"""The cursor's own floors over made floors and roofs (custom geometry plan, M5b; findings register F-128).

The game's 3D cursor finds its floors in the level's cursor volumes alone (XComCursorVolume, F-88): the floor it is
on is a volume's m_iFloorNumber, and it looks down from that volume's top for the ground. A made floor whose top is
under a break of the map's cursor floors is taken by the cursor of the floor below, and the room under it is not cut
away on the floor above (EXP-76 run E). So each made floor and roof (a `fracSlab`) brings floors of its own over its
footprint:

- each of the map's plain cursor volumes that overlaps a footprint is taken out and stands again as clones of itself
  over what it covered outside the footprints (the same floor and heights; nothing overlaps, as in the game's maps);
- over the footprints the floors are made again cell by cell: the map's breaks there, each slab's break taking the
  nearest within HALF a storey (never the column's bottom) or adding one of its own. A slab's break is UNDER units
  under its underside: the cursor of a floor looks down from its volume's top, and one starting on the slab's top
  landed on it where no building cut the slab away (EXP-80 run G, the long floor), while the floor over it finds
  the slab's top inside its own volume;
- stair and turned volumes stay as they are; a footprint over one is reported.

A building whose floors are the cursor's (a project building with `cursorFloors`: the building cursor floors plan,
private/plans/done/building-cursor-floors-plan.md) is an `area`: its floor boxes are a footprint too, and over them
the floors are its own, cell by cell (building_breaks): floor k starts UNDER under the bottom of its box over the cell
and ends where the next floor over the cell starts, the last at its box's top, numbered as the building's floor
(k + 1), so a cell an upper floor alone covers starts at that floor, as the game's own maps have it; a floor starting
at or under the one before it there is left out (unordered says which). A made slab inside such a footprint brings no
break of its own there, and of two such buildings over one cell the first has it. Nothing is laid over the top floor
or under the first.

A slab's footprint is its box; a slab turned off the quarter turns about the vertical stands in steps instead (steps:
a box round its part of each tile it reaches), so its floors' break stays over it rather than over the corners of the
box round it (EXP-90 check 5). Which tiles a made slab is floor on is the game's rule, one line down through each
tile's centre (tiles; F-147): the cursor's floors over a tile it covers in part give it no floor there. A placed model
that is a deck (is_deck) brings a slab for each of its tops instead of its box (deck_slabs; F-980): its plate from
its underside to its top over the tiles it is a floor on, whatever stands under it in the model.

split() is the rule, on plain numbers: the compiler runs it on its cursor_storeys and the page's twin is
web/floors.js madeStoreys (outline, tiles and steps: slabOutline, slabFloorTiles and slabSteps, with the cases both read,
tests/slab_tiles_cases.json). apply() is the Build's writer (native_copy, after the made pieces are written), given
the slabs by build_slabs."""
import math

HALF = 96.0         # a slab's break takes a map break this near it (half a storey)
EDGE = 1.0          # an overlap thinner than this is none
TOP_SLACK = 2.0     # a slab's break this near the column's top adds no floor
UNDER = 2.0         # a slab's floor starts this far under its underside
TILE = 96.0         # a tile of the game's grid, across
# a made slab reaching into a tile by no more than this covers none of it (the editor's tile lines, where a slab
# drawn with the snap on stands, are a unit inside the game's: tileGrid.origin against tileGrid.tiles)
TILE_EDGE = 2.0


def turned(rotation):
    """Whether a made slab's rotator turns it off the quarter turns about the vertical alone (pitched or rolled, it is
    the compiler's made-tilted, and keeps its box)."""
    pitch, yaw, roll = (round(v) for v in rotation)
    return bool(yaw % 16384) and not pitch % 65536 and not roll % 65536


def outline(location, rotation, n):
    """A made slab's footprint, or a hole of it, in the world: the four corners [(x, y)] round the rectangle n (x0, x1,
    y0, y1 in the piece's frame), the frame turned by the rotator's yaw as the package holds it (a whole number). The
    made pieces' numbers stand in their actor's frame (as the compiler's grid_crossings and mapping_origin read them)."""
    yaw = round(rotation[1]) * 2 * math.pi / 65536
    c, s = math.cos(yaw), math.sin(yaw)
    lx, ly = float(location[0]), float(location[1])
    return [(lx + c * x - s * y, ly + s * x + c * y)
            for x, y in ((n['x0'], n['y0']), (n['x1'], n['y0']), (n['x1'], n['y1']), (n['x0'], n['y1']))]


def _half_up(v, places=3):
    k = 10 ** places
    r = math.floor(v * k + 0.5) / k
    return 0.0 if r == 0 else r


def _inside(poly, p):
    """Whether the point p is in the convex polygon poly (corners either way round); on an edge counts."""
    sign = 0
    for k, (ax, ay) in enumerate(poly):
        bx, by = poly[(k + 1) % len(poly)]
        cross = (bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax)
        if abs(cross) <= 1e-9:
            continue
        if sign == 0:
            sign = 1 if cross > 0 else -1
        elif (cross > 0) != (sign > 0):
            return False
    return True


def _clip(poly, x0, y0, x1, y1):
    """The convex polygon poly cut to the box [x0, x1] by [y0, y1]: its corners (none when nothing is left)."""
    pts = list(poly)
    for k, v, keep in ((0, x0, 1.0), (0, x1, -1.0), (1, y0, 1.0), (1, y1, -1.0)):
        out = []
        for i, b in enumerate(pts):
            a = pts[i - 1]
            ina, inb = (a[k] - v) * keep >= 0, (b[k] - v) * keep >= 0
            if ina != inb:
                t = (v - a[k]) / (b[k] - a[k])
                cut = a[1 - k] + (b[1 - k] - a[1 - k]) * t
                out.append((v, cut) if k == 0 else (cut, v))
            if inb:
                out.append(b)
        pts = out
        if not pts:
            break
    return pts


def _area(pts):
    if len(pts) < 3:
        return 0.0
    return abs(sum(pts[i - 1][0] * p[1] - p[0] * pts[i - 1][1] for i, p in enumerate(pts))) / 2


def _tile_span(points, corner, k):
    return range(math.floor((min(p[k] for p in points) - corner[k]) / TILE),
                 math.floor((max(p[k] for p in points) - corner[k]) / TILE) + 1)


def tiles(solids, corner):
    """Which tiles of the game's grid a made floor or roof is floor on, by the game's rule: the tile rebuild looks for
    a tile's floor with one line down through the tile's centre (research/native-code-notes.md, "Where a tile's floor
    and cover are looked for"; F-82, F-147), so a slab is a tile's floor only where it covers the tile's centre, out of
    its holes. `solids`: [dict(outline, holes)] (outline()'s corners, each hole's too), the pieces of one slab; `corner`:
    where the game counts its tiles from (x, y; the compiler's tile_corner). Gives dict(floor: [[i, j]] the tiles it is
    floor on, part: [[i, j, share]] those it reaches into by more than TILE_EDGE short of their centre (share: how much
    of the tile its footprint covers, to a thousandth)), by tile. A tile whose centre is in a hole is in neither."""
    pts = [p for s in solids for p in s['outline']]
    floor, part = [], []
    if not pts:
        return dict(floor=floor, part=part)
    for i in _tile_span(pts, corner, 0):
        for j in _tile_span(pts, corner, 1):
            x0, y0 = corner[0] + TILE * i, corner[1] + TILE * j
            centre = (x0 + TILE / 2, y0 + TILE / 2)
            on = [s for s in solids if _inside(s['outline'], centre)]
            if any(not any(_inside(h, centre) for h in s.get('holes') or []) for s in on):
                floor.append([i, j])
            elif not on and any(_area(_clip(s['outline'], x0 + TILE_EDGE, y0 + TILE_EDGE, x0 + TILE - TILE_EDGE,
                                            y0 + TILE - TILE_EDGE)) > 1e-9 for s in solids):
                share = sum(_area(_clip(s['outline'], x0, y0, x0 + TILE, y0 + TILE)) for s in solids) / (TILE * TILE)
                part.append([i, j, _half_up(share)])
    return dict(floor=floor, part=part)


def steps(solids, z0, z1, corner):
    """A made slab turned off the quarter turns as boxes square to the world over its footprint, the slabs split()
    takes: for each tile of the game's grid that its footprint reaches into by more than TILE_EDGE, the box round its
    part of that tile [x0, y0, z0, x1, y1, z1], each number to a thousandth, by tile. One box round it would lay its
    floors' break over the box's corners beside it too. Its holes are not taken out, as an unturned slab's box keeps
    them."""
    pts = [p for s in solids for p in s['outline']]
    out = []
    if not pts:
        return out
    for i in _tile_span(pts, corner, 0):
        for j in _tile_span(pts, corner, 1):
            x0, y0 = corner[0] + TILE * i, corner[1] + TILE * j
            inner = (x0 + TILE_EDGE, y0 + TILE_EDGE, x0 + TILE - TILE_EDGE, y0 + TILE - TILE_EDGE)
            parts = [p for s in solids if _area(_clip(s['outline'], *inner)) > 1e-9
                     for p in [_clip(s['outline'], x0, y0, x0 + TILE, y0 + TILE)]]
            if parts:
                q = [p for c in parts for p in c]
                out.append([_half_up(min(p[0] for p in q)), _half_up(min(p[1] for p in q)), z0,
                            _half_up(max(p[0] for p in q)), _half_up(max(p[1] for p in q)), z1])
    return out


def slab_break(box):
    """Where a made slab's floor starts: UNDER under its underside (box [x0, y0, z0, x1, y1, z1])."""
    return box[2] - UNDER


def _overlap(a, b):
    """Whether two boxes [x0, y0, z0, x1, y1, z1] overlap in X and Y by more than EDGE."""
    return min(a[3], b[3]) - max(a[0], b[0]) > EDGE and min(a[4], b[4]) - max(a[1], b[1]) > EDGE


def _covers(box, x, y):
    return box[0] <= x <= box[3] and box[1] <= y <= box[4]


def rectangles(xs, ys, value):
    """The cells [xs[i], xs[i + 1]] x [ys[j], ys[j + 1]] merged into rectangles of one value: `value(i, j)` gives the
    cell's (hashable) value, or None for a cell left out. Runs along X in each row, then runs of the same span and
    value carried up Y. Returns [(value, [x0, y0, x1, y1])], in the order they close."""
    out, open_ = [], {}
    nx, ny = len(xs) - 1, len(ys) - 1
    for j in range(ny + 1):
        runs = []
        i = 0
        while j < ny and i < nx:
            v = value(i, j)
            if v is None:
                i += 1
                continue
            start = i
            while i + 1 < nx and value(i + 1, j) == v:
                i += 1
            runs.append((start, i + 1, v))
            i += 1
        now = {}
        for r in runs:
            now[r] = open_.pop(r, j)
        for (a, b, v), start in open_.items():
            out.append((v, [xs[a], ys[start], xs[b], ys[j]]))
        open_ = now
    return out


def _column(cx, cy, plain, slabs, grid):
    """The floors over the cell at (cx, cy): ((z0, z1, floor), ...) from the lowest up, and the source volume of each
    (the key of the map's volume whose break it is or that the floor stands in), or (None, None) for a cell with no
    volume over it and no grid."""
    over = [v for v in plain if _covers(v['box'], cx, cy)]
    if over:
        bottom = min(v['box'][2] for v in over)
        top = max(v['box'][5] for v in over)
        marks = []
        for v in sorted(over, key=lambda v: (v['box'][2], -(v['floor'] or 0), str(v['key']))):
            z = v['box'][2]
            if not any(abs(z - m['z']) <= EDGE for m in marks):
                marks.append(dict(z=z, floor=v['floor'] or 0, source=v['key'], taken=False))
    elif grid:
        bottom, top = grid[2], grid[5]
        marks = [dict(z=bottom, floor=1, source=None, taken=False)]
    else:
        return None, None
    for t in sorted({slab_break(s['box']) for s in slabs if _covers(s['box'], cx, cy)}):
        if t <= bottom + HALF or t >= top - TOP_SLACK:
            continue
        near = [m for m in marks[1:] if not m['taken'] and abs(m['z'] - t) <= HALF]
        if near:
            m = min(near, key=lambda m: (abs(m['z'] - t), m['z']))
            m.update(z=t, taken=True)
        else:
            below = max((m for m in marks if m['z'] < t), key=lambda m: m['z'])
            marks.append(dict(z=t, floor=None, source=below['source'], taken=True))
        marks.sort(key=lambda m: m['z'])
    floor = None
    for m in marks:
        if m['floor'] is None or (floor is not None and m['floor'] <= floor):
            m['floor'] = (floor if floor is not None else 0) + 1
        floor = m['floor']
    ends = [m['z'] for m in marks[1:]] + [top]
    return (tuple((round(m['z'], 3), round(end, 3), m['floor']) for m, end in zip(marks, ends)),
            tuple(m['source'] for m in marks))


def area_boxes(area):
    """A building area's floor boxes, every floor's, [x0, y0, z0, x1, y1, z1] each (those with room across)."""
    return [b for boxes in area['floors'] for b in boxes if b[3] - b[0] > EDGE and b[4] - b[1] > EDGE]


def building_breaks(area, cx, cy):
    """The cursor's floors a building area gives the cell at (cx, cy): (((z0, z1, floor), ...) from the lowest up, or
    None when no floor box of it is over the cell, [the floors left out there for starting at or under the floor
    before]). Floor k (from 0) starts UNDER under the lowest bottom of its boxes over the cell (as a made slab's
    floor starts under its underside: a surface on the start reads as the floor above it), ends where the next floor
    kept starts, the last at the highest top of its boxes over the cell, and is the cursor's floor k + 1."""
    marks, dropped = [], []
    for k, boxes in enumerate(area['floors']):
        over = [b for b in boxes if b[3] - b[0] > EDGE and b[4] - b[1] > EDGE and _covers(b, cx, cy)]
        if not over:
            continue
        z0, top = min(b[2] for b in over) - UNDER, max(b[5] for b in over)
        if marks and z0 <= marks[-1][0] + EDGE:
            dropped.append(k + 1)
            continue
        marks.append((z0, top, k + 1))
    if not marks:
        return None, dropped
    bands = tuple((round(z0, 3), round(marks[n + 1][0] if n + 1 < len(marks) else top, 3), floor)
                  for n, (z0, top, floor) in enumerate(marks))
    return bands, dropped


def unordered(area):
    """The floors of a building area that start at or under the floor before them over some part of its footprint,
    and so are left out of the cursor's floors there: sorted floor numbers (from 1)."""
    boxes = area_boxes(area)
    xs = sorted({e for b in boxes for e in (b[0], b[3])})
    ys = sorted({e for b in boxes for e in (b[1], b[4])})
    out = set()
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            cx, cy = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
            out.update(building_breaks(area, cx, cy)[1])
    return sorted(out)


def _moves(slab, plain, grid):
    """Whether a slab's break changes the floors over its centre (split's rule)."""
    b = slab['box']
    cx, cy, top_z = (b[0] + b[3]) / 2, (b[1] + b[4]) / 2, slab_break(b)
    over = [v for v in plain if _covers(v['box'], cx, cy)]
    if over:
        bottom, top = min(v['box'][2] for v in over), max(v['box'][5] for v in over)
        breaks = [v['box'][2] for v in over if v['box'][2] > bottom + EDGE]
    elif grid:
        bottom, top, breaks = grid[2], grid[5], []
    else:
        return False
    return bottom + HALF < top_z < top - TOP_SLACK and not any(abs(z - top_z) <= EDGE for z in breaks)


def _source(plain, cx, cy):
    """The key of the plain volume a building's floor over (cx, cy) is cloned from: the lowest floor over it, or None
    (any)."""
    over = [v for v in plain if _covers(v['box'], cx, cy)]
    return min(over, key=lambda v: (v['floor'] or 0, str(v['key'])))['key'] if over else None


def split(volumes, slabs, grid=None, areas=None):
    """The map's cursor volumes with the made slabs' floors over their footprints, and the buildings' own over theirs.
    - `volumes`: [dict(key, floor, box [x0, y0, z0, x1, y1, z1], stair, turned)], the map's (listed) cursor volumes;
    - `slabs`: [dict(box [x0, y0, z0, x1, y1, z1], label)], the made floors and roofs;
    - `grid`: the tile grid's box, for footprint cells no volume is over;
    - `areas`: [dict(label, floors: [[box, ...], ...])], the buildings whose floors are the cursor's, in order.
    Returns dict(hidden: the keys of the volumes taken out, volumes: [dict(source: a key to clone, or None for any,
    floor, box, over: True for a footprint's floor, False for what a hidden volume covered outside them; building:
    the area's label, for a building's floor)], crossed: [dict(slab or building: label, volume: key, why: 'stair' or
    'turned')]). Only the slabs whose tops change the floors over them count (one on a break already, or within half a
    storey of the column's bottom, changes nothing); a building area always does."""
    slabs = [s for s in slabs if s['box'][3] - s['box'][0] > EDGE and s['box'][4] - s['box'][1] > EDGE]
    areas = [a for a in areas or [] if area_boxes(a)]
    out = dict(hidden=[], volumes=[], crossed=[])
    plain = [v for v in volumes if not v.get('stair') and not v.get('turned')]
    # the slabs that change the floors over them: a top inside the column's floors (over its centre), past half a
    # storey over its bottom, not on a break already
    moving = [s for s in slabs if _moves(s, plain, grid)]
    if not moving and not areas:
        return out
    for v in volumes:
        if v.get('stair') or v.get('turned'):
            why = 'stair' if v.get('stair') else 'turned'
            for s in moving:
                if _overlap(v['box'], s['box']):
                    out['crossed'].append(dict(slab=s.get('label'), volume=v['key'], why=why))
            for a in areas:
                if any(_overlap(v['box'], b) for b in area_boxes(a)):
                    out['crossed'].append(dict(building=a.get('label'), volume=v['key'], why=why))
    feet = [s['box'] for s in moving] + [b for a in areas for b in area_boxes(a)]
    hit = [v for v in plain if any(_overlap(v['box'], f) for f in feet)]

    def inside(x, y):
        return any(f[0] < x < f[3] and f[1] < y < f[4] for f in feet)

    # what each hidden volume covered outside the footprints, as clones of it
    for v in hit:
        b = v['box']
        xs = sorted({b[0], b[3]} | {e for f in feet for e in (f[0], f[3]) if b[0] < e < b[3]})
        ys = sorted({b[1], b[4]} | {e for f in feet for e in (f[1], f[4]) if b[1] < e < b[4]})
        for _, r in rectangles(xs, ys, lambda i, j: None if inside((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2) else 1):
            out['volumes'].append(dict(source=v['key'], floor=v['floor'], box=[r[0], r[1], b[2], r[2], r[3], b[5]], over=False))
    # the footprints' floors, cell by cell, cut by the footprints' and the hit volumes' edges
    lo = [min(f[k] for f in feet) for k in (0, 1)]
    hi = [max(f[k + 3] for f in feet) for k in (0, 1)]
    xs = sorted({e for f in feet for e in (f[0], f[3])} | {e for v in hit for e in (v['box'][0], v['box'][3]) if lo[0] < e < hi[0]})
    ys = sorted({e for f in feet for e in (f[1], f[4])} | {e for v in hit for e in (v['box'][1], v['box'][4]) if lo[1] < e < hi[1]})
    sources = {}
    owned = {}      # a building's cells: (i, j) -> {(area, (z0, z1, floor), source)}, laid floor by floor below

    def cell(i, j):
        cx, cy = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
        if not inside(cx, cy):
            return None
        # a building's floors first (the first area over the cell), else the made slabs' over the map's
        for n, a in enumerate(areas):
            bands, _ = building_breaks(a, cx, cy)
            if bands is not None:
                source = _source(plain, cx, cy)
                owned[(i, j)] = {(n, band, source) for band in bands}
                return None
        bands, keys = _column(cx, cy, plain, slabs, grid)
        if bands is not None:
            sources.setdefault(bands, keys)
        return bands

    for bands, r in rectangles(xs, ys, cell):
        for (z0, z1, floor), key in zip(bands, sources[bands]):
            out['volumes'].append(dict(source=key, floor=floor, box=[r[0], r[1], z0, r[2], r[3], z1], over=True))
    # each floor of a building as few boxes as its cells make (a floor the same over cells whose columns differ, as
    # under a smaller floor above, stays one box)
    for n, (z0, z1, floor), key in sorted({b for c in owned.values() for b in c},
                                          key=lambda b: (b[0], b[1][2], b[1][0], b[1][1], str(b[2]))):
        value = (n, (z0, z1, floor), key)
        for _, r in rectangles(xs, ys, lambda i, j: 1 if value in owned.get((i, j), ()) else None):
            out['volumes'].append(dict(source=key, floor=floor, box=[r[0], r[1], z0, r[2], r[3], z1], over=True,
                                       building=areas[n].get('label')))
    out['hidden'] = [v['key'] for v in hit]
    return out


def storeys(volumes, slabs, grid=None, areas=None):
    """The cursor's floors after split(): [(floor, box)], the volumes that stay and the new ones (the compiler's
    cursor_storeys form; stair and turned volumes left out)."""
    s = split(volumes, slabs, grid, areas)
    gone = set(s['hidden'])
    kept = [(v['floor'], list(v['box'])) for v in volumes if v['key'] not in gone and not v.get('stair') and not v.get('turned')]
    return kept + [(v['floor'], v['box']) for v in s['volumes']]


def deck_slabs(tops):
    """A placed model's slabs as split() takes them, where it is a deck (is_deck; KB-172, F-980): each top a soldier
    stands on (model_tiles.tops: a tile the forecast makes a floor on the model) from the underside of the model's
    solid under it to its top, over the tile's square cut to the model's collision; tops side by side of one underside
    and height one box. So the cursor's floors over a deck break 2 under its plate, whether its legs are models of
    their own or drawn in it, and a solid block's or step's top, its underside the ground, changes nothing (split's
    rule: never within half a storey of the bottom), as the game's maps read a raised solid platform's top on the
    ground's floor round it. [[x0, y0, z0, x1, y1, z1]], each number to a thousandth, by underside and top, then
    place; the compiler keeps them in the model's request (`build.tops`), which build_slabs reads."""
    if not tops:
        return []
    xs = sorted({_half_up(v) for t in tops for v in (t['foot'][0], t['foot'][2])})
    ys = sorted({_half_up(v) for t in tops for v in (t['foot'][1], t['foot'][3])})
    cells = {}
    for t in tops:
        key = (_half_up(t['under']), _half_up(t['at'][2]))
        f = [_half_up(v) for v in t['foot']]
        for i in range(len(xs) - 1):
            for j in range(len(ys) - 1):
                if f[0] <= (xs[i] + xs[i + 1]) / 2 <= f[2] and f[1] <= (ys[j] + ys[j + 1]) / 2 <= f[3]:
                    cells.setdefault((i, j), set()).add(key)
    out = []
    for key in sorted({k for s in cells.values() for k in s}):
        for _, r in rectangles(xs, ys, lambda i, j: 1 if key in cells.get((i, j), ()) else None):
            out.append([r[0], r[1], key[0], r[2], r[3], key[1]])
    return out


def build_slabs(p, records, copies):
    """The made floors and roofs as split() takes them in the Build, as the compiler's made_edits.made_slab_boxes gives
    them: each one's box as the Build made it (`records`, frac_walls.add_walls'), [x0, y0, z0, x1, y1, z1]; one turned
    off the quarter turns its steps on the map's tile grid (native_copy.level_grid's tile corner), from its copy's pose
    and numbers in the native edit (`copies`, by label); a placed model that is a deck its tops as the compiler worked
    them out (deck_slabs, in its request's `build.tops`: its first mesh's)."""
    by_label = {c.get('label'): c for c in copies or []}
    out, corner = [], None
    for r in records:
        copy = by_label.get(r['label'])
        if r['kind'] == 'model' and is_deck(copy):
            # (a placed model that collides with its Floor on: its tops, KB-172 and F-980)
            out += [dict(box=list(b), label=r['label']) for b in copy['generated']['build'].get('tops') or []]
            continue
        if r['kind'] == 'shell' and is_deck(copy):
            # (a made shape that is a floor, a deck: its box, made_shells plan 6.5)
            b = r['box']
            out.append(dict(box=[b[0], b[2], b[4], b[1], b[3], b[5]], label=r['label']))
            continue
        if r['kind'] != 'fracSlab':
            continue
        b, c = r['box'], copy
        if c is not None and c.get('rotation') is not None and turned(c['rotation']):
            if corner is None:
                import native_copy
                grid = native_copy.level_grid(p)
                corner = (grid['tx'], grid['ty'])
            solid = dict(outline=outline(c['location'], c['rotation'], c['generated']['slab']), holes=[])
            out += [dict(box=s, label=r['label']) for s in steps([solid], b[4], b[5], corner)]
        else:
            out.append(dict(box=[b[0], b[2], b[4], b[1], b[3], b[5]], label=r['label']))
    return out


def is_deck(copy):
    """Whether a made shape's copy (the native edit's, or the compiler's) is a deck: a structure whose record turns
    its floor on (a structure is no floor by default: piece_flags.MADE_SHELL), so it brings cursor floors of its own
    over its box as a made floor does (made shells plan, 6.4, 6.5). A shape whose collision mode is 'none' collides
    with nothing (piece_flags.shell_collides), so it is no floor and no deck whatever its flags say."""
    if copy and (copy.get('generated') or {}).get('kind') == 'model':
        # (a placed model: its roles and collision as the compiler resolved them from its asset, the asset library
        # plan 6.6; its floor on by its asset's flags or its own)
        b = copy['generated'].get('build') or {}
        floor = (copy.get('flags') or {}).get('floor', (b.get('roles') or {}).get('floor'))
        return bool(b.get('collides')) and floor is True
    if not copy or (copy.get('generated') or {}).get('kind') != 'shell':
        return False
    shell = copy['generated'].get('shell') or {}
    if (shell.get('collision') or {}).get('mode') == 'none':
        return False
    return shell.get('role', 'structure') == 'structure' and (copy.get('flags') or {}).get('floor') is True


def build_areas(buildings):
    """The buildings whose floors are the cursor's as split() takes them in the Build: the native edit's buildings
    with `cursorFloors` ([dict(name, id, floors: [dict(boxes)])]), in order, as the compiler's
    floor_edits.cursor_areas gives them."""
    return [dict(label=b.get('name') or b.get('id'), floors=[[[float(v) for v in x] for x in f['boxes']] for f in b['floors']])
            for b in buildings or [] if b.get('cursorFloors') is True]


def apply(g, p, slabs, areas=None):
    """The Build's writer: the map `p` (being grown as `g`) given the made slabs' floors and the buildings' own.
    `slabs`: [dict(box, label)], world boxes [x0, y0, z0, x1, y1, z1]; `areas`: [dict(label, floors: [[box, ...]])],
    the buildings whose floors are the cursor's (split). The hit volumes are taken out of the level's list, and clones
    of them, each sized by its span and given its floor, are returned to be listed. Returns (record or None, the
    clones); an added volume of a building's floors names it (`building`)."""
    import native_copy
    import shell
    live = shell.listed(p)
    found = [i for i in shell.actors(p, 'XComCursorVolume') if i in live]
    if not found or not (slabs or areas):
        return None, []
    volumes = []
    for i in found:
        turned = any(p.own(i, 'Rotation', [0, 0, 0]))
        if turned:
            # (an approximate box, for the crossing report only: its brush's bounds round its place)
            origin, extent = native_copy.brush_bounds(p, i)
            loc = p.own(i, 'Location', [0.0, 0.0, 0.0])
            r = max(extent) * max(p.own(i, 'DrawScale3D', [1.0, 1.0, 1.0])) * p.own(i, 'DrawScale', 1.0)
            box = [loc[k] + origin[k] - r for k in range(3)] + [loc[k] + origin[k] + r for k in range(3)]
        else:
            lo, hi = native_copy.brush_box(p, i)
            box = list(lo) + list(hi)
        volumes.append(dict(key=i, floor=p.effective(i, 'm_iFloorNumber') or 0, box=box, turned=turned,
                            stair=bool(p.effective(i, 'm_bTreatAsStair'))))
    try:
        grid = shell.grid_box(p)
    except ValueError:
        grid = None
    plan = split(volumes, slabs, grid, areas)
    if not plan['hidden'] and not plan['volumes']:
        return (dict(hidden=[], added=[], crossed=[dict(c, volume=p.name(c['volume']).rsplit('.', 1)[-1]) for c in plan['crossed']])
                if plan['crossed'] else None), []
    native_copy.empty_slots(g, p, set(plan['hidden']))
    walker = native_copy.Walker(p, g)
    fallback = min((v for v in volumes if not v['stair'] and not v['turned']), key=lambda v: (v['floor'], v['key']),
                   default=None)
    if fallback is None:
        raise ValueError('the map has no plain cursor volume to clone the made floors\' from')
    clones, added = [], []
    for v in plan['volumes']:
        source = v['source'] if v['source'] is not None else fallback['key']
        made = native_copy.clone_actor(g, p, source, p.own(source, 'Location', [0.0, 0.0, 0.0]), [0, 0, 0])
        b = v['box']
        box = shell.set_span(walker, g, p, made['actor'], {0: (b[0], b[3]), 1: (b[1], b[4]), 2: (b[2], b[5])},
                             like=source, props={'m_iFloorNumber': v['floor']})
        clones.append(made['actor'])
        added.append(dict(export=made['actor'], clone=p.name(source).rsplit('.', 1)[-1], floor=v['floor'],
                          box=[round(x, 3) for x in box], over=v['over'],
                          **({'building': v['building']} if 'building' in v else {})))
    record = dict(hidden=sorted(p.name(i).rsplit('.', 1)[-1] for i in plan['hidden']), added=added,
                  crossed=[dict(c, volume=p.name(c['volume']).rsplit('.', 1)[-1]) for c in plan['crossed']])
    return record, clones


def verify(q, record):
    """The written map `q` read back: each added volume listed, with its floor and box; each hidden one not listed.
    Raises ValueError on a difference."""
    import native_copy
    import shell
    live = shell.listed(q)
    names = {q.name(i).rsplit('.', 1)[-1]: i for i in shell.actors(q, 'XComCursorVolume')}
    for name in record['hidden']:
        if names.get(name) in live:
            raise ValueError('the cursor volume %s is still in the level\'s list' % name)
    for a in record['added']:
        i = a['export']
        if i not in live or q.cls(i) != 'XComCursorVolume':
            raise ValueError('the made floors\' cursor volume %d is not in the level\'s list' % i)
        if (q.effective(i, 'm_iFloorNumber') or 0) != a['floor']:
            raise ValueError('cursor volume %s has floor %s, not %s' % (q.name(i), q.effective(i, 'm_iFloorNumber'), a['floor']))
        lo, hi = native_copy.brush_box(q, i)
        if max(abs(x - y) for x, y in zip(list(lo) + list(hi), a['box'])) > 0.05:
            raise ValueError('cursor volume %s spans %s, not %s' % (q.name(i), list(lo) + list(hi), a['box']))
