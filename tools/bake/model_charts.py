"""A placed model's light charts (the asset library plan, 6.4): the pieces its lightmap is laid out in, each at its
own size in the world (a texel a 1/density units), tried in this order at the asset's light density and the one that
served said:

  second  the file's second texture coordinates (TEXCOORD_1, a lightmap unwrap): every triangle has them, finite and
          of some area, and within each part (an instance of a reused mesh is a part of its own) no two triangles'
          interiors overlap; their islands repacked at world density
  first   the first texture coordinates' islands, joined only through a shared edge whose two ends meet in place and
          in texture coordinates (not through a single shared corner, which can join faces that only touch); an
          island whose own layout overlaps itself, or has no area (missing texture coordinates), is split as below
  split   overlapping or degenerate islands split into connected pieces facing one way (the six directions of the
          axes), each laid flat on its plane; a piece that still overlaps itself is split into its triangles, each
          laid flat in its own plane

An asset's `light.charts` may ask for one (`second`, `first`, `split`) or leave the order (`auto`); one that can't
serve is said and the next tried. `auto` passes over the file's second coordinates where they can't be lit cleanly at
the light density (stage C1, KB-139): where more than THIN_SHARE of the surface lies in charts narrower than THIN
texels (each lit by a line of texels and the gutter round it: blotches) and the first coordinates' islands leave at
least THIN_BETTER less of it so (`light-charts-thin`, said with both shares); `second` asked for is kept, the same said
as a note. Every chart's triangles are given in chart units (world units at the placement's
size), which made_model packs into each mesh's lightmap rectangle with made_mesh.pack_rect; `check` reads the packed
coordinates again after they are rounded to the half floats the mesh keeps: every corner inside the rectangle, no two
triangles over one texel, no triangle lost to the rounding.

    make(p, method='auto')        dict(method, island (n,), cuv (n, 3, 2) chart units, count, notes, tried, split)
    overlapping(points, tol, groups)
                                  which of the triangles `points` (m, 3, 2), in texels, overlap another's interior by
                                  more than `tol` texels (m,), only within each of `groups` where given
    check(lm, rect)               ([problems], collapsed) of the packed coordinates (n, 3, 2) in 0..1 after rounding
"""
import math

import numpy as np

METHODS = ('auto', 'second', 'first', 'split')
ORDER = ('second', 'first', 'split')
GRAIN = 1.0 / 16384         # texture coordinates this close are one
TINY = 1e-10                # a triangle of less area than this (texture units squared) has none
TEST_SIDE = 1024            # the side a part's second coordinates are tested for overlaps at
PAIRS = 6_000_000           # the most (triangle, grid cell) pairs one overlap test takes at once
OVERLAP = 0.05              # texels two triangles of one chart may overlap by before they are said to (a rounding's)
PACKED = 0.5                # texels two packed triangles may overlap by after the half floats' rounding
THIN = 2.0                  # texels: a chart narrower than this (its area over its longest side) is lit by a line of them
THIN_SHARE = 0.25           # auto passes over the file's own unwrap where more of the surface than this lies in thin charts
THIN_BETTER = 0.10          # ... and the first coordinates' islands leave at least this much less of it so


# ---------------------------------------------------------------- shared pieces
def _area2(t):
    e1, e2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    return (e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / 2


def _area3(p):
    return np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) / 2


def _keys(values, grain):
    return np.rint(np.asarray(values, np.float64) / grain).astype(np.int64)


def _union(n, pairs):
    """Connected groups of 0..n-1 joined by `pairs` (m, 2): (group of each, count), numbered by first member."""
    parent = np.arange(n)

    def find(a):
        root = a
        while parent[root] != root:
            root = parent[root]
        while parent[a] != root:
            parent[a], a = root, parent[a]
        return root
    for a, b in pairs:
        ra, rb = find(int(a)), find(int(b))
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)
    roots = np.array([find(a) for a in range(n)], np.int64)
    _, first, inverse = np.unique(roots, return_index=True, return_inverse=True)
    rank = np.empty(len(first), np.int64)
    rank[np.argsort(first)] = np.arange(len(first))
    return rank[inverse], len(first)


def edge_islands(positions, uvs, part, among=None):
    """(island of each triangle, count): triangles of one part joined where they share an edge whose two ends meet in
    place and in texture coordinates (to GRAIN); `among` (n,) a group of each triangle they must share as well."""
    n = len(positions)
    if not n:
        return np.zeros(0, np.int64), 0
    pk = _keys(positions, 1e-4)
    uk = _keys(uvs, GRAIN)
    corner = np.concatenate([pk, uk], 2)                                    # (n, 3, 5)
    _, cid = np.unique(corner.reshape(n * 3, -1), axis=0, return_inverse=True)
    cid = cid.reshape(n, 3)
    group = np.asarray(part, np.int64) if among is None else np.asarray(part, np.int64) * (1 << 20) + np.asarray(among)
    rows = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        lo, hi = np.minimum(cid[:, a], cid[:, b]), np.maximum(cid[:, a], cid[:, b])
        rows.append(np.stack([group, lo, hi, np.arange(n)], 1))
    edges = np.concatenate(rows)
    order = np.lexsort((edges[:, 3], edges[:, 2], edges[:, 1], edges[:, 0]))
    edges = edges[order]
    same = (edges[1:, :3] == edges[:-1, :3]).all(1)
    pairs = np.stack([edges[:-1, 3][same], edges[1:, 3][same]], 1)
    return _union(n, pairs)


def overlapping(points, tol=OVERLAP, groups=None):
    """Which triangles `points` (m, 3, 2), in texels, overlap another one's interior by more than `tol` texels (the
    two separated along no edge's direction, the triangles' edges tried as the axes: exact for triangles); triangles
    that meet along an edge or at a corner don't. `groups` (m,): only triangles of one group are compared."""
    m = len(points)
    out = np.zeros(m, bool)
    if m < 2:
        return out
    points = np.asarray(points, np.float64)
    area = np.abs(_area2(points))
    solid = area > 1e-12
    lo, hi = points.min(1), points.max(1)
    cell = max(float(np.median((hi - lo).max(1))) * 2, 1e-6)
    group = np.zeros(m, np.int64) if groups is None else np.asarray(groups, np.int64)
    while True:
        c0 = np.floor(lo / cell).astype(np.int64)
        c1 = np.floor(hi / cell).astype(np.int64)
        span = c1 - c0 + 1
        count = span[:, 0] * span[:, 1] * solid
        if count.sum() <= PAIRS:
            break
        cell *= math.sqrt(count.sum() / PAIRS) * 1.01
    tri = np.repeat(np.arange(m), count)
    j = np.arange(len(tri)) - np.repeat(np.cumsum(count) - count, count)
    cx = c0[tri, 0] + j % np.maximum(span[tri, 0], 1)
    cy = c0[tri, 1] + j // np.maximum(span[tri, 0], 1)
    key = np.stack([group[tri], cx, cy], 1)
    order = np.lexsort((tri, cy, cx, group[tri]))
    key, tri = key[order], tri[order]
    edge = np.flatnonzero(np.any(key[1:] != key[:-1], axis=1)) + 1
    starts = np.concatenate([[0], edge])
    lengths = np.diff(np.concatenate([starts, [len(tri)]]))
    pairs = []
    for length in np.unique(lengths[lengths > 1]):
        a, b = np.triu_indices(int(length), 1)
        runs = starts[lengths == length]
        pairs.append(np.stack([tri[runs[:, None] + a[None, :]].reshape(-1), tri[runs[:, None] + b[None, :]].reshape(-1)], 1))
    if not pairs:
        return out
    pairs = np.unique(np.sort(np.concatenate(pairs), 1), axis=0)
    for k in range(0, len(pairs), 1 << 20):
        i, jj = pairs[k:k + (1 << 20), 0], pairs[k:k + (1 << 20), 1]
        A, B = points[i], points[jj]
        apart = np.zeros(len(i), bool)
        for T in (A, B):
            for e in range(3):
                d = T[:, (e + 1) % 3] - T[:, e]
                axis = np.stack([-d[:, 1], d[:, 0]], 1)
                length = np.linalg.norm(axis, axis=1, keepdims=True)
                axis = axis / np.maximum(length, 1e-12)
                pa, pb = (A * axis[:, None, :]).sum(2), (B * axis[:, None, :]).sum(2)
                depth = np.minimum(pa.max(1), pb.max(1)) - np.maximum(pa.min(1), pb.min(1))
                apart |= (length[:, 0] > 1e-12) & (depth < tol)
        hit = ~apart
        out[i[hit]] = True
        out[jj[hit]] = True
    return out


# ---------------------------------------------------------------- laying charts at world size
def _scaled(points, uvs, island, count):
    """Each island's texture coordinates at its own size in the world: (cuv (n, 3, 2) in world units, unit (count,))."""
    a3, a2 = _area3(points), np.abs(_area2(uvs))
    whole = math.sqrt(float(a3.sum()) / max(float(a2.sum()), 1e-12))
    s3, s2 = np.bincount(island, a3, count), np.bincount(island, a2, count)
    unit = np.where(s2 > TINY, np.sqrt(s3 / np.maximum(s2, TINY)), whole)
    return uvs * unit[island][:, None, None], unit


def _island_overlaps(cuv, island, count, density):
    """Which islands' own layouts (cuv, world units) overlap themselves at `density` texels a unit."""
    bad = np.zeros(count, bool)
    hit = overlapping(cuv * density, OVERLAP, island)
    bad[np.unique(island[hit])] = True
    return bad


def _flat_basis(n):
    """Two unit directions square to the unit normals `n` (m, 3) and to each other."""
    helper = np.where(np.abs(n[:, 2:3]) < 0.9, [[0.0, 0.0, 1.0]], [[1.0, 0.0, 0.0]])
    u = np.cross(helper, n)
    u /= np.maximum(np.linalg.norm(u, axis=1, keepdims=True), 1e-12)
    return u, np.cross(n, u)


def _split(points, part, tris, density):
    """[(triangles, cuv (k, 3, 2))]: the triangles `tris` split into connected pieces facing one of the six axis
    directions, each laid flat on its plane (world units); a piece that overlaps itself split into its triangles, each
    laid flat in its own plane."""
    pts = points[tris]
    face = np.cross(pts[:, 1] - pts[:, 0], pts[:, 2] - pts[:, 0])
    length = np.linalg.norm(face, axis=1, keepdims=True)
    n = np.where(length > 1e-12, face / np.maximum(length, 1e-12), [[0.0, 0.0, 1.0]])
    axis = np.abs(n).argmax(1)
    direction = axis * 2 + (np.take_along_axis(n, axis[:, None], 1)[:, 0] < 0)
    drop = [(1, 2), (0, 2), (0, 1)]
    plane = np.empty((len(tris), 3, 2))
    for a in range(3):
        sel = axis == a
        plane[sel] = pts[sel][:, :, list(drop[a])]
    group, count = edge_islands(pts, plane, np.asarray(part)[tris], among=direction)
    out = []
    order = np.argsort(group, kind='stable')
    bounds = np.searchsorted(group[order], np.arange(count + 1))
    bad = np.zeros(count, bool)
    bad[np.unique(group[overlapping(plane * density, OVERLAP, group)])] = True
    for k in range(count):
        mine = order[bounds[k]:bounds[k + 1]]
        if bad[k]:
            u, v = _flat_basis(n[mine])
            for j, t in enumerate(mine):
                p = pts[t] - pts[t][0]
                out.append((tris[t:t + 1], np.stack([p @ u[j], p @ v[j]], 1)[None]))
        else:
            out.append((tris[mine], plane[mine]))
    return out


# ---------------------------------------------------------------- the methods
def _second(p):
    """(island, cuv, count) from the second texture coordinates, or (None, why)."""
    uv2, given = p.get('uv2'), p.get('given', {}).get('uv2')
    n = len(p['positions'])
    if uv2 is None or given is None or not given.all():
        return None, ('the file has no second texture coordinates' if uv2 is None or given is None or not given.any()
                      else '%d of its %d triangles have no second texture coordinates' % (int((~given).sum()), n))
    if not np.isfinite(uv2).all():
        return None, 'its second texture coordinates are not all finite numbers'
    flat = np.abs(_area2(uv2)) <= TINY
    if flat.any():
        return None, '%d of its triangles have no area in the second texture coordinates' % int(flat.sum())
    part = np.asarray(p['part'])
    span = max(float(np.ptp(uv2.reshape(-1, 2), 0).max()), 1e-9)
    hit = overlapping((uv2 - uv2.reshape(-1, 2).min(0)) * (TEST_SIDE / span), OVERLAP, part)
    if hit.any():
        k = int(part[np.flatnonzero(hit)[0]])
        return None, 'its second texture coordinates overlap within its part %s' % (p['parts'][k] if p.get('parts') else k)
    island, count = edge_islands(p['positions'], uv2, part)
    cuv, _ = _scaled(p['positions'], uv2, island, count)
    return (island, cuv, count), None


def _first(p, density):
    """(island, cuv, count, split) from the first texture coordinates' islands, those that overlap themselves or have
    no area split (split: how many islands were)."""
    points, uvs, part = p['positions'], p['uvs'], np.asarray(p['part'])
    island, count = edge_islands(points, uvs, part)
    cuv, _ = _scaled(points, uvs, island, count)
    a2 = np.bincount(island, np.abs(_area2(uvs)), count)
    bad = (a2 <= TINY) | _island_overlaps(cuv, island, count, density)
    if not bad.any():
        return island, cuv, count, 0
    out_island = np.full(len(points), -1, np.int64)
    out_cuv = cuv.copy()
    next_id = 0
    for k in range(count):
        mine = np.flatnonzero(island == k)
        if not bad[k]:
            out_island[mine] = next_id
            next_id += 1
            continue
        for tris, c in _split(points, part, mine, density):
            out_island[tris] = next_id
            out_cuv[tris] = c
            next_id += 1
    return out_island, out_cuv, next_id, int(bad.sum())


def _all_split(p, density):
    tris = np.arange(len(p['positions']))
    island = np.zeros(len(tris), np.int64)
    cuv = np.zeros((len(tris), 3, 2))
    k = 0
    for mine, c in _split(p['positions'], p['part'], tris, density):
        island[mine] = k
        cuv[mine] = c
        k += 1
    return island, cuv, k


def thin_share(points, island, cuv, count, density):
    """The share of the surface (by area in the world) that lies in charts narrower than THIN texels at `density`: a
    chart's width its area in texels over its longest side (a square's side; a strip's width)."""
    a3 = _area3(points)
    total = float(a3.sum())
    if total <= 0 or not count:
        return 0.0
    texels = np.bincount(island, np.abs(_area2(cuv)), count) * density * density
    pts = cuv.reshape(-1, 2) * density
    owner = np.repeat(island, 3)
    lo = np.full((count, 2), np.inf)
    hi = np.full((count, 2), -np.inf)
    np.minimum.at(lo, owner, pts)
    np.maximum.at(hi, owner, pts)
    width = texels / np.maximum((hi - lo).max(1), 1e-9)
    return float(a3[(width < THIN)[island]].sum() / total)


def make(p, method='auto', density=0.2):
    """The light charts of the placed geometry `p` (made_model.placed's) at `density` texels a unit (the module's
    notes): dict(method (the one that served), island, cuv, count, split (islands split), tried [(method, why not)],
    notes)."""
    if method not in METHODS:
        raise ValueError('a model\'s light charts are %s' % ', '.join(METHODS))
    order = ORDER if method == 'auto' else (method,) + tuple(m for m in ORDER if m != method)
    tried, notes = [], []
    for m in order:
        if m == 'second':
            got, why = _second(p)
            if got is None:
                tried.append((m, why))
                continue
            island, cuv, count = got
            split = 0
            # (an unwrap in pieces too thin to be lit cleanly at this density: auto lays them out itself, KB-139)
            thin = thin_share(p['positions'], island, cuv, count, density)
            if thin > THIN_SHARE:
                first = _first(p, density)
                theirs = thin_share(p['positions'], first[0], first[1], first[2], density)
                said = ('its own second texture coordinates leave %d%% of its surface in light charts under %g texels '
                        'across at density %g, its texture\'s islands %d%%' % (round(100 * thin), THIN, density,
                                                                              round(100 * theirs)))
                if method == 'auto' and theirs <= thin - THIN_BETTER:
                    tried.append((m, said))
                    notes.append(dict(code='light-charts-thin', words='%s, so the Build laid its light charts out '
                                      'itself; a higher light density, or an unwrap in larger pieces, lets it use its '
                                      'own' % said))
                    island, cuv, count, split = first
                    m = 'first'
                elif method == 'second':
                    notes.append(dict(code='light-charts-thin', words='%s: its baked light may show blotches; auto or '
                                      'first lets the Build lay them out' % said))
                else:
                    # (auto keeps its own where its texture's islands are as thin: neither lights it evenly)
                    notes.append(dict(code='light-charts-thin', words='%s: its baked light may show blotches; a higher '
                                      'light density lights it more evenly' % said))
        elif m == 'first':
            island, cuv, count, split = _first(p, density)
        else:
            island, cuv, count = _all_split(p, density)
            split = count
        break
    if method != 'auto' and tried and tried[0][0] == method:
        notes.append(dict(code='light-charts-fallback', words='its light charts were asked of the %s method, which '
                          'can\'t serve (%s): the %s method laid them out' % (method, tried[0][1], m)))
    if m == 'first' and split:
        notes.append(dict(code='light-charts-split', words='%d of its texture\'s islands overlap themselves or have no '
                          'area, so they were split into pieces facing one way for the lightmap' % split))
    return dict(method=m, island=island, cuv=cuv, count=int(count), split=int(split), tried=tried, notes=notes)


def check(lm, rect):
    """(problems, collapsed): the packed lightmap coordinates `lm` (n, 3, 2), in 0..1 of a rectangle `rect` (w, h)
    texels, read as the mesh keeps them (half floats): a triangle lost (its coordinates not numbers), a corner outside
    the rectangle, two triangles overlapping by more than PACKED texels; and how many triangles of some area have none
    left after the rounding (each still lit along its line: counted, not a problem)."""
    lm = np.asarray(lm, np.float64)
    problems = []
    lost = ~np.isfinite(lm).all((1, 2))
    if lost.any():
        problems.append(dict(code='lost', triangles=np.flatnonzero(lost)[:8].tolist(), count=int(lost.sum())))
        lm = np.where(np.isfinite(lm), lm, 0.0)
    stored = lm.astype(np.float16).astype(np.float64)
    outside = ((stored < 0) | (stored > 1)).any((1, 2))
    if outside.any():
        problems.append(dict(code='outside', triangles=np.flatnonzero(outside)[:8].tolist(), count=int(outside.sum())))
    texels = stored * np.array(rect, np.float64)
    over = overlapping(texels, PACKED)
    if over.any():
        problems.append(dict(code='overlap', triangles=np.flatnonzero(over)[:8].tolist(), count=int(over.sum())))
    collapsed = int(((np.abs(_area2(texels)) <= 1e-9) & (np.abs(_area2(lm * rect)) > 1e-9)).sum())
    return problems, collapsed


__all__ = ['METHODS', 'ORDER', 'THIN', 'THIN_BETTER', 'THIN_SHARE', 'check', 'edge_islands', 'make', 'overlapping',
           'thin_share']
