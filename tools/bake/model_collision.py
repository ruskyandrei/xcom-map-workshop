"""A model's collision (the asset library plan, 6.5): what moves, cover and sight meet (F-308), made from its asset's
geometry in the asset's own frame (asset_model.geometry: game units at its size, less its pivot) by the asset's
collision mode, and baked under a placement's signed scale exactly as its mesh is (made_model.placed).

    make(geo, collision, limits)     dict(mode, cell, pieces, notes, leaks, closed, counts): the solids of mode
                                     `collision['mode']` in the asset's frame, `collision` the asset's record's
    placed(made, scale)              the solids under a placement's signed scale, as frac_walls.body_setup_boxes takes
                                     them: a box (lo, hi) stays a box (a mirror swaps its ends), a hull's corners scale
                                     and its faces turn round under a mirror (hulls.hull_element, faces given)
    own_boxes(boxes, size, pivot)    the record's own boxes (the model's own frame) in the asset's frame
    moved_boxes(boxes, offset)       boxes of the asset's frame under a wreck's offset (model_wrecks.placed)
    as_own(made, size, pivot)        a collision's solids as boxes of the user's own, the record's form: what the asset
                                     view's Start from begins with

The modes:
  given   the file's helpers (model_file: UCX_<part>_<n> a convex hull, UBX_<part>_<n> a box) for the drawing nodes
          the asset draws. A UCX helper that is not convex is taken as its hull, with a note; a UBX helper that is a
          box on the model's axes is a box, one turned is a hull of its eight corners, and one the file's transforms
          skew is a hull with a note. A degenerate or unmatched helper is left out, named (the reader's notes).
  boxes   filled boxes (D15's default where the file gives no helpers): the cells of a grid of `cell` units (CELLS)
          that a triangle touches, padded by an empty cell all round and flooded from outside; what the flood does
          not reach is solid, joined into boxes along x, then y, then z, in a stable order. A box face that looks out
          (every cell past it is outside) is drawn in to the drawing it holds (sampled every cell / SAMPLES units), so a
          box stands where the model's surface is rather than a cell beyond it; never thinner than THIN. The grid is
          bounded before it is made (GRID_CELLS) and the boxes (BOXES).
          Two faults a grid can make are looked for and reported, never mended by another mode: a `leak` (a hollow the
          flood reached through an opening narrower than about two cells: the model is solid only in its shell there)
          and a `closed` space (a hollow or a passage at half the cell that this grid seals: a coarse grid can close a
          doorway), each as boxes in the asset's frame with its size.
  hulls   a convex hull round each drawing node's corners: the true hull where it has HULL_POINTS corners or fewer,
          else the hull of the HULL_POINTS corners it is built up from by adding the corner farthest outside, its
          largest miss of the true hull reported (`miss`). A part whose corners make no solid (a flat sign, a line) has
          none, and says why.
  own     the user's own boxes (`collision['boxes']`, the record's: each a centre, a size and a turn about the up axis
          in the model's own frame, game units at size 1 from the file's origin; own_boxes takes them into the asset's
          frame, as asset_model.collision does): a box on the model's axes, or turned by a whole number of quarter turns,
          is a box (its sides swapped on an odd one); one turned by any other angle is the hull of its eight corners
          (`collision-own-turned`, a note), as a turned UBX helper is: nothing is rounded to an axis. What the boxes
          close of the space the drawing leaves open is found at half the start's cell and said (`collision-own-closed`:
          a doorway or a passage they fill), never mended.
  none    nothing: scenery that is walked and seen through.

A placement turns its actor, never its solids: a fractional turn turns every box with the mesh, so a box is still a
box of the mesh's frame. Only the placement's scale is baked in, as three factors on the mesh's own axes, so a box
stays a box under any of them (a mirror too) and the actor's and its component's scale stay one (F-319).
"""
import math

import numpy as np

import hulls

CELLS = (12, 24, 48)        # the cell sizes an asset may set (units)
CELL = 24                   # to start with
GRID_CELLS = 1 << 24        # the most cells a model's grid may hold, checked before the grid is made
BOXES = 8000                # the most boxes the grid may make (6.7: 8,000 generated pieces)
SAMPLES = 8                 # a box face is drawn in on samples of the drawing every cell / SAMPLES units
THIN = 2.0                  # the thinnest a drawn-in box gets (a sheet's box stands this thick about it)
HULL_POINTS = 32            # a hull's most corners
HULL_MISS = 1.0             # a built-up hull is made exact when every corner lies within this of it
LIMITS = dict(cells=GRID_CELLS, boxes=BOXES, helpers=64)
MODES = ('given', 'boxes', 'hulls', 'own', 'none')
OWN_BOXES = 256             # the most boxes of the user's own a model keeps (asset_store.OWN_BOXES)
QUARTER = 90.0              # a turn of a whole number of these keeps a box a box


class CollisionError(ValueError):
    """A collision that can't be made as asked (a limit), with `code`, `limit`, `found` and words that say what to
    do."""

    def __init__(self, code, message, **numbers):
        super().__init__(message)
        self.code, self.numbers = code, numbers


# ---------------------------------------------------------------- the whole
def make(geo, collision, limits=None):
    """The asset's collision in its own frame (the module's notes). `geo`: asset_model.geometry's (its positions, part,
    parts and helpers in the asset's frame); `collision`: the record's {mode, cell}."""
    limits = dict(LIMITS, **(limits or {}))
    mode = (collision or {}).get('mode', 'boxes')
    cell = float((collision or {}).get('cell', CELL))
    out = dict(mode=mode, cell=cell, pieces=[], notes=[], leaks=[], closed=[], counts={})
    if mode == 'none':
        out['counts'] = dict(pieces=0)
        return out
    if mode == 'given':
        out.update(given(geo))
    elif mode == 'boxes':
        out.update(filled(geo['positions'], cell, limits))
    elif mode == 'hulls':
        out.update(part_hulls(geo))
    elif mode == 'own':
        # (what the boxes close is looked for at half the start's cell, whatever cell the record keeps for filled boxes)
        out.update(own(geo['positions'], (collision or {}).get('boxes') or [], CELL, limits))
    else:
        raise ValueError('no collision mode %r: they are %s' % (mode, ', '.join(MODES)))
    out['counts'] = dict(pieces=len(out['pieces']), boxes=sum(1 for p in out['pieces'] if p['kind'] == 'box'),
                         hulls=sum(1 for p in out['pieces'] if p['kind'] == 'hull'), **out.get('counts', {}))
    if not out['pieces']:
        out['notes'].append(dict(code='collision-none', words='its collision mode %s gives it no solid at all: it is '
                                 'walked and seen through as scenery is' % mode))
    return out


def placed(made, scale):
    """The solids of `made` (make's) under the signed `scale`: [(lo, hi) for a box | hulls.hull_element's fields for a
    hull], in make's order."""
    s = np.asarray(scale, np.float64)
    mirror = sum(1 for v in scale if v < 0) % 2 == 1
    out = []
    for p in made['pieces']:
        if p['kind'] == 'box':
            a, b = np.asarray(p['lo']) * s, np.asarray(p['hi']) * s
            out.append(([float(v) for v in np.minimum(a, b)], [float(v) for v in np.maximum(a, b)]))
        else:
            corners = (np.asarray(p['points'], np.float64) * s).tolist()
            loops = [list(reversed(f)) for f in p['loops']] if mirror else [list(f) for f in p['loops']]
            out.append(hulls.hull_element(corners, faces=loops))
    return out


def corners_of(element):
    """A placed solid's corners (8 for a box), for the traces (tile_world.solid_piece) and the page."""
    if isinstance(element, dict):
        return [list(v) for v in element['VertexData']]
    lo, hi = element
    return [[(lo, hi)[i >> k & 1][k] for k in range(3)] for i in range(8)]


# ---------------------------------------------------------------- a convex hull of points
def hull_of(points, most=HULL_POINTS, miss=HULL_MISS):
    """dict(points, loops, miss, exact) of the convex hull of `points` (k, 3), or (None, why): the true hull's corners
    where they are `most` or fewer, else built up from the corners farthest out (the module's notes); `loops` the
    faces as the cooker's hull gives them (hulls.physx_hull), each counter-clockwise from outside."""
    from scipy.spatial import ConvexHull, QhullError
    pts = np.unique(np.round(np.asarray(points, np.float64), 4), axis=0)
    if len(pts) < 4:
        return None, 'it has %d distinct corner%s, and a solid needs four' % (len(pts), '' if len(pts) == 1 else 's')
    span = float(np.ptp(pts, axis=0).max())
    try:
        whole = ConvexHull(pts)
    except QhullError:
        return None, 'its corners lie in one plane or on one line, so they hold no space'
    if whole.volume <= max(span, 1e-6) ** 3 * 1e-9:
        return None, 'its corners lie in one plane or on one line, so they hold no space'
    corners = pts[whole.vertices]
    worst = 0.0
    if len(corners) > most:
        picked = _built_up(corners, most)
        sub = ConvexHull(corners[picked])
        worst = float(max(0.0, (corners @ sub.equations[:, :3].T + sub.equations[:, 3]).max()))
        corners = corners[picked]
    order, loops = hulls.physx_hull([hulls.cooker_vertex(c) for c in corners])
    if order is None or loops is None:
        # (the cooker's hull, emulated, takes no such corners: qhull's triangles, each a face, wound outwards)
        sub = ConvexHull(corners)
        loops = []
        for simplex, eq in zip(sub.simplices, sub.equations):
            a, b, c = (int(i) for i in simplex)
            n = np.cross(corners[b] - corners[a], corners[c] - corners[a])
            loops.append([a, b, c] if float(n @ eq[:3]) > 0 else [a, c, b])
        order = list(range(len(corners)))
    else:
        corners = corners[order]
    return dict(points=corners.tolist(), loops=[list(map(int, f)) for f in loops], miss=round(worst, 2),
                exact=worst <= 1e-6), None


def _built_up(corners, most, miss=HULL_MISS):
    """The indices of at most `most` of the hull's `corners`: the six farthest along the axes, then each time the corner
    farthest outside the hull of those taken, until none lies past `miss` or `most` are taken."""
    from scipy.spatial import ConvexHull, QhullError
    picked = []
    for k in range(3):
        for i in (int(np.argmin(corners[:, k])), int(np.argmax(corners[:, k]))):
            if i not in picked:
                picked.append(i)
    centre = corners.mean(0)
    while len(picked) < 4:
        far = int(np.argmax(np.linalg.norm(corners - centre, axis=1) * ~np.isin(np.arange(len(corners)), picked)))
        picked.append(far)
    while len(picked) < most:
        try:
            sub = ConvexHull(corners[picked])
        except QhullError:
            rest = [i for i in range(len(corners)) if i not in picked]
            picked.append(rest[0])
            continue
        d = (corners @ sub.equations[:, :3].T + sub.equations[:, 3]).max(1)
        d[picked] = -np.inf
        far = int(np.argmax(d))
        if d[far] <= miss:
            break
        picked.append(far)
    return picked


def part_hulls(geo):
    """dict(pieces, notes): a hull round each drawing node's corners (the module's notes)."""
    pieces, notes = [], []
    for k, name in enumerate(geo['parts']):
        pts = geo['positions'][geo['part'] == k].reshape(-1, 3)
        if not len(pts):
            continue
        h, why = hull_of(pts)
        if h is None:
            notes.append(dict(code='collision-part-flat', part=name, words='its part %s has no hull: %s' % (name, why)))
            continue
        if not h['exact']:
            notes.append(dict(code='collision-hull-built', part=name, words='its part %s\'s hull keeps %d of its corners: '
                              'every other lies within %.1f units of it' % (name, len(h['points']), h['miss'])))
        pieces.append(dict(kind='hull', part=name, points=h['points'], loops=h['loops'], miss=h['miss']))
    return dict(pieces=pieces, notes=notes)


# ---------------------------------------------------------------- the file's helpers
def given(geo):
    """dict(pieces, notes): the file's helpers (the module's notes) for the drawing nodes the asset draws."""
    pieces, notes = [], []
    drawn = set(geo.get('drawn') or geo['parts'])
    loose = {_loose(p) for p in drawn}
    for h in geo.get('helpers') or []:
        if h.get('degenerate') or not h.get('matched'):
            continue            # (named by the reader's notes)
        if h['target'] not in drawn and _loose(h['target']) not in loose:
            notes.append(dict(code='collision-helper-skipped', part=h['target'], words='its helper %s is for %s, which '
                              'the asset does not draw (another detail level): left out' % (h['name'], h['target'])))
            continue
        pts = np.asarray(h['points'], np.float64)
        if h['kind'] == 'box':
            piece, note = _box_helper(h, pts)
        else:
            piece, note = _hull_helper(h, pts)
        if note:
            notes.append(note)
        if piece is not None:
            pieces.append(piece)
    if not pieces:
        notes.append(dict(code='collision-given-none', words='its file gives no helper the asset can use (UCX_ or UBX_ '
                          'nodes named for the parts it draws): it has no collision in mode given'))
    return dict(pieces=pieces, notes=notes)


def _loose(name):
    import re
    return re.sub(r'\.\d{3}$', '', name)


def _hull_helper(h, pts):
    got, why = hull_of(pts)
    if got is None:
        return None, dict(code='collision-helper-flat', part=h['target'], words='its helper %s gives no solid: %s; left '
                          'out' % (h['name'], why))
    note = None
    from scipy.spatial import ConvexHull
    hull = ConvexHull(np.asarray(got['points']))
    inside = (pts @ hull.equations[:, :3].T + hull.equations[:, 3]).max(1)
    if (inside < -max(HULL_MISS, 1e-3 * float(np.ptp(pts, axis=0).max()))).any():
        note = dict(code='collision-helper-concave', part=h['target'], words='its helper %s is not convex: its convex hull '
                    'is taken, which fills its hollows' % h['name'])
    elif not got['exact']:
        note = dict(code='collision-hull-built', part=h['target'], words='its helper %s\'s hull keeps %d of its corners: '
                    'every other lies within %.1f units of it' % (h['name'], len(got['points']), got['miss']))
    return dict(kind='hull', part=h['target'], helper=h['name'], points=got['points'], loops=got['loops'],
                miss=got['miss']), note


def _box_helper(h, pts):
    """A UBX helper as a box on the model's axes, else as the hull of its corners (turned, or skewed with a note)."""
    lo, hi = pts.min(0), pts.max(0)
    size = hi - lo
    tol = max(1e-3, 1e-4 * float(size.max()))
    corners = np.array([[(lo, hi)[i >> k & 1][k] for k in range(3)] for i in range(8)])
    on_corner = np.min(np.linalg.norm(pts[:, None, :] - corners[None, :, :], axis=2), axis=1) <= tol
    if on_corner.all() and (size > tol).all():
        return dict(kind='box', part=h['target'], helper=h['name'], lo=lo.tolist(), hi=hi.tolist()), None
    got, why = hull_of(pts)
    if got is None:
        return None, dict(code='collision-helper-flat', part=h['target'], words='its helper %s gives no solid: %s; left '
                          'out' % (h['name'], why))
    piece = dict(kind='hull', part=h['target'], helper=h['name'], points=got['points'], loops=got['loops'],
                 miss=got['miss'])
    if _is_turned_box(np.asarray(got['points'])):
        return piece, dict(code='collision-helper-turned', part=h['target'], words='its box helper %s is turned off the '
                           'model\'s axes: it is kept as a hull of its eight corners' % h['name'])
    return piece, dict(code='collision-helper-skewed', part=h['target'], words='its box helper %s is no box once its '
                       'transforms are applied (they skew it, or it has more than eight corners): it is taken as a '
                       'convex hull' % h['name'])


def _is_turned_box(corners):
    """Whether eight corners are a box (three edge directions square to each other from one corner, every corner one of
    the box's)."""
    import itertools
    if len(corners) != 8:
        return False
    a = corners[0]
    others = corners[1:] - a
    # (any three of the seven others: a tall thin box's face diagonal is nearer its corner than its long edge)
    for trio in itertools.combinations(range(7), 3):
        edges = others[list(trio)]
        lengths = np.linalg.norm(edges, axis=1)
        if (lengths < 1e-6).any():
            continue
        unit = edges / lengths[:, None]
        if max(abs(float(unit[0] @ unit[1])), abs(float(unit[0] @ unit[2])), abs(float(unit[1] @ unit[2]))) > 1e-3:
            continue
        want = np.array([a + sum(edges[k] for k in range(3) if i >> k & 1) for i in range(8)])
        gap = np.min(np.linalg.norm(want[:, None, :] - corners[None, :, :], axis=2), axis=1)
        if (gap <= 1e-3 * lengths.max()).all():
            return True
    return False


# ---------------------------------------------------------------- the user's own boxes
def own_boxes(boxes, size=1.0, pivot=(0.0, 0.0, 0.0)):
    """The record's boxes (each {centre, size, turn?} in the model's own frame: game units at size 1 from the file's
    origin, a turn in degrees about the up axis, +X toward +Y as a placement's yaw) in the asset's frame at `size`
    less its `pivot` (a point of the model at size 1, as asset_model.geometry takes it off): [{centre, size, turn}]."""
    s = float(size)
    p = np.asarray(pivot, np.float64)
    return [dict(centre=[float(v) for v in (np.asarray(b['centre'], np.float64) - p) * s],
                 size=[float(v) * s for v in b['size']], turn=float(b.get('turn', 0.0))) for b in boxes]


def moved_boxes(boxes, offset):
    """Boxes of the asset's frame (own_boxes') under a wreck's offset (model_wrecks: sized, then turned about the up
    axis, then moved, pivot on pivot): their centres taken along, their sizes sized, their turns added."""
    if not offset:
        return [dict(b) for b in boxes]
    a = math.radians(float(offset['turn']))
    c, s, k = math.cos(a), math.sin(a), float(offset['size'])
    move = [float(v) for v in offset['move']]
    out = []
    for b in boxes:
        x, y, z = (float(v) * k for v in b['centre'])
        out.append(dict(centre=[c * x - s * y + move[0], s * x + c * y + move[1], z + move[2]],
                        size=[float(v) * k for v in b['size']], turn=float(b.get('turn', 0.0)) + float(offset['turn'])))
    return out


def box_corners(centre, size, turn=0.0):
    """The eight corners of a box of `centre` and `size` turned `turn` degrees about the up axis through its centre,
    numbered as corners_of numbers a box's (bit k: its high side on its own axis k)."""
    a = math.radians(float(turn))
    c, s = math.cos(a), math.sin(a)
    out = []
    for i in range(8):
        d = [(size[k] / 2.0) * (1 if i >> k & 1 else -1) for k in range(3)]
        out.append([centre[0] + c * d[0] - s * d[1], centre[1] + s * d[0] + c * d[1], centre[2] + d[2]])
    return out


def _quarters(turn):
    """The whole number of quarter turns `turn` (degrees) is, or None where it is any other angle (no tolerance: a
    box a hair off its axes is a hull, nothing rounded)."""
    q = float(turn) / QUARTER
    return int(q) % 4 if q == int(q) else None


def own_piece(box, k):
    """One of the user's boxes (the asset's frame: own_boxes') as a solid: a box where its turn is a whole number of
    quarter turns, else the hull of its corners; (piece, note or None)."""
    centre, size, turn = [float(v) for v in box['centre']], [float(v) for v in box['size']], float(box.get('turn', 0.0))
    q = _quarters(turn)
    name = 'box %d' % (k + 1)
    if q is not None:
        sx, sy = (size[1], size[0]) if q % 2 else (size[0], size[1])
        half = (sx / 2.0, sy / 2.0, size[2] / 2.0)
        return dict(kind='box', part=name, box=k, lo=[centre[j] - half[j] for j in range(3)],
                    hi=[centre[j] + half[j] for j in range(3)]), None
    got, why = hull_of(box_corners(centre, size, turn))
    if got is None:
        return None, dict(code='collision-own-flat', box=k, words='its %s holds no space (%s): left out' % (name, why))
    return (dict(kind='hull', part=name, box=k, points=got['points'], loops=got['loops'], miss=got['miss']),
            dict(code='collision-own-turned', box=k, words='its %s is turned %g degrees off the model\'s axes: it is '
                 'built as the hull of its eight corners' % (name, turn)))


def own(positions, boxes, cell=CELL, limits=None):
    """dict(pieces, notes, closed, boxes, counts) of the user's boxes (the module's notes), `boxes` in the asset's
    frame (own_boxes')."""
    limits = dict(LIMITS, **(limits or {}))
    pieces, notes = [], []
    for k, b in enumerate(boxes):
        piece, note = own_piece(b, k)
        if note:
            notes.append(note)
        if piece is not None:
            pieces.append(piece)
    closed = []
    if pieces and len(positions):
        found = _closed(positions, pieces, cell, limits)
        if found is None:
            notes.append(dict(code='collision-closed-unchecked', words='whether its boxes close a doorway or a passage '
                              'was not worked out: the grid of %g units would be larger than the bound' % (cell / 2.0)))
        else:
            closed = found
    for r in closed:
        notes.append(dict(code='collision-own-closed', words='its boxes fill a space of %s units that its drawing '
                          'leaves open: a passage or doorway there is solid (trim or move the box there)'
                          % _size_words(r), box=r['box']))
    return dict(pieces=pieces, notes=notes, closed=closed, boxes=[dict(b) for b in boxes], counts=dict(given=len(boxes)))


def as_own(made, size=1.0, pivot=(0.0, 0.0, 0.0)):
    """A collision's solids (make's, in the asset's frame at `size` less `pivot`) as the user's own boxes in the
    model's own frame (the record's form, own_boxes' inverse), to start from: a box as it is; a hull that is a box
    turned about the up axis (a turned UBX helper, a turned box of the user's) as that box and turn; any other hull as
    the box round its corners on the model's axes. ([box], [words of what was taken round])."""
    s = float(size)
    p = [float(v) for v in pivot]
    out, said = [], []

    def put(centre, extent, turn=0.0):
        row = dict(centre=[round(centre[j] / s + p[j], 4) for j in range(3)], size=[round(v / s, 4) for v in extent])
        if turn:
            row['turn'] = round(turn, 4)
        out.append(row)
    for piece in made.get('pieces') or []:
        if piece['kind'] == 'box':
            lo, hi = piece['lo'], piece['hi']
            put([(lo[j] + hi[j]) / 2.0 for j in range(3)], [hi[j] - lo[j] for j in range(3)])
            continue
        pts = np.asarray(piece['points'], np.float64)
        turned = _upright_box(pts)
        if turned is not None:
            put(*turned)
            continue
        lo, hi = pts.min(0), pts.max(0)
        put([(lo[j] + hi[j]) / 2.0 for j in range(3)], [hi[j] - lo[j] for j in range(3)])
        said.append('the hull of %s is taken as the box round it' % (piece.get('helper') or piece.get('part') or 'a part'))
    return out, said


def _upright_box(pts):
    """(centre, size, turn) of eight corners that are a box turned about the up axis alone, or None."""
    if len(pts) != 8 or not _is_turned_box(pts):
        return None
    z = np.unique(np.round(pts[:, 2], 6))
    if len(z) != 2:
        return None
    floor = pts[np.isclose(pts[:, 2], pts[:, 2].min(), atol=1e-6)]
    if len(floor) != 4:
        return None
    centre = pts.mean(0)
    d = floor[:, :2] - centre[:2]
    # (the side from the corner of least angle to its nearer neighbour: its direction is the box's x)
    a = floor[np.argmin(np.arctan2(d[:, 1], d[:, 0]) % (2 * math.pi))]
    rest = sorted((float(np.linalg.norm(q[:2] - a[:2])), tuple(q)) for q in floor if not np.allclose(q, a))
    b, c = np.asarray(rest[0][1]), np.asarray(rest[1][1])
    ex, ey = b[:2] - a[:2], c[:2] - a[:2]
    turn = math.degrees(math.atan2(ex[1], ex[0]))
    return ([float(v) for v in centre], [float(np.linalg.norm(ex)), float(np.linalg.norm(ey)),
                                         float(pts[:, 2].max() - pts[:, 2].min())], turn)


# ---------------------------------------------------------------- filled boxes
def grid_shape(lo, hi, cell):
    """(origin, dims) of the grid over lo..hi: cells on whole multiples of `cell` from the asset's pivot, one empty
    cell more on every side."""
    first = np.floor(np.asarray(lo, np.float64) / cell).astype(np.int64) - 1
    last = np.floor(np.asarray(hi, np.float64) / cell).astype(np.int64) + 1
    return first * cell, (last - first + 1).astype(np.int64)


def grid_problem(positions, cell, limits=None):
    """None, or (code, words, limit, found) where the grid over `positions` would hold more than its bound: worked out
    from the model's box alone, before any cell is made."""
    limits = dict(LIMITS, **(limits or {}))
    flat = np.asarray(positions).reshape(-1, 3)
    _, dims = grid_shape(flat.min(0), flat.max(0), cell)
    cells = int(np.prod(dims))
    if cells > limits['cells']:
        return ('limit-collision-grid', 'filling it with boxes of %g units takes a grid of %d by %d by %d cells (%d), more '
                'than the %d one model may have: set a larger cell (%s units) or another collision mode (hulls, or '
                'helpers given in the file)' % (cell, dims[0], dims[1], dims[2], cells, limits['cells'],
                                                ', '.join(str(c) for c in CELLS if c > cell) or 'none larger'),
                limits['cells'], cells)
    return None


def touched(positions, origin, dims, cell):
    """The grid's cells (dims, bool) that a triangle of `positions` (n, 3, 3) touches: a triangle against each closed
    cell of its box by the separating axes (the cell's three, the triangle's normal, the nine edge crosses)."""
    grid = np.zeros(tuple(int(d) for d in dims), bool)
    tri = _split_large((np.asarray(positions, np.float64) - origin) / cell)     # in cells
    lo = np.floor(tri.min(1) - 1e-9).astype(np.int64)
    hi = np.floor(tri.max(1) + 1e-9).astype(np.int64)
    lo = np.clip(lo, 0, dims - 1)
    hi = np.clip(hi, 0, dims - 1)
    span = hi - lo + 1
    count = np.prod(span, axis=1)
    single = count == 1
    if single.any():
        c = lo[single]
        grid[c[:, 0], c[:, 1], c[:, 2]] = True
    rest = np.flatnonzero(~single)
    # each other triangle against every cell of its box, about a million pairs at a time
    bounds = np.searchsorted(np.cumsum(count[rest]), np.arange(1, 1 + int(count[rest].sum()) // (1 << 20) + 1) << 20)
    for take in np.split(rest, np.unique(bounds[(bounds > 0) & (bounds < len(rest))])):
        if not len(take):
            continue
        reps = count[take]
        which = np.repeat(take, reps)
        offset = np.arange(len(which)) - np.repeat(np.cumsum(reps) - reps, reps)
        sy, sz = span[which, 1], span[which, 2]
        cells = lo[which] + np.stack([offset // (sy * sz), (offset // sz) % sy, offset % sz], 1)
        hit = _tri_box(tri[which], cells + 0.5, 0.5)
        c = cells[hit]
        grid[c[:, 0], c[:, 1], c[:, 2]] = True
    return grid


SPAN = 4.0                  # a triangle wider than this many cells on an axis is cut in four, again until none is


def _split_large(tri):
    """The triangles (in cells) with each one wider than SPAN cut at its edges' middles into four, until none is: the
    same cells are touched, and no triangle's box holds more than about (SPAN + 1) cubed of them."""
    out = []
    while len(tri):
        wide = np.ptp(tri, axis=1).max(1) > SPAN
        out.append(tri[~wide])
        t = tri[wide]
        if not len(t):
            break
        a, b, c = t[:, 0], t[:, 1], t[:, 2]
        ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
        tri = np.concatenate([np.stack(q, 1) for q in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))])
    return np.concatenate(out) if out else np.zeros((0, 3, 3))


def _tri_box(tri, centre, half):
    """Whether each triangle (m, 3, 3) meets the closed box of its `centre` (m, 3) and half side `half` (Akenine-Moller's
    separating axes)."""
    v = tri - centre[:, None, :]
    e = np.stack([v[:, 1] - v[:, 0], v[:, 2] - v[:, 1], v[:, 0] - v[:, 2]], 1)
    eps = 1e-9
    ok = np.ones(len(tri), bool)
    for k in range(3):                  # the box's own axes
        ok &= (v[:, :, k].min(1) <= half + eps) & (v[:, :, k].max(1) >= -half - eps)
    n = np.cross(e[:, 0], e[:, 1])
    r = half * np.abs(n).sum(1)
    d = np.einsum('ij,ij->i', n, v[:, 0])
    ok &= np.abs(d) <= r + eps
    axes = np.eye(3)
    for i in range(3):
        for j in range(3):
            a = np.cross(np.broadcast_to(axes[j], e[:, i].shape), e[:, i])
            p = np.einsum('mkj,mj->mk', v, a)
            r = half * np.abs(a).sum(1)
            ok &= (p.min(1) <= r + eps) & (p.max(1) >= -r - eps)
    return ok


def runs_to_boxes(solid):
    """The solid cells (a bool grid) joined into boxes [(lo cell, hi cell exclusive)]: runs along x, those of one
    extent joined along y, then along z, in order of z, y and x."""
    nx, ny, nz = solid.shape
    open_z = {}             # (x0, x1, y0, y1) -> z0 of a box growing up
    done = []
    for z in range(nz):
        rects = []
        open_y = {}         # (x0, x1) -> y0 of a rectangle growing along y
        for y in range(ny):
            row = solid[:, y, z]
            if row.any():
                d = np.diff(np.concatenate([[0], row.view(np.int8), [0]]))
                starts, ends = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
                here = set(zip(starts.tolist(), ends.tolist()))
            else:
                here = set()
            for key in list(open_y):
                if key not in here:
                    rects.append((key[0], key[1], open_y.pop(key), y))
            for key in sorted(here):
                open_y.setdefault(key, y)
        rects += [(k[0], k[1], y0, ny) for k, y0 in open_y.items()]
        here = set(rects)
        for key in list(open_z):
            if key not in here:
                done.append((key, open_z.pop(key), z))
        for key in sorted(here):
            open_z.setdefault(key, z)
    done += [(k, z0, nz) for k, z0 in open_z.items()]
    out = [((x0, y0, z0), (x1, y1, z1)) for (x0, x1, y0, y1), z0, z1 in done]
    return sorted(out, key=lambda b: (b[0][2], b[0][1], b[0][0], b[1][2], b[1][1], b[1][0]))


def _face_out(solid, lo, hi, k, side):
    """Which cells of a box's face (lo..hi in cells, its side `side` 0 low, 1 high on axis `k`) look out: the cell past
    each is outside the solid or past the grid. A 2D bool array over the face's other two axes."""
    at = lo[k] - 1 if side == 0 else hi[k]
    if at < 0 or at >= solid.shape[k]:
        others = [j for j in range(3) if j != k]
        return np.ones((hi[others[0]] - lo[others[0]], hi[others[1]] - lo[others[1]]), bool)
    index = [slice(lo[j], hi[j]) for j in range(3)]
    index[k] = at
    return ~solid[tuple(index)]


def split_mixed(boxes, solid, most=BOXES):
    """The boxes cut where a face of one looks out in part and in in part (an arch's lintel over its jambs, a ledge
    over a wall), until every face of every box looks out whole or not at all, so each face that looks out can be drawn
    in to the drawing; cut at the first change along the face, in order; at most `most` boxes (past it the rest are left
    whole)."""
    out, stack = [], list(reversed(boxes))
    while stack:
        lo, hi = (list(v) for v in stack.pop())
        cut = None
        for k in range(3):
            for side in (0, 1):
                mask = _face_out(solid, lo, hi, k, side)
                if mask.all() or not mask.any():
                    continue
                others = [j for j in range(3) if j != k]
                for a, j in enumerate(others):
                    rows = np.moveaxis(mask, a, 0)
                    change = np.flatnonzero((rows != rows[:1]).any(axis=tuple(range(1, rows.ndim))))
                    if len(change):
                        cut = (j, lo[j] + int(change[0]))
                        break
                if cut:
                    break
            if cut:
                break
        if cut is None or len(out) + len(stack) + 2 > most:
            out.append((tuple(lo), tuple(hi)))
            continue
        j, at = cut
        a_hi, b_lo = list(hi), list(lo)
        a_hi[j], b_lo[j] = at, at
        stack.append((tuple(b_lo), tuple(hi)))
        stack.append((tuple(lo), tuple(a_hi)))
    return sorted(out, key=lambda b: (b[0][2], b[0][1], b[0][0], b[1][2], b[1][1], b[1][0]))


def filled(positions, cell, limits=None):
    """dict(pieces, notes, leaks, closed, counts) of filled boxes (the module's notes); CollisionError past a bound."""
    from scipy import ndimage
    limits = dict(LIMITS, **(limits or {}))
    if cell not in CELLS:
        raise ValueError('a filled box\'s cell is %s units, not %g' % (' or '.join(map(str, CELLS)), cell))
    problem = grid_problem(positions, cell, limits)
    if problem:
        raise CollisionError(problem[0], problem[1], limit=problem[2], found=problem[3])
    flat = np.asarray(positions).reshape(-1, 3)
    origin, dims = grid_shape(flat.min(0), flat.max(0), cell)
    surface = touched(positions, origin, dims, cell)
    solid = ndimage.binary_fill_holes(surface)
    cells = runs_to_boxes(solid)
    if len(cells) > limits['boxes']:
        raise CollisionError('limit-collision-boxes', 'filling it with boxes of %g units makes %d boxes, more than the %d '
                             'one model may have: set a larger cell (%s units) or another collision mode (hulls, or '
                             'helpers given in the file)' % (cell, len(cells), limits['boxes'],
                                                             ', '.join(str(c) for c in CELLS if c > cell) or 'none larger'),
                             limit=limits['boxes'], found=len(cells))
    cells = split_mixed(cells, solid, limits['boxes'])
    samples = _Samples(_samples(positions, cell / SAMPLES), origin, dims, cell)
    pieces = [_drawn_in(b, solid, origin, cell, samples) for b in cells]
    notes, leaks, closed = [], _leaks(surface, solid, origin, cell), _closed(positions, pieces, cell, limits)
    if closed is None:
        notes.append(dict(code='collision-closed-unchecked', words='whether boxes of %g close a doorway or a passage was '
                          'not worked out: the grid of half that cell would be larger than the bound' % cell))
        closed = []
    for r in leaks:
        notes.append(dict(code='collision-leak', words='a hollow of %s units is open to the outside through a gap of '
                          'under about %d units, so it is solid only in its shell there (a cell of %s keeps it, or give '
                          'helpers in the file)' % (_size_words(r), int(2 * cell), ', '.join(str(c) for c in CELLS if c > cell)
                                                    or 'no larger cell'), box=r['box']))
    for r in closed:
        notes.append(dict(code='collision-closed', words='a space of %s units that is open at half the cell is closed by '
                          'boxes of %g: a passage or doorway there is solid (a cell of %s keeps it open, or give helpers '
                          'in the file)' % (_size_words(r), cell, ', '.join(str(c) for c in CELLS if c < cell) or 'none '
                                            'smaller'), box=r['box']))
    return dict(pieces=pieces, notes=notes, leaks=leaks, closed=closed,
                counts=dict(grid=[int(d) for d in dims], cells=int(solid.sum()), surface=int(surface.sum())))


def _size_words(region):
    b = region['box']
    return '%d by %d by %d' % tuple(round(b[1][k] - b[0][k]) for k in range(3))


def _samples(positions, step):
    """Points on every triangle no farther than about `step` apart (its corners, and a lattice of barycentric points by
    its longest edge)."""
    tri = np.asarray(positions, np.float64)
    longest = np.sqrt(((tri[:, [1, 2, 0]] - tri) ** 2).sum(2)).max(1)
    out = [tri.reshape(-1, 3)]
    steps = np.minimum(np.ceil(longest / step).astype(np.int64), 256)
    for n in np.unique(steps[steps > 1]):
        sel = tri[steps == n]
        i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1), indexing='ij')
        keep = i + j <= n
        a, b = (i[keep] / n), (j[keep] / n)
        w = np.stack([1 - a - b, a, b], 1)                       # (p, 3)
        out.append(np.einsum('pk,tkj->tpj', w, sel).reshape(-1, 3))
    return np.concatenate(out)


class _Samples:
    """Sample points sorted by the grid's cell they lie in, so a box's are found by its cells."""

    def __init__(self, points, origin, dims, cell):
        c = np.clip(np.floor((points - origin) / cell).astype(np.int64), 0, dims - 1)
        lin = np.ravel_multi_index(c.T, tuple(int(d) for d in dims))
        order = np.argsort(lin, kind='stable')
        self.points, self.lin, self.dims = points[order], lin[order], tuple(int(d) for d in dims)

    def in_cells(self, lo, hi):
        """The samples of the cells lo..hi (exclusive) and of the cells one past hi (a point on the box's high side is
        the next cell's)."""
        top = np.minimum(np.asarray(hi) + 1, self.dims)
        ix = [np.arange(lo[k], top[k]) for k in range(3)]
        ids = np.ravel_multi_index(np.meshgrid(*ix, indexing='ij'), self.dims).reshape(-1)
        starts, ends = np.searchsorted(self.lin, ids, 'left'), np.searchsorted(self.lin, ids, 'right')
        keep = ends > starts
        if not keep.any():
            return self.points[:0]
        starts, ends = starts[keep], ends[keep]
        n = ends - starts
        at = np.repeat(starts - np.concatenate([[0], np.cumsum(n)[:-1]]), n) + np.arange(int(n.sum()))
        return self.points[at]


def _drawn_in(cells, solid, origin, cell, samples):
    """A box of whole cells with each face that looks out (every cell past it outside the solid) drawn in to the
    furthest sample of the drawing inside the box, never thinner than THIN."""
    (x0, y0, z0), (x1, y1, z1) = cells
    lo = origin + np.array([x0, y0, z0], np.float64) * cell
    hi = origin + np.array([x1, y1, z1], np.float64) * cell
    nx, ny, nz = solid.shape
    out_lo = [x0 == 0 or not solid[x0 - 1, y0:y1, z0:z1].any(), y0 == 0 or not solid[x0:x1, y0 - 1, z0:z1].any(),
              z0 == 0 or not solid[x0:x1, y0:y1, z0 - 1].any()]
    out_hi = [x1 >= nx or not solid[x1, y0:y1, z0:z1].any(), y1 >= ny or not solid[x0:x1, y1, z0:z1].any(),
              z1 >= nz or not solid[x0:x1, y0:y1, z1].any()]
    new_lo, new_hi = lo.copy(), hi.copy()
    if any(out_lo) or any(out_hi):
        near = samples.in_cells((x0, y0, z0), (x1, y1, z1))
        inside = near[((near >= lo - 1e-6) & (near <= hi + 1e-6)).all(1)]
        if len(inside):
            got_lo, got_hi = inside.min(0), inside.max(0)
            for k in range(3):
                if out_lo[k]:
                    new_lo[k] = max(lo[k], got_lo[k])
                if out_hi[k]:
                    new_hi[k] = min(hi[k], got_hi[k])
                if new_hi[k] - new_lo[k] < THIN:
                    mid = (new_lo[k] + new_hi[k]) / 2
                    new_lo[k], new_hi[k] = max(lo[k], mid - THIN / 2), min(hi[k], mid + THIN / 2)
    return dict(kind='box', lo=[round(float(v), 4) for v in new_lo], hi=[round(float(v), 4) for v in new_hi],
                cells=[[int(v) for v in cells[0]], [int(v) for v in cells[1]]])


def _regions(mask, origin, cell, least=1):
    """Each connected region of `mask` (six neighbours) of `least` cells or more: dict(cells, box ((lo), (hi))) in the
    asset's frame, largest first."""
    from scipy import ndimage
    labels, n = ndimage.label(mask)
    out = []
    for k, where in enumerate(ndimage.find_objects(labels), 1):
        if where is None:
            continue
        size = int((labels[where] == k).sum())
        if size < least:
            continue
        lo = origin + np.array([s.start for s in where], np.float64) * cell
        hi = origin + np.array([s.stop for s in where], np.float64) * cell
        out.append(dict(cells=size, box=[[float(v) for v in lo], [float(v) for v in hi]]))
    return sorted(out, key=lambda r: (-r['cells'], r['box']))


def _leaks(surface, solid, origin, cell):
    """The hollows the flood reached through an opening narrower than about two cells: inside the shell once the
    shell is grown by a cell all round, and not solid."""
    from scipy import ndimage
    grown = ndimage.binary_dilation(surface)
    hollow = ndimage.binary_fill_holes(grown) & ~grown & ~solid
    return _regions(hollow, origin, cell)


CLOSED_LEAST = 4            # a closed space is reported from this many half-cells (fewer: a box's corner over a notch)
CLOSED_VOLUME = 12.0 ** 3 * 4   # and from this many cubic units, whatever the cell


def _closed(positions, pieces, cell, limits):
    """The spaces the boxes seal: the cells of a grid of half this cell that the flood reaches there (so nothing of the
    drawing is in them and they are open to the outside) whose middles lie inside a box: a doorway, a passage or a
    hollow this cell closes. Worked out only where the finer grid keeps within its bound; None otherwise."""
    from scipy import ndimage
    fine = cell / 2.0
    flat = np.asarray(positions).reshape(-1, 3)
    f_origin, f_dims = grid_shape(flat.min(0), flat.max(0), fine)
    if int(np.prod(f_dims)) > limits['cells']:
        return None
    outside = ~ndimage.binary_fill_holes(touched(positions, f_origin, f_dims, fine))
    covered = np.zeros_like(outside)
    for p in pieces:
        if p['kind'] == 'box':
            a = np.ceil((np.asarray(p['lo']) + 1.0 - f_origin) / fine - 0.5).astype(np.int64)
            b = np.floor((np.asarray(p['hi']) - 1.0 - f_origin) / fine - 0.5).astype(np.int64) + 1
            a, b = np.clip(a, 0, f_dims), np.clip(b, 0, f_dims)
            if (b > a).all():
                covered[a[0]:b[0], a[1]:b[1], a[2]:b[2]] = True
            continue
        # (a hull: the cells of its box whose middles lie a unit or more inside every face)
        from scipy.spatial import ConvexHull
        pts = np.asarray(p['points'], np.float64)
        planes = ConvexHull(pts).equations
        a = np.clip(np.floor((pts.min(0) - f_origin) / fine).astype(np.int64), 0, f_dims)
        b = np.clip(np.ceil((pts.max(0) - f_origin) / fine).astype(np.int64), 0, f_dims)
        if not (b > a).all():
            continue
        ix = np.stack(np.meshgrid(*[np.arange(a[k], b[k]) for k in range(3)], indexing='ij'), -1).reshape(-1, 3)
        mids = f_origin + (ix + 0.5) * fine
        inside = ((mids @ planes[:, :3].T + planes[:, 3]) <= -1.0).all(1)
        hit = ix[inside]
        covered[hit[:, 0], hit[:, 1], hit[:, 2]] = True
    return _regions(outside & covered, f_origin, fine, max(CLOSED_LEAST, int(math.ceil(CLOSED_VOLUME / fine ** 3))))


__all__ = ['BOXES', 'CELL', 'CELLS', 'CollisionError', 'GRID_CELLS', 'HULL_POINTS', 'LIMITS', 'MODES', 'OWN_BOXES',
           'as_own', 'box_corners', 'corners_of', 'filled', 'given', 'grid_problem', 'hull_of', 'make', 'moved_boxes',
           'own', 'own_boxes', 'own_piece', 'part_hulls', 'placed', 'runs_to_boxes', 'touched']
