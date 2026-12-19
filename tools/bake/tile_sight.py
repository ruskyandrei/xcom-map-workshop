"""The game's sight rule inside sight radius, worked out over a map's static flags: research/native/line-of-sight.md,
section 2.3 (a viewer's sources, the ray walk and its marking) and 3.1 (the step-out tiles). It reads the static
flags of the tiles and nothing else, as the game's walk does: no collision, no unit, no dynamic flag. Pure over a
{tile: static flags} map and the grid's size; nothing here reads a package or writes a flag.

  walk(flags, src, dst)                 whether a ray from tile src reaches tile dst
  sees(flags, dims, src, target)        whether src marks target in a viewer's tile map (its low byte)
  eye(dims, floor_tile)                 a soldier's eye tile, from which its rays start
  step_out_tile(flags, dims, tile, way) the tile a step-out from a soldier's floor tile looks from, or None
  viewer_sources(flags, dims, tile, cover)
                                        a soldier's sources: its eye tile and the step-out tiles its cover flags allow
  lane(flags, dims, start, way, most)   the tiles straight ahead of a tile at its level, up to the first closed edge

What it can't know is a battle's: a unit standing on a step-out tile (which drops it), a destroyed piece (whose tiles
the battle rebuilds), the viewer's own sight radius (SIGHT_METRES is the common one) and squadsight beyond it."""
import tile_rule


FLOOR = 0x2000
UP, DOWN = 0x1000, 0x800
# the sight bit blocking each way out of a tile (line-of-sight.md, section 1)
SIGHT = {(-1, 0, 0): 0x80, (1, 0, 0): 0x100, (0, -1, 0): 0x200, (0, 1, 0): 0x400, (0, 0, -1): DOWN, (0, 0, 1): UP}
SIGHT_METRES = 27               # nearly every character's sight radius in LWR's DefaultGameCore.ini
# Source masks use the face and side's straight offset, even on diagonal cover.
EYE_MASK = 0x01
PEEK_MASK = {(0, 1): 0x02, (0, -1): 0x04, (-1, 0): 0x08, (1, 0): 0x10}


def _sign(v):
    return (v > 0) - (v < 0)


def walk(flags, src, dst, trace=None):
    """Whether a ray from tile `src` to tile `dst` is open: the walk in eighths of a tile (0xFA9870), each step into
    a new tile stopped when the tile left has its sight bit that way or the tile entered has the opposite one."""
    dx, dy, dz = (dst[k] - src[k] for k in range(3))
    ax, ay, az = 8 * abs(dx), 8 * abs(dy), 8 * abs(dz)
    sx, sy, sz = _sign(dx), _sign(dy), _sign(dz)
    steep = dz != 0 and (abs(dx) + abs(dy)) / abs(dz) < 1.0
    px, py, pz = 8 * src[0] + 4, 8 * src[1] + 4, 8 * src[2] + (8 if steep else 4)
    cur = tuple(src)
    new = list(src)
    exy, exz, eyz = ay - ax, az - ax, ay - az
    for _ in range(ax + ay + az):
        if exy < 0 and exz < 0:
            px += sx
            new[0] = px // 8
            exy += 2 * ay
            exz += 2 * az
            step = (sx, 0, 0)
        elif exy < 0 or eyz < 0:
            pz += sz
            new[2] = pz // 8
            exz -= 2 * ax
            eyz += 2 * ay
            step = (0, 0, sz)
        else:
            py += sy
            new[1] = py // 8
            exy -= 2 * ax
            eyz -= 2 * az
            step = (0, sy, 0)
        if tuple(new) != cur:
            back = (-step[0], -step[1], -step[2])
            if flags.get(cur, 0) & SIGHT[step] or flags.get(tuple(new), 0) & SIGHT[back]:
                if trace is not None:
                    trace.append(dict(tile=cur, next=tuple(new), leaving=bool(flags.get(cur, 0) & SIGHT[step]),
                                      entering=bool(flags.get(tuple(new), 0) & SIGHT[back])))
                return False
            cur = tuple(new)
    return True


def inside(dims, t):
    return all(0 <= t[k] < dims[k] for k in range(3))


def in_reach(src, target, metres=SIGHT_METRES):
    """Whether the solver looks at `target` from `src` at all: within its radius in tiles on every axis, and nearer
    than its radius across (tile middles, 2D)."""
    radius = metres * 64
    tiles = int(radius / 96)
    d = [target[k] - src[k] for k in range(3)]
    return max(abs(v) for v in d) <= tiles - 1 and (96 * d[0]) ** 2 + (96 * d[1]) ** 2 < radius * radius


def sees(flags, dims, src, target, metres=SIGHT_METRES, trace=None):
    """Whether a ray from `src` marks `target` with its mask (the low byte of the viewer's word there): the ray to the
    target is open, or, the target being a floor tile, the ray to the tile under or over it is open and the floor
    between them lets it down or up (the marking of section 2.3)."""
    if not inside(dims, target) or not in_reach(src, target, metres):
        return False
    if walk(flags, src, target, trace):
        return True
    f = flags.get(tuple(target), 0)
    if not f & FLOOR:
        return False
    x, y, z = target
    below, above = (x, y, z - 1), (x, y, z + 1)
    if inside(dims, below) and not flags.get(below, 0) & UP and not f & DOWN and in_reach(src, below, metres) \
            and walk(flags, src, below):
        return True
    return bool(inside(dims, above) and not flags.get(above, 0) & DOWN and not f & UP and in_reach(src, above, metres)
                and walk(flags, src, above))


def eye(dims, floor_tile):
    """The eye tile of a soldier on `floor_tile`: the tile over it, or the tile itself on the top level."""
    x, y, z = floor_tile
    return (x, y, z + 1) if z + 1 < dims[2] else (x, y, z)


def floor_near(flags, t):
    """Whether the game's floor search (GetFloorTileZ) finds a floor from tile `t`: t, then the two under it, then the
    one over it."""
    x, y, z = t
    return any(flags.get((x, y, z - k), 0) & FLOOR for k in (0, 1, 2)) or bool(flags.get((x, y, z + 1), 0) & FLOOR)


def step_out_tile(flags, dims, tile, way):
    """The tile a soldier on floor tile `tile` looks from when it steps out `way` ((dx, dy), one tile across): its eye
    tile moved one tile that way, or None when it lies off the grid or no floor is found under it (the game drops
    such a step-out)."""
    e = eye(dims, tile)
    t = (e[0] + way[0], e[1] + way[1], e[2])
    if not inside(dims, t) or not floor_near(flags, t):
        return None
    return t


def peek(e, sign, diagonal):
    """Return the eye tile offset, lateral unit vector for flanking and face/side mask."""
    straight = tuple(int(sign * v) for v in e['R'])
    if not diagonal:
        return straight, straight, PEEK_MASK[straight]
    # From the tile centre, move 96 across and 32 towards cover (line-of-sight.md §3.1).
    # Only the larger component crosses a tile edge. The flank test uses the unrounded vector.
    lateral = tuple(sign * v for v in e['RR'])
    step = tuple(round(v + d / 3) for v, d in zip(lateral, e['dd']))
    return step, lateral, PEEK_MASK[straight]


def viewer_sources(flags, dims, tile, cover, table):
    """{source tile: mask} of a soldier on floor tile `tile` with the cover word `cover`: its eye tile, and each
    step-out the word allows (a direction with cover and its left or right bit), at the eye's level. `table` is
    tile_rule.TABLE (the bits, and each direction's way d and right vector R; left is -R)."""
    out = {eye(dims, tile): EYE_MASK}
    for e in table:
        if not cover & e['cover']:
            continue
        for key, sign in (('left', -1), ('right', 1)):
            if cover & e[key]:
                way, _, mask = peek(e, sign, cover & tile_rule.DIAGONAL)
                t = step_out_tile(flags, dims, tile, way)
                if t is not None:
                    out.setdefault(t, mask)
    return out


def lane(flags, dims, start, way, most=6):
    """The tiles straight ahead of tile `start` along `way` ((dx, dy)) at its level, at most `most`, up to the first
    edge whose sight is closed by either tile's bit or the grid's edge."""
    step = (way[0], way[1], 0)
    back = (-way[0], -way[1], 0)
    out, cur = [], tuple(start)
    for _ in range(most):
        nxt = (cur[0] + way[0], cur[1] + way[1], cur[2])
        if not inside(dims, nxt) or flags.get(cur, 0) & SIGHT[step] or flags.get(nxt, 0) & SIGHT[back]:
            break
        out.append(nxt)
        cur = nxt
    return out


def seen(flags, dims, sources, targets, metres=SIGHT_METRES):
    """The targets any of the sources sees (a set)."""
    return {t for t in targets if any(sees(flags, dims, s, t, metres) for s in sources)}
