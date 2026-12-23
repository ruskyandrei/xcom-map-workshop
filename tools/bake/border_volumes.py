"""Keep baked perimeter columns out of the startup rebuild.

Keep every volume that misses the protected columns in its slot, including priority
volumes for ladder tops. Refit only the missing coverage. Work with the full reach
of the volumes so that neither new seed bits nor holes left for diagonal cover change
which interior tiles the game can rebuild.
"""
from collections import Counter

import native_copy
import rebuild_fit
import scene_metadata


CLASS = 'XComRebuildWorldDataVolume'


def _volumes(p):
    return [i for i in native_copy.level_actors(p) if i > 0 and p.cls(i) == CLASS]


def fixed(p, priority):
    """Volume exports the caller must leave clear of its protected columns."""
    counts = Counter(_volumes(p))
    if not counts:
        return set()
    named, _, _, unread = scene_metadata.kismet_walk(p)
    if unread:
        return set(counts)
    scripted = {a for row in named.values() for a, _ in row}
    return {a for a, n in counts.items() if n > 1 or a in priority or a in scripted
            or p.own(a, 'Tag') != CLASS or any(p.own(a, 'Rotation', (0, 0, 0)))
            or not native_copy.plain_volume(p, a)}


def _grid(p):
    g = native_copy.level_grid(p)
    return (g['tx'], g['ty'], g['tz']), (g['nx'], g['ny'], g['nz'])


def _rectangle(span):
    (x0, x1), (y0, y1), (z0, z1) = span
    if z0 <= z1:
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                yield x, y


def columns(p, volumes):
    """XY columns reached on at least one level by the given volume exports."""
    corner, dims = _grid(p)
    return {xy for v in volumes
            for xy in _rectangle(rebuild_fit.span(*native_copy.volume_sphere(p, v), corner, dims))}


def _starts(lo, hi, width):
    """Overlap the last block with the preceding one to avoid a thin strip of single tiles."""
    yield from range(lo, hi - width + 1, width)
    yield hi - width + 1


def _vertical(common, todo, nz, width):
    """Yield cubes as (bottom, width, levels mask), leaving short gaps for smaller squares."""
    height = rebuild_fit.levels(width)
    remaining = todo & common
    while remaining:
        first = remaining & -remaining
        z = first.bit_length() - 1
        # Shift down if a hole above us cuts the cube short. Clamp only the mask.
        ceiling = next((i for i in range(z + 1, min(nz, z + height)) if not common & (1 << i)), None)
        bottom = z if ceiling is None else ceiling - height
        mask = (1 << min(nz, bottom + height)) - (1 << max(0, bottom))
        if mask & ~common:
            if width == 1:
                yield z, 0, first
            remaining &= ~first
        else:
            yield bottom, width, mask
            remaining &= ~mask


def _cover(allowed, needed, nz):
    """Exact cover with vertical bit masks per XY column. Subdivide only at holes.

    Each square uses the levels common to all its columns. For any remaining tiles
    descend to smaller squares, down to a single tile on a single level. A cube may
    extend above or below the grid, where the game's queue is clamped.
    """
    left = {xy: mask for xy, mask in needed.items() if mask}
    if not left:
        return []
    cubes = []

    def square(x, y, width):
        block = [(i, j) for i in range(x, x + width) for j in range(y, y + width)]
        common, todo = (1 << nz) - 1, 0
        for xy in block:
            common &= allowed.get(xy, 0)
            todo |= left.get(xy, 0)
        for bottom, size, mask in _vertical(common, todo, nz, width):
            cubes.append((x, y, bottom, size))
            for xy in block:
                if xy in left:
                    left[xy] &= ~mask
            todo &= ~mask
        if todo:
            half = width // 2
            for i in (x, x + half):
                for j in (y, y + half):
                    square(i, j, half)

    xs, ys = zip(*left)
    side = min(max(xs) - min(xs) + 1, max(ys) - min(ys) + 1)
    width = min(8, 1 << (side.bit_length() - 1))
    for x in _starts(min(xs), max(xs), width):
        for y in _starts(min(ys), max(ys), width):
            square(x, y, width)
    return cubes


def clip(p, grow, protected, priority):
    """Refit the affected startup volumes in grow. Leave writing and readback to the caller."""
    if not protected:
        return {}
    corner, dims = _grid(p)
    locked = fixed(p, priority)
    volumes = _volumes(p)
    allowed, kept, replace = {}, {}, []
    for v in volumes:
        span = rebuild_fit.span(*native_copy.volume_sphere(p, v), corner, dims)
        lo, hi = span[2]
        if hi < lo:
            continue
        mask = (1 << (hi + 1)) - (1 << lo)
        touched = any(xy in protected for xy in _rectangle(span))
        if touched:
            if v in locked:
                raise ValueError('A fixed rebuild volume reaches a protected border column.')
            replace.append(v)
        for xy in _rectangle(span):
            if xy not in protected:
                allowed[xy] = allowed.get(xy, 0) | mask
                if not touched:
                    kept[xy] = kept.get(xy, 0) | mask
    if not replace:
        return {}
    needed = {xy: mask & ~kept.get(xy, 0) for xy, mask in allowed.items()}
    cubes = _cover(allowed, needed, dims[2])
    walker = native_copy.Walker(p, grow)
    added = []
    for n, cube in enumerate(cubes):
        centre, radius = rebuild_fit.pose(cube, corner)
        if n < len(replace):
            v = replace[n]
            box = native_copy.reach_box(p, p.name(v)[len(native_copy.PL):], centre, radius)
            location, scale = native_copy.volume_pose(p, v, box)
            native_copy.set_pose(walker, grow, p, v, location=location, relative=scale,
                                 names=('Location', 'Rotation', 'DrawScale3D'))
        else:
            template = native_copy.rebuild_template(p)
            box = native_copy.reach_box(p, template, centre, radius)
            added.append(native_copy.add_volume(grow, p, box, CLASS, template)['export'])
    if added:
        native_copy.add_to_level(grow, p, added)
    if len(replace) > len(cubes):
        native_copy.empty_slots(grow, p, set(replace[len(cubes):]))
    return dict(volumesBefore=len(volumes), volumesAfter=len(volumes) - len(replace) + len(cubes),
                replaced=len(replace), added=len(added))
