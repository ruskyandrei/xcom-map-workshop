"""Making made shapes from numbers (the made shells plan, section 7.1, its first half): a small library a generator
script calls, as the private prefab and project writers are called, to write a shell record's numbers
(tools/bake/made_shell.py's) without writing them by hand.

Profiles (lines in (u, v), as a sweep's or a turn's profile holds them: [[u, v], or [u, v, {options}], ...], a point's
options for the stretch from it to the next):
  line(*points, skin, band)       straight stretches; a band across the whole line shared out by length
  arc(centre, radius, start, end) an arc (degrees, counter-clockwise from +u), in stretches of 90 degrees at most
  join(*lines)                    lines end to end, one point where one ends and the next starts
  fillet(points, radius, at)      corners rounded by arcs tangent to both stretches
  offset(points, distance)        the line moved to its left (behind a surface that faces its right); arcs as chords
  mirror(points, axis), symmetric(half, axis)   a line mirrored about u = axis (still facing its right), or made
                                  whole from its right half
  rect, circle, bullnose, cove, batter          ready ones (closed, counter-clockwise: facing out)
  from_piece(piece, plane, ...)   a kit piece's own section (kit.section) as a profile: its points from an anchor,
                                  each stretch's skin and its band the piece's own texture coordinates
Paths (a sweep's path, {closed, points [[x, y, z, {options}] ...]}):
  polyline, arc_path (tangent runs with rounded corners: the arc exactly), rounded_rect, loop_round(tiles) (the outline
  of a set of tiles, offset and rounded), offset_path (in plan), from_piece_edge (a kit piece's open edge, simplified)
Parts and their joins:
  sweep, turn, plate, loft (the numbers fit.bridge writes), opening (numbers only: {s0, s1, t0, t1}),
  cut_for_floors(shell, floors, ...)   a shape cut in two at the height a building's boxes give by F-87's rule
                                  (plan 6.5), each record read against the rule before it is given back
Records:
  look, skin, Skins               a skin's look and map, and a record's list of them (each added once)
  catalogue_band(material, ...)   a band of the band catalogue (bands.py's bands.json) as a line's band and its
                                  world height and repeat
  record(donor, skins, parts)     a record's fields ({from, components, generated}), checked
  check_record(record)            the compiler's own rule (tools/editor/made_edits.py MadeEdits.shell_valid, which
                                  asks made_shell.check and its limits) and the Build's (made_shell.build_all): the
                                  errors and notes it gives, the meshes, triangles, collision elements and box

The frames: a sweep's profile point (u, v) stands at u across and v up seen from ahead looking back along the path:
+u lies to the left of the path seen from above (inside a counter-clockwise loop), as made_shell_sweep.py has it.
"""
import copy
import json
import math
from pathlib import Path
import sys

import numpy as np

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))       # tools/paths.py
import paths  # noqa: E402

paths.use('shapes', 'bake', 'viewer', 'upk', 'editor')
import kit  # noqa: E402
import made_shell  # noqa: E402
import made_shell_profile as prof  # noqa: E402
import outline  # noqa: E402

TOLERANCE = made_shell.TOLERANCE
TILE = 96.0
MARGIN = 20.0       # floor_listing.MARGIN: a piece is a floor's when its bottom is more than this under a box's top
SLACK = 2.0         # buildings.SLACK: a box this near a floor's box touches it


class MakeError(ValueError):
    """Numbers the making tools can't make: what and why."""


def _opts(p):
    return dict(p[2]) if len(p) > 2 and isinstance(p[2], dict) else {}


def pt(u, v, **options):
    """A line's point: [u, v] or [u, v, {options}] (rounded to a thousandth)."""
    out = [round(float(u), 4), round(float(v), 4)]
    options = {k: v for k, v in options.items() if v is not None}
    return out + [options] if options else out


def _with(p, **options):
    """Point p with options set (None removes one)."""
    o = _opts(p)
    for k, v in options.items():
        if v is None:
            o.pop(k, None)
        else:
            o[k] = v
    return [p[0], p[1], o] if o else [p[0], p[1]]


def exact_band(v0, v1):
    """The band [a, b] that made_shell_profile.expand draws as exactly v0 to v1: it pulls a band in by its inset at
    both ends (so the next band never bleeds in); a stretch carried on from a piece's own coordinates must not move,
    so the inset is given back here."""
    span = v1 - v0
    if span == 0:
        return [round(v0, 6), round(v1, 6)]
    s = math.copysign(1.0, span)
    widen = prof.BAND_INSET if abs(span) >= 2 * prof.BAND_INSET else abs(span) / 2.0
    return [round(v0 - s * widen, 6), round(v1 + s * widen, 6)]


# ---------------------------------------------------------------------------------------------------- profiles
def line(*points, skin=None, band=None, crease=None):
    """Straight stretches through `points` ((u, v) pairs). `skin` is the first stretch's (the rest take it on);
    `band` [v0, v1] is laid across the whole line, each stretch its share by length; `crease` marks every point."""
    pts = [(float(p[0]), float(p[1])) for p in points]
    if len(pts) < 2:
        raise MakeError('a line needs two points or more')
    lengths = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
    total = sum(lengths) or 1.0
    out, run = [], 0.0
    for k, (u, v) in enumerate(pts):
        o = {}
        if k == 0 and skin is not None:
            o['skin'] = int(skin)
        if band is not None and k < len(lengths):
            a = band[0] + (band[1] - band[0]) * run / total
            b = band[0] + (band[1] - band[0]) * (run + lengths[k]) / total
            o['band'] = [round(a, 6), round(b, 6)]
            run += lengths[k]
        if crease is not None:
            o['crease'] = bool(crease)
        out.append(pt(u, v, **o))
    return out


def arc(centre, radius, start, end, skin=None, band=None):
    """An arc about `centre` of `radius` from angle `start` to `end` (degrees, counter-clockwise from +u; end under
    start turns clockwise), as stretches of 90 degrees at most, each carrying its bulge; `band` shared by length."""
    turn = float(end) - float(start)
    if abs(turn) < 1e-9 or radius <= 0:
        raise MakeError('an arc needs a radius and a turn')
    n = max(1, int(math.ceil(abs(turn) / 90.0 - 1e-9)))
    step = turn / n
    bulge = math.tan(math.radians(step) / 4.0)
    out = []
    for k in range(n + 1):
        a = math.radians(float(start) + step * k)
        o = {}
        if k < n:
            o['arc'] = round(bulge, 9)
            if k == 0 and skin is not None:
                o['skin'] = int(skin)
            if band is not None:
                o['band'] = [round(band[0] + (band[1] - band[0]) * k / n, 6),
                             round(band[0] + (band[1] - band[0]) * (k + 1) / n, 6)]
        out.append(pt(centre[0] + radius * math.cos(a), centre[1] + radius * math.sin(a), **o))
    return out


def join(*lines, tolerance=1e-6):
    """Lines end to end: where one ends at the next's start the two points are one, with the next's options (its
    first stretch's)."""
    out = []
    for ln in lines:
        ln = [list(p) for p in ln]
        if out and ln and math.dist(out[-1][:2], ln[0][:2]) <= tolerance:
            keep = _opts(out[-1])
            merged = dict(_opts(ln[0]))
            if 'crease' in keep and 'crease' not in merged:
                merged['crease'] = keep['crease']
            out[-1] = [out[-1][0], out[-1][1], merged] if merged else [out[-1][0], out[-1][1]]
            ln = ln[1:]
        out += ln
    return out


def _band_at(p_opts, f):
    b = p_opts.get('band')
    return None if b is None else b[0] + (b[1] - b[0]) * f


def fillet(points, radius, at=None, closed=False):
    """The line with its corners (every point between two straight stretches, or those numbered in `at`) rounded by
    an arc of `radius` tangent to both stretches. A band is shared between the stretch, the arc and the next stretch
    by length. MakeError where a radius is too large for its stretches."""
    pts = [list(p) for p in points]
    n = len(pts)
    corners = set(range(n) if closed else range(1, n - 1)) if at is None else {k % n for k in at}
    cut = {}
    for k in sorted(corners):
        if not closed and (k == 0 or k == n - 1):
            continue
        a, p, b = pts[k - 1], pts[k], pts[(k + 1) % n]
        if _opts(a).get('arc') or _opts(p).get('arc'):
            continue                        # (a corner of an arc is not filleted)
        t_in = np.subtract(p[:2], a[:2])
        t_out = np.subtract(b[:2], p[:2])
        l_in, l_out = float(np.linalg.norm(t_in)), float(np.linalg.norm(t_out))
        t_in, t_out = t_in / l_in, t_out / l_out
        cos = max(-1.0, min(1.0, float(t_in @ t_out)))
        angle = math.acos(cos)
        if angle < 1e-6:
            continue
        d = radius * math.tan(angle / 2.0)
        cut[k] = (d, l_in, l_out, t_in, t_out, angle, math.copysign(1.0, t_in[0] * t_out[1] - t_in[1] * t_out[0]))
    for k, (d, l_in, l_out, *_) in cut.items():
        before = cut.get((k - 1) % n, (0.0,))[0] if (closed or k - 1 >= 0) else 0.0
        after = cut.get((k + 1) % n, (0.0,))[0] if (closed or k + 1 < n) else 0.0
        if d + before > l_in + 1e-6 or d + after > l_out + 1e-6:
            raise MakeError('point %d: a fillet of radius %g needs %.1f of each stretch beside it' % (k, radius, d))
    out = []
    for k, p in enumerate(pts):
        if k not in cut:
            out.append(p)
            continue
        d, l_in, l_out, t_in, t_out, angle, sign = cut[k]
        prev_opts = _opts(pts[k - 1])
        here = _opts(p)
        start = np.subtract(p[:2], t_in * d)
        end = np.add(p[:2], t_out * d)
        # the stretch coming in ends at `start`: its band shortened
        if out and prev_opts.get('band') is not None:
            seg_start = cut.get((k - 1) % n, (0.0,))[0] if (k - 1) % n in cut else 0.0
            f = (l_in - d) / l_in
            b = prev_opts['band']
            lo = b[0] if seg_start == 0 else b[0]
            out[-1] = _with(out[-1], band=[round(lo, 6), round(b[0] + (b[1] - b[0]) * f, 6)])
        arc_opts = {k2: v for k2, v in here.items() if k2 in ('skin',)}
        arc_opts['arc'] = round(sign * math.tan(angle / 4.0), 9)
        vin = _band_at(prev_opts, (l_in - d) / l_in) if prev_opts.get('band') is not None else None
        vout = _band_at(here, d / l_out) if here.get('band') is not None else None
        if vin is not None and vout is not None:
            arc_opts['band'] = [round(vin, 6), round(vout, 6)]
        out.append(pt(start[0], start[1], **arc_opts))
        end_opts = {k2: v for k2, v in here.items() if k2 not in ('arc', 'crease')}
        if here.get('band') is not None:
            end_opts['band'] = [round(_band_at(here, d / l_out), 6), here['band'][1]]
        out.append(pt(end[0], end[1], **end_opts))
    return out


def dense(points, closed=False, tolerance=TOLERANCE):
    """The line with its arcs cut into chords by `tolerance`, each chord keeping its stretch's skin and its share of
    the band, the arc's own points smooth (crease False)."""
    pts = [list(p) for p in points]
    n = len(pts)
    out = []
    for k in range(n if closed else n - 1):
        a, b = pts[k], pts[(k + 1) % n]
        o = _opts(a)
        bulge = float(o.get('arc') or 0.0)
        chain = outline.arc(tuple(a[:2]), tuple(b[:2]), bulge, tolerance) + [tuple(b[:2])]
        lengths = [math.dist(p, q) for p, q in zip(chain, chain[1:])]
        total, run = sum(lengths) or 1.0, 0.0
        for i, q in enumerate(chain[:-1]):
            c = {key: v for key, v in o.items() if key in ('skin',) and i == 0}
            if i == 0 and 'crease' in o:
                c['crease'] = o['crease']
            if i > 0:
                c['crease'] = False
            if o.get('band') is not None:
                c['band'] = [round(_band_at(o, run / total), 6), round(_band_at(o, (run + lengths[i]) / total), 6)]
            run += lengths[i]
            out.append(pt(q[0], q[1], **c))
    if not closed:
        last = pts[-1]
        out.append(pt(last[0], last[1], **{k: v for k, v in _opts(last).items() if k == 'crease'}))
    return out


def offset(points, distance, closed=False, tolerance=TOLERANCE):
    """The line moved `distance` to its left (negative: its right): behind a surface that faces its right. Its arcs
    are taken as chords (dense); each point keeps its options (a band stays the stretch's)."""
    pts = dense(points, closed, tolerance) if any(_opts(p).get('arc') for p in points) else [list(p) for p in points]
    moved = outline.offset([tuple(p[:2]) for p in pts], distance, closed)
    return [pt(q[0], q[1], **_opts(p)) for p, q in zip(pts, moved)]


def mirror(points, axis=0.0):
    """The line mirrored about u = axis, its order turned so that its surface still faces its right: each stretch
    keeps its skin, bulge and band (the band turned round), each point its crease."""
    pts = [list(p) for p in points]
    n = len(pts)
    out = []
    for j in range(n):
        p = pts[n - 1 - j]
        o = {}
        if 'crease' in _opts(p):
            o['crease'] = _opts(p)['crease']
        if j < n - 1:
            stretch = _opts(pts[n - 2 - j])           # the old stretch from n-2-j to n-1-j, now from j to j+1
            for key in ('arc', 'skin'):
                if key in stretch:
                    o[key] = stretch[key]
            if 'band' in stretch:
                o['band'] = [stretch['band'][1], stretch['band'][0]]
        out.append(pt(2 * axis - p[0], p[1], **o))
    # (a skin is taken on by the stretches after it: give each stretch its skin outright)
    return _skins_outright(out, points)


def _skins_outright(out, original):
    """Each stretch of `out` (a mirror of `original`) given the skin it had in `original`."""
    n = len(original)
    skins, cur = [], 0
    for k in range(n - 1):
        cur = _opts(original[k]).get('skin', cur)
        skins.append(cur)
    fixed = []
    for j, p in enumerate(out):
        if j < n - 1:
            p = _with(p, skin=skins[n - 2 - j])
        fixed.append(p)
    return fixed


def symmetric(half, axis=0.0):
    """A whole line from its right half: `half` drawn from its right end to the axis (u = axis), its mirror carrying
    on from there to the left end (a vault's profile from its right foot over the crown to its left foot)."""
    if abs(half[-1][0] - axis) > 1e-6:
        raise MakeError('a half ends on its axis (u = %g; it ends at %g)' % (axis, half[-1][0]))
    return join(half, mirror(half, axis))


def rect(u0, v0, u1, v1, skin=None):
    """A closed rectangle, counter-clockwise (facing out)."""
    return [pt(u0, v0, skin=skin), pt(u1, v0), pt(u1, v1), pt(u0, v1)]


def circle(radius, centre=(0.0, 0.0), skin=None):
    """A closed circle of four quarter arcs, counter-clockwise (facing out): a pipe's profile."""
    cu, cv = centre
    b = round(math.tan(math.pi / 8), 9)
    return [pt(cu + radius, cv, arc=b, skin=skin), pt(cu, cv + radius, arc=b), pt(cu - radius, cv, arc=b),
            pt(cu, cv - radius, arc=b)]


def bullnose(height, depth, radius, skin=None):
    """A kerb's or a cornice's block, closed: from (0, 0) along the bottom to `depth`, up its front, its front top
    corner rounded by `radius`, back along its top to u = 0. Counter-clockwise: facing out."""
    if not 0 < radius <= min(height, depth):
        raise MakeError('a bullnose radius is above 0 and no more than its height and depth')
    return [pt(0, 0, skin=skin), pt(depth, 0), pt(depth, height - radius, arc=round(math.tan(math.pi / 8), 9)),
            pt(depth - radius, height), pt(0, height)]


def cove(radius, skin=None):
    """A cove filling the corner of a wall (u = 0) and a ceiling (v = 0) above it, its face a quarter round hollowed
    toward the corner: closed, from the wall at v = -radius round the hollow to the ceiling at u = radius, then to the
    corner. Counter-clockwise: facing out."""
    return [pt(0, -radius, arc=round(-math.tan(math.pi / 8), 9), skin=skin), pt(radius, 0), pt(0, 0)]


def batter(height, bottom, top, back='vertical', skin=None):
    """A battered wall's section, closed: `bottom` wide at v = 0 and `top` wide at `height`, its face toward +u
    leaning back; back 'vertical' (its back at u = 0) or 'both' (both faces lean, centred on u = 0)."""
    if back == 'vertical':
        return [pt(0, 0, skin=skin), pt(bottom, 0), pt(top, height), pt(0, height)]
    return [pt(-bottom / 2, 0, skin=skin), pt(bottom / 2, 0), pt(top / 2, height), pt(-top / 2, height)]


def _placed(piece, place):
    """A copy of the piece placed by `place` (a 4 x 4 matrix from its mesh's frame to the record's; None: its own
    matrix, the record's frame the world's)."""
    if place is None:
        return piece
    out = copy.copy(piece)
    out.matrix = np.asarray(place, float).reshape(4, 4)
    return out


def _merge_short(fpts, fuv, fslot, ftri, least):
    """from_piece's cut stretches (points, their UVs, each stretch's slot and triangle; lists, changed in place) with
    each stretch under `least` long merged into a neighbour of its slot: the point between them left out, so the
    merged stretch runs from the one's far end to the other's (its triangle the longer's). The first and last points
    stay. Returns how many were merged."""
    merged = 0
    while True:
        lengths = [math.dist(fpts[k], fpts[k + 1]) for k in range(len(fslot))]
        best = None
        for j in range(1, len(fpts) - 1):
            a, b = lengths[j - 1], lengths[j]
            if min(a, b) < least and fslot[j - 1] == fslot[j] and (best is None or min(a, b) < best[0]):
                best = (min(a, b), j)
        if best is None:
            return merged
        j = best[1]
        if lengths[j] > lengths[j - 1]:
            ftri[j - 1] = ftri[j]
        del fpts[j], fuv[j], fslot[j], ftri[j]
        merged += 1


def from_piece(piece, plane, anchor=None, reach=None, place=None, least=1.0):
    """A kit piece's own section as a profile (the plan's mapping "as its piece"). `plane`: (point, normal) in the
    record's frame (the piece placed there by `place`; see _placed), its normal the way a sweep's path goes; `anchor`:
    the point of the record's frame the profile's origin stands at, in the plane (the cut's chain nearest it is
    taken; the profile's points stay where the piece's are about the anchor itself, wherever on or off the chain it
    lies, so a path through it lays the made surface on the piece's; left out, the longest chain's start, the
    origin); `reach`: how far along the chain from the anchor's end to take (left out, all);
    `least`: a stretch of the cut shorter than this is merged into its neighbour of the same material (the point
    between left out, a note said), since a sweep along a stretch under a unit is all slivers (G8).

    Returns dict(points, closed, skins: [dict(slot, material, look)], plane, anchor (on the chain), gap (from the
    anchor given to the chain's end), chain (kit's),
    rates: {skin: the change of the texture's u a unit along the normal, over that skin's stretches}, u: {skin: its
    texture's u at the anchor's end, the middle over its stretches}, uSpread: {skin: how far its u strays across the
    profile, in repeats}, notes). Each stretch takes its slot's skin and, as its band, the piece's own v at its two
    ends (exact_band): the texture across is the piece's. The texture along is u: where the piece lays u across and
    v along, a note says so."""
    P = _placed(piece, place)
    point, normal = np.asarray(plane[0], float), np.asarray(plane[1], float)
    normal = normal / np.linalg.norm(normal)
    cut = kit.section(P, (point, normal), 'world')
    chains = cut['chains']
    if not chains:
        raise MakeError('the plane cuts nothing of %s' % (piece.name or piece.mesh))
    notes = []
    gap = 0.0
    inner = None            # where the anchor stands inside a chain: (segment, share along it)
    if anchor is None:
        chain = chains[0]
        at_end = 'start'
    else:
        anchor = np.asarray(anchor, float)
        best = None
        for c in chains:
            pts = np.array(c['points'])
            seq = np.vstack([pts, pts[:1]]) if c['closed'] else pts
            near = (np.inf, 0, 0.0)
            for k in range(len(seq) - 1):
                a, b = seq[k], seq[k + 1]
                ab = b - a
                ll = float(ab @ ab)
                t = 0.0 if ll < 1e-12 else min(max(float((anchor - a) @ ab) / ll, 0.0), 1.0)
                d = float(np.linalg.norm(a + t * ab - anchor))
                if d < near[0]:
                    near = (d, k, t)
            if best is None or near[0] < best[0][0]:
                best = (near, c)
        (gap, k_near, t_near), chain = best
        pts = np.array(chain['points'])
        ends = [float(np.linalg.norm(pts[0] - anchor)), float(np.linalg.norm(pts[-1] - anchor))]
        if not chain['closed'] and min(ends) <= gap + 1.0:
            at_end = 'start' if ends[0] <= ends[1] else 'end'
        else:
            at_end, inner = 'inside', (k_near, t_near)
            if reach is not None:
                notes.append('the anchor stands inside the cut, not at its end: the whole section is taken (no reach)')
        if gap > 4.0:
            notes.append('the anchor lies %.1f from the cut' % gap)
    pts = np.array(chain['points'])
    flat = np.array(chain['flat'])
    segs = chain['segments']
    uv = [np.array(s['uv']) for s in segs]
    # the stretch from the anchor's end, `reach` long (a chain ending at the anchor walked from there for the cut,
    # then turned back so that it still faces its right); an anchor inside the chain: all of it
    order = list(range(len(segs)))
    backwards = at_end == 'end' and not chain['closed']
    if backwards:
        order = order[::-1]
    keep, left = [], reach if (reach is not None and at_end != 'inside') else math.inf
    for k in order:
        L = segs[k]['length']
        if left <= 1e-9:
            break
        if L <= left + 1e-9:
            keep.append((k, 1.0))
            left -= L
        else:
            keep.append((k, left / L))
            left = 0.0
    fpts, fuv, fslot, ftri = [], [], [], []
    for k, f in keep:
        a, b = flat[k], flat[(k + 1) % len(flat)]
        ua, ub = uv[k][0], uv[k][1]
        if backwards:
            a, b, ua, ub = b, a, ub, ua         # (walked backwards: the segment's far end first)
        if f < 1.0:
            b = a + (b - a) * f
            ub = ua + (ub - ua) * f
        if not fpts:
            fpts.append(a)
            fuv.append(ua)
        fpts.append(b)
        fuv.append(ub)
        fslot.append(segs[k]['slot'])
        ftri.append(segs[k].get('triangle'))
    merged = _merge_short(fpts, fuv, fslot, ftri, least)
    if merged:
        notes.append('%d stretch%s under %g units long merged into %s neighbour%s (a sweep along such a stretch is all '
                     'slivers)' % (merged, '' if merged == 1 else 'es', least, 'its' if merged == 1 else 'their',
                                   '' if merged == 1 else 's'))
    if backwards:
        fpts, fuv, fslot, ftri = fpts[::-1], fuv[::-1], fslot[::-1], ftri[::-1]
        origin, anchor_point = fpts[-1], pts[-1]
    elif inner is not None:
        k, t = inner
        a, b = flat[k], flat[(k + 1) % len(flat)]
        pa, pb = pts[k], pts[(k + 1) % len(pts)]
        origin, anchor_point = a + (b - a) * t, pa + (pb - pa) * t
    else:
        origin, anchor_point = fpts[0], pts[0]
    if anchor is not None:
        # (the profile about the anchor itself, not about the chain's point nearest it: an anchor a few units off the
        # chain, as one given at a roof edge's ridge beside its rounded top, would otherwise move the whole made part
        # that far off the piece, unsaid under the 4 units of the note below)
        origin = np.asarray(cut['plane']['axes'], float) @ anchor
    slots = []
    for s in fslot:
        if s not in slots:
            slots.append(s)
    skins = [dict(slot=s, material=piece.material(s),
                  look=dict(mesh=piece.mesh, material=piece.material(s),
                            **({'map': piece.source['map']} if piece.source and piece.source.get('map') else {}),
                            slot=int(s))) for s in slots]
    closed = bool(chain['closed']) and reach is None
    out = []
    for k, q in enumerate(fpts[:-1] if closed else fpts):
        o = {}
        if k < len(fslot):
            o['skin'] = slots.index(fslot[k])
            o['band'] = exact_band(float(fuv[k][1]), float(fuv[k + 1][1]))
        out.append(pt(q[0] - origin[0], q[1] - origin[1], **o))
    # the texture along: u's change a unit along the normal on each skin's triangles
    pos, tris, _ = kit.framed(P, 'world')
    gu, gv, _ = kit.gradients(pos, P.uv0, tris)
    rates, us, spread = {}, {}, {}
    along_v = 0.0
    for i, s in enumerate(slots):
        rows = [(ftri[k], math.dist(fpts[k], fpts[k + 1]), fuv[k], fuv[k + 1]) for k in range(len(fslot))
                if fslot[k] == s and ftri[k] is not None]
        if not rows:
            continue
        w = np.array([r[1] for r in rows])
        du = np.array([float(gu[r[0]] @ normal) for r in rows])
        dv = np.array([float(gv[r[0]] @ normal) for r in rows])
        rates[i] = float(np.average(du, weights=w)) if w.sum() > 0 else 0.0
        along_v += float(np.average(np.abs(dv), weights=w)) - float(np.average(np.abs(du), weights=w))
        u_all = np.array([r[2][0] for r in rows] + [rows[-1][3][0]])
        us[i] = float(np.median(u_all))
        spread[i] = round(float(u_all.max() - u_all.min()), 4)
    if along_v > 0:
        notes.append('the piece lays its texture with v along this run (bands along v): a made part runs u along, so '
                     'its texture lies a quarter turned from the piece\'s')
    return dict(points=out, closed=closed, skins=skins, plane=dict(point=[float(v) for v in point],
                                                                  normal=[float(v) for v in normal]),
                anchor=[float(v) for v in anchor_point], chain=chain, rates=rates, u=us, uSpread=spread, notes=notes,
                gap=round(float(gap), 4))


# ---------------------------------------------------------------------------------------------------- paths
def _p3(p, **options):
    out = [round(float(p[0]), 4), round(float(p[1]), 4), round(float(p[2]), 4)]
    o = dict(p[3]) if len(p) > 3 and isinstance(p[3], dict) else {}
    o.update({k: v for k, v in options.items() if v is not None})
    return out + [o] if o else out


def polyline(points, closed=False, corner=None, radius=None, scale=None, roll=None):
    """A path through `points` ((x, y, z), or (x, y, z, {options})): with corner 'round' and a radius, each point
    where two runs meet rounded (an open path's ends are not corners); with corner 'fillet' and a radius, each a
    mitre whose crease is rounded off (every profile point's line on its own arc, as the game's rounded hips and
    valleys: made_shell_sweep.py); `scale` and `roll` on every point."""
    pts = [list(p) for p in points]
    n = len(pts)
    out = []
    for k, p in enumerate(pts):
        o = {}
        inner = closed or 0 < k < n - 1
        if corner in ('round', 'fillet') and inner:
            o.update(corner=corner, radius=float(radius))
        if scale is not None:
            o['scale'] = float(scale)
        if roll is not None:
            o['roll'] = float(roll)
        out.append(_p3(p, **o))
    return dict(closed=bool(closed), points=out)


def arc_path(centre, radius, start, end, z=0.0):
    """A level path along an arc about `centre` (x, y) of `radius` from angle `start` to `end` (degrees,
    counter-clockwise from +x): runs tangent to the arc meeting at rounded corners of the arc's radius, each turning
    90 degrees at most, so the sweep draws the arc itself (cut by its tolerance)."""
    turn = float(end) - float(start)
    if abs(turn) < 1e-9 or radius <= 0:
        raise MakeError('an arc path needs a radius and a turn')
    n = max(1, int(math.ceil(abs(turn) / 90.0 - 1e-9)))
    step = math.radians(turn / n)
    cx, cy = centre
    a0 = math.radians(start)
    pts = [[cx + radius * math.cos(a0), cy + radius * math.sin(a0), z]]
    for k in range(n):
        mid = a0 + step * (k + 0.5)
        reach = radius / math.cos(step / 2.0)       # the corner where the tangents at the step's ends meet
        pts.append([cx + reach * math.cos(mid), cy + reach * math.sin(mid), z, dict(corner='round', radius=float(radius))])
        a1 = a0 + step * (k + 1)
        pts.append([cx + radius * math.cos(a1), cy + radius * math.sin(a1), z])
    # (the points where two steps meet lie on the arc between two corners: dropped, the runs meeting in line there)
    keep = [pts[0]] + [p for k, p in enumerate(pts[1:-1], 1) if k % 2 == 1] + [pts[-1]]
    return dict(closed=False, points=[_p3(p) for p in keep])


def rounded_rect(x0, y0, x1, y1, radius, z=0.0):
    """A closed level path round a rectangle, counter-clockwise seen from above, its corners rounded by `radius`
    (0: mitred)."""
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    o = dict(corner='round', radius=float(radius)) if radius > 0 else {}
    return dict(closed=True, points=[_p3((x, y, z), **o) for x, y in corners])


def tile_outlines(tiles, tile=TILE, corner=(0.0, 0.0)):
    """The outlines of a set of tiles ((i, j) pairs, tile i from corner x + i * tile): [[(x, y)]], each outer one
    counter-clockwise and each hole clockwise seen from above, the points where it turns only."""
    cells = {(int(i), int(j)) for i, j in tiles}
    if not cells:
        raise MakeError('no tiles')
    edges = {}
    for i, j in cells:
        for (a, b), (di, dj) in ((((i, j), (i + 1, j)), (0, -1)), (((i + 1, j), (i + 1, j + 1)), (1, 0)),
                                 (((i + 1, j + 1), (i, j + 1)), (0, 1)), (((i, j + 1), (i, j)), (-1, 0))):
            if (i + di, j + dj) not in cells:
                edges.setdefault(a, []).append(b)
    loops = []
    while edges:
        start = next(iter(edges))
        loop, at = [start], start
        prev_dir = None
        while True:
            outs = edges[at]
            if len(outs) > 1 and prev_dir is not None:
                # (two tiles touching at a corner only: turn left first, keeping the loops apart)
                outs.sort(key=lambda b: -((prev_dir[0] * (b[1] - at[1]) - prev_dir[1] * (b[0] - at[0]))))
            nxt = outs.pop(0)
            if not outs:
                del edges[at]
            prev_dir = (nxt[0] - at[0], nxt[1] - at[1])
            at = nxt
            if at == start:
                break
            loop.append(at)
        # the points where it turns only
        n = len(loop)
        turns = [loop[k] for k in range(n) if (loop[k][0] - loop[k - 1][0], loop[k][1] - loop[k - 1][1]) !=
                 (loop[(k + 1) % n][0] - loop[k][0], loop[(k + 1) % n][1] - loop[k][1])]
        loops.append([(corner[0] + tile * i, corner[1] + tile * j) for i, j in turns])
    loops.sort(key=lambda L: -abs(outline.area(L)))
    return loops


def loop_round(tiles, offset=0.0, radius=0.0, z=0.0, tile=TILE, corner=(0.0, 0.0)):
    """The outline of a set of tiles as closed level paths (the plan's loop_round): each outer outline counter-clockwise
    seen from above (so a profile's +u lies inside it), each hole clockwise, moved `offset` outward (negative: in)
    and its corners rounded by `radius` where it fits (a corner whose runs are too short for it takes the most they
    allow, said in the result's notes). Returns dict(paths, notes)."""
    notes = []
    paths_out = []
    for L in tile_outlines(tiles, tile, corner):
        moved = outline.offset(L, -offset, closed=True) if offset else L      # (left of a ccw outline is inside)
        n = len(moved)
        pts = []
        for k, (x, y) in enumerate(moved):
            o = {}
            if radius > 0:
                a, b = moved[k - 1], moved[(k + 1) % n]
                room = min(math.dist(a, (x, y)), math.dist((x, y), b)) / 2.0
                r = radius
                t_in = np.subtract((x, y), a) / max(math.dist(a, (x, y)), 1e-9)
                t_out = np.subtract(b, (x, y)) / max(math.dist((x, y), b), 1e-9)
                half = math.acos(max(-1.0, min(1.0, float(t_in @ t_out)))) / 2.0
                if half > 1e-6 and r * math.tan(half) > room:
                    r = room / math.tan(half)
                    notes.append('corner (%.0f, %.0f): radius %.1f where its runs allow no more' % (x, y, r))
                if half > 1e-6:
                    o = dict(corner='round', radius=round(max(r, 0.5), 3))
            pts.append(_p3((x, y, z), **o))
        paths_out.append(dict(closed=True, points=pts))
    return dict(paths=paths_out, notes=notes)


def offset_path(path, distance):
    """A path moved `distance` sideways in plan (to its left seen from above, the profile's +u side; negative to its
    right), its heights and options kept, a rounded corner's radius grown or shrunk as the offset runs outside or
    inside its turn (at least 0.5)."""
    pts = path['points']
    closed = bool(path.get('closed'))
    plan = [(float(p[0]), float(p[1])) for p in pts]
    moved = outline.offset(plan, distance, closed)
    n = len(pts)
    out = []
    for k, (p, q) in enumerate(zip(pts, moved)):
        o = dict(p[3]) if len(p) > 3 and isinstance(p[3], dict) else {}
        if o.get('corner') == 'round' and (closed or 0 < k < n - 1):
            a, c = plan[k - 1], plan[(k + 1) % n]
            turn = (plan[k][0] - a[0]) * (c[1] - plan[k][1]) - (plan[k][1] - a[1]) * (c[0] - plan[k][0])
            # a left turn (counter-clockwise) has its centre on the left: moving left shrinks the radius
            o['radius'] = round(max(0.5, o['radius'] - distance if turn > 0 else o['radius'] + distance), 3)
        out.append(_p3((q[0], q[1], p[2]), **o) if o else _p3((q[0], q[1], p[2])))
    return dict(closed=closed, points=out)


def simplify3(points, tolerance):
    """A line in space with the points it can do without (Douglas-Peucker: none further than `tolerance` from what is
    kept), its ends kept."""
    pts = np.asarray(points, float)
    if len(pts) < 3:
        return pts
    keep = {0, len(pts) - 1}
    stack = [(0, len(pts) - 1)]
    while stack:
        i, j = stack.pop()
        if j <= i + 1:
            continue
        a, b = pts[i], pts[j]
        ab = b - a
        ll = float(ab @ ab)
        mid = pts[i + 1:j]
        if ll < 1e-12:
            d = np.linalg.norm(mid - a, axis=1)
        else:
            t = np.clip((mid - a) @ ab / ll, 0, 1)
            d = np.linalg.norm(mid - (a + t[:, None] * ab), axis=1)
        k = int(np.argmax(d))
        if d[k] > tolerance:
            keep.add(i + 1 + k)
            stack += [(i, i + 1 + k), (i + 1 + k, j)]
    return pts[sorted(keep)]


def from_piece_edge(edge, part=None, tolerance=1.0, reverse=False):
    """A path along a kit piece's open edge (a loop of kit.edges, its points in the record's frame: the piece placed
    there), simplified within `tolerance`. `part`: (first, last) point numbers of the loop to take (inclusive; a
    closed loop's may wrap round), or a function of a point saying whether to take it (the longest run of points it
    takes); `reverse` turns it round. A closed loop taken whole stays closed."""
    pts = np.asarray(edge['points'] if isinstance(edge, dict) else edge, float)
    closed = bool(edge.get('closed')) if isinstance(edge, dict) else False
    if part is not None:
        if callable(part):
            ok = [bool(part(p)) for p in pts]
            best, cur = (0, -1), None
            seq = list(range(len(pts))) + (list(range(len(pts))) if closed else [])
            run = []
            for k in seq:
                if ok[k] and (not run or len(run) < len(pts)):
                    run.append(k)
                else:
                    if len(run) > best[1] - best[0] + 1:
                        best = (run[0], run[-1]) if run else best
                        cur = list(run)
                    run = []
            if len(run) > (len(cur) if cur else 0):
                cur = list(run)
            if not cur:
                raise MakeError('no point of the edge is taken')
            idx = cur
        else:
            i0, i1 = part
            idx = list(range(i0, i1 + 1)) if i1 >= i0 else list(range(i0, len(pts))) + list(range(0, i1 + 1))
        pts = pts[idx]
        closed = False
    if reverse:
        pts = pts[::-1]
    if closed:
        simple = simplify3(np.vstack([pts, pts[:1]]), tolerance)[:-1]
    else:
        simple = simplify3(pts, tolerance)
    return dict(closed=closed, points=[_p3(p) for p in simple])


# ---------------------------------------------------------------------------------------------------- parts
def _place(part, at, turn):
    if at is not None:
        part['at'] = [round(float(v), 4) for v in at]
    if turn is not None:
        part['turn'] = [round(float(v), 4) for v in turn]
    return part


def _profile(profile, closed, sides):
    if isinstance(profile, dict):
        out = dict(profile)
    else:
        out = dict(closed=bool(closed), points=[list(p) for p in profile])
    if sides is not None:
        out['sides'] = int(sides)
    return out


def sweep(profile, path, ends=None, end_skin=None, closed=False, sides=None, at=None, turn=None):
    """A sweep part: `profile` (a line, or {closed, points, sides}; `closed` for a line) along `path` (a path, or a
    list of points: a polyline)."""
    if not isinstance(path, dict):
        path = polyline(path)
    part = dict(kind='sweep', profile=_profile(profile, closed, sides), path=copy.deepcopy(path))
    if ends is not None:
        part['ends'] = list(ends)
    if end_skin is not None:
        part['endSkin'] = int(end_skin)
    return _place(part, at, turn)


def turn(profile, start=None, end=None, ends=None, end_skin=None, closed=False, sides=None, at=None, turn=None):
    """A turn part: `profile` in (r, z) turned about the part's z axis from `start` to `end` (degrees; left out, all
    the way round)."""
    part = dict(kind='turn', profile=_profile(profile, closed, sides))
    if start is not None:
        part['from'] = float(start)
    if end is not None:
        part['to'] = float(end)
    if ends is not None:
        part['ends'] = list(ends)
    if end_skin is not None:
        part['endSkin'] = int(end_skin)
    return _place(part, at, turn)


def plate(outline_points, z0, z1, holes=(), skin=None, edge_skin=None, faces=None, at=None, turn=None):
    """A plate part: an outline (points (x, y) or [x, y, {options}]) with holes, from z0 to z1."""
    def line_of(points):
        return [list(p) if len(p) > 2 else [round(float(p[0]), 4), round(float(p[1]), 4)] for p in points]
    part = dict(kind='plate', outline=line_of(outline_points), z0=float(z0), z1=float(z1))
    if holes:
        part['holes'] = [line_of(h) for h in holes]
    if skin is not None:
        part['skin'] = int(skin)
    if edge_skin is not None:
        part['edgeSkin'] = int(edge_skin)
    if faces is not None:
        part['faces'] = list(faces)
    return _place(part, at, turn)


def loft(sections, closed=False, at=None, turn=None):
    """A loft part's numbers (the plan's 3.3, `kind: 'loft', sections`): sections of the same point count, each a
    list of points in the part's frame [x, y, z] or [x, y, z, {skin?, band?, crease?}] (a point's options for the
    stretch from it to the next within its section), `closed` where each section is a loop. Each is written as the
    loft's free section ({free: true, points}: made_shell_loft.py), which stands in no plane; the first section's
    options are every section's, so a later one's are left off."""
    counts = {len(s) for s in sections}
    if len(sections) < 2 or len(counts) != 1:
        raise MakeError('a loft needs two sections or more, all of the same point count')
    out = []
    for k, s in enumerate(sections):
        pts = [_p3(p) for p in s]
        if k:
            pts = [p[:3] for p in pts]
        out.append(dict(free=True, points=pts))
    part = dict(kind='loft', closed=bool(closed), sections=out)
    return _place(part, at, turn)


def opening(s0, s1, t0, t1):
    """An opening's numbers (the plan's 3.1): a rectangle of a sweep's, turn's or loft's surface left out, from s0 to
    s1 along its path and from t0 to t1 up its profile (units)."""
    if not (s1 > s0 and t1 > t0):
        raise MakeError('an opening runs from s0 to s1 along and t0 to t1 up, each its second larger')
    return dict(s0=float(s0), s1=float(s1), t0=float(t0), t1=float(t1))


def with_openings(part, *openings):
    """The part with openings added (numbers only; their geometry is the shell kind's)."""
    out = copy.deepcopy(part)
    out.setdefault('openings', []).extend(dict(o) for o in openings)
    return out


# ---------------------------------------------------------------------------------------------------- cuts
def _split_stretch(a, b, bulge, c):
    """The parameters (0 to 1 along the stretch from a to b) where it crosses v = c, in order: a straight stretch by
    its line, an arc by its circle (each crossing's turned share of the arc)."""
    info = outline.arc_of(tuple(a), tuple(b), bulge)
    if info is None:
        da, db = a[1] - c, b[1] - c
        if (da < 0 < db) or (db < 0 < da):
            return [da / (da - db)]
        return []
    cx, cy = info['centre']
    r, s0, turn = info['radius'], info['start'], info['turn']
    if abs(c - cy) >= r:
        return []
    out = []
    base = math.asin((c - cy) / r)
    for ang in (base, math.pi - base):
        # the share of the turn at which the arc's angle reaches `ang`
        d = (ang - s0) % (2 * math.pi)
        if turn < 0:
            d = d - 2 * math.pi if d > 1e-12 else d
        f = d / turn if turn else 0.0
        if 1e-9 < f < 1 - 1e-9:
            out.append(f)
    return sorted(set(round(f, 12) for f in out))


def _sub_arc_point(a, b, bulge, f):
    info = outline.arc_of(tuple(a), tuple(b), bulge)
    if info is None:
        return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
    ang = info['start'] + info['turn'] * f
    return (info['centre'][0] + info['radius'] * math.cos(ang), info['centre'][1] + info['radius'] * math.sin(ang))


def split_line(points, closed, c):
    """A profile cut by the level line v = c: (the runs below it, the runs above it), each run an open line with its
    stretches' options (an arc cut keeps its circle, a band its share). A closed profile gives runs open at the cut."""
    pts = [list(p) for p in points]
    n = len(pts)
    pieces = []         # (side, [points]) in order
    skin = 0
    for k in range(n if closed else n - 1):
        a, b = pts[k], pts[(k + 1) % n]
        o = _opts(a)
        skin = o.get('skin', skin)
        bulge = float(o.get('arc') or 0.0)
        fs = [0.0] + _split_stretch(a[:2], b[:2], bulge, c) + [1.0]
        for f0, f1 in zip(fs, fs[1:]):
            q0, q1 = _sub_arc_point(a[:2], b[:2], bulge, f0), _sub_arc_point(a[:2], b[:2], bulge, f1)
            mid = _sub_arc_point(a[:2], b[:2], bulge, (f0 + f1) / 2)
            side = 'below' if mid[1] < c else 'above'
            so = {'skin': skin}
            if bulge:
                info = outline.arc_of(tuple(a[:2]), tuple(b[:2]), bulge)
                so['arc'] = round(math.tan(info['turn'] * (f1 - f0) / 4.0), 9)
            if o.get('band') is not None:
                so['band'] = [round(_band_at(o, f0), 6), round(_band_at(o, f1), 6)]
            if f0 == 0.0 and 'crease' in o:
                so['crease'] = o['crease']
            if f0 > 0.0:
                so['crease'] = True
            if abs(q0[1] - c) < 1e-9 and abs(q1[1] - c) < 1e-9 and abs(mid[1] - c) < 1e-9:
                continue                    # (a stretch lying on the cut line)
            seg = [pt(q0[0], q0[1], **so), pt(q1[0], q1[1])]
            if pieces and pieces[-1][0] == side and math.dist(pieces[-1][1][-1][:2], seg[0][:2]) < 1e-9:
                pieces[-1][1][-1] = seg[0]
                pieces[-1][1].append(seg[1])
            else:
                pieces.append((side, seg))
    if closed and len(pieces) > 1 and pieces[0][0] == pieces[-1][0] and \
            math.dist(pieces[-1][1][-1][:2], pieces[0][1][0][:2]) < 1e-9:
        side, last = pieces.pop()
        pieces[0] = (side, last[:-1] + [last[-1][:2] + ([_opts(pieces[0][1][0])] if _opts(pieces[0][1][0]) else [])]
                     + pieces[0][1][1:])
    below = [run for side, run in pieces if side == 'below']
    above = [run for side, run in pieces if side == 'above']
    return below, above


def _yaw_box(box6, location, yaw):
    """A local box [x0, x1, y0, y1, z0, z1] turned by `yaw` degrees and moved to `location`: the world box
    [x0, y0, z0, x1, y1, z1] round it (the floors' order)."""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    xs, ys = [], []
    for x in box6[0:2]:
        for y in box6[2:4]:
            xs.append(location[0] + x * c - y * s)
            ys.append(location[1] + x * s + y * c)
    return [min(xs), min(ys), location[2] + box6[4], max(xs), max(ys), location[2] + box6[5]]


def touched(box, floors, margin=MARGIN, slack=SLACK):
    """The floors (indices) a world box [x0, y0, z0, x1, y1, z1] counts for by the game editor's rule (F-87;
    floor_listing.touched, with buildings.SLACK): it meets one of the floor's boxes, or comes within `slack`, with
    its bottom more than `margin` under that box's top."""
    out = []
    for k, boxes in enumerate(floors):
        for v in boxes:
            if box[2] < v[5] - margin and all(box[j] <= v[j + 3] + slack and box[j + 3] >= v[j] - slack for j in range(3)):
                out.append(k)
                break
    return out


def _sweep_scales(part):
    """A sweep's profile scale at each of its path points (1 where a point gives none)."""
    return [float((p[3] if len(p) > 3 else {}).get('scale', 1.0)) for p in part['path']['points']]


def _cut_part(part, c, where, span=None):
    """A part cut at the height c of the record's frame: (its parts below, its parts above). MakeError where a part
    can't be cut by a level line (a climbing or tilted path, a profile rolled or scaled differently along its path that
    the cut crosses, a tilted part). A sweep scaled alike all along its path is cut as a plain one, its profile at the
    cut's height over the scale; one scaled differently along it is taken whole to the side it lies on (`span()`: the
    part's lowest and highest z in the record's frame), the cut crossing it refused: a level cut meets its profile at
    a different height at each path point, so no one line of the profile is the cut."""
    turn_ = part.get('turn') or [0, 0, 0]
    if abs(turn_[0]) > 1e-6 or abs(turn_[2]) > 1e-6:
        raise MakeError('%s is tilted (its pitch or roll): it can\'t be cut by a level line' % where)
    z_at = float((part.get('at') or [0, 0, 0])[2])
    kind = part['kind']
    if kind == 'plate':
        z0, z1 = z_at + part['z0'], z_at + part['z1']
        if z1 <= c + 1e-6:
            return [part], []
        if z0 >= c - 1e-6:
            return [], [part]
        raise MakeError('%s (a plate from %g to %g) straddles the cut at %g' % (where, z0, z1, c))
    scale = 1.0
    if kind == 'sweep':
        pts = part['path']['points']
        zs = {round(float(p[2]), 6) for p in pts}
        if len(zs) != 1:
            raise MakeError('%s: its path climbs, so a level cut is no line of its profile: cut it by hand' % where)
        if any(float((p[3] if len(p) > 3 else {}).get('roll', 0.0)) != 0.0 for p in pts):
            raise MakeError('%s: its profile is rolled along its path: cut it by hand' % where)
        base = z_at + float(pts[0][2])
        scales = _sweep_scales(part)
        if max(scales) - min(scales) > 1e-9:
            z0, z1 = span() if span else (-math.inf, math.inf)
            if z1 <= c + 1e-6:
                return [part], []
            if z0 >= c - 1e-6:
                return [], [part]
            k0, k1 = scales.index(min(scales)), scales.index(max(scales))
            raise MakeError(
                '%s: its profile is scaled along its path (%g at path point %d, %g at point %d), so the level cut at %g '
                'crosses its profile at v %.1f at the one and v %.1f at the other: no one line of the profile is the '
                'cut, and a sweep keeps one profile. Make it as two lofts that meet at the cut (make.loft, each '
                "section's line cut at the height with make.split_line), or scale only parts that lie wholly above or "
                'below the cut: those are taken whole' % (where, scales[k0], k0, scales[k1], k1, c,
                                                         (c - base) / scales[k0], (c - base) / scales[k1]))
        scale = scales[0]
    elif kind == 'turn':
        base = z_at
    else:
        raise MakeError('%s: a %s part is cut by hand' % (where, kind))
    profile = part['profile']
    line_pts = prof.dense(profile['points'], bool(profile.get('closed')), 1.0)
    if profile.get('closed'):
        line_pts = line_pts + [line_pts[0]]     # (its closing stretch, where t goes on to)
    for o in part.get('openings') or []:
        # the opening's height: the stretch of each chord from t0 to t1, not the chord's ends
        acc, vs = 0.0, []
        for a, b in zip(line_pts, line_pts[1:]):
            length = math.dist(a, b)
            t_a, t_b = max(float(o['t0']), acc), min(float(o['t1']), acc + length)
            if length > 1e-12 and t_a <= t_b:
                vs += [(a[1] + (b[1] - a[1]) * (t - acc) / length) * scale + base for t in (t_a, t_b)]
            acc += length
        if vs and min(vs) < c < max(vs):
            raise MakeError('%s: the cut at %g crosses an opening' % (where, c))
    below, above = split_line(profile['points'], bool(profile.get('closed')), (c - base) / scale)
    out = []
    for runs in (below, above):
        side = []
        for run in runs:
            p2 = copy.deepcopy(part)
            p2['profile'] = dict({k: v for k, v in profile.items() if k != 'points'}, closed=False, points=run)
            p2.pop('openings', None)
            kept = _openings_on(part.get('openings') or [], profile, run)
            if kept:
                p2['openings'] = kept
            side.append(p2)
        out.append(side)
    return out[0], out[1]


def _cut_given(collision, c):
    """A shape's hand-written collision (mode 'given', made_shell.solids: boxes [x0, x1, y0, y1, z0, z1] and hulls of
    points, in the record's frame) cut at the height c of that frame: (the lower record's collision, the upper's,
    notes). Each solid goes to the side it lies on; a box the cut crosses is split at it; a hull it crosses is refused
    (MakeError: no one set of its points is each side's). A side left with no solids has mode 'none'. Other modes are
    made from the parts, so they go with them: (collision, collision, [])."""
    if not (isinstance(collision, dict) and collision.get('mode') == 'given'):
        return collision, collision, []
    sides = ([], [])
    for k, s in enumerate(collision.get('solids') or []):
        if 'box' in s:
            z0, z1 = float(s['box'][4]), float(s['box'][5])
        else:
            z0, z1 = min(float(p[2]) for p in s['hull']), max(float(p[2]) for p in s['hull'])
        if z1 <= c + 1e-6:
            sides[0].append(copy.deepcopy(s))
        elif z0 >= c - 1e-6:
            sides[1].append(copy.deepcopy(s))
        elif 'box' in s:
            sides[0].append(dict(box=list(s['box'][:5]) + [round(c, 6)]))
            sides[1].append(dict(box=list(s['box'][:4]) + [round(c, 6), s['box'][5]]))
        else:
            raise MakeError('collision solid %d (a hull from %g to %g) straddles the cut at %g: a hull is not cut here; '
                            'give it as two hulls (or boxes) that meet at the cut, each wholly on one side' % (k, z0, z1, c))
    out, notes = [], []
    for name, solids in zip(('lower', 'upper'), sides):
        rest = {key: v for key, v in collision.items() if key != 'solids'}
        if solids:
            out.append(dict(rest, solids=solids))
        else:
            out.append(dict(rest, mode='none'))
            notes.append('the %s record has none of the given collision solids: its collision is mode none' % name)
    return out[0], out[1], notes


def _openings_on(openings, profile, run, tolerance=1.0):
    """The openings of a part that lie on `run` (a run split_line cut from the part's profile), each with its t (the
    length along the profile's line from its first point) counted from the run's first point instead: a cut keeps a
    door or a window on the side it stands on (the cut never crosses one: _cut_part refuses that first)."""
    if not openings:
        return []
    closed = bool(profile.get('closed'))
    line = prof.dense(profile['points'], closed, tolerance)
    if closed:
        line = line + [line[0]]
    acc = [0.0]
    for a, b in zip(line, line[1:]):
        acc.append(acc[-1] + math.dist(a, b))
    total = acc[-1]
    first = run[0][:2]
    best = (math.inf, 0.0)
    for k, (a, b) in enumerate(zip(line, line[1:])):
        ab = (b[0] - a[0], b[1] - a[1])
        ll = ab[0] ** 2 + ab[1] ** 2
        f = 0.0 if ll < 1e-12 else min(max(((first[0] - a[0]) * ab[0] + (first[1] - a[1]) * ab[1]) / ll, 0.0), 1.0)
        d = math.dist(first, (a[0] + f * ab[0], a[1] + f * ab[1]))
        if d < best[0]:
            best = (d, acc[k] + f * math.sqrt(ll))
    start = best[1]
    run_line = prof.dense(run, False, tolerance)
    length = sum(math.dist(a, b) for a, b in zip(run_line, run_line[1:]))
    kept = []
    for o in openings:
        t0, t1 = float(o['t0']), float(o['t1'])
        if closed and t1 < start - 1e-6:
            t0, t1 = t0 + total, t1 + total     # (a run of a closed profile that goes on past its first point)
        if t0 >= start - 1e-6 and t1 <= start + length + 1e-6:
            kept.append(dict(o, t0=round(max(0.0, t0 - start), 6), t1=round(min(length, t1 - start), 6)))
    return kept


def cut_for_floors(shell, floors, location=(0.0, 0.0, 0.0), yaw=0.0, height=None, margin=MARGIN, slack=SLACK):
    """A shape reaching from one floor of a building up past the next cut into two records (the made shells plan,
    6.5): the upper record is listed on the upper floor alone, so it hides with it (a piece two floors list never
    hides with the upper one, F-276), its bottom no more than `margin` under the top of every box of a floor below
    that it touches (F-87's rule; boxes may overlap, as the small scout's do). `shell`: its numbers; `floors`:
    the building's floors' boxes ([[[x0, y0, z0, x1, y1, z1], ...], ...]); `location` and `yaw` (degrees) the
    record's place. The height is the lowest that serves, or a profile point within the range that serves (the
    first above its bottom), or `height` where given and it serves. A part's openings go with the side they stand on,
    their t counted from that side's own profile (a storey's windows stay in its wall). A sweep scaled alike all along
    its path is cut as a plain one; one scaled differently along it (a swelling hull) goes whole to the side it lies
    on, and a cut that crosses it is refused, saying why (_cut_part: no one line of its profile is a level cut).
    Hand-written collision (mode 'given') goes solid by solid with the side it lies on, a box the cut crosses split at
    it (_cut_given).

    Returns dict(ok, height, range [lowest, past highest], lower, upper (each shell numbers), lists {lower, upper}:
    the floors each is listed on by the rule, notes); ok False with `reason` where no height serves (the boxes leave
    none, a part can't be cut by a level line, the cut would cross an opening or a given hull), nothing cut."""
    def box_of(numbers):
        return _yaw_box(made_shell.local_box(numbers), location, yaw)
    whole = box_of(shell)
    reached = touched(whole, floors, margin, slack)
    if len(reached) < 2:
        return dict(ok=False, reason='the shape is listed on %s by the rule: nothing to cut' % (
            'floor %d alone' % reached[0] if reached else 'no floor'), lists=dict(whole=reached))
    # the upper floor: of those it reaches, the one whose boxes stand highest
    def top_of(k):
        return max(v[5] for v in floors[k])
    top_floor = max(reached, key=lambda k: (min(v[2] for v in floors[k]), top_of(k)))
    lo = whole[2]
    hi = whole[5]
    least = lo
    for k in reached:
        if k == top_floor:
            continue
        for v in floors[k]:
            if all(whole[j] <= v[j + 3] + slack and whole[j + 3] >= v[j] - slack for j in range(2)):
                least = max(least, v[5] - margin)
    most = max([v[5] - margin for v in floors[top_floor]
                if all(whole[j] <= v[j + 3] + slack and whole[j + 3] >= v[j] - slack for j in range(2))] + [lo])
    most = min(most, hi)
    if least >= most:
        return dict(ok=False, reason='no height serves: the upper record\'s bottom must be at %.1f or higher (the boxes '
                                     'below it) and under %.1f (to be on floor %d at all, or the shape\'s top)'
                                     % (least, most, top_floor), range=[least, most])
    notes = []
    if height is not None:
        if not least <= height < most:
            return dict(ok=False, reason='the cut at %.1f does not serve: it must be from %.1f to under %.1f'
                                         % (height, least, most), range=[least, most])
        c = float(height)
    else:
        c = math.ceil(least * 10 - 1e-9) / 10.0
        # a point of a profile within the range: cut there (a crease looks better than the middle of a stretch)
        z_points = []
        for part in shell['parts']:
            # (in the world, as the range is: the record's place under its part's)
            base, scale = float(location[2]) + float((part.get('at') or [0, 0, 0])[2]), 1.0
            if part['kind'] == 'sweep':
                base += float(part['path']['points'][0][2])
                scales = _sweep_scales(part)
                if max(scales) - min(scales) > 1e-9:
                    continue        # (scaled along its path: its points stand at no one height)
                scale = scales[0]
            if part['kind'] in ('sweep', 'turn'):
                z_points += [base + float(p[1]) * scale for p in part['profile']['points']]
        inside = sorted(z for z in z_points if least <= z < most and z > lo + 1e-6)
        if inside:
            c = inside[0]
            notes.append('cut at a point of a profile, %.1f (the lowest that serves is %.1f)' % (c, least))
    c_local = c - location[2]
    lower_parts, upper_parts = [], []
    def span_of(part):
        box = made_shell.local_box(dict({key: v for key, v in shell.items() if key != 'cut'}, parts=[part]))
        return box[4], box[5]
    try:
        for k, part in enumerate(shell['parts']):
            b, a = _cut_part(part, c_local, 'part %d' % k, span=lambda part=part: span_of(part))
            lower_parts += b
            upper_parts += a
        lower_collision, upper_collision, given_notes = _cut_given(shell.get('collision'), c_local)
    except MakeError as error:
        return dict(ok=False, reason=str(error), range=[least, most])
    if not lower_parts or not upper_parts:
        return dict(ok=False, reason='the cut at %.1f leaves nothing on one side' % c, range=[least, most])
    lower = dict(copy.deepcopy(shell), parts=lower_parts)
    upper = dict(copy.deepcopy(shell), parts=upper_parts)
    if 'collision' in shell:
        lower['collision'], upper['collision'] = copy.deepcopy(lower_collision), copy.deepcopy(upper_collision)
    notes += given_notes
    lists = dict(lower=touched(box_of(lower), floors, margin, slack), upper=touched(box_of(upper), floors, margin, slack))
    if lists['upper'] != [top_floor]:
        return dict(ok=False, reason='cut at %.1f the upper record is still on floors %s, not floor %d alone'
                                     % (c, lists['upper'], top_floor), range=[least, most], lists=lists)
    if len(lists['lower']) > 1:
        notes.append('the lower record is on floors %s: it only stays drawn with the upper one' % lists['lower'])
    return dict(ok=True, height=c, range=[least, most], lower=lower, upper=upper, lists=lists, notes=notes)


# ---------------------------------------------------------------------------------------------------- records
def look(mesh, material, map=None, slot=None):
    """A skin's look: a game mesh that draws the material (its map where the base map lacks it, its slot)."""
    out = dict(mesh=mesh, material=material)
    if map:
        out['map'] = map
    if slot is not None:
        out['slot'] = int(slot)
    return out


def skin(look_, mode='run', repeat=None, offset=None, origin=None, turn=None, colour=None):
    """A skin: its look and how its texture lies (made_shell.py's map)."""
    m = dict(mode=mode)
    if repeat is not None:
        m['repeat'] = [round(float(v), 4) for v in repeat] if isinstance(repeat, (list, tuple)) else round(float(repeat), 4)
    if offset is not None:
        m['offset'] = [round(float(v), 6) for v in offset]
    if origin is not None:
        m['origin'] = [round(float(v), 4) for v in origin]
    if turn is not None:
        m['turn'] = float(turn)
    out = dict(look=dict(look_), map=m)
    if colour is not None:
        out['colour'] = colour
    return out


def catalogue_band(material, index=None, high=None, catalogue=None):
    """A band of the band catalogue (tools/bake/looks/bands.json, bands.py) as a profile line's numbers: the band
    `index` of `material`, else the one whose world height is nearest `high`, else the one with the largest share.
    Returns dict(material, index, band: [v0, v1] for line(..., band=) laid from a line's first point to its last going
    up the surface (exact_band: drawn as the catalogue has it; reversed where the kit lays it the other way up),
    high: its world height, repeat: its repeat along the run (world units, a skin's map repeat), across, runs, kind,
    notes). MakeError where the catalogue has no such material or it has no bands."""
    import bands
    records = bands.load(catalogue) if catalogue else bands.load()
    rec = records.get(material)
    if rec is None:
        raise MakeError('the band catalogue has no material %s' % material)
    if not rec.get('bands'):
        raise MakeError('%s is laid as %s: it has no bands' % (material, rec.get('kind')))
    found = rec['bands']
    if index is None:
        if high is not None:
            index = min(range(len(found)), key=lambda k: abs(found[k]['worldHigh'] - float(high)))
        else:
            index = max(range(len(found)), key=lambda k: found[k]['share'])
    if not 0 <= index < len(found):
        raise MakeError('%s has %d bands, not a band %d' % (material, len(found), index))
    b = found[index]
    v0, v1 = b['at']
    if b.get('acrossUp', rec.get('acrossUp')) == -1:
        v0, v1 = v1, v0
    notes = []
    if rec.get('across') != 'v':
        notes.append('%s lays its bands across %s (%s): a made part lays a line\'s band on v, so its skin\'s map is '
                     'turned to lie as the kit\'s' % (material, rec.get('across'), rec.get('kind')))
    if b.get('acrossUp', 0) == 0:
        notes.append('the kit lays band %d both ways up: which way is a choice' % index)
    return dict(material=material, index=index, band=exact_band(v0, v1), high=b['worldHigh'],
                repeat=b['repeatAlong'], across=rec.get('across'), runs=b['runs'], kind=rec['kind'], notes=notes)


class Skins(list):
    """A record's skins, each added once: add(skin) gives its index (the same skin twice, the same index)."""

    def add(self, s):
        key = json.dumps(s, sort_keys=True)
        for k, have in enumerate(self):
            if json.dumps(have, sort_keys=True) == key:
                return k
        self.append(copy.deepcopy(s))
        return len(self) - 1

    def renumber(self, points, mapping):
        """A line's points with each stretch's skin renumbered by `mapping` ({old: new})."""
        return [_with(p, skin=mapping[_opts(p)['skin']]) if 'skin' in _opts(p) else list(p) for p in points]


def shell(skins, parts, role=None, collision=None, light=None, tolerance=None):
    """A shell's numbers (made_shell.py's)."""
    out = dict(skins=[copy.deepcopy(s) for s in skins], parts=[copy.deepcopy(p) for p in parts])
    if role is not None:
        out['role'] = role
    if collision is not None:
        out['collision'] = dict(collision)
    if light is not None:
        out['light'] = dict(light)
    if tolerance is not None:
        out['tolerance'] = float(tolerance)
    return out


def record(donor, skins, parts, check=True, **options):
    """A record's fields for a made shape: {from, components, generated} (`donor`: dict(package, actor, component?),
    the piece whose class and mesh template it takes; None: generated alone), its numbers made by shell(skins, parts,
    **options). With `check` the compiler's and the Build's rules are asked first (check_record) and MakeError says
    what they refuse. The writers (pf.py, fw.py) add its actor, place and turn."""
    numbers = shell(skins, parts, **options)
    rec = {'generated': {'kind': 'shell', 'version': 1, 'shell': numbers}}
    if donor is not None:
        actor = donor['actor'] if donor['actor'].startswith('TheWorld.') else 'TheWorld.PersistentLevel.' + donor['actor']
        rec['from'] = {'package': donor['package'], 'level': donor.get('level', 'base'), 'actor': actor}
        if donor.get('component'):
            rec['components'] = [donor['component']]
    if check:
        report = check_record(rec)
        if not report['ok']:
            raise MakeError('the shape is refused: %s' % '; '.join('%s: %s' % e for e in report['errors']))
    return rec


class _Collector:
    """A stand-in for the compiler as its made family reports: errors and notes collected."""

    def __init__(self):
        self.errors, self.notes = [], []

    def error(self, code, message, **_):
        self.errors.append((code, message))

    def note(self, code, message, **_):
        self.notes.append((code, message))


def check_record(rec):
    """A made shape's record read as the compiler reads it (tools/editor/made_edits.py MadeEdits.shell_valid: its
    limits, its fields, made_shell.check) and built as the Build builds it (made_shell.build_all): dict(ok, errors
    [(code, message)], notes, meshes (how many the compiler makes of it), triangles, vertices, solids (collision
    elements), box (its local box [x0, x1, y0, y1, z0, z1]))."""
    import made_edits
    c = _Collector()
    edits = made_edits.MadeEdits(c)
    g = rec.get('generated') if isinstance(rec, dict) else None
    out = dict(ok=False, errors=c.errors, notes=c.notes)
    if not (isinstance(g, dict) and g.get('kind') == 'shell'):
        c.errors.append(('kind', "a made shape's generated is {kind: 'shell', version: 1, shell}"))
        return out
    if g.get('version') not in made_edits.GENERATED_VERSIONS['shell']:
        c.errors.append(('version', 'a made shape is version %s' % ', '.join(map(str, made_edits.GENERATED_VERSIONS['shell']))))
        return out
    rec = copy.deepcopy(rec)
    if not edits.shell_valid(rec, rec['generated'], {}):
        return out
    try:
        built = made_shell.build_all(rec['generated']['shell'])
    except made_shell.ShellError as error:
        c.errors.append((error.code, str(error)))
        return out
    out.update(ok=True, meshes=len(built), triangles=sum(b['counts']['triangles'] for b in built),
               vertices=sum(b['counts']['vertices'] for b in built), solids=sum(len(b['solids']) for b in built),
               box=[round(v, 2) for v in made_shell.local_box(rec['generated']['shell'])])
    return out
