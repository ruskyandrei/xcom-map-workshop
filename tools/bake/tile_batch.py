"""Group independent tile queries by solid. The passes still run in tile order.

Occupancy only needs a yes or no. Blocking needs that per channel and direction
unless a path could hit the piece of a ramp. Those tiles keep the ordered
per-piece test, as do starts that can move during the standing-room step.
"""
import numpy as np

import tile_build as build
import tile_rule
import tile_world as world

MIN_TILES = 2048


def _positions(view, order):
    step = np.asarray(tile_rule.TILE)
    return np.asarray(view.corner) + np.asarray(order) * step + step / 2


def _near(tree, element, pad):
    """Conservative search only. Apply the original bounds test to its results."""
    centre = (element.lo + element.hi) * 0.5
    radius = float(np.max((element.hi - element.lo) * 0.5 + pad))
    return np.asarray(tree.query_ball_point(centre, radius + 0.1, p=np.inf), dtype=np.intp)


def _overlaps(elements, centres, extent):
    from scipy.spatial import cKDTree
    tree = cKDTree(centres)
    ext = np.asarray(extent)
    low, high = centres - ext - 0.01, centres + ext + 0.01
    hit = np.zeros(len(centres), bool)
    for el in elements:
        rows = _near(tree, el, ext)
        if not len(rows):
            continue
        rows = rows[~hit[rows] & (el.lo <= high[rows]).all(1) & (el.hi >= low[rows]).all(1)]
        if not len(rows):
            continue
        if isinstance(el, world.Triangles):
            for r in rows:
                hit[r] = world._overlap(el, centres[r], ext)
            continue
        axes, (lo, hi) = el.projection(True)
        r = abs(axes) @ ext
        for group in _groups(rows, axes):
            origin = (axes @ centres[group, :, None])[:, :, 0]
            hit[group] = ((lo - r <= origin) & (origin <= hi + r)).all(1)
    return hit


def _groups(rows, axes):
    """Bound the number of projections held at once, including large hulls."""
    size = max(1, 131072 // len(axes))
    for i in range(0, len(rows), size):
        yield rows[i:i + size]


def occupancy(scene, view, order):
    """Pass one's two static box tests, as the occupied and partly occupied bits."""
    positions = _positions(view, order)
    elements = [el for pc in scene.pieces if build._occupies(pc) for el in pc.occupancy]
    big = _overlaps(elements, positions + (0, 0, build.LIFT), build.BIG)
    bits = big.astype(np.int32) * build.OCCUPIED
    if big.any():
        small = _overlaps(elements, positions[big] + (0, 0, 16. + build.LIFT), build.SMALL)
        bits[big] |= (~small).astype(np.int32) * build.PARTLY
    return bits.tolist()


def _intervals(axes, lo, hi, starts, moves):
    """The same separating axes and arithmetic as tile_world._sat, one
    matrix times a column vector per row (including at touching faces).
    """
    origin = (axes @ starts[:, :, None])[:, :, 0]
    v = (axes @ moves[:, :, None])[:, :, 0]
    still = abs(v) < 1e-9
    low, high = lo - origin, hi - origin
    outside = (still & ((low > 0) | (high < 0))).any(1)
    with np.errstate(divide='ignore', invalid='ignore'):
        a, b = low / v, high / v
    times = np.where(still, -np.inf, np.minimum(a, b))
    enter = times.max(1)
    leave = np.where(still, np.inf, np.maximum(a, b)).min(1)
    hit = ~outside & (enter <= leave) & (enter <= 1.) & (leave >= 0.)
    return hit, enter, leave, times


def floors(scene, view, order):
    """The first downward contact with a path-colliding piece. A tie needs
    the spatial index's order. A steep face can hide a lower walkable face
    on a different piece. Leave both to the original multi-hit trace.
    """
    from scipy.spatial import cKDTree
    positions = _positions(view, order)
    tree = cKDTree(positions)
    starts, ends = positions + (0, 0, 30.), positions - (0, 0, 34.)
    moves = ends - starts
    low, high = ends - 0.01, starts + 0.01
    best = np.full(len(order), np.inf)
    normal = np.zeros_like(starts)
    owner = np.full(len(order), -1, np.intp)
    tied = np.zeros(len(order), bool)
    for index, pc in enumerate(scene.pieces):
        if not pc.flags.get('bPathColliding'):
            continue
        for el in pc.engine_line:
            rows = _near(tree, el, (0., 0., 34.))
            if not len(rows):
                continue
            rows = rows[(el.lo <= high[rows]).all(1) & (el.hi >= low[rows]).all(1)]
            if not len(rows):
                continue
            if isinstance(el, world.Triangles):
                # A mesh can have many one-sided faces in the same column.
                owner[rows] = -2
                best[rows] = -1.
                continue
            axes, (lo, hi) = el.projection(False)
            for group in _groups(rows, axes):
                hit, enter, _, times = _intervals(axes, lo, hi, starts[group], moves[group])
                if el.box:
                    hit &= enter >= 0.
                time = np.maximum(enter, 0.)
                tied[group[hit & (time == best[group])]] = True
                keep = hit & (time < best[group])
                if not keep.any():
                    continue
                ids = group[keep]
                n = axes[times[keep].argmax(1)]
                n[n[:, 2] <= 0.] *= -1.
                inside = enter[keep] < 0.
                if inside.any():
                    # Preserve even the sign of zero in the stored floor
                    # normal, as in tile_world._line's -move / length.
                    delta = moves[ids[inside]]
                    n[inside] = -delta / np.linalg.norm(delta, axis=1, keepdims=True)
                best[ids], normal[ids], owner[ids], tied[ids] = time[keep], n, index, False
    result = [None] * len(order)
    for i in np.flatnonzero(owner != -1):
        if owner[i] == -2 or tied[i] or normal[i, 2] <= 0.7:
            result[i] = build.find_floor(scene, positions[i])
        elif (pc := scene.pieces[owner[i]]).flags.get('bCanStepUpOn'):
            result[i] = dict(loc=starts[i] + moves[i] * best[i], normal=normal[i], piece=pc)
    return result


def _times(el, starts, moves, ext):
    """The contact time from tile_world._sweep for a batch of box sweeps.
    Use matrix times column vector throughout, including at touching faces.
    """
    if isinstance(el, world.Triangles):
        return np.array([r[0] if (r := world._sweep(el, p, m, ext)) else np.inf for p, m in zip(starts, moves)])
    axes, (lo, hi) = el.projection(True)
    r = abs(axes) @ ext
    result = np.empty(len(starts))
    for rows in _groups(np.arange(len(starts)), axes):
        hit, enter, leave, _ = _intervals(axes, lo - r, hi + r, starts[rows], moves[rows])
        if world.INSIDE != 'start':
            hit &= (enter >= 0.) | ((world.INSIDE == 'deeper') & (-enter <= leave))
        result[rows] = np.where(hit, np.maximum(enter, 0.), np.inf)
    return result


def _starts(view, order):
    starts = _positions(view, order)
    skip = np.zeros(len(order), bool)
    for i, tile in enumerate(order):
        flags = view.flag(tile)
        if flags & build.FLOOR:
            # The floor can disappear in pass two, changing the start.
            above = view.flag((tile[0], tile[1], tile[2] + 1))
            if build.loses_floor(flags, above):
                continue
            if flags & build.RAMP:
                skip[i] = True
            elif tile in view.floor:
                starts[i] = view.floor[tile]['loc']
                starts[i, 2] += 64.
    return starts, skip


def blocking(scene, view, order):
    """Pass two's six pairs of bits. None delegates a tile to the ordered checks."""
    from scipy.spatial import cKDTree
    starts, skip = _starts(view, order)
    tree = cKDTree(starts)
    ramps = {floor.get('actor') for t, floor in view.floor.items() if view.flag(t) & build.RAMP}
    ext = np.asarray(build.BLOCK_EXTENT)
    directions = np.array([s for _, _, s in build.BLOCKS])
    pad = ext + abs(directions).max(0)
    bits = np.zeros(len(order), np.int32)
    for pc in scene.pieces:
        if not pc.box_solids:
            continue
        path = world._takes(pc, pc.box_solids[0], 'pathing', True)
        sight = world._takes(pc, pc.box_solids[0], 'sight', True)
        if not (path or sight):
            continue
        masks = np.array([(p if path else 0) | (s if sight else 0) for p, s, _ in build.BLOCKS], np.int32)
        for el in pc.box_solids:
            rows = _near(tree, el, pad)
            for i in range(0, len(rows), 8192):
                which = rows[i:i + 8192]
                which = which[~skip[which]]
                if not len(which):
                    continue
                origin = starts[which, None, :]
                ends = origin + directions
                low = np.minimum(origin, ends) - ext - 0.01
                high = np.maximum(origin, ends) + ext + 0.01
                row, side = np.nonzero((el.lo <= high).all(2) & (el.hi >= low).all(2))
                if not len(row):
                    continue
                ids = which[row]
                moves = ends[row, side] - starts[ids]
                times = _times(el, starts[ids], moves, ext)
                hit = np.isfinite(times)
                if path and pc in ramps and hit.any():
                    # Ramps can disappear during the ordered pass but never
                    # appear. Defer only a possible ramp rejection.
                    locations = starts[ids[hit]] + moves[hit] * times[hit, None]
                    for index, loc in zip(ids[hit], locations):
                        if build._ramp_of(view, dict(piece=pc, location=loc)):
                            skip[index] = True
                np.bitwise_or.at(bits, ids[hit], masks[side[hit]])
    return [None if fallback else value for fallback, value in zip(skip, bits.tolist())]
