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
- a **loft** (a face round a top whose profile changes along it, a section a corner): between each two of its rows, a
  convex piece under each stretch of its line simplified to LAND_PROFILE units (a point kept in every section where
  any section's line keeps it), down to the part's lowest point, as a sweep's face is; a closed line filled
  (made_shell_loft.collision 'solid');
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
        return _loft(part, tolerance, max_run, skins, drawn_tolerance)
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


def _loft(part, tolerance, max_run, skins, drawn_tolerance):
    """A loft of an open line as land: its line simplified alike in every section, its rows by the collision's
    tolerance (a stretch between two creased sections is one row), a piece under each stretch between two rows."""
    secs = part['sections']
    built = prof.expand_sections(made_shell_loft._lines(part), False, made_shell_loft._tolerances(part, 1.0))
    lines = [prof.points_of(e, False) for e, _ in built]
    n = len(lines[0])
    kept = set()
    for line in lines:
        at = {p: i for i, p in enumerate(line)}
        kept |= {at[p] for p in outline.simplify(line, LAND_PROFILE, False) if p in at}
    kept = sorted(kept | {0, n - 1})
    pts = [[made_shell_loft._placer(s)(line[i]) for i in kept] for s, line in zip(secs, lines)]
    drawn = made_shell_loft.Loft(part, skins, drawn_tolerance, max_run)
    creases = [bool(s.get('crease')) for s in secs]
    rows = made_shell_loft.Curve(pts, creases, drawn.curve.T).rows(max(tolerance * RAMP_SHARE, LAND_PROFILE), max_run,
                                                                   (), along=drawn)
    bottom = min(q[2] for r in rows for q in r['pts'])
    out = []
    for a, b in zip(rows, rows[1:]):
        for i in range(len(kept) - 1):
            top = [a['pts'][i], a['pts'][i + 1], b['pts'][i + 1], b['pts'][i]]
            out.append(top + [(x, y, bottom) for x, y, _ in top])
    return out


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
