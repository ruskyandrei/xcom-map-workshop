"""A made shape's collision in mode 'land' (made shells plan, 6.3; the ground role's default): the ground filled from
its bottom up to a simplified copy of its surface, close where units stand and loose on faces nobody stands on.

- a **plate** (a top): its outline's convex pieces from its bottom z0 up to its top z1 (made_shell_plate.collision);
- a **sweep** (a cliff's or a bank's face, a ramp): along each straight run of its path, a convex piece under each
  stretch of its profile simplified to LAND_PROFILE units, down to the part's lowest point; a path that keeps one
  height (a face round a top) simplified in plan by the collision's tolerance first, a climbing one's rounded corners
  cut no coarser than a third of it (RAMP_SHARE, never under LAND_PROFILE); a closed profile filled
  (made_shell_sweep.collision 'solid');
- a **surface**: its grid's blocks within made_shell_surface.LAND_STAND of its heights where units stand, filled from
  z0, and a piece under each face of its edge (made_shell_surface.collision 'land');
- a **loft** (a face round a top whose profile changes along it, a section a corner): the sections kept that the
  face can't leave out without straying more than the collision's tolerance from a section's points, and between each
  two kept, one convex piece of their points and their feet at the part's lowest point (a face's hollows and undercuts
  filled, as the game's own few hulls a plateau fill theirs; a section a corner would make thousands); a closed line
  filled (made_shell_loft.collision 'solid');
- a **turn**: its profile filled and turned (made_shell_turn.collision 'solid').

So a top's collision is its drawn top, and P10 (feet within 4 units of the drawn ground under every tile's middle)
holds on tops and ramps; on a face it follows the profile within LAND_PROFILE and the outline within the tolerance.
A part's rough is for the eye: its collision is made from its shape before it is roughened."""
import made_shell_loft
import made_shell_plate
import made_shell_profile as prof
import made_shell_surface
import made_shell_sweep
import made_shell_turn
import outline

LAND_PROFILE = 2.0          # a sweep's profile simplified to this (its lip and foot kept where units stand)
RAMP_SHARE = 1.0 / 3.0      # a climbing path's rounded corners cut at this share of the collision's tolerance
LEVEL = 0.01                # a path whose points lie within this of one height keeps one height


def pieces(part, tolerance, thickness, index, max_run=None, skins=(), drawn_tolerance=1.5):
    """The part's land collision as convex pieces' corners [[(x, y, z)]] in the part's frame (`skins` and
    `drawn_tolerance`, the shape's own: a loft's rows take their distances along from the loft as drawn)."""
    kind = part['kind']
    if kind == 'plate':
        return made_shell_plate.collision(part, tolerance, thickness, index)
    if kind == 'surface':
        return made_shell_surface.collision(part, tolerance, thickness, 'land', index)
    if kind == 'turn':
        return made_shell_turn.collision(part, tolerance, thickness, 'solid', index)
    if kind == 'loft':
        if part.get('closed'):
            return made_shell_loft.collision(part, tolerance, thickness, 'solid', index, max_run, drawn_tolerance, skins)
        return _loft(part, tolerance)
    if kind == 'sweep':
        if part['profile'].get('closed'):
            return made_shell_sweep.collision(part, tolerance, thickness, 'solid', index, max_run)
        return _sweep(part, tolerance, max_run)
    return []       # (a part kind this collision does not know: no land pieces of its own)


def _sweep(part, tolerance, max_run):
    path = _land_path(part['path'], tolerance)
    simple = outline.simplify(prof.dense(part['profile']['points'], False, 1.0), LAND_PROFILE, False)
    if len(simple) < 2:
        return []
    ready = made_shell_sweep.Path(path, max(tolerance * RAMP_SHARE, LAND_PROFILE), max_run)
    joints = [{p: ready.joint(i, p) for p in simple} for i in range(len(ready.points))]
    bottom = min(q[2] for row in joints for q in row.values())
    out = []
    for r in ready.runs:
        for p, q in zip(simple, simple[1:]):
            top = [joints[r['a']][p], joints[r['a']][q], joints[r['b']][q], joints[r['b']][p]]
            out.append(top + [(x, y, bottom) for x, y, _ in top])
    return out


def _loft(part, tolerance):
    """A loft of an open line as land: its sections' points (each line as drawn, arcs cut by the tolerance) in the
    part's frame, the sections the straight lines between their neighbours can't stand in for kept (_kept_sections), a
    convex piece between each two kept: their points and those points' feet at the part's lowest point. A free
    section is placed as the loft places it (made_shell_loft._prepared: its own points, on the plane it is given)."""
    part = made_shell_loft._prepared(part)
    secs = part['sections']
    built = prof.expand_sections(made_shell_loft._lines(part), False, made_shell_loft._tolerances(part, tolerance))
    lines = [prof.points_of(e, False) for e, _ in built]
    pts = [[made_shell_loft._placer(s)(p) for p in line] for s, line in zip(secs, lines)]
    keep = _kept_sections(pts, tolerance)
    bottom = min(q[2] for row in pts for q in row)
    out = []
    for a, b in zip(keep, keep[1:]):
        corners = list(pts[a]) + list(pts[b])
        out.append(corners + [(x, y, bottom) for x, y, _ in corners])
    return out


def _kept_sections(pts, tolerance):
    """Which sections (pts: [section][point], points alike one for one) a loft's collision keeps: the first, the last,
    and greedily the farthest each time whose straight lines from the last kept, point for point, pass within
    `tolerance` of every section between."""
    import math

    def near(p, a, b):
        ab = [b[k] - a[k] for k in range(3)]
        ll = sum(v * v for v in ab)
        t = 0.0 if ll < 1e-12 else max(0.0, min(1.0, sum((p[k] - a[k]) * ab[k] for k in range(3)) / ll))
        return math.dist(p, [a[k] + ab[k] * t for k in range(3)])
    n = len(pts)
    keep, i = [0], 0
    while i < n - 1:
        j = i + 1
        while j + 1 < n and all(near(pts[m][q], pts[i][q], pts[j + 1][q]) <= tolerance
                                for m in range(i + 1, j + 1) for q in range(len(pts[i]))):
            j += 1
        keep.append(j)
        i = j
    return keep


def _land_path(path, tolerance):
    """A path made ready for land collision: one that keeps one height, its rounded corners made arcs at the
    collision's tolerance and then simplified in plan by it (each point a mitre); any other as it is."""
    pts = path['points']
    zs = [float(p[2]) for p in pts]
    if max(zs) - min(zs) > LEVEL or any(len(p) > 3 and isinstance(p[3], dict) and (p[3].get('scale', 1) != 1 or p[3].get('roll', 0))
                                        for p in pts):
        return path
    ready = made_shell_sweep.Path(path, tolerance)
    plan = [(p[0], p[1]) for p in ready.points]
    closed = bool(path.get('closed'))
    simple = outline.simplify(plan, tolerance, closed)
    if len(simple) < (3 if closed else 2):
        return path
    z = zs[0]
    return dict(closed=closed, points=[[x, y, z] for x, y in simple])
