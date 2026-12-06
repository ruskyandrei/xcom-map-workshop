"""Making tools for made ground: the made shells plan's section 7.1, its second half, on the parts of the made shape kind
(tools/bake/made_shell*.py) in its ground role (sections 3.4 and 6.8). A generator script calls them, as it calls
pf.py, and writes what they give into a record (`record`) of a prefab or a project.

Everything is in the record's own frame (x along, y across, z up, game units). `base` is the height of the map's own
ground there (its level line, kit_land.level_line, read from the map, not assumed), so tops come out on whole levels
over it. `grid` is where the tile grid's corner lies in that frame (a prefab's floor corner is a tile corner: for a
record placed at (X, Y) in a prefab, (-X, -Y)), so the tools can say which tiles' middles a face takes.

  plateau(outline, levels, edge, align?)   a top cut to any outline (a plate, its level kept as a true floor) and a
                                           face round it (a sweep of a cliff's or a bank's profile), the outline kept
                                           as drawn; align='tiles' moves it so foot and crest pass between tile
                                           middles and says how far each point moved; without it the tiles whose
                                           middles a face takes are listed
  align(ring, reach, grid, fixed?)         a crest ring moved as plateau's align moves its outline, the face's reach
                                           one number or one a point, some points fixed (a generator's own face)
  terraces(steps)                          plateaus one on another, each standing on the top under it
  ramp_along(path, width, start, end, landings)   a way up along any path, its floor level across, its sides falling
                                           by a bank's profile, its grade set against the game's ramps (9.5 to 21
                                           degrees), its ends level with what they meet
  cliff(height), bank(height)              faces' profiles from A7's numbers (a rounded lip of about 3.5 in the first
                                           16 units, 80% of a level's drop in 12 to 18 units, steepest in its lower
                                           part, a short foot; a bank under 45 degrees)
  mound(outline, height), uneven(outline, depth)   a surface part: a rise, or ground a little uneven
  rough(part, like, where)                 a part made rough as the game's piece `like` is (ROUGH)
  paint(shell, skin, level, steep)         a skin painted by slope from the layers the paint catalogue says its
                                           material instance draws; a layer it can't draw is said and the fallback
                                           taken (one skin on the tops, another on the faces, each in its colour)
  meet(shell, heights, place)              the shape's foot laid under the map's ground (kit_land.heights) and its last
                                           ring painted to the ground it meets
  dress(made, like)                        where the game stands rocks, bushes and trees at such a foot and crest: a
                                           list of copies to place (DRESS, A7's numbers)
  record(skins, parts)                     the shape's numbers, checked as the Build checks them

What comes out keeps ground's rules (6.8): tops on whole levels; a face's foot and crest between tile middles when
asked; no cover on a ramp (its tiles are sloped, F-81), so a long ramp gets a level landing within a move; rough tops
kept level by a level area; nothing lower than the map's own ground. Each tool returns its words (`said`) for what
departs from them."""
import copy
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import paths  # noqa: E402
paths.use('shapes', 'bake')
import made_shell  # noqa: E402
import made_shell_rough  # noqa: E402
import made_shell_skin  # noqa: E402
import outline  # noqa: E402

TILE, LEVEL = 96.0, 64.0
# A7 (research/made-shells-ground-audits.md): the game's one-level faces
LIP_RUN, LIP_DROP = 16.0, 3.5           # the drop 16 units out from the top's edge
FACE_RUN = {1: 15.0, 2: 28.0, 3: 32.0}  # the run from 10% to 90% of the drop, by levels
HALFWAY = 0.7                           # where between those half the drop is reached
FOOT = 6.0                              # the run from 90% to the whole drop
BANK_SLOPE = 30.0                       # a bank's mean slope (A7: a fifth of the game's profiles are under 45)
RAMP_GRADE = (9.5, 21.0)                # the game's ramps (BranchRamp_B, _A at 14.5, _C)
RAMP_WIDTH = (1.7, 2.1)                 # their clear widths in tiles
MOVE = 7 * TILE                         # a soldier's move, near enough: a ramp longer than this wants a landing
SINK = 8.0                              # how far a shape's bottom goes under the ground it meets
EDGE_MARGIN = 8.0                       # a tile middle this near a face's foot or crest counts as on it
SLOPED = 10.0                           # F-81
ALIGN_COLLISION = 4.0                   # a lined-up shape's collision tolerance: its collision's crest and foot
#                                         stray no further from the drawn ones than its lip and margin leave room for
ALIGN_MOST = 0.75 * TILE                # align moves an outline's point no further (a two-level face's band, crest to
#                                         past its foot, is over half a tile across: S8's high top needed 58)
# rough as the game's pieces are (A7's roughness of their faces at the 8 and 32 grains: plateau 0.5 and 3.5, mud 0.4
# and 3.2, blocking 0.4 and 2.7), the layers' depths set so a one-level face of plateau() measured as kit_land
# measures the game's comes to those (measured: 0.55 and 3.55 for 'plateau'; its 96 grain, 11 against the game's
# 14, is the face's own shape more than its rough); a top is kept within check P10's 4 units of its collision, at the
# 96 grain alone (a finer layer a unit deep shows little and cuts the top nine times finer)
ROUGH = {
    'plateau': dict(faces=[dict(grain=96, depth=10.0), dict(grain=32, depth=12.0)],
                    tops=[dict(grain=96, depth=3.0)]),
    'mud': dict(faces=[dict(grain=96, depth=10.0), dict(grain=32, depth=11.0)],
                tops=[dict(grain=96, depth=2.5)]),
    'blocking': dict(faces=[dict(grain=96, depth=10.0), dict(grain=32, depth=9.0)],
                     tops=[dict(grain=96, depth=2.5)]),
}
# A7's dressing: what stands at a foot, on a face and at a crest, how far out or in, and how often
DRESS = dict(foot=dict(every=520.0, out=32.0, kinds=('rock', 'bush'), names=('RocksNoWalk96', 'Bush_A_B')),
             crest=dict(every=1100.0, inward=(18.0, 48.0), kinds=('tree', 'bush'), names=('pineTree', 'Bush_A_B')),
             face=dict(every=1500.0, kinds=('bush',), names=('Bush_A_B',)))
# words a layer's texture is known by (its parameter's name says nothing: RocksRiver_VertPaint's Grass is mud)
LAYER_WORDS = dict(rock=('rock',), grass=('grass',), mud=('mud',), dirt=('dirt', 'mud'), leaves=('leaves', 'leaf'),
                   snow=('snow',), grey=('chasm',))


class Made:
    """What a making tool gives: parts (made_shell part numbers), level (the areas kept true: tops and landings, in
    the record's frame, each {outline, z0, z1}), said (lines on what departs from ground's rules), and what the other
    tools read: crest and foot (rings of plan points), top (its height), profile (the face's [u, v] points), tiles (the
    tile middles a face takes), moved (align's moves), floor (a ramp's floor as a plan outline), grade."""

    def __init__(self, parts=None, **kw):
        self.parts = list(parts or [])
        self.level, self.said, self.tiles, self.moved = [], [], [], []
        self.crest = self.foot = self.top = self.profile = self.floor = self.grade = None
        for k, v in kw.items():
            setattr(self, k, v)

    def __add__(self, other):
        out = Made(self.parts + other.parts)
        out.level, out.said = self.level + other.level, self.said + other.said
        out.tiles, out.moved = self.tiles + other.tiles, self.moved + other.moved
        return out


# ---------------------------------------------------------------------------------------------------- profiles
def _pchip(xs, ys, x):
    """Monotone cubic through (xs, ys) at x (Fritsch-Carlson): no overshoot, so a face never climbs back."""
    n = len(xs)
    h = [xs[k + 1] - xs[k] for k in range(n - 1)]
    d = [(ys[k + 1] - ys[k]) / h[k] for k in range(n - 1)]
    m = [d[0]] + [0.0 if d[k - 1] * d[k] <= 0 else
                  (3 * (h[k - 1] + h[k])) / ((2 * h[k] + h[k - 1]) / d[k - 1] + (h[k] + 2 * h[k - 1]) / d[k])
                  for k in range(1, n - 1)] + [d[-1]]
    k = max(0, min(n - 2, next((i for i in range(n - 1) if x <= xs[i + 1]), n - 2)))
    t = (x - xs[k]) / h[k]
    h00, h10, h01, h11 = 2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t, -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2
    return h00 * ys[k] + h10 * h[k] * m[k] + h01 * ys[k + 1] + h11 * h[k] * m[k + 1]


def face_profile(height, run, lip_run=LIP_RUN, lip_drop=LIP_DROP, halfway=HALFWAY, foot=FOOT, step=3.0):
    """A face's profile from its crest (0, height) out and down to its foot (-reach, 0), for a sweep that goes round
    its top counter-clockwise (u to the left is in, so out is -u): [[u, v]], smooth all along."""
    lip_drop = min(lip_drop, 0.08 * height)
    s10 = lip_run + max(1.0, 0.1 * height - lip_drop) if 0.1 * height > lip_drop else lip_run
    knots_s = [0.0, lip_run, s10, s10 + halfway * run, s10 + run, s10 + run + foot]
    knots_d = [0.0, lip_drop, max(0.1 * height, lip_drop + 0.01), 0.5 * height, 0.9 * height, height]
    out = []
    reach = knots_s[-1]
    n = max(4, int(math.ceil(reach / step)))
    for k in range(n + 1):
        s = reach * k / n
        out.append([round(-s, 4), round(height - _pchip(knots_s, knots_d, s), 4)])
    out[-1][1] = 0.0
    return out


def cliff(height, run=None, **kw):
    """A cliff's profile (A7's one-level face, its run longer for two and three levels)."""
    levels = max(1, min(3, int(round(height / LEVEL))))
    return face_profile(height, run if run is not None else FACE_RUN[levels] * max(1.0, height / (levels * LEVEL)), **kw)


def bank(height, slope=BANK_SLOPE, **kw):
    """A bank's profile: the same shape at a gentle mean slope."""
    return face_profile(height, 0.8 * height / math.tan(math.radians(slope)), lip_run=kw.pop('lip_run', 8.0), **kw)


def _profile_of(edge, height):
    if edge == 'cliff' or edge is None:
        return cliff(height)
    if edge == 'bank':
        return bank(height)
    if callable(edge):
        return edge(height)
    return [list(p) for p in edge]


# ---------------------------------------------------------------------------------------------------- plateaus
def _ring(points, tolerance, longest=None):
    """An outline as plain points, counter-clockwise, its arcs cut by `tolerance` and straight stretches longer than
    `longest` cut evenly (so align has points to move)."""
    import made_shell_profile as prof
    ring = outline.counter_clockwise(prof.dense([list(p) for p in points], True, tolerance))
    if not longest:
        return ring
    out = []
    for a, b in zip(ring, ring[1:] + ring[:1]):
        n = max(1, int(math.ceil(math.dist(a, b) / longest)))
        out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n)]
    return out


def tile_middles(grid, lo, hi):
    """The tile middles (x, y) of the grid whose corner is `grid` (the record's frame) within lo..hi."""
    gx, gy = grid
    i0, i1 = math.floor((lo[0] - gx) / TILE), math.ceil((hi[0] - gx) / TILE)
    j0, j1 = math.floor((lo[1] - gy) / TILE), math.ceil((hi[1] - gy) / TILE)
    return [(gx + TILE * i + TILE / 2, gy + TILE * j + TILE / 2) for i in range(i0, i1 + 1) for j in range(j0, j1 + 1)]


def _reaches(reach, n):
    """A face's reach a ring point: one number for all, or one a point (a face whose profile changes round it)."""
    if isinstance(reach, (int, float)):
        return [float(reach)] * n
    out = [float(r) for r in reach]
    if len(out) != n:
        raise ValueError('a reach a ring point: %d for %d points' % (len(out), n))
    return out


def faces_tiles(crest, reach, grid, margin=EDGE_MARGIN, inner=None):
    """The tile middles that lie on a face: outside its crest ring (counter-clockwise) and within `reach` of it, or
    within `margin` of the crest or the foot. With `inner`, from `inner` out from the crest (0: the crest itself; under
    0, inside it) to `margin` past the foot. `reach`: one number, or one a crest point (a middle takes the larger of
    its nearest stretch's two ends')."""
    reaches = _reaches(reach, len(crest))
    most = max(reaches)
    xs, ys = [p[0] for p in crest], [p[1] for p in crest]
    out = []
    stretches = list(zip(crest, crest[1:] + crest[:1]))
    for q in tile_middles(grid, (min(xs) - most - TILE, min(ys) - most - TILE),
                          (max(xs) + most + TILE, max(ys) + most + TILE)):
        ds = [outline._distance_to_segment(q, a, b) for a, b in stretches]
        k = min(range(len(ds)), key=ds.__getitem__)
        out_from = -ds[k] if outline.inside(q, crest) else ds[k]       # (out from the crest: under 0 inside it)
        r = max(reaches[k], reaches[(k + 1) % len(crest)])
        if (-margin if inner is None else inner) <= out_from <= r + margin:
            out.append([round(q[0], 2), round(q[1], 2)])
    return out


def _align(ring, reach, grid, margin=EDGE_MARGIN, most=ALIGN_MOST, step=2.0, inner=None, fixed=None):
    """The ring moved, each point along its outward mitre, so that no tile middle lies on its face band (crest to
    foot, `margin` either side; with `inner`, from `inner` past the crest: faces_tiles), the moves even along the
    ring: (ring, moves). `reach`: the face's reach, one number or one a point (a face whose profile changes round the
    outline: each point's band its own); `fixed`: [bool] a point that may not move (where a ramp meets a straight crest
    laid between the middles).
    First the least moves that clear every point's band with neighbours' moves no more than ALIGN_SLOPES of their
    distance apart (the gentlest of them that works) (_even_moves: a way through each point's clearing moves round the ring, by dynamic programming), so
    the outline bends smoothly between the middles. Where no such way is, or it folds the face: each point's least
    clearing move evened over its neighbours, and the two taken in turn (the moves evened, then each that leaves a
    middle on its band put back to the clearing move nearest it) until the face clears every middle and folds
    nowhere; the best ring found is kept (fewest middles with no fold), and the outline as drawn when every ring tried
    folds."""
    import made_shell_surface
    n = len(ring)
    reaches = _reaches(reach, n)
    far = max(reaches)
    held = [bool(f) for f in (fixed or [False] * n)]
    offsets = made_shell_surface.mitres(ring)
    middles = tile_middles(grid, (min(p[0] for p in ring) - far - TILE, min(p[1] for p in ring) - far - TILE),
                           (max(p[0] for p in ring) + far + TILE, max(p[1] for p in ring) + far + TILE))
    tries = sorted({0.0} | {s * step for s in range(1, int(most / step) + 1)} | {-s * step for s in range(1, int(most / step) + 1)},
                   key=lambda c: (abs(c), c))
    nears = []
    for k, p in enumerate(ring):
        nx, ny = offsets[k]
        ll = math.hypot(nx, ny) or 1.0
        nx, ny = nx / ll, ny / ll
        tx, ty = -ny, nx
        near = [((q[0] - p[0]) * nx + (q[1] - p[1]) * ny, abs((q[0] - p[0]) * tx + (q[1] - p[1]) * ty))
                for q in middles if math.dist(q, p) < reaches[k] + TILE + most]
        near = [t for t, w in near if w < TILE / 2]
        nears.append(near)
    lo = -margin if inner is None else inner        # (the band's inner end, past the crest)

    def clears(k, c, spare=0.0):
        if held[k]:
            return c == 0.0             # (a fixed point stays, whatever its band holds)
        return all(not (c + lo - spare < t < c + reaches[k] + margin + spare) for t in nears[k])
    wanted = [next((c for c in tries if clears(k, c)), 0.0) for k in range(n)]

    def moved_by(moves):
        return [(p[0] + offsets[k][0] * moves[k], p[1] + offsets[k][1] * moves[k]) for k, p in enumerate(ring)]
    for slope in ALIGN_SLOPES:
        smooth_way = _even_moves(ring, tries, clears, slope)
        if smooth_way is None:
            continue
        moved = moved_by(smooth_way)
        if not folds(moved, reaches) and not outline.crossing(moved, closed=True) and \
                not faces_tiles(moved, reaches, grid, margin, inner):
            return moved, smooth_way
    # evened: each move the mean of its neighbours' within a tile, keeping the least needed
    even = []
    for k in range(n):
        around = [wanted[(k + j) % n] for j in range(-3, 4)]
        even.append(0.0 if held[k] else sum(around) / len(around) if abs(wanted[k]) < 1e-9 else wanted[k])
    best = None
    for _ in range(80):
        moved = moved_by(even)
        if not folds(moved, reaches) and not outline.crossing(moved, closed=True):
            left = len(faces_tiles(moved, reaches, grid, margin, inner))
            if best is None or left < best[0]:
                best = (left, moved, list(even))
            if not left:
                break
        smooth = [0.0 if held[k] else (even[k - 2] + 2 * even[k - 1] + 3 * even[k] + 2 * even[(k + 1) % n]
                                       + even[(k + 2) % n]) / 9 for k in range(n)]
        even = [s if clears(k, s) else min((c for c in tries if clears(k, c)), key=lambda c: abs(c - s), default=s)
                for k, s in enumerate(smooth)]
    if best is not None:
        return best[1], best[2]
    # (every ring tried folds: evened further until it doesn't, else the outline kept as drawn)
    for _ in range(40):
        moved = moved_by(even)
        if not folds(moved, reaches) and not outline.crossing(moved, closed=True):
            return moved, even
        even = [0.0 if held[k] else (even[k - 1] + even[k] + even[(k + 1) % n]) / 3 for k in range(n)]
    return ring, [0.0] * n


def align(ring, reach, grid, fixed=None, margin=EDGE_MARGIN):
    """A counter-clockwise ring of plan points (a crest) moved, as plateau's align='tiles' moves its outline, so that
    no tile middle lies on its face from the crest to `margin` past the foot: (ring, moves). `reach`: how far the face
    reaches out, one number or one a point (a face whose profile changes round the ring); `fixed`: [bool] the points
    that stay (a straight crest a ramp meets, laid between the middles). A generator that makes its own face round a
    top (a loft through a profile a point) lines its crest up with this."""
    return _align([tuple(map(float, p[:2])) for p in ring], reach, grid, margin=margin, inner=0.0, fixed=fixed)


ALIGN_SLOPES = (0.35, 0.5, 0.7, 1.0)  # align: neighbours' moves no more than this share of their distance apart,
#                                    the gentlest that clears every middle without folding the face (19 to 45 degrees)
ALIGN_SPARE = 1.0        # align: a clearing move keeps a middle this much further than the band's margin


def _even_moves(ring, tries, clears, slope=ALIGN_SLOPES[0], small=0.05):
    """One move a ring point from `tries`, each one `clears(k, move)` says leaves its band clear (with ALIGN_SPARE),
    neighbours' moves no more than `slope` of their distance apart, the sum of the squared steps between neighbours
    and `small` times the squared moves least: a way round the closed ring by dynamic programming, started at the
    point with the fewest clearing moves and closed on the move it started with. [move] or None where none is."""
    import numpy as np
    n = len(ring)
    cand = np.array(sorted(tries), float)
    ok = np.array([[clears(k, c, ALIGN_SPARE) for c in cand] for k in range(n)])
    if n < 3 or not ok.any(axis=1).all():
        return None
    gaps = [math.dist(ring[k], ring[(k + 1) % n]) for k in range(n)]
    start = int(np.argmin(ok.sum(axis=1)))
    order = [(start + j) % n for j in range(n)]
    diff = cand[None, :] - cand[:, None]
    far = 1.0e18
    own = np.where(ok, small * cand[None, :] ** 2, far)
    best = None
    for s in np.flatnonzero(ok[start]):
        cost = np.full(len(cand), far)
        cost[s] = own[start, s]
        back = []
        for j in range(1, n + 1):
            prev, k = order[j - 1], order[j % n]
            step = np.where(np.abs(diff) <= slope * gaps[prev] + 1e-9, diff ** 2, far)
            total = cost[:, None] + step
            back.append(total.argmin(axis=0))
            cost = total.min(axis=0)
            if j < n:
                cost = cost + own[k]
            else:
                cost = np.where(np.arange(len(cand)) == s, cost, far)
        if cost[s] < far / 2 and (best is None or cost[s] < best[0]):
            moves, at = [0.0] * n, s
            for j in range(n, 0, -1):
                moves[order[j % n]] = float(cand[at])
                at = int(back[j - 1][at])
            best = (float(cost[s]), moves)
    return None if best is None else best[1]


def folds(ring, reach, slack=1.1):
    """The stretches of a counter-clockwise ring along which a face reaching `reach` out from it (one number, or one a
    point) would pass through itself (its foot's offset running backward there: a corner too tight for the face),
    `slack` times the reach to spare: [k] (the stretch from point k to k + 1)."""
    import made_shell_surface
    offsets = made_shell_surface.mitres(ring)
    n = len(ring)
    far = [r * slack + 2.0 for r in _reaches(reach, n)]
    out = []
    for k in range(n):
        a, b = ring[k], ring[(k + 1) % n]
        tx, ty = b[0] - a[0], b[1] - a[1]
        j = (k + 1) % n
        qx = tx + offsets[j][0] * far[j] - offsets[k][0] * far[k]
        qy = ty + offsets[j][1] * far[j] - offsets[k][1] * far[k]
        if qx * tx + qy * ty <= 1e-3 * math.hypot(tx, ty):
            out.append(k)
    return out


def plateau(outline_points, levels=1, edge='cliff', base=0.0, grid=None, align=None, skins=(0, 1), bottom=None,
            tolerance=1.5, rough_faces=None, rough_top=None, seed=0):
    """A top `levels` levels over `base` cut to `outline_points` ([[x, y, {arc?}] ...]) and a face round it.
    `edge`: 'cliff', 'bank', or a profile [[u, v] ...] from (0, height) out to (-reach, 0) (a function of the height
    too); `skins`: (the top's, the face's); `bottom`: the top's plate reaches down to it (left out, SINK under base);
    `rough_faces`, `rough_top`: a ROUGH name (or layers) for the face and the top (the top keeps its level line: a
    level area over all of it unless rough_top is given). `align` 'tiles' (with `grid`): the outline moved so that no
    tile middle lies from its crest to EDGE_MARGIN past its foot; record() it with its collision's
    tolerance ALIGN_COLLISION or less (dict(mode='land', tolerance=ALIGN_COLLISION)), or the collision's simplified
    crest and foot meet the middles the drawn ones keep off. Made."""
    height = levels * LEVEL
    profile = _profile_of(edge, height)
    reach = -min(p[0] for p in profile)
    # (the band from the crest itself: a middle on the lip, once it drops under the top's level line, is a floor a
    # level lower, and sloped a ramp tile, which the game joins plainly to the tile a level under it beside the face:
    # tile_links' plain step, S8's way up a two-level face. A band from further in, as far as the collision strays,
    # would keep middles off the collision's sloped lip too, but a two-level face's band is then too wide to clear)
    inner = 0.0
    ring = _ring(outline_points, tolerance, longest=TILE / 4 if align == 'tiles' else None)
    made = Made(profile=profile, top=base + height)
    if align == 'tiles':
        if grid is None:
            raise ValueError('align="tiles" needs the grid: where the tile corner lies in the record\'s frame')
        ring, moves = _align(ring, reach, grid, inner=inner)
        made.moved = moves
        made.said.append('the outline moved to keep foot and crest between tile middles: by %.0f at most, %.1f on '
                         'average' % (max(abs(m) for m in moves), sum(abs(m) for m in moves) / len(moves)))
    bad = folds(ring, reach, 1.0)
    if bad:
        made.said.append('its face passes through itself at %d stretches of the outline (corners too tight for a face '
                         'reaching %.0f out): the Build refuses it; round those corners or move them apart' % (len(bad), reach))
    top = base + height
    pts = [[round(x, 3), round(y, 3)] for x, y in ring]
    plate = dict(kind='plate', outline=pts, z0=float(bottom if bottom is not None else base - SINK), z1=float(top),
                 faces=['top'], skin=int(skins[0]))
    sweep = dict(kind='sweep', path=dict(closed=True, points=[[x, y, float(base)] for x, y in pts]),
                 profile=dict(closed=False, points=[[u, v] + ([dict(skin=int(skins[1]))] if k == 0 else [])
                                                    for k, (u, v) in enumerate(profile)]))
    level = dict(outline=pts, z0=float(top), z1=float(top))
    made.level.append(level)
    if rough_faces:
        rough(sweep, rough_faces, 'faces', seed=seed, level=[level])
    if rough_top:
        rough(plate, rough_top, 'tops', seed=seed + 1)
    made.parts = [plate, sweep]
    made.crest = [tuple(p) for p in pts]
    import made_shell_surface
    offsets = made_shell_surface.mitres(made.crest)
    made.foot = [(x + ox * reach, y + oy * reach) for (x, y), (ox, oy) in zip(made.crest, offsets)]
    if grid is not None:
        made.tiles = faces_tiles(made.crest, reach, grid, inner=inner)
        if made.tiles:
            made.said.append('%d tile middles lie on its face (off its crest, out to %.0f and %g past its foot): no floor '
                             'there, a lip floor a level under the top joins the ground beside it, and the crest and foot '
                             'read jagged against the tiles' % (len(made.tiles), reach, EDGE_MARGIN))
    if levels == 1:
        made.said.append('a top one level up is climbed onto from its foot as the game\'s are (F-301), unless what '
                         'stands at its foot leaves no room')
    return made


def terraces(steps, base=0.0, grid=None, skins=(0, 1), **kw):
    """Plateaus one on another: steps [dict(outline, levels (over the step below), edge?)], lowest first, each
    standing on the top under it. Made, its parts all the steps'."""
    out = Made()
    at = base
    under = None
    for k, s in enumerate(steps):
        p = plateau(s['outline'], s.get('levels', 1), s.get('edge', 'cliff'), base=at, grid=grid, skins=skins,
                    bottom=at - SINK, seed=kw.get('seed', 0) + 2 * k,
                    **{key: v for key, v in kw.items() if key in ('align', 'tolerance', 'rough_faces', 'rough_top')})
        if under is not None and not all(outline.inside(q, under.crest) for q in p.foot):
            p.said.append('step %d\'s foot leaves the top under it' % k)
        out = out + p
        out.top, out.crest, out.foot, out.profile = p.top, p.crest, p.foot, p.profile
        at = p.top
        under = p
    return out


# ---------------------------------------------------------------------------------------------------- ramps
def ramp_along(path, width=2 * TILE, start=0.0, end=LEVEL, landings=(), sides='bank', depth=None, skins=(0, 1),
               radius=None):
    """A way up along `path` ([[x, y] ...], the record's frame): its floor `width` wide and level across, from
    `start` (the ground it leaves) to `end` (the top it lands on), level along `landings` ([(s0, s1)]: distances along
    the path) and at an even grade elsewhere; its sides fall by a bank's profile (or 'cliff', or a profile as a
    plateau's edge takes: [[u, v] ...] from (0, depth) out to (-reach, 0), or a function of the depth giving one)
    `depth` down (left out, as far as it rises and SINK more), so they reach the ground wherever it runs; `radius`
    rounds its turns. Made, its grade and floor (a plan outline) set."""
    pts = [tuple(map(float, p[:2])) for p in path]
    s = [0.0]
    for a, b in zip(pts, pts[1:]):
        s.append(s[-1] + math.dist(a, b))
    total = s[-1]
    deep = depth if depth is not None else abs(end - start) + SINK
    side = _profile_of(sides, deep)
    reach = width / 2 - min(p[0] for p in side)

    # how far along the path a turn's mitre carries the profile's farthest point (a run must be longer than its two
    # ends' carry, or the profile folds through itself there)
    carry = {}
    for k in range(1, len(pts) - 1):
        a, b, c = pts[k - 1], pts[k], pts[k + 1]
        turn = abs(math.atan2((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]),
                              (b[0] - a[0]) * (c[0] - b[0]) + (b[1] - a[1]) * (c[1] - b[1])))
        carry[s[k]] = 1.2 * reach * math.tan(min(turn, 2.5) / 2) + 4.0

    def snapped(v):
        # (a landing's end near a turn moved onto it, or away to where its run is long enough)
        for at, need in carry.items():
            if abs(v - at) < need:
                return at if abs(v - at) < need / 2 else at + math.copysign(need, v - at)
        return v
    def clamped(v):
        # (an end within a hundredth of the path's ends taken as on them: no point that close to another)
        v = snapped(float(v))
        return 0.0 if v < 0.01 else total if v > total - 0.01 else v
    flat = [(clamped(a), clamped(b)) for a, b in landings]
    marks = sorted({0.0, total} | {v for l in flat for v in l if 0 < v < total})
    sloped = total - sum(min(b, total) - max(a, 0.0) for a, b in flat)
    rise = end - start
    if sloped <= 0:
        raise ValueError('a ramp all landing rises nowhere')
    grade = math.degrees(math.atan2(abs(rise), sloped))

    def height(at):
        done = 0.0
        for k in range(len(marks) - 1):
            a, b = marks[k], marks[k + 1]
            if at <= a:
                break
            piece = min(at, b) - a
            if not any(a >= l0 - 1e-9 and b <= l1 + 1e-9 for l0, l1 in flat):
                done += piece
        return start + rise * done / sloped

    # the path's points, with a point where each landing starts and ends
    out_pts = []
    for k in range(len(pts)):
        out_pts.append((pts[k], s[k]))
        if k + 1 < len(pts):
            for m in marks:
                if s[k] < m < s[k + 1]:
                    f = (m - s[k]) / (s[k + 1] - s[k])
                    out_pts.append(((pts[k][0] + (pts[k + 1][0] - pts[k][0]) * f,
                                     pts[k][1] + (pts[k + 1][1] - pts[k][1]) * f), m))
    half = width / 2
    # from its right side's foot up over its floor to its left side's foot, so its floor faces up
    right = [[half - u, v - deep] for u, v in side]          # (the side's profile, out to +u)
    profile = [[round(u, 3), round(v, 3)] for u, v in reversed(right)]
    profile += [[round(-u, 3), round(v, 3)] for u, v in right]
    profile[0].append(dict(skin=int(skins[1])))
    k_floor = len(right) - 1
    profile[k_floor].append(dict(skin=int(skins[0]), crease=True))
    profile[k_floor + 1].append(dict(skin=int(skins[1]), crease=True))
    path_pts = []
    tightened = []
    for k, ((x, y), at) in enumerate(out_pts):
        point = [round(x, 3), round(y, 3), round(height(at), 3)]
        if radius and 0 < k < len(out_pts) - 1 and not any(abs(at - m) < 1e-6 for m in marks):
            # (a turn's arc takes no more than half of either run beside it)
            a, b, c = out_pts[k - 1][0], out_pts[k][0], out_pts[k + 1][0]
            turn = abs(math.atan2((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]),
                                  (b[0] - a[0]) * (c[0] - b[0]) + (b[1] - a[1]) * (c[1] - b[1])))
            if turn > 1e-3:
                most = 0.5 * min(math.dist(a, b), math.dist(b, c)) / math.tan(turn / 2)
                r = min(float(radius), most)
                if r < radius:
                    tightened.append(round(r))
                if r >= 0.5:
                    point.append(dict(corner='round', radius=round(r, 3)))
        path_pts.append(point)
    sweep = dict(kind='sweep', path=dict(closed=False, points=path_pts), profile=dict(closed=False, points=profile),
                 ends=['flat', 'flat'], endSkin=int(skins[1]))
    made = Made([sweep], grade=round(grade, 2))
    left = outline.offset(pts, half, False)
    righ = outline.offset(pts, -half, False)
    made.floor = [tuple(p) for p in righ] + [tuple(p) for p in reversed(left)]
    for l0, l1 in flat:
        a, b = max(l0, 0.0), min(l1, total)
        z = height(a)
        land_pts = [p for p, at in out_pts if a - 1e-6 <= at <= b + 1e-6]
        if len(land_pts) >= 2:
            ring = [tuple(p) for p in outline.offset(land_pts, -half, False)] + \
                [tuple(p) for p in reversed(outline.offset(land_pts, half, False))]
            made.level.append(dict(outline=[[round(x, 3), round(y, 3)] for x, y in ring], z0=z, z1=z))
    tiles = width / TILE
    if tightened:
        made.said.append('turns too near another point rounded tighter than asked: radius %s' % ', '.join(map(str, tightened)))
    if not (RAMP_GRADE[0] <= grade <= RAMP_GRADE[1]):
        made.said.append('its grade is %.1f degrees, outside the game\'s ramps\' %g to %g' % (grade, *RAMP_GRADE))
    if abs(tiles - round(tiles)) > 1e-6:
        made.said.append('its floor is %.2f tiles wide: not a whole number of tiles, so a row of its tiles may be half '
                         'on it' % tiles)
    if not (RAMP_WIDTH[0] <= tiles <= RAMP_WIDTH[1] + 1e-9):
        made.said.append('its floor is %.2f tiles wide; the game\'s ramps are %g to %g' % (tiles, *RAMP_WIDTH))
    if grade > SLOPED:
        made.said.append('its tiles are sloped (over %g degrees): no cover on them (F-81); cover stands on its landings'
                         % SLOPED)
    longest, run_from = 0.0, 0.0
    for m0, m1 in zip(marks, marks[1:]):
        if any(m0 >= l0 - 1e-9 and m1 <= l1 + 1e-9 for l0, l1 in flat):
            run_from = m1
            continue
        longest = max(longest, m1 - run_from)
    if longest > MOVE:
        made.said.append('a sloped stretch of %.0f units (%.1f tiles) with no landing: longer than a move' % (
            longest, longest / TILE))
    return made


# ---------------------------------------------------------------------------------------------------- surfaces
def _grid_over(points, cell, margin):
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    x0, y0 = math.floor((min(xs) - margin) / cell) * cell, math.floor((min(ys) - margin) / cell) * cell
    cols = int(math.ceil((max(xs) + margin - x0) / cell)) + 1
    rows = int(math.ceil((max(ys) + margin - y0) / cell)) + 1
    return x0, y0, cols, rows


def _surface(outline_points, cell, base, bottom, value, edge, skin, edge_skin, tolerance=1.5):
    """A surface part over an outline: its grid laid over the outline's box, its heights base + value(x, y, d) (d: a
    grid point's distance in from the outline, negative outside)."""
    ring = _ring(outline_points, tolerance)
    x0, y0, cols, rows = _grid_over(ring, cell, cell)
    heights = []
    for j in range(rows):
        for i in range(cols):
            x, y = x0 + i * cell, y0 + j * cell
            d = min(outline._distance_to_segment((x, y), a, b) for a, b in zip(ring, ring[1:] + ring[:1]))
            d = d if outline.inside((x, y), ring) else -d
            heights.append(round(base + max(0.0, value(x, y, d)), 3))
    part = dict(kind='surface', at=[x0, y0, 0.0], outline=[[round(x - x0, 3), round(y - y0, 3)] for x, y in ring],
                cell=float(cell), rows=rows, columns=cols, heights=heights,
                z0=float(bottom if bottom is not None else base - SINK), skin=int(skin))
    if edge is not None:
        part['edge'] = [list(p) for p in edge]
    if edge_skin is not None and int(edge_skin) != int(skin):
        part['edgeSkin'] = int(edge_skin)
    return part


def mound(outline_points, height, cell=32.0, base=0.0, bottom=None, falloff=None, edge=None, skins=(0, 0)):
    """A rise within an outline: from base at its outline up to `height` over it, smoothly over `falloff` units in from
    the outline (left out, half the way to its middle). Made, its part a surface."""
    ring = _ring(outline_points, 1.5)
    inner = max(min(outline._distance_to_segment(c, a, b) for a, b in zip(ring, ring[1:] + ring[:1]))
                for c in [(sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring))])
    fall = falloff or max(cell, inner / 2)

    def value(x, y, d):
        t = min(max(d / fall, 0.0), 1.0)
        return height * t * t * (3 - 2 * t)
    part = _surface(outline_points, cell, base, bottom, value, edge, skins[0], skins[1])
    made = Made([part])
    steep = math.degrees(math.atan(1.5 * height / fall))
    if steep > 45:
        made.said.append('its sides reach about %.0f degrees: steeper than a floor (45), so no one stands there' % steep)
    elif steep > SLOPED:
        made.said.append('its slopes reach about %.0f degrees: its tiles there are sloped, no cover on them (F-81)' % steep)
    return made


def uneven(outline_points, depth, cell=32.0, base=0.0, bottom=None, seed=0, grain=192.0, skins=(0, 0)):
    """Ground a little uneven within an outline: up to `depth` over base by a seeded pattern at `grain`, coming down to
    base over a cell at the outline. Made, its part a surface."""
    import numpy as np
    key = made_shell_rough.layer_key(seed, 0)

    def value(x, y, d):
        n = float(made_shell_rough.noise(np.array([[x, y, 0.0]]), grain, key)[0])
        return depth * (n + 1) / 2 * min(max(d / cell, 0.0), 1.0)
    part = _surface(outline_points, cell, base, bottom, value, None, skins[0], skins[1])
    made = Made([part])
    steepest = math.degrees(math.atan(made_shell_rough.SLOPE_GAIN * depth / 2 / grain))
    if steepest > SLOPED:
        made.said.append('it may lean up to about %.0f degrees: tiles there read sloped and give no cover (F-81)' % steepest)
    return made


# ---------------------------------------------------------------------------------------------------- rough and paint
def rough(part, like='plateau', where='faces', seed=0, level=None, scale=1.0, shading='smooth'):
    """The part made rough as the game's piece `like` is (a ROUGH name, or layers [{grain, depth}]) on its `where`
    ('faces' or 'tops'), its depths times `scale`; `level`: areas kept true; `shading` 'smooth' (as the game's rock is
    lit: its corners' normals shared) or 'flat' (lit in facets). Returns the part."""
    layers = ROUGH[like][where] if isinstance(like, str) else like
    part['rough'] = dict(seed=int(seed), layers=[dict(grain=float(l['grain']), depth=round(float(l['depth']) * scale, 3))
                                                 for l in layers], shading=shading)
    if level:
        part['rough']['level'] = copy.deepcopy(level)
    return part


def find_layer(record, word):
    """The layer of a catalogue record whose texture is known by `word` (LAYER_WORDS), and why not where none is:
    (layer name or None, words)."""
    keys = LAYER_WORDS.get(word, (word,))
    for l in record['layers']:
        tex = l['texture'].split('.')[-1].lower()
        if any(k in tex for k in keys):
            return l['layer'], None
    for l in record.get('namedNotDrawn') or []:
        tex = l['texture'].split('.')[-1].lower()
        if any(k in tex for k in keys):
            return None, ('names %s for its %s layer, which its shader never samples (F-167, F-305)'
                          % (l['texture'].split('.')[-1], l['layer']))
    return None, 'draws no %s layer (its layers: %s)' % (word, ', '.join(
        '%s (%s)' % (l['layer'], l['texture'].split('.')[-1]) for l in record['layers']))


def paint(shell, skin=0, level='grass', steep='rock', wobble=10.0, seed=0, grain=64.0, slopes=(10.0, 45.0)):
    """Skin `skin` of `shell` painted by slope: `level` on what is level, `steep` on what is steep (words a layer's
    texture is known by, LAYER_WORDS), from the layers the paint catalogue says its material instance draws. A layer
    it can't draw (or a material that mixes nothing by painted colour) is said, and the fallback taken: the skin kept
    for the tops in the level layer's colour, a copy of it added for the faces (the sweeps' profiles and the
    surfaces' edges) in the steep one's (or the base layer's), the seam where the crease between them is. Returns its
    words: what it did."""
    s = shell['skins'][skin]
    material = s['look']['material']
    record = made_shell_skin.recipe(material)
    if record is None or record.get('mix') != 'vertex colour':
        why = ('is not in the paint catalogue' if record is None else 'mixes its layers by %s, not by painted colour'
               % record.get('mix'))
        return _fallback(shell, skin, None, None, '%s %s' % (material.split('.')[-1], why))
    lev, why_level = find_layer(record, level)
    stp, why_steep = find_layer(record, steep)
    if lev is None or stp is None:
        why = '; '.join('%s: it %s' % (w, y) for w, y in ((level, why_level), (steep, why_steep)) if y)
        return _fallback(shell, skin, record, lev or stp, '%s asked for %s on what is level and %s on what is steep, '
                         'and %s' % (material.split('.')[-1], level, steep, why), steep_layer=stp, level_layer=lev)
    s['paint'] = dict(level=made_shell_skin.layer_colour(record, lev), steep=made_shell_skin.layer_colour(record, stp),
                      seed=int(seed), wobble=float(wobble), grain=float(grain), **{'from': float(slopes[0]), 'to': float(slopes[1])})
    return 'skin %d (%s) painted by slope: %s (%s) on what is level, %s (%s) on what is steep' % (
        skin, material.split('.')[-1], lev, level, stp, steep)


def _fallback(shell, skin, record, known, why, steep_layer=None, level_layer=None):
    s = shell['skins'][skin]
    s.pop('paint', None)
    if record is not None:
        base = record['layers'][0]['layer']
        top_colour = made_shell_skin.layer_colour(record, level_layer or base)
        face_colour = made_shell_skin.layer_colour(record, steep_layer or base)
        s['colour'] = top_colour
    else:
        top_colour = face_colour = s.get('colour', 'ffffffff')
    faces = dict(copy.deepcopy(s), colour=face_colour)
    shell['skins'].append(faces)
    f = len(shell['skins']) - 1
    for part in shell['parts']:
        if part['kind'] == 'sweep':
            _steep_stretches(part['profile']['points'], skin, f)
        elif part['kind'] == 'surface' and int(part.get('edgeSkin', part.get('skin', 0))) == skin:
            part['edgeSkin'] = f
    return ('the fallback: %s; skin %d keeps the tops in one colour (%s), skin %d the faces in another (%s), the seam '
            'where the crease between them is' % (why, skin, top_colour, f, face_colour))


FACE_SLOPE = 30.0       # the fallback: a profile's stretch steeper than this is a face (A7: rock comes in about here)


def _steep_stretches(points, skin, face):
    """A profile's stretches of `skin` steeper than FACE_SLOPE given the skin `face`, each stretch's skin written on
    its first point (so the ones after it keep theirs)."""
    current = 0
    plan = []
    for k in range(len(points) - 1):
        o = points[k][2] if len(points[k]) > 2 and isinstance(points[k][2], dict) else {}
        current = o.get('skin', current)
        du, dv = points[k + 1][0] - points[k][0], points[k + 1][1] - points[k][1]
        steep = math.degrees(math.atan2(abs(dv), abs(du))) > FACE_SLOPE
        plan.append(face if (current == skin and steep) else current)
    for k, sk in enumerate(plan):
        if len(points[k]) == 2:
            points[k].append({})
        points[k][2]['skin'] = sk


# ---------------------------------------------------------------------------------------------------- the map
def meet(shell, heights, place=(0.0, 0.0, 0.0), made=None, colour=None, ring=12.0):
    """The shape laid to the map's ground: `heights` (kit_land.heights, the world), the record placed at `place`.
    Each part's bottom taken SINK under the lowest ground under it, a face's profile run down to that depth, and with
    a painted skin its last ring painted (`colour`, left out its level colour) up to the highest ground at its foot
    and blended over `ring` units. Returns its words: the ground's spread at the foot."""
    import kit_land
    px, py, pz = place
    said = []

    def ground(x, y):
        z = kit_land.height_at(heights, x + px, y + py)
        return None if z is None else z - pz
    lows, highs = [], []
    for part in shell['parts']:
        pts = _plan_points(part)
        zs = [g for g in (ground(x, y) for x, y in pts) if g is not None]
        if not zs:
            continue
        low, high = min(zs), max(zs)
        lows.append(low)
        highs.append(high)
        if part['kind'] in ('plate', 'surface'):
            part['z0'] = round(min(float(part['z0']), low - SINK), 3)
            if part['kind'] == 'surface':
                floor = part['z0']
                part['heights'] = [max(h, floor) for h in part['heights']]
        elif part['kind'] == 'sweep':
            base = min(p[2] for p in part['path']['points'])
            prof = part['profile']['points']
            bottom = min(p[1] for p in prof)
            want = low - SINK - base
            if want < bottom:
                # (the face run straight down from its foot to under the lowest ground)
                last = prof[-1]
                prof.append([last[0], round(want, 3)])
    if not lows:
        return 'no ground read under the shape'
    spread = max(highs) - min(lows)
    said.append('the ground under it lies from %.0f to %.0f (the record\'s frame)' % (min(lows), max(highs)))
    if spread > 4:
        said.append('it spreads %.0f: the foot is buried by up to that much where the ground is high' % spread)
    for s in shell['skins']:
        if s.get('paint'):
            s['paint']['edge'] = dict(colour=colour or s['paint']['level'], z=round(max(highs), 2), blend=float(ring))
    return '; '.join(said)


def _plan_points(part):
    """A part's points in plan, in the record's frame (its place added; a turn other than a yaw's is not undone)."""
    at = part.get('at', [0, 0, 0])
    yaw = math.radians((part.get('turn') or [0, 0, 0])[1])
    c, s = math.cos(yaw), math.sin(yaw)
    if part['kind'] in ('plate', 'surface'):
        pts = [(p[0], p[1]) for p in part['outline']]
    elif part['kind'] == 'sweep':
        pts = [(p[0], p[1]) for p in part['path']['points']]
    else:
        pts = []
    return [(at[0] + x * c - y * s, at[1] + x * s + y * c) for x, y in pts]


def dress(made, like='plateau', seed=0):
    """Where the game stands rocks, bushes and trees at a made ground's foot, face and crest (DRESS, A7's numbers): [dict(
    where, kind, name (the commonest game mesh for it), at [x, y, z])] in the record's frame. The pieces themselves are
    copies: a generator takes each name's nearest donor in its own map."""
    import random
    rnd = random.Random(seed)
    out = []
    if not made.crest or not made.foot:
        return out
    top = made.top if made.top is not None else 0.0
    base = top - max(p[1] for p in made.profile) if made.profile else 0.0

    def along(ring, every, place):
        length = outline.length(ring, closed=True)
        n = max(1, int(round(length / every)))
        start = rnd.uniform(0, length / n)
        for k in range(n):
            out.append(place(_at_length(ring, (start + k * length / n) % length), k))

    import made_shell_surface
    foot_dirs = made_shell_surface.mitres([tuple(p) for p in made.foot])
    crest_dirs = made_shell_surface.mitres([tuple(p) for p in made.crest])

    def outward(ring, dirs, p):
        k = min(range(len(ring)), key=lambda i: math.dist(ring[i], p))
        return dirs[k]
    d = DRESS
    along(made.foot, d['foot']['every'], lambda p, k: (lambda o: dict(
        where='foot', kind=d['foot']['kinds'][k % 2], name=d['foot']['names'][k % 2],
        at=[round(p[0] + o[0] * d['foot']['out'], 1), round(p[1] + o[1] * d['foot']['out'], 1), round(base, 1)]))(
            outward(made.foot, foot_dirs, p)))
    along(made.crest, d['crest']['every'], lambda p, k: (lambda o, r: dict(
        where='crest', kind=d['crest']['kinds'][k % 2], name=d['crest']['names'][k % 2],
        at=[round(p[0] - o[0] * r, 1), round(p[1] - o[1] * r, 1), round(top, 1)]))(
            outward(made.crest, crest_dirs, p), rnd.uniform(*d['crest']['inward'])))
    if made.profile:
        mid = min(made.profile, key=lambda q: abs(q[1] - (top - base) / 2))
        along(made.crest, d['face']['every'], lambda p, k: (lambda o: dict(
            where='face', kind='bush', name=d['face']['names'][0],
            at=[round(p[0] - o[0] * mid[0], 1), round(p[1] - o[1] * mid[0], 1), round(base + mid[1], 1)]))(
                outward(made.crest, crest_dirs, p)))
    return out


def _at_length(ring, s):
    for a, b in zip(ring, ring[1:] + ring[:1]):
        ll = math.dist(a, b)
        if s <= ll:
            f = s / ll if ll else 0.0
            return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
        s -= ll
    return tuple(ring[-1])


# ---------------------------------------------------------------------------------------------------- the record
def skin(material, mesh, mode='box', repeat=256.0, look_map=None, slot=None):
    """A skin naming a material through a game mesh that draws it (its map where the base map lacks it)."""
    look = dict(mesh=mesh, material=material)
    if look_map:
        look['map'] = look_map
    if slot is not None:
        look['slot'] = slot
    return dict(look=look, map=dict(mode=mode, repeat=repeat))


def record(skins, parts, collision=None, role='ground', light=None):
    """A made shape's numbers (generated.shell), checked as the Build checks them (made_shell.check: a ShellError
    with its code for numbers that can't be built)."""
    shell = dict(role=role, skins=copy.deepcopy(list(skins)), parts=copy.deepcopy(list(parts)))
    if collision:
        shell['collision'] = dict(collision)
    if light:
        shell['light'] = dict(light)
    made_shell.check(shell)
    return shell
