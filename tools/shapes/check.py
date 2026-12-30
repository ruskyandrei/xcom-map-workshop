"""The shape checks an agent runs on a built map or a prefab test (made-shells plan, stage S2, section 8): leaks,
seen backs, open edges, pieces through walls, flicker, bad triangles, seams and facets (G1 to G8), play (P1 to P7,
play_checks.py; P8 to P12 on made ground, ground_checks.py), texture and light (T1 to T5, L1 to L4,
texture_checks.py, stage S7) and whether it belongs (F1, F4, F5, belong.py), each finding with a code, a place, the
pieces it lies between, a size and a picture aimed at it. A report is a table and sheets of those pictures, in two
lists: "must be none" (the work is not done while one stands) and "to judge" (looked at, then fixed or answered in a
line). Nothing here stops a Build or a save.

  python -B tools/shapes/check.py <built map or prefab test folder> [<project or prefab>] --shots <folder>
      [--opening x0 x1 y0 y1 z0 z1 ...] [--pieces <actor> ...] [--directions 2000] [--only G1 G3 ...]
  python -B tools/shapes/check.py turns <prefab.json> --server http://127.0.0.1:<port> --shots <folder>
      P7: the prefab built at four turns on a test server, the counts and reports set side by side

Places are world places; a prefab test's are also given in the prefab's own space (as its builder shows it), and so
are the openings given (--opening, x0 x1 y0 y1 z0 z1). The pictures go in --shots; report.json and report.md too
unless --out says otherwise. Run on a quick test build (a prefab's takes about fifteen seconds).

What each check does, and where it can be wrong:
- G1 leaks: rays in about two thousand even directions from every floor tile's middle at head height inside the
  building's boxes, against the building's own drawn pieces (a prefab's pieces, else what its floors list, else
  --pieces), doors shut (their reference pose), see-through faces closed, declared openings closed, a stage's hidden
  ground closed. A ray that leaves the envelope (the boxes grown a tile, a level up and down) before meeting anything
  is a leak, whatever stands beyond. Leaks are gathered into holes, each with its place (where its neighbouring rays
  met the hull), its size about there and the pieces round it. It samples: the report says the smallest hole it could
  not have missed; G3 is the exact one. The same from the battle camera's eight directions up from every floor tile.
- G2 seen backs: the back of a one-sided face met first by a ray of the turntable, of the battle camera (the whole
  building, then each floor with those above cut away) or of the G1 rays from inside.
- G3 open edges: every edge of a piece's mesh that one triangle alone uses, corners welded, that no other surface
  closes within two units and that some view sees (the turntable's, the battle camera's, the floor seeds'). A made
  piece's run 48 long or more is must be none; a game mesh's are one to-judge finding a piece (game meshes are often
  open where their own maps hide them, and where that shows in the building G1 and G2 say so too). Closing is tested
  by rays from just past the edge, so a surface that comes near only between those three points is missed.
- G5 through walls: for each room (a floor's room tiles side by side with nothing of the building drawn between
  their middles at 60 and 120 up, so a door drawn shut parts two rooms), the pieces its rays meet more than 24 in from
  its edge, under its lowest ceiling, whose most part stands in another room or none, with how deep they reach in
  (must be none from 40); and from outside, a piece standing under a room's ceiling 24 or more in from its edge that
  the turntable or the whole battle camera sees. Rooms are tile squares: a partition inside what reads as one room
  (an opening joins its two sides) is a piece of no room and may show as through a wall.
- G6 flicker: faces of two pieces, or of one piece's two materials, in one plane over one another and facing the same
  way (parallel within a degree, within half a unit, overlapping more than 64 square units), one finding a pair.
- G8 bad triangles: zero areas and slivers, and a made piece's faces crossing each other (a fold at a tight mitre);
  a made piece's must be none, a game mesh's to judge.
- G4 seams (to judge): each pair of pieces within 16 units: the crack (how near their edges come, listed when over a
  unit along a stretch of 24 or more), how deep one enters the other (listed over 8), the step between near-parallel
  faces (over 2), the angle, and the texture across (density, direction, materials). Sampled, about every 8 units
  over the faces and 2 along the edges; a seam with none of these is counted, not listed.
- G7 facets (to judge): adjacent faces of a smooth run (their corners share a normal) more than twelve degrees
  apart; chord_error() and kinks() take a made part's arcs and outlines when there are any.
"""
import argparse
import json
import math
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import paths  # noqa: E402
paths.use('shapes', 'bake', 'upk', 'viewer')
import geometry  # noqa: E402
from geometry import LEVEL, TILE  # noqa: E402
import sheets  # noqa: E402

MUST, JUDGE = 'must be none', 'to judge'
GAME_OWN = " (the game's own piece as its map has it)"   # a finding about one game piece's own mesh is to judge
HEAD = 96.0             # a seed's height over its floor: about a soldier's head
DIRECTIONS = 2000       # G1's directions a seed (about 4.5 degrees apart)
CLOSE = 2.0             # G3: an edge another surface comes this near is closed
FLICKER = dict(angle=1.0, gap=0.5, area=64.0)
SEAM = 16.0
MAP_REACH = (4 * TILE, 4 * TILE, 4 * LEVEL)   # with_map: the map's pieces this far round a project's made shapes
FACET = 12.0
NAMES = dict(G1='leak', G2='seen back', G3='open edge', G4='seam', G5='through a wall', G6='flicker',
             G7='facet', G8='bad triangle', P1='floors', P2='cover', P3='sight and walking', P4='collision',
             P5='floor lists', P6='weight', P7='four turns', P8='levels', P9='ways up', P10='feet', P11='slopes',
             P12='edges', T1='texture stretch', T2='texture density', T3='bands', T4='texture runs on',
             T5='repetition', L1='lightmap charts', L2='lightmap texels', L3='light across seams', L4='sun inside',
             F1='against its kit', F4='objected to before', F5='where it stands', F6='natural ground')


class Finding:
    """One finding: code, list (MUST or JUDGE), what (a line of words), place (a world point), pieces (labels), size
    (units, or None), toward (a point or direction the picture looks from, or None), extra (numbers)."""

    def __init__(self, code, list_, what, place=None, pieces=(), size=None, toward=None, **extra):
        self.code, self.list, self.what = code, list_, what
        self.place = None if place is None else np.asarray(place, float)
        self.pieces, self.size, self.toward, self.extra = list(pieces), size, toward, extra
        self.picture = None

    def to_dict(self, target=None):
        out = dict(code=self.code, name=NAMES.get(self.code, ''), list=self.list, what=self.what,
                   pieces=self.pieces, size=None if self.size is None else round(float(self.size), 1))
        if self.place is not None:
            out['place'] = [round(float(v), 1) for v in self.place]
            if target is not None and target.shift is not None:
                out['prefab'] = [round(float(v), 1) for v in target.local(self.place)]
        if self.picture:
            out['picture'] = self.picture
        out.update({k: _plain(v) for k, v in self.extra.items()})
        return out


def _plain(v):
    if isinstance(v, np.ndarray):
        return [_plain(x) for x in v.tolist()]
    if isinstance(v, (np.floating, float)):
        return round(float(v), 2)
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (list, tuple)):
        return [_plain(x) for x in v]
    if isinstance(v, dict):
        return {str(k): _plain(x) for k, x in v.items()}
    return v


def _labels(scene, indices):
    return [scene.pieces[int(k)].label for k in indices if 0 <= int(k) < len(scene.pieces)]


def _top(values, n=2, skip=()):
    """The n most common values (most first), leaving out `skip`."""
    vals, counts = np.unique([v for v in values if v not in skip], return_counts=True) if len(values) else ([], [])
    order = np.argsort(-np.asarray(counts), kind='stable')
    return [vals[k] for k in order[:n]]


def ground_quad(z, lo, hi, margin=2000.0):
    """Two triangles of a ground at height z under the box lo..hi, facing up."""
    x0, y0 = lo[0] - margin, lo[1] - margin
    x1, y1 = hi[0] + margin, hi[1] + margin
    return geometry.quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))


def enclosure(scene, ground=None, openings=(), region=None):
    """The scene the leak rays meet: `scene`, a ground at `ground` (a stage's hidden ground), and each declared
    opening [(lo, hi)] as a closed box."""
    lo, hi = region if region is not None else scene.box()
    out = scene
    if ground is not None:
        out = out.with_extra('ground', ground_quad(ground, lo, hi))
    for k, (a, b) in enumerate(openings):
        out = out.with_extra('opening %d' % (k + 1), geometry.box_triangles(a, b))
    return out


def with_map(enc, target, reach=MAP_REACH):
    """The enclosure and the map's own pieces round a project's made shapes (within `reach` of their region, none
    larger than geometry.BIG: the sky and the backdrop), as one more piece: in a map its ground and its neighbours
    close a made shape's edges and hide them, as a prefab stage's hidden ground does (a face's foot laid under the
    map's ground is no open edge anyone sees)."""
    lo, hi = (np.asarray(v, float) for v in target.region)
    lo, hi = lo - reach, hi + reach
    own = set(target.own)
    near = [k for k, pc in enumerate(target.scene.pieces)
            if k not in own and pc.lo is not None and (pc.hi - pc.lo).max() <= geometry.BIG
            and (pc.hi >= lo).all() and (pc.lo <= hi).all()]
    if not near:
        return enc
    return enc.with_extra('the map', target.scene.tris[np.isin(target.scene.owner, near)])


def neighbours(directions, k=8):
    """Each direction's k nearest others (indices (n, k))."""
    from scipy.spatial import cKDTree
    tree = cKDTree(directions)
    _, idx = tree.query(directions, k=k + 1)
    return idx[:, 1:]


class _Union:
    def __init__(self, n):
        self.parent = np.arange(n)

    def find(self, i):
        root = i
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[i] != root:
            self.parent[i], i = root, self.parent[i]
        return root

    def join(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[ra] = rb

    def groups(self):
        out = {}
        for i in range(len(self.parent)):
            out.setdefault(self.find(i), []).append(i)
        return list(out.values())


# ---------------------------------------------------------------- G1 leaks

def leaks(scene, boxes, seeds, directions=DIRECTIONS, grow=(TILE, TILE, LEVEL), cell=64.0):
    """G1 from seed points: dict(holes [Finding], rays (the hit arrays, seed by seed: piece, point, front, distance,
    leak; shape (seeds, directions)), directions, seeds, sampling). `scene` is what encloses (enclosure()); a ray
    that leaves the envelope (`boxes` grown by `grow`) before meeting it is a leak."""
    dirs = geometry.even_directions(directions) if np.isscalar(directions) else np.asarray(directions, float)
    n = len(dirs)
    env = geometry.Envelope(boxes, grow)
    seeds = np.asarray(seeds, float).reshape(-1, 3)
    seeds = seeds[env.contains(seeds)] if len(seeds) else seeds
    s = len(seeds)
    out = dict(holes=[], directions=dirs, seeds=seeds, sampling={})
    if not s:
        out['sampling'] = dict(seeds=0, note='no seed inside the envelope')
        return out
    origins = np.repeat(seeds, n, 0)
    d = np.tile(dirs, (s, 1))
    exit_ = env.exit(origins, d)
    got = scene.rays().hit(origins, d, far=float(exit_.max()) + 1.0)
    leak = ~(got['distance'] <= exit_)
    shape = (s, n)
    rays = dict(piece=got['piece'].reshape(shape), point=got['point'].reshape(s, n, 3),
                front=got['front'].reshape(shape), distance=got['distance'].reshape(shape), leak=leak.reshape(shape),
                two_sided=got['two_sided'].reshape(shape), see_through=got['see_through'].reshape(shape),
                exit=exit_.reshape(shape))
    out['rays'] = rays
    extra = {k for k, pc in enumerate(scene.pieces) if pc.kind == 'extra'}
    # the sampling: how far the hull is from the seeds that see it
    hull = ~rays['leak'] & ~np.isin(rays['piece'], list(extra))
    theta = geometry.spacing(n)
    if hull.any():
        pts = rays['point'][hull]
        dist = rays['distance'][hull]
        keys = np.floor(pts / 48.0).astype(np.int64)
        _, inv = np.unique(keys, axis=0, return_inverse=True)
        nearest = np.full(inv.max() + 1, np.inf)
        np.minimum.at(nearest, inv.reshape(-1), dist)
        far_d = float(nearest.max())
        out['sampling'] = dict(seeds=s, directions=n, spacingDegrees=round(math.degrees(theta), 2),
                               hullFarthest=round(far_d, 1), hull90=round(float(np.percentile(nearest, 90)), 1),
                               smallestSure=round(far_d * theta * math.sqrt(2), 1),
                               smallestSure90=round(float(np.percentile(nearest, 90)) * theta * math.sqrt(2), 1))
    lk = np.argwhere(rays['leak'])
    if not len(lk):
        return out
    nb = neighbours(dirs, 8)
    si, di = lk[:, 0], lk[:, 1]
    nbd = rays['distance'][si[:, None], nb[di]]
    nbl = rays['leak'][si[:, None], nb[di]]
    nbp = rays['piece'][si[:, None], nb[di]]
    # a leak ray's place: how far its neighbours that met the hull met it (the middle of them); with none, where
    # it leaves the envelope
    near = np.sort(np.where(nbl, np.inf, nbd), axis=1)
    count = (~nbl).sum(1)
    mid = np.take_along_axis(near, np.maximum(count - 1, 0)[:, None] // 2, axis=1)[:, 0]
    place_d = np.where(count > 0, mid, rays['exit'][si, di])
    places = seeds[si] + dirs[di] * place_d[:, None]
    # gather leak rays into holes: neighbours of one seed, and places of any seeds in touching cells
    u = _Union(len(lk))
    index = {(int(a), int(b)): k for k, (a, b) in enumerate(lk)}
    for k, (a, b) in enumerate(lk):
        for j in nb[b]:
            other = index.get((int(a), int(j)))
            if other is not None:
                u.join(k, other)
    keys = np.floor(places / cell).astype(np.int64)
    first = {}
    for k, key in enumerate(map(tuple, keys)):
        first.setdefault(key, k)
        u.join(k, first[key])
    for key, k in list(first.items()):
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    other = first.get((key[0] + dx, key[1] + dy, key[2] + dz))
                    if other is not None:
                        u.join(k, other)
    for group in u.groups():
        g = np.array(group)
        pts = places[g]
        centre = pts.mean(0)
        best = g[np.argmin(np.linalg.norm(pts - centre, axis=1))]
        span = float(np.linalg.norm(pts.max(0) - pts.min(0)))
        cone = 0.0
        for seed in np.unique(si[g]):
            mine = g[si[g] == seed]
            cone = max(cone, 2 * float(np.median(place_d[mine])) * math.sqrt(4.0 * len(mine) / n))
        round_pieces = [int(x) for x in nbp[g][~nbl[g]] if x >= 0 and x not in extra]
        between = _top(round_pieces, 2)
        size = max(span, cone)
        seen_from = seeds[si[best]]
        out['holes'].append(Finding(
            'G1', MUST, 'a leak: %d rays from %d seeds leave the building here with nothing met' % (
                len(g), len(np.unique(si[g]))),
            place=places[best], pieces=_labels(scene, between), size=size, toward=seen_from, rays=len(g),
            seeds=int(len(np.unique(si[g]))), direction=dirs[di[best]]))
    out['holes'].sort(key=lambda f: -f.extra['rays'])
    return out


def camera_leaks(scene, boxes, points, turns=sheets.GAME_TURNS, grow=(TILE, TILE, LEVEL), jitter=30.0):
    """G1 from the battle camera: from each floor point (and four round it, `jitter` away) toward the camera at each
    of its turns; a ray that leaves the envelope with nothing met is a floor the player sees into with the roof on.
    [Finding], one for each turn's group of tiles (touching tiles join)."""
    env = geometry.Envelope(boxes, grow)
    skin = geometry.Envelope(boxes, (0.0, 0.0, 0.0))
    points = np.asarray(points, float).reshape(-1, 3)
    if not len(points):
        return []
    offsets = np.array([[0, 0, 0], [jitter, 0, 0], [-jitter, 0, 0], [0, jitter, 0], [0, -jitter, 0]], float)
    out = []
    for k in range(turns):
        d = -sheets.game_direction(k)
        o = (points[:, None, :] + offsets[None]).reshape(-1, 3) + [0, 0, 4.0]
        dd = np.broadcast_to(d, o.shape)
        exit_ = env.exit(o, dd)
        got = scene.rays().hit(o, dd, far=float(exit_.max()) + 1.0)
        leak = ~(got['distance'] <= exit_)
        grid = leak.reshape(len(points), len(offsets))
        per_tile = grid.any(1)
        if not per_tile.any():
            continue
        # a tile is seen surely when its middle or two of its five points are; by one point off its middle, to judge
        sure = grid[:, 0] | (grid.sum(1) >= 2)
        tiles = np.floor(points[per_tile][:, :2] / TILE).astype(np.int64)
        idx = np.nonzero(per_tile)[0]
        u = _Union(len(idx))
        where = {tuple(t): j for j, t in enumerate(tiles)}
        for j, t in enumerate(tiles):
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    other = where.get((t[0] + dx, t[1] + dy))
                    if other is not None:
                        u.join(j, other)
        o3 = o.reshape(len(points), len(offsets), 3)
        for group in u.groups():
            members = idx[group]
            pts = points[members]
            centre = pts.mean(0)
            seen_at = o3[members][grid[members]]
            place = seen_at[np.argmin(np.linalg.norm(seen_at - centre, axis=1))]
            through = skin.exit(place[None], d[None])[0]
            strong = bool(sure[members].any())
            out.append(Finding('G1', MUST if strong else JUDGE,
                               'seen from the battle camera at turn %d with the roof on: %d floor tiles%s' % (
                                   k, len(group), '' if strong else ' (only a point 30 off a tile\'s middle)'),
                               place=place, size=float(np.linalg.norm(pts.max(0) - pts.min(0))) + TILE,
                               toward=place + d * 1256.0, turn=k, tiles=len(group), out=place + d * through))
    return out


# ---------------------------------------------------------------- G2 seen backs

def cast(scene, camera, hide=()):
    """What each pixel of `camera` meets (sheets.render's answer without the picture)."""
    return sheets.render(scene, camera, 'shade', hide=hide)[1]


def backs(scene, views, min_pixels=3):
    """G2 from views [(camera, hide)]: [Finding], one a piece whose back (a one-sided face) some view meets first on
    at least `min_pixels` pixels; a see-through face's back is to judge (from behind it draws nothing)."""
    count, best, see = {}, {}, {}
    for cam, hide in views:
        hits = cast(scene, cam, hide)
        back = (hits['piece'] >= 0) & ~hits['front'] & ~hits['two_sided']
        if not back.any():
            continue
        pieces, n = np.unique(hits['piece'][back], return_counts=True)
        for pc, c in zip(pieces, n):
            pc = int(pc)
            count[pc] = count.get(pc, 0) + int(c)
            if c > best.get(pc, (0,))[0]:
                pts = hits['point'][back & (hits['piece'] == pc)]
                best[pc] = (int(c), cam, pts.mean(0))
    out = []
    for pc, total in sorted(count.items(), key=lambda kv: -kv[1]):
        c, cam, place = best[pc]
        if c < min_pixels or scene.pieces[pc].kind == 'extra':
            continue
        tri = scene.of(pc)
        see_through = bool(scene.see_through[tri].mean() > 0.5) if len(tri) else False
        game = not scene.pieces[pc].made
        out.append(Finding('G2', JUDGE if see_through or game else MUST,
                           'the back of a one-sided face of %s is seen (%d pixels in %s, %d in all)%s%s' % (
                               scene.pieces[pc].label, c, cam.name, total,
                               '; it is see-through, so from behind it draws nothing' if see_through else '',
                               GAME_OWN if game else ''),
                           place=place, pieces=[scene.pieces[pc].label], toward=cam.eye, pixels=total, view=cam.name))
    return out


def backs_from_rays(scene, rays, seeds, min_rays=3):
    """G2 from inside: the G1 rays whose first hit is a back. [Finding] a piece."""
    if not rays:
        return []
    back = (rays['piece'] >= 0) & ~rays['front'] & ~rays['two_sided'] & ~rays['leak']
    out = []
    for pc in np.unique(rays['piece'][back]):
        pc = int(pc)
        if scene.pieces[pc].kind == 'extra':
            continue
        mine = back & (rays['piece'] == pc)
        n = int(mine.sum())
        if n < min_rays:
            continue
        si = np.argwhere(mine)[:, 0]
        pts = rays['point'][mine]
        see_through = bool(rays['see_through'][mine].mean() > 0.5)
        game = not scene.pieces[pc].made
        out.append(Finding('G2', JUDGE if see_through or game else MUST,
                           'the back of a one-sided face of %s is seen from inside (%d rays from %d seeds)%s%s' % (
                               scene.pieces[pc].label, n, len(np.unique(si)),
                               '; it is see-through, so from behind it draws nothing' if see_through else '',
                               GAME_OWN if game else ''),
                           place=pts.mean(0), pieces=[scene.pieces[pc].label], toward=seeds[np.bincount(si).argmax()],
                           rays=n, view='inside'))
    return out


# ---------------------------------------------------------------- G3 open edges

class TriangleGrid:
    """Triangles hashed into cells by their boxes grown by `reach`: what lies within reach of a point (with `region`,
    of a point in that box)."""

    def __init__(self, tris, reach=CLOSE, cell=32.0, region=None):
        self.tris = np.asarray(tris, float).reshape(-1, 3, 3)
        self.cell, self.reach = cell, reach
        self.cells = {}
        if not len(self.tris):
            return
        lo = np.floor((self.tris.min(1) - reach) / cell).astype(np.int64)
        hi = np.floor((self.tris.max(1) + reach) / cell).astype(np.int64)
        if region is not None:
            # only the cells over `region` (lo, hi): the points asked about lie in it (a ground plate's or a sky
            # dome's triangle would fill thousands of cells)
            lo = np.maximum(lo, np.floor((np.asarray(region[0], float) - reach) / cell).astype(np.int64))
            hi = np.minimum(hi, np.floor((np.asarray(region[1], float) + reach) / cell).astype(np.int64))
        for t, (a, b) in enumerate(zip(lo, hi)):
            for x in range(a[0], b[0] + 1):
                for y in range(a[1], b[1] + 1):
                    for z in range(a[2], b[2] + 1):
                        self.cells.setdefault((x, y, z), []).append(t)

    def distances(self, points):
        """Each point's distance to the nearest triangle within reach (inf where none), a cell's points at once."""
        points = np.asarray(points, float).reshape(-1, 3)
        out = np.full(len(points), np.inf)
        if not len(points) or not self.cells:
            return out
        keys = np.floor(points / self.cell).astype(np.int64)
        uniq, inv = np.unique(keys, axis=0, return_inverse=True)
        inv = inv.reshape(-1)
        order = np.argsort(inv, kind='stable')
        bounds = np.searchsorted(inv[order], np.arange(len(uniq) + 1))
        for u, key in enumerate(map(tuple, uniq)):
            cands = self.cells.get(key)
            if not cands:
                continue
            idx = order[bounds[u]:bounds[u + 1]]
            t = self.tris[np.array(cands)]
            for start in range(0, len(t), 512):
                part = t[start:start + 512]
                q = geometry.closest_point(points[idx][:, None, :], part[None, :, 0], part[None, :, 1],
                                           part[None, :, 2])
                d = np.linalg.norm(q - points[idx][:, None, :], axis=2).min(1)
                out[idx] = np.minimum(out[idx], d)
        return out


def edge_closure(scene, segs, owner_tris, close=CLOSE, angles=(0, 45, -45, 90, -90, 135, -135)):
    """Whether something closes each open edge: from a point just past it (at a quarter, the middle and three
    quarters along), rays into the half-space beyond the edge (outward in the plane of the edge's own triangle,
    turned about the edge toward either side) meet a surface within `close`. (n,) bool, closed where two of the
    three points are."""
    segs = np.asarray(segs, float).reshape(-1, 2, 3)
    if not len(segs):
        return np.zeros(0, bool)
    a, b = segs[:, 0], segs[:, 1]
    e = b - a
    e /= np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-12)
    t = scene.tris[owner_tris]
    n = scene.normal[owner_tris]
    centre = t.mean(1)
    mid = (a + b) / 2
    o = mid - centre
    o -= (o * e).sum(1, keepdims=True) * e
    o /= np.maximum(np.linalg.norm(o, axis=1, keepdims=True), 1e-12)
    closed = np.zeros((3, len(segs)), bool)
    for s, f in enumerate((0.25, 0.5, 0.75)):
        p = a + (b - a) * f + o * 0.05
        for ang in angles:
            r = math.radians(ang)
            d = o * math.cos(r) + n * math.sin(r)
            # (an edge of a triangle with no area has no side to look from: nothing of it is drawn, so it
            # counts as closed; a ray with no direction is refused by the ray caster)
            aimed = np.linalg.norm(d, axis=1) > 1e-6
            closed[s, ~aimed] = True
            if aimed.any():
                got = scene.rays().hit(p[aimed], d[aimed], far=close)
                closed[s, aimed] |= got['triangle'] >= 0
    return closed.sum(0) >= 2


def open_edge_findings(scene, pieces, viewpoints, close=CLOSE, min_length=2.0, long_run=48.0):
    """G3: open edges of `pieces` (scene indices) that nothing closes within `close` (edge_closure) and that a point
    of `viewpoints` sees. A run of them 48 long or more is a finding of its own (must be none); a piece's shorter runs
    together are one (to judge). `scene` holds what may close an edge (a stage's hidden ground among it)."""
    rays = scene.rays()
    viewpoints = np.asarray(viewpoints, float).reshape(-1, 3)
    out = []
    for pc in pieces:
        tri = scene.of(pc)
        if not len(tri) or scene.pieces[pc].kind == 'extra':
            continue
        segs, owner, _ = geometry.open_edges(scene.tris[tri])
        if not len(segs):
            continue
        length = np.linalg.norm(segs[:, 1] - segs[:, 0], axis=1)
        keep = length > 0.05
        segs, owner, length = segs[keep], owner[keep], length[keep]
        open_ = ~edge_closure(scene, segs, tri[owner], close)
        if not open_.any():
            continue
        idx = np.nonzero(open_)[0]
        mids = segs.mean(1)
        short = []
        for run in geometry.runs(segs[idx]):
            run = idx[run]
            total = float(length[run].sum())
            if total < min_length:
                continue
            pts = mids[run]
            pick = pts[np.linspace(0, len(pts) - 1, min(6, len(pts))).astype(int)]
            seen_by = None
            for q in pick:
                toward = viewpoints - q
                nrm = np.linalg.norm(toward, axis=1, keepdims=True)
                start = q + toward / np.maximum(nrm, 1e-9) * 0.5
                ok = rays.seen(viewpoints, start, margin=0.25)
                if ok.any():
                    seen_by = viewpoints[np.nonzero(ok)[0][0]]
                    break
            if seen_by is None:
                continue
            place = pts[len(pts) // 2]
            span = float(np.linalg.norm(pts.max(0) - pts.min(0)))
            if total < long_run or not scene.pieces[pc].made:
                short.append((total, len(run), place, seen_by))
                continue
            out.append(Finding('G3', MUST, 'an open edge of %s, %.0f long in %d edges, closed by nothing within %.0f and '
                               'seen' % (scene.pieces[pc].label, total, len(run), close), place=place,
                               pieces=[scene.pieces[pc].label], size=max(total, span), toward=seen_by, length=total,
                               edges=len(run), ends=[segs[run].reshape(-1, 3).min(0), segs[run].reshape(-1, 3).max(0)]))
        if short:
            total = sum(s[0] for s in short)
            longest = max(short, key=lambda s: s[0])
            if scene.pieces[pc].made:
                what = '%s has %d short open edges (under %.0f each, %.0f in all) closed by nothing and seen' % (
                    scene.pieces[pc].label, len(short), long_run, total)
            else:
                what = ('%s, a game mesh, has %d runs of open edges closed by nothing and seen, %.0f in all, the longest '
                        '%.0f: as the game has it, a fault where the building shows what its own map hid' % (
                            scene.pieces[pc].label, len(short), total, longest[0]))
            out.append(Finding('G3', JUDGE, what, place=longest[2], pieces=[scene.pieces[pc].label], size=longest[0],
                               toward=longest[3], length=total, runs=len(short), longest=longest[0]))
    out.sort(key=lambda f: (f.list != MUST, -f.extra['length']))
    return out


# ---------------------------------------------------------------- G5 through walls

def room_regions(rooms, corner):
    """Each room as a region: its tiles' squares, each with its floor and ceiling heights, and the edge of the tile
    set: [dict(name, squares (k, 4) x0 y0 x1 y1, floor (k,), ceiling (k,), edges (m, 2, 2))]. rooms: [dict(name,
    tiles, floors {tile: z} or z0, ceilings {tile: z} or z1)]."""
    out = []
    for room in rooms:
        tiles = room['tiles']
        sq = np.array([[corner[0] + t[0] * TILE, corner[1] + t[1] * TILE, corner[0] + (t[0] + 1) * TILE,
                        corner[1] + (t[1] + 1) * TILE] for t in tiles], float).reshape(-1, 4)
        floors = room.get('floors') or {}
        ceilings = room.get('ceilings') or {}
        fl = np.array([floors.get(t, room.get('z0', 0.0)) for t in tiles], float)
        ce = np.array([ceilings[t] if ceilings.get(t) is not None else room.get('z1', np.nan) for t in tiles], float)
        have = {(t[0], t[1]) for t in tiles}
        edges = []
        for (x, y) in have:
            x0, y0 = corner[0] + x * TILE, corner[1] + y * TILE
            if (x - 1, y) not in have:
                edges.append(((x0, y0), (x0, y0 + TILE)))
            if (x + 1, y) not in have:
                edges.append(((x0 + TILE, y0), (x0 + TILE, y0 + TILE)))
            if (x, y - 1) not in have:
                edges.append(((x0, y0), (x0 + TILE, y0)))
            if (x, y + 1) not in have:
                edges.append(((x0, y0 + TILE), (x0 + TILE, y0 + TILE)))
        known = ce[np.isfinite(ce)]
        cap = float(known.min()) if len(known) else 3 * LEVEL + float(fl.min(initial=0.0))
        top = float(known.max()) if len(known) else cap
        out.append(dict(squares=sq, floor=fl, ceiling=ce, cap=cap, top=top,
                        edges=np.array(edges, float).reshape(-1, 2, 2), name=room['name'],
                        partitions=dict(room.get('partitions') or {})))
    return out


def inside_room(region, points, margin=0.0, slack=8.0, whole=False):
    """Which points lie in the room: over one of its tiles, more than `slack` over that tile's floor and under the
    room's lowest ceiling (with `whole`, up to a level over its highest), and at least `margin` across the floor
    from the room's edge."""
    pts = np.asarray(points, float).reshape(-1, 3)
    if not len(pts) or not len(region['squares']):
        return np.zeros(len(pts), bool)
    sq = region['squares']
    over = ((pts[:, None, 0] >= sq[None, :, 0]) & (pts[:, None, 0] <= sq[None, :, 2])
            & (pts[:, None, 1] >= sq[None, :, 1]) & (pts[:, None, 1] <= sq[None, :, 3]))
    roof = region['top'] + LEVEL if whole else region['cap'] - slack
    between = (pts[:, None, 2] > region['floor'][None] + slack) & (pts[:, None, 2] < roof)
    inside = (over & between).any(1)
    if margin > 0 and inside.any():
        inside[inside] = edge_distance(region, pts[inside]) >= margin
    return inside


def edge_distance(region, points):
    """Each point's distance across the floor to the room's edge."""
    pts = np.asarray(points, float).reshape(-1, 3)[:, :2]
    e = region['edges']
    if not len(e):
        return np.full(len(pts), np.inf)
    a, b = e[:, 0], e[:, 1]
    ab = b - a
    t = np.clip(((pts[:, None] - a[None]) * ab[None]).sum(2) / np.maximum((ab * ab).sum(1), 1e-9)[None], 0, 1)
    q = a[None] + t[..., None] * ab[None]
    return np.linalg.norm(pts[:, None] - q, axis=2).min(1)


def piece_homes(scene, regions, strict=False):
    """{piece: the room holding most of its area, or -1 when most of it lies in no room}. A room holds what stands
    over its tiles up to a level over its highest ceiling (its walls, roof and furniture); with `strict`, what stands
    under its lowest ceiling 24 or more in from its edge (its furniture, not its walls or doors)."""
    out = {}
    for k, pc in enumerate(scene.pieces):
        if pc.kind == 'extra':
            continue
        tri = scene.of(k)
        area = scene.area[tri]
        if not len(tri) or area.sum() <= 0:
            continue
        shares = [float(area[inside_room(r, scene.centroid[tri], margin=24.0 if strict else 0.0,
                                         slack=8.0 if strict else -8.0, whole=not strict)].sum()) for r in regions]
        rest = float(area.sum()) - sum(shares)
        best = int(np.argmax(shares)) if shares else -1
        out[k] = best if shares and shares[best] > rest else -1
    return out


def through_walls(scene, regions, rays, seed_room, homes=None, core=24.0, depth_must=40.0, min_rays=2):
    """G5 from inside: for each room, the pieces its seeds' rays meet well inside it (more than `core` from its edge,
    between floor and ceiling) whose home (piece_homes) is another room or no room: a piece through a wall into the
    room. Must be none from `depth_must` in. [Finding]."""
    out = []
    if not rays:
        return out
    homes = piece_homes(scene, regions) if homes is None else homes
    seed_room = np.asarray(seed_room)
    for r, region in enumerate(regions):
        mine = seed_room == r
        if not mine.any():
            continue
        hit = rays['piece'][mine]
        seen = (hit >= 0) & ~rays['leak'][mine]
        for pc in np.unique(hit[seen]):
            pc = int(pc)
            if pc not in homes or homes[pc] == r:
                continue
            sel = np.zeros(rays['piece'].shape, bool)
            sel[mine] = (hit == pc) & seen
            pts = rays['point'][sel]
            deep = pts[inside_room(region, pts, core)]
            if len(deep) < min_rays:
                continue
            depth = edge_distance(region, deep)
            si = np.argwhere(sel)[:, 0]
            elsewhere = 'no room' if homes[pc] < 0 else regions[homes[pc]]['name']
            # a piece standing between two of the room's own tiles (joined round it) is a wall within the room
            within = region.get('partitions', {}).get(pc, 0) >= 2
            out.append(Finding('G5', MUST if depth.max() >= depth_must and not within else JUDGE,
                               '%s, whose most part is in %s, shows %.0f into %s (%d rays meet it there)%s' % (
                                   scene.pieces[pc].label, elsewhere, float(depth.max()), region['name'], len(deep),
                                   '; it stands between %d pairs of that room\'s own tiles, which join round it: a wall '
                                   'within the room?' % region['partitions'][pc] if within else ''),
                               place=deep[np.argmax(depth)], pieces=[scene.pieces[pc].label],
                               size=float(depth.max()), toward=rays_seed_point(rays, si), room=region['name'],
                               depth=float(depth.max())))
    return out


def rays_seed_point(rays, seed_indices):
    seeds = rays.get('seeds')
    if seeds is None or not len(seed_indices):
        return None
    return seeds[np.bincount(seed_indices).argmax()]


def seen_from_outside(scene, homes, views, regions, min_pixels=3):
    """G5 from outside: a piece whose home is a room (piece_homes) that a view from outside (roof on) meets
    first."""
    inside = {k: r for k, r in homes.items() if r >= 0}
    count, best = {}, {}
    for cam, hide in views:
        hits = cast(scene, cam, hide)
        mask = np.isin(hits['piece'], list(inside))
        if not mask.any():
            continue
        pcs, n = np.unique(hits['piece'][mask], return_counts=True)
        for pc, c in zip(pcs, n):
            pc = int(pc)
            count[pc] = count.get(pc, 0) + int(c)
            if c > best.get(pc, (0,))[0]:
                best[pc] = (int(c), cam, hits['point'][hits['piece'] == pc].mean(0))
    out = []
    for pc, total in count.items():
        c, cam, place = best[pc]
        if c < min_pixels:
            continue
        out.append(Finding('G5', MUST, '%s, inside %s, is seen from outside with the roof on (%d pixels in %s)' % (
            scene.pieces[pc].label, regions[inside[pc]]['name'], c, cam.name), place=place,
            pieces=[scene.pieces[pc].label], toward=cam.eye, pixels=total, view=cam.name))
    return out


# ---------------------------------------------------------------- G6 flicker, G8 bad triangles

def _clip(poly, edge_a, edge_b):
    """The part of convex polygon `poly` (2D points) left of the line a -> b."""
    out = []
    n = len(poly)
    for i in range(n):
        p, q = poly[i], poly[(i + 1) % n]
        sp = (edge_b[0] - edge_a[0]) * (p[1] - edge_a[1]) - (edge_b[1] - edge_a[1]) * (p[0] - edge_a[0])
        sq = (edge_b[0] - edge_a[0]) * (q[1] - edge_a[1]) - (edge_b[1] - edge_a[1]) * (q[0] - edge_a[0])
        if sp >= 0:
            out.append(p)
        if (sp >= 0) != (sq >= 0) and sp != sq:
            t = sp / (sp - sq)
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def overlap_area(a, b):
    """The area two triangles in one plane share (2D corners, any winding)."""
    def ccw(t):
        t = [tuple(x) for x in t]
        s = (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[1][1] - t[0][1]) * (t[2][0] - t[0][0])
        return t if s >= 0 else t[::-1]
    poly, clip = ccw(a), ccw(b)
    for i in range(3):
        poly = _clip(poly, clip[i], clip[(i + 1) % 3])
        if len(poly) < 3:
            return 0.0
    area = 0.0
    for i in range(len(poly)):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % len(poly)]
        area += x1 * y2 - x2 * y1
    return abs(area) / 2


def _flicker_batches(tri, lo, hi):
    """Pairs of triangle lists for G6. lo and hi include the gap and are in whole cells."""
    small = np.prod(hi - lo + 1, axis=1) <= 64
    cells = {}
    for t, a, b in zip(tri[small], lo[small], hi[small]):
        for x in range(a[0], b[0] + 1):
            for y in range(a[1], b[1] + 1):
                for z in range(a[2], b[2] + 1):
                    cells.setdefault((x, y, z), []).append(t)
    for members in cells.values():
        if len(members) > 1:
            group = np.array(members)
            # Visit the rows in order, including in crowded cells where both sides need
            # splitting. The first visit decides which face is the projection plane.
            for row in range(0, len(group), 256):
                for first in range(0, len(group), 1024):
                    yield group[row:row + 256], group[first:first + 1024]
    del cells
    if small.all():
        return

    # A broad face can span thousands of cells. Group nearby boxes once, then test just the
    # groups each broad face touches. Keeping a copy of all the other indices per face took
    # more memory than the map itself by orders of magnitude on a quarry with a distant skyline.
    width = 128
    middle = (lo + hi) // 2
    order = np.lexsort((middle[:, 2], middle[:, 1], middle[:, 0] // 8))
    starts = np.arange(0, len(order), width)
    low = np.minimum.reduceat(lo[order], starts, axis=0)
    high = np.maximum.reduceat(hi[order], starts, axis=0)
    offsets = np.arange(width)
    for i in np.flatnonzero(~small):
        touched = ((low <= hi[i]) & (high >= lo[i])).all(axis=1)
        indices = (starts[touched, None] + offsets).ravel()
        nearby = order[indices[indices < len(order)]]
        keep = ((lo[nearby] <= hi[i]) & (hi[nearby] >= lo[i])).all(axis=1) & (tri[nearby] != tri[i])
        # Keep the original order for the accumulated area and representative point.
        candidates = tri[np.sort(nearby[keep])]
        for first in range(0, len(candidates), 1024):
            yield tri[i:i + 1], candidates[first:first + 1024]


def flicker(scene, pieces, angle=FLICKER['angle'], gap=FLICKER['gap'], area=FLICKER['area'], cell=64.0):
    """G6: [Finding], one a pair of pieces (or one piece's two materials) with faces in one plane over one another
    for more than `area` square units, facing the same way."""
    pieces = list(pieces)
    tri = np.concatenate([scene.of(k) for k in pieces]) if len(pieces) else np.zeros(0, np.int64)
    tri = tri[scene.area[tri] > 1e-6]
    if not len(tri):
        return []
    cos = math.cos(math.radians(angle))
    lo = np.floor((scene.tris[tri].min(1) - gap) / cell).astype(np.int64)
    hi = np.floor((scene.tris[tri].max(1) + gap) / cell).astype(np.int64)
    pairs = {}
    seen = set()
    def add(ta, tb):
        if (tb, ta) in seen or (ta, tb) in seen:
            return
        seen.add((ta, tb))
        n = scene.normal[ta]
        u = np.cross(n, [0, 0, 1.0] if abs(n[2]) < 0.9 else [1.0, 0, 0])
        u /= np.linalg.norm(u)
        v = np.cross(n, u)
        pa = [(float(p @ u), float(p @ v)) for p in scene.tris[ta]]
        pb = [(float(p @ u), float(p @ v)) for p in scene.tris[tb]]
        shared = overlap_area(pa, pb)
        if shared <= 1e-3:
            return
        # two pieces are one finding whatever their materials; one piece's two materials are one
        oa, ob = int(scene.owner[ta]), int(scene.owner[tb])
        ka = (oa, -1 if oa != ob else int(scene.material[ta]))
        kb = (ob, -1 if oa != ob else int(scene.material[tb]))
        got = pairs.setdefault(tuple(sorted([ka, kb])), [0.0, [], 0, n])
        got[0] += shared
        got[1].append((scene.centroid[ta] + scene.centroid[tb]) / 2)
        got[2] += 1

    for a, b in _flicker_batches(tri, lo, hi):
        nb = scene.normal[b]
        lo_b, hi_b = scene.tris[b].min(1), scene.tris[b].max(1)
        na = scene.normal[a]
        par = (na @ nb.T) > cos
        off = np.abs((scene.centroid[b][None, :, :] - scene.centroid[a][:, None, :]) * na[:, None, :]).sum(2) <= gap
        other = (scene.owner[a][:, None] != scene.owner[b][None, :]) | \
                (scene.material[a][:, None] != scene.material[b][None, :])
        lo_a, hi_a = scene.tris[a].min(1), scene.tris[a].max(1)
        boxes = ((lo_a[:, None] <= hi_b[None] + gap) & (hi_a[:, None] >= lo_b[None] - gap)).all(2)
        for i, j in np.argwhere(par & off & other & boxes):
            add(int(a[i]), int(b[j]))
    out = []
    for (ka, kb), (shared, pts, count, normal) in sorted(pairs.items(), key=lambda kv: -kv[1][0]):
        if shared < area:
            continue
        pts = np.array(pts)
        place = pts[np.argmin(np.linalg.norm(pts - pts.mean(0), axis=1))]
        names = _labels(scene, [ka[0], kb[0]]) if ka[0] != kb[0] else _labels(scene, [ka[0]])
        what = ('faces of %s and %s lie in one plane over one another: %.0f square units' % (names[0], names[1], shared)
                if ka[0] != kb[0] else 'two materials of %s lie in one plane over one another: %.0f square units' % (
                    names[0], shared))
        # one game piece's own two materials, as its map has it: to judge
        own = ka[0] == kb[0] and not scene.pieces[ka[0]].made
        out.append(Finding('G6', JUDGE if own else MUST, what + (GAME_OWN if own else ''), place=place, pieces=names,
                           size=math.sqrt(shared),
                           toward=place + normal * 300, area=shared, triangles=count))
    return out


def _segment_hits(p0, p1, tris):
    """Whether each segment p0 -> p1 (n, 3) crosses its triangle (n, 3, 3) (Moller-Trumbore, ends excluded)."""
    d = p1 - p0
    e1, e2 = tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]
    h = np.cross(d, e2)
    a = (e1 * h).sum(1)
    ok = np.abs(a) > 1e-9
    f = np.where(ok, 1.0 / np.where(ok, a, 1.0), 0.0)
    s = p0 - tris[:, 0]
    u = f * (s * h).sum(1)
    q = np.cross(s, e1)
    v = f * (d * q).sum(1)
    t = f * (e2 * q).sum(1)
    return ok & (u > 1e-6) & (v > 1e-6) & (u + v < 1 - 1e-6) & (t > 1e-6) & (t < 1 - 1e-6)


def bad_triangles(scene, pieces, zero=0.01, sliver=0.5):
    """G8: [Finding]: each piece's zero-area triangles and slivers (a corner under `sliver` degrees), a made piece's
    faces that cross each other. A made piece's are must be none; a game piece's, as the game has it, to judge."""
    out = []
    for pc in pieces:
        tri = scene.of(pc)
        if not len(tri):
            continue
        made = scene.pieces[pc].made
        t = scene.tris[tri]
        e = [t[:, 1] - t[:, 0], t[:, 2] - t[:, 1], t[:, 0] - t[:, 2]]
        lens = np.stack([np.linalg.norm(x, axis=1) for x in e], 1)
        area = scene.area[tri]
        with np.errstate(divide='ignore', invalid='ignore'):
            angles = []
            for i in range(3):
                a, b = -e[(i + 2) % 3], e[i]
                c = (a * b).sum(1) / np.maximum(np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1), 1e-12)
                angles.append(np.degrees(np.arccos(np.clip(c, -1, 1))))
        least = np.min(np.stack(angles, 1), 1)
        zeros = area < zero
        slivers = ~zeros & (least < sliver) & (lens.max(1) > 1.0)
        if zeros.any() or slivers.any():
            worst = tri[np.argmax(np.where(zeros | slivers, lens.max(1), -1))]
            out.append(Finding('G8', MUST if made else JUDGE,
                               '%s has %d zero-area triangles and %d slivers (a corner under %.1f degrees)%s' % (
                                   scene.pieces[pc].label, int(zeros.sum()), int(slivers.sum()), sliver,
                                   '' if made else ', as the game has it'),
                               place=scene.centroid[worst], pieces=[scene.pieces[pc].label],
                               size=float(lens.max(1)[np.argmax(np.where(zeros | slivers, lens.max(1), -1))]),
                               zero=int(zeros.sum()), slivers=int(slivers.sum())))
        if made:
            crossing = self_crossings(t)
            if len(crossing):
                # within one joined surface a crossing is a fold (must be none); two surfaces of the shape that are
                # not joined (a ramp run into a plateau, two parts set through each other) meet as pieces do
                part = surfaces(t)
                fold = part[crossing[:, 0]] == part[crossing[:, 1]]
                for sel, lst, words in ((fold, MUST, '%s folds over itself: %d pairs of faces of one surface cross'),
                                        (~fold, JUDGE, '%s has surfaces that pass through each other: %d pairs of '
                                                       'faces of surfaces not joined cross (parts meeting)')):
                    if not sel.any():
                        continue
                    pts = t[crossing[sel].reshape(-1)].reshape(-1, 3)
                    out.append(Finding('G8', lst, words % (scene.pieces[pc].label, int(sel.sum())), place=pts.mean(0),
                                       pieces=[scene.pieces[pc].label],
                                       size=float(np.linalg.norm(pts.max(0) - pts.min(0))), pairs=int(sel.sum())))
    return out


def surfaces(tris):
    """(n,): each triangle's joined surface, triangles sharing a corner (welded) being of one."""
    ids = geometry.weld(np.asarray(tris, float).reshape(-1, 3)).reshape(-1, 3)
    parent = np.arange(int(ids.max()) + 1 if len(ids) else 0)

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for a, b, c in ids:
        ra, rb, rc = find(a), find(b), find(c)
        parent[rb] = ra
        parent[find(rc)] = ra
    return np.array([find(a) for a in ids[:, 0]], np.int64)


def self_crossings(tris, cell=48.0):
    """Pairs (i, j) of a mesh's triangles that cross each other and share no corner."""
    tris = np.asarray(tris, float)
    if len(tris) < 2:
        return np.zeros((0, 2), np.int64)
    ids = geometry.weld(tris.reshape(-1, 3)).reshape(-1, 3)
    lo, hi = tris.min(1), tris.max(1)
    keys = np.floor((lo + hi) / 2 / cell).astype(np.int64)
    cells = {}
    for i, key in enumerate(map(tuple, keys)):
        cells.setdefault(key, []).append(i)
    cand = set()
    for key, members in cells.items():
        near = []
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    near += cells.get((key[0] + dx, key[1] + dy, key[2] + dz), [])
        for i in members:
            for j in near:
                if j > i and (lo[i] <= hi[j]).all() and (hi[i] >= lo[j]).all() \
                        and not set(ids[i]) & set(ids[j]):
                    cand.add((i, j))
    if not cand:
        return np.zeros((0, 2), np.int64)
    pairs = np.array(sorted(cand))
    hit = np.zeros(len(pairs), bool)
    for a, b in ((0, 1), (1, 2), (2, 0)):
        for x, y in ((0, 1), (1, 0)):
            src, dst = pairs[:, x], pairs[:, y]
            hit |= _segment_hits(tris[src, a], tris[src, b], tris[dst])
    return pairs[hit]


# ---------------------------------------------------------------- G4 seams, G7 facets

def surface_samples(tris, spacing=6.0, cap=3000, seed=0):
    """Points spread over triangles by area (one about every spacing squared, at most `cap`), and the triangle
    each lies on; the same every run."""
    tris = np.asarray(tris, float)
    area = np.linalg.norm(np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]), axis=1) / 2
    total = float(area.sum())
    if total <= 0:
        return np.zeros((0, 3)), np.zeros(0, np.int64)
    n = int(min(cap, max(len(tris), total / (spacing * spacing))))
    rng = np.random.default_rng(seed)
    which = rng.choice(len(tris), size=n, p=area / total)
    r1, r2 = rng.random(n), rng.random(n)
    s = np.sqrt(r1)
    w = np.stack([1 - s, s * (1 - r2), s * r2], 1)
    return (tris[which] * w[:, :, None]).sum(1), which


def uv_axis(tris, uv):
    """Each triangle's world direction of its texture's u, and its texture repeats a unit (sqrt of the uv area over
    the world area)."""
    e1, e2 = tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]
    d1, d2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]
    with np.errstate(divide='ignore', invalid='ignore'):
        u_dir = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / det[:, None]
        u_dir /= np.linalg.norm(u_dir, axis=1, keepdims=True)
        world = np.linalg.norm(np.cross(e1, e2), axis=1) / 2
        repeats = np.sqrt(np.abs(det) / 2 / np.maximum(world, 1e-12))
    return u_dir, repeats


def edge_samples(tris, lo=None, hi=None, step=2.0, cap=600):
    """Points along a mesh's edges (each edge once, corners welded), one every `step`, those within the box lo..hi
    when given: (points (k, 3), the length each stands for). At most `cap` points, spread evenly."""
    tris = np.asarray(tris, float).reshape(-1, 3, 3)
    if not len(tris):
        return np.zeros((0, 3)), 0.0
    ids = geometry.weld(tris.reshape(-1, 3)).reshape(-1, 3)
    ends = np.concatenate([np.stack([tris[:, a], tris[:, b]], 1) for a, b in ((0, 1), (1, 2), (2, 0))])
    keys = np.concatenate([np.sort(np.stack([ids[:, a], ids[:, b]], 1), 1) for a, b in ((0, 1), (1, 2), (2, 0))])
    _, first = np.unique(keys, axis=0, return_index=True)
    ends = ends[first]
    if lo is not None:
        elo, ehi = ends.min(1), ends.max(1)
        ends = ends[((elo <= hi) & (ehi >= lo)).all(1)]
    if not len(ends):
        return np.zeros((0, 3)), 0.0
    length = np.linalg.norm(ends[:, 1] - ends[:, 0], axis=1)
    count = np.maximum(1, np.ceil(length / step).astype(int))
    which = np.repeat(np.arange(len(ends)), count)
    within = np.arange(len(which)) - np.repeat(np.cumsum(count) - count, count)
    f = (within + 0.5) / count[which]
    pts = ends[which, 0] + (ends[which, 1] - ends[which, 0]) * f[:, None]
    each = length[which] / count[which]
    if lo is not None:
        keep = ((pts >= lo) & (pts <= hi)).all(1)
        pts, each = pts[keep], each[keep]
    if len(pts) > cap:
        pick = np.linspace(0, len(pts) - 1, cap).astype(int)
        each = np.full(cap, float(each.sum()) / cap)
        pts = pts[pick]
    return pts, each


def crack(scene, ta, tb, grid_a, grid_b, reach=SEAM, near=2.0):
    """How near two pieces come along their edges, and along how long a stretch: (the least distance from either's
    edges to the other, how far apart the ends of the edges within `near` more than that lie). A crack is a seam
    whose least is over a unit; a stretch under 24 long is a place where two things come near, not a seam."""
    a, b = scene.tris[ta], scene.tris[tb]
    sides = []
    for src, grid, other in ((a, grid_b, b), (b, grid_a, a)):
        lo, hi = other.reshape(-1, 3).min(0) - reach, other.reshape(-1, 3).max(0) + reach
        pts, _ = edge_samples(src, lo, hi)
        if len(pts):
            sides.append((pts, grid.distances(pts)))
    best = min((float(d.min()) for _, d in sides if len(d)), default=np.inf)
    if not np.isfinite(best):
        return best, 0.0
    stretch = 0.0
    for pts, d in sides:
        close = pts[d <= best + near]
        if len(close):
            stretch = max(stretch, float(np.linalg.norm(close.max(0) - close.min(0))))
    return best, stretch


def seams(scene, pieces, reach=SEAM, p=None):
    """G4 (to judge): for each pair of `pieces` whose boxes come within `reach`, the seam's numbers. ([Finding],
    the number of seams measured), worst first: a crack (their edges a unit to `reach` apart along a stretch of 24 or
    more), one entering more than 8 behind the other, a step over 2 between near-parallel faces."""
    pieces = [k for k in pieces if scene.pieces[k].lo is not None and scene.pieces[k].kind != 'extra']
    out = []
    grids = {}
    counted = [0]
    for i, a in enumerate(pieces):
        pa = scene.pieces[a]
        for b in pieces[i + 1:]:
            pb = scene.pieces[b]
            gap_box = np.maximum(np.maximum(pa.lo - pb.hi, pb.lo - pa.hi), 0)
            if np.linalg.norm(gap_box) > reach:
                continue
            ta, tb = scene.of(a), scene.of(b)
            pts, which = surface_samples(scene.tris[ta], spacing=8.0, cap=1500, seed=a * 7919 + b)
            lo, hi = pb.lo - reach, pb.hi + reach
            near = ((pts >= lo) & (pts <= hi)).all(1)
            if not near.any():
                continue
            pts, which = pts[near], which[near]
            if b not in grids:
                grids[b] = TriangleGrid(scene.tris[tb], reach, cell=48.0)
            g = grids[b]
            dist = g.distances(pts)
            sel = dist <= reach
            if sel.sum() < 4:
                continue
            pts, which, dist = pts[sel], which[sel], dist[sel]
            slo, shi = pts.min(0) - reach, pts.max(0) + reach
            tb_near = tb[((scene.tris[tb].min(1) <= shi) & (scene.tris[tb].max(1) >= slo)).all(1)]
            if not len(tb_near):
                continue
            q, k = np.zeros_like(pts), np.zeros(len(pts), np.int64)
            for start in range(0, len(pts), 256):
                _, q[start:start + 256], k[start:start + 256] = geometry.nearest_on_triangles(
                    pts[start:start + 256], scene.tris[tb_near])
            k = np.searchsorted(tb, tb_near[k])
            na = scene.normal[ta[which]]
            nb = scene.normal[tb[k]]
            angle = np.degrees(np.arccos(np.clip(np.abs((na * nb).sum(1)), 0, 1)))
            signed = ((pts - q) * nb).sum(1)
            behind = signed < -0.5
            depth = float(-signed[behind].min()) if behind.any() else 0.0
            parallel = angle < 15
            step = float(np.median(np.abs(signed[parallel]))) if parallel.any() else 0.0
            if a not in grids:
                grids[a] = TriangleGrid(scene.tris[ta], reach, cell=48.0)
            gap, stretch = crack(scene, ta, tb, grids[a], g, reach)
            # what makes a seam worth a look: a crack (their edges 1 to 16 apart along 24 or more), one face entering
            # more than 8 behind the other, a step over 2 between near-parallel faces; a seam with none of these is
            # counted, not listed
            is_crack = 1.0 < gap <= reach and stretch >= 24.0
            score = max(gap if is_crack else 0.0, depth if depth > 8.0 else 0.0, step if step > 2.0 else 0.0)
            counted[0] += 1
            if score <= 0:
                continue
            texture = {}
            if scene.uv is not None:
                ua, ra = uv_axis(scene.tris[ta[which]], scene.uv[ta[which]])
                ub, rb = uv_axis(scene.tris[tb[k]], scene.uv[tb[k]])
                ok = np.isfinite(ra) & np.isfinite(rb) & (ra > 0) & (rb > 0)
                if ok.any():
                    texture['densityRatio'] = round(float(np.median(ra[ok] / rb[ok])), 2)
                    texture['uTurnDegrees'] = round(float(np.degrees(np.median(np.arccos(np.clip(np.abs(
                        (ua[ok] * ub[ok]).sum(1)), 0, 1))))), 1)
            texture['materials'] = [_material_name(p, int(_top(list(scene.material[ta[which]]), 1)[0])),
                                    _material_name(p, int(_top(list(scene.material[tb[k]]), 1)[0]))]
            place = pts[np.argmin(dist)] if score == gap else pts[np.argmin(signed)] if score == depth else pts.mean(0)
            out.append(Finding('G4', JUDGE, 'seam %s | %s: %s, enters %.1f, step %.1f, angle %.0f' % (
                pa.label, pb.label, ('a crack %.1f wide along %.0f' % (gap, stretch)) if is_crack else
                ('nearest %.1f' % gap), depth, step, float(np.median(angle))),
                place=place, pieces=[pa.label, pb.label], size=score, gap=gap, along=stretch, enters=depth,
                step=step, angle=float(np.median(angle)), samples=int(len(pts)), score=score, **texture))
    out.sort(key=lambda f: -f.extra['score'])
    return out, counted[0]


def _material_name(p, mat):
    if p is None or not mat:
        return str(mat)
    try:
        return p.name(mat).split('.')[-1]
    except Exception:  # noqa: BLE001
        return str(mat)


def facets(scene, pieces, limit=FACET, agree=0.99):
    """G7 (to judge): faces next to each other on a smooth run (their shared corners have one normal) more than
    `limit` degrees apart. [Finding] a piece."""
    if scene.corner_normal is None:
        return []
    out = []
    cos = math.cos(math.radians(limit))
    for pc in pieces:
        tri = scene.of(pc)
        if len(tri) < 2:
            continue
        t = scene.tris[tri]
        ids = geometry.weld(t.reshape(-1, 3)).reshape(-1, 3)
        cn = scene.corner_normal[tri]
        edges = {}
        for a, b in ((0, 1), (1, 2), (2, 0)):
            for i in range(len(tri)):
                key = (min(ids[i, a], ids[i, b]), max(ids[i, a], ids[i, b]))
                edges.setdefault(key, []).append((i, a, b))
        bad = []
        for key, users in edges.items():
            if len(users) != 2:
                continue
            (i, a1, b1), (j, a2, b2) = users
            corner_i = {ids[i, a1]: cn[i, a1], ids[i, b1]: cn[i, b1]}
            corner_j = {ids[j, a2]: cn[j, a2], ids[j, b2]: cn[j, b2]}
            smooth = all(float(corner_i[v] @ corner_j[v]) > agree for v in key)
            if not smooth:
                continue
            c = float(scene.normal[tri[i]] @ scene.normal[tri[j]])
            if c < cos:
                bad.append((math.degrees(math.acos(max(-1.0, min(1.0, c)))), i, j))
        if bad:
            bad.sort(reverse=True)
            worst, i, j = bad[0]
            out.append(Finding('G7', JUDGE, '%s: %d edges of a smooth run turn more than %.0f degrees (the most %.0f)' % (
                scene.pieces[pc].label, len(bad), limit, worst), place=(scene.centroid[tri[i]] + scene.centroid[tri[j]]) / 2,
                pieces=[scene.pieces[pc].label], size=worst, edges=len(bad), most=worst))
    return out


def chord_error(radius, step_degrees):
    """How far the chords of an arc of `radius` cut every `step_degrees` stand off the arc (the sagitta)."""
    return radius * (1 - math.cos(math.radians(step_degrees) / 2))


def arc_findings(arcs, tolerance=1.5, limit=FACET):
    """G7 for a made part's arcs [dict(name, radius, steps (degrees between its points), smooth)]: an arc whose chord
    error passes `tolerance`, a smooth one turning more than `limit` a point. [Finding]."""
    out = []
    for arc in arcs:
        err = chord_error(arc['radius'], max(arc['steps']))
        if err > tolerance:
            out.append(Finding('G7', JUDGE, '%s: its chords stand %.2f off the arc (tolerance %.2f)' % (
                arc['name'], err, tolerance), size=err, pieces=[arc['name']], chordError=err))
        if arc.get('smooth') and max(arc['steps']) > limit:
            out.append(Finding('G7', JUDGE, '%s: a smooth run turns %.0f degrees at a point' % (
                arc['name'], max(arc['steps'])), size=max(arc['steps']), pieces=[arc['name']]))
    return out


def kinks(points, declared=(), limit=FACET, closed=False):
    """The corners of an outline (2D or 3D points) that turn more than `limit` degrees and are not among the
    `declared` indices: [(index, degrees)]."""
    pts = np.asarray(points, float)
    n = len(pts)
    out = []
    rng = range(n) if closed else range(1, n - 1)
    for i in rng:
        a, b, c = pts[(i - 1) % n], pts[i], pts[(i + 1) % n]
        u, v = b - a, c - b
        nu, nv = np.linalg.norm(u), np.linalg.norm(v)
        if nu < 1e-9 or nv < 1e-9:
            continue
        turn = math.degrees(math.acos(max(-1.0, min(1.0, float(u @ v) / (nu * nv)))))
        if turn > limit and i not in declared:
            out.append((i, turn))
    return out


# ---------------------------------------------------------------- running it on a target

def views_for(target, scene, size_turn=(200, 125), size_game=(256, 144), cut=True):
    """The views the checks look from: (turntable [(camera, hide)], battle camera [(camera, hide)]). With `cut`, the
    battle camera once more for each floor with those above cut away."""
    centre, radius = sheets.bounds_of(scene)
    turn = [(c, set()) for c in sheets.turntable(centre, radius, size=size_turn)]
    remap = {old: new for new, old in enumerate(target.own)}
    floors = [dict(f, pieces={remap[k] for k in f['pieces'] if k in remap}) for f in target.floors]
    zoom = sheets.game_zoom(radius)
    game = [(c, set()) for c in sheets.game_cameras(centre, size=size_game, zoom=zoom)]
    if cut:
        for level in sheets.cut_levels(floors):
            hide = sheets.cutaway(floors, level)
            look_at = centre.copy()
            look_at[2] = min(lo[2] for lo, _ in floors[level]['boxes']) if floors[level]['boxes'] else centre[2]
            for c in sheets.game_cameras(look_at, size=size_game, zoom=zoom):
                c.name += ', cursor on floor %d' % level
                game.append((c, hide))
    return turn, game


def picture(scene, finding, path, hide=()):
    """The finding's picture: aimed at its place from the side it was seen, its place ringed."""
    if finding.place is None:
        return None
    toward = finding.toward
    distance, fov = 380.0, 50.0
    if finding.size:
        distance = min(1600.0, max(260.0, finding.size * 3.5))
    if toward is not None and np.linalg.norm(np.asarray(toward, float) - finding.place) < distance:
        # seen from close by (a seed inside): from there, wider, so what is round it shows
        distance = max(120.0, float(np.linalg.norm(np.asarray(toward, float) - finding.place)) * 0.9)
        fov = 80.0
    cam = sheets.aimed(finding.place, toward, distance=distance, fov=fov, name=finding.code)
    img, _ = sheets.render(scene, cam, 'pieces', hide=hide)
    pic = sheets.mark(img, cam, [finding.place])
    pic.save(path)
    return cam


def write_sheets(findings, shots, scene, prefix):
    """The pictures of the findings (the first 40 of each list) and one sheet a list."""
    from PIL import Image
    shots = Path(shots)
    by_list = {MUST: [], JUDGE: []}
    for k, f in enumerate(findings, 1):
        f.number = k
        by_list[f.list].append(f)
    for name, items in by_list.items():
        pics, caps = [], []
        for f in items[:40]:
            path = shots / ('%s-%03d-%s.png' % (prefix, f.number, f.code))
            try:
                cam = picture(scene, f, path, f.extra.get('hide', ()))
            except Exception as error:  # noqa: BLE001  a picture that fails leaves the finding without one
                f.extra['pictureError'] = str(error)
                cam = None
            if cam is not None:
                f.picture = path.name
                pics.append(Image.open(path).convert('RGB'))
                caps.append('%d %s %s' % (f.number, f.code, (f.pieces[0] if f.pieces else '')[:38]))
        if pics:
            sheets.sheet(pics, caps, columns=5, title='%s: %s' % (prefix, name)).save(
                shots / ('%s-sheet-%s.png' % (prefix, 'must' if name == MUST else 'judge')))


def asked(only):
    """The checks a run with --only `only` makes (empty: all): each named, and those a named one is made of (F4 is
    the findings of the checks its objections are tied to, belong.OBJECTIONS)."""
    only = set(only or [])
    if 'F4' in only:
        import belong
        only |= {c for o in belong.OBJECTIONS for c in o['checks']}
    return only


def run(target, opts):
    """Every check asked for on a Target: (findings [Finding], numbers dict). A check asked for alone is given what it
    needs of the others' work (P4 the rays from inside that G1 makes)."""
    import play_checks
    only = asked(opts.get('only'))

    def wanted(code):
        return not only or code in only
    scene = target.scene.subset(target.own)
    numbers = dict(pieces=len(scene.pieces), triangles=int(len(scene.tris)), made=sum(pc.made for pc in scene.pieces))
    findings = []
    openings = [tuple(np.asarray(x, float) + (target.shift if target.shift is not None else 0) for x in o)
                for o in opts.get('openings', [])]
    enc = enclosure(scene, target.ground, openings, target.region)
    if getattr(target, 'in_map', False):
        enc = with_map(enc, target)
    tiles = play_checks.Tiles(target, decks=opts.get('deck', ()))
    seeds, seed_tiles = tiles.seeds(HEAD)
    numbers['seeds'] = len(seeds)
    rooms = tiles.rooms()
    regions = room_regions(rooms, tiles.corner)
    numbers['rooms'] = [dict(name=r['name'], tiles=len(r['tiles'])) for r in rooms]
    rays = None
    if wanted('G1') or wanted('G2') or wanted('G5') or wanted('P4'):
        # (the rays from inside: G1's, which G2, G5 and P4's faces against collision read too)
        got = leaks(enc, target.boxes, seeds, opts.get('directions', DIRECTIONS))
        rays = got.get('rays')
        if rays is not None:
            rays['seeds'] = got['seeds']
            rays['directions'] = got['directions']
        numbers['G1'] = got['sampling']
        if wanted('G1'):
            findings += got['holes']
            findings += camera_leaks(enc, target.boxes, tiles.floor_points())
    turn, game = views_for(target, scene)
    if wanted('G2'):
        findings += backs(scene, turn + game)
        findings += backs_from_rays(enc, rays, seeds) if rays is not None else []
    if wanted('G3'):
        viewpoints = np.concatenate([np.array([c.eye for c, _ in turn + game]).reshape(-1, 3),
                                     np.asarray(seeds, float).reshape(-1, 3)[::2]])
        findings += open_edge_findings(enc, [k for k in range(len(scene.pieces))], viewpoints)
    if wanted('G5'):
        homes = piece_homes(scene, regions)
        if rays is not None:
            seed_room = tiles.room_of(seed_tiles, rooms, got['seeds'], seeds)
            findings += through_walls(enc, regions, rays, seed_room, homes)
        whole = [(c, h) for c, h in game if not h]
        findings += seen_from_outside(scene, piece_homes(scene, regions, strict=True), turn + whole, regions)
    if wanted('G6'):
        findings += flicker(scene, range(len(scene.pieces)))
    if wanted('G8'):
        findings += bad_triangles(scene, range(len(scene.pieces)))
    if wanted('G4'):
        got, numbers['G4'] = seams(scene, range(len(scene.pieces)), p=target.p)
        numbers['G4'] = dict(seams=numbers['G4'], listed=len(got))
        findings += got
    if wanted('G7'):
        findings += facets(scene, range(len(scene.pieces)))
    play, play_numbers = play_checks.run(target, tiles, scene, opts, wanted)
    findings += play
    numbers.update(play_numbers)
    # (the ground role's play checks, P8 to P12, on the made ground shapes it holds: ground_checks.py)
    import ground_checks
    ground, ground_numbers = ground_checks.run(target, tiles, scene, wanted)
    findings += ground
    numbers.update(ground_numbers)
    if wanted('P4') and rays is not None:
        findings += play_checks.p4_faces(tiles, enc, rays, rays['seeds'])
    import texture_checks
    got, texture_numbers = texture_checks.run(target, tiles, regions, opts, wanted)
    findings += got
    numbers.update(texture_numbers)
    import belong
    got, belong_numbers = belong.run(target, opts, wanted)
    findings += got
    numbers.update(belong_numbers)
    return findings, numbers


def report(target, findings, numbers, opts):
    must = [f for f in findings if f.list == MUST]
    judge = [f for f in findings if f.list == JUDGE]
    counts = {}
    for f in findings:
        counts.setdefault(f.code, {MUST: 0, JUDGE: 0})[f.list] += 1
    import belong
    # (a check asked for that was skipped, its numbers say why: a quick build's L1 to L3, F1 with no family, a check
    # whose input was not found, has not run for F4's objections)
    skipped = {code for code, n in numbers.items() if isinstance(n, dict) and n.get('skipped')}
    ran = (asked(opts.get('only')) or set(NAMES)) - skipped
    return dict(name=target.name, source=target.source, shift=None if target.shift is None else
                [round(float(v), 2) for v in target.shift], notes=target.notes, numbers=_plain(numbers),
                counts=counts, mustBeNone=[f.to_dict(target) for f in must], toJudge=[f.to_dict(target) for f in judge],
                objections=belong.objections(findings, ran),
                options={k: _plain(v) for k, v in opts.items() if k not in ('family', 'like')})


def markdown(rep):
    lines = ['# Shape checks: %s' % rep['name'], '']
    if rep.get('shift'):
        lines += ['A prefab test: places are world places, then the prefab\'s own (world less %s).' % rep['shift'], '']
    lines += ['| code | check | must be none | to judge |', '|---|---|---|---|']
    for code in sorted(rep['counts']):
        c = rep['counts'][code]
        lines.append('| %s | %s | %d | %d |' % (code, NAMES.get(code, ''), c[MUST], c[JUDGE]))
    g1 = rep['numbers'].get('G1') or {}
    if g1.get('smallestSure') is not None:
        lines += ['', 'G1 sampled from %d seeds in %d directions (%.1f degrees apart): any hole wider than %.0f '
                  'anywhere on the hull would have been met; on the nearest nine tenths of it, wider than %.0f.' % (
                      g1['seeds'], g1['directions'], g1['spacingDegrees'], g1['smallestSure'], g1['smallestSure90'])]
    for title, key in (('Must be none', 'mustBeNone'), ('To judge', 'toJudge')):
        rows = rep[key]
        lines += ['', '## %s (%d)' % (title, len(rows)), '', '| # | code | what | place | prefab | size | picture |',
                  '|---|---|---|---|---|---|---|']
        for k, f in enumerate(rows, 1):
            lines.append('| %d | %s | %s | %s | %s | %s | %s |' % (
                k, f['code'], f['what'].replace('|', '/'), f.get('place', ''), f.get('prefab', ''),
                '' if f['size'] is None else f['size'], f.get('picture', '')))
    if rep.get('objections'):
        lines += ['', '## What was objected to before (F4)', '', '| objection | checks | must be none | to judge | '
                  'first |', '|---|---|---|---|---|']
        for o in rep['objections']:
            counts = ('%d | %d' % (o['mustBeNone'], o['toJudge'])) if o.get('ran', True) else 'not run | not run'
            lines.append('| %s | %s | %s | %s |' % (o['what'], ' '.join(o['checks']), counts,
                                                   (o['first'] or '').replace('|', '/')[:120]))
    if rep.get('notes'):
        lines += ['', '## Notes', ''] + ['- ' + n for n in rep['notes']]
    return '\n'.join(lines) + '\n'


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == 'turns':
        import play_checks
        return play_checks.turns_main(argv[1:])
    ap = argparse.ArgumentParser(description='The shape checks on a built map or a prefab test (G1-G8, P1-P12).')
    ap.add_argument('built', help='a built map (.upk) or a prefab test folder')
    ap.add_argument('source', nargs='?', help='the project, prefab test project or prefab it was built from')
    ap.add_argument('--shots', required=True, help='the folder the pictures go in')
    ap.add_argument('--out', help='the folder report.json and report.md go in (default: --shots)')
    ap.add_argument('--opening', nargs=6, type=float, action='append', default=[],
                    metavar=('X0', 'X1', 'Y0', 'Y1', 'Z0', 'Z1'), help='a meant opening (prefab space for a prefab test)')
    ap.add_argument('--pieces', nargs='+', help='the actors whose pieces are the building\'s own')
    ap.add_argument('--directions', type=int, default=DIRECTIONS)
    ap.add_argument('--only', nargs='+', help='only these checks (G1 ... G8, P1 ... P6, P8 ... P12, T1 ... T5, '
                    'L1 ... L4, F1, F4, F5, F6; each with what it needs of the others: F4 runs the checks its '
                    'objections are tied to)')
    ap.add_argument('--deck', nargs='+', default=[], help='actors whose tops are meant as floors (P1)')
    ap.add_argument('--bands', help='a band catalogue (JSON: material short name to its bands) for T3')
    ap.add_argument('--quick', action='store_true', help='take the build as unbaked (no L1 to L3), whatever it says')
    ap.add_argument('--family', help="a family's numbers (kit_family's JSON, kit.py kit) for F1")
    ap.add_argument('--like', help="a game piece of ground's numbers (kit_land.land's JSON) for F6")
    args = ap.parse_args(argv)
    notes = []
    target = geometry.load(args.built, args.source, pieces=args.pieces, notes=notes)
    openings = [((o[0], o[2], o[4]), (o[1], o[3], o[5])) for o in args.opening]
    opts = dict(openings=openings, directions=args.directions, only=args.only or [], deck=args.deck)
    if args.bands:
        opts['bands'] = json.loads(Path(args.bands).read_text(encoding='utf-8'))
    if args.quick:
        opts['baked'] = False
    if args.family:
        opts['family'] = json.loads(Path(args.family).read_text(encoding='utf-8'))
    if args.like:
        opts['like'] = json.loads(Path(args.like).read_text(encoding='utf-8'))
    findings, numbers = run(target, opts)
    shots = Path(args.shots)
    shots.mkdir(parents=True, exist_ok=True)
    out = Path(args.out) if args.out else shots
    out.mkdir(parents=True, exist_ok=True)
    order = {MUST: 0, JUDGE: 1}
    findings.sort(key=lambda f: (order[f.list], f.code))
    write_sheets(findings, shots, target.scene.subset(target.own), 'check')
    rep = report(target, findings, numbers, opts)
    (out / 'report.json').write_text(json.dumps(rep, indent=1), encoding='utf-8', newline='\n')
    (out / 'report.md').write_text(markdown(rep), encoding='utf-8', newline='\n')
    print('%s: %d must be none, %d to judge; report in %s' % (target.name, len(rep['mustBeNone']),
                                                              len(rep['toJudge']), out))
    return 0


if __name__ == '__main__':
    sys.exit(main())
