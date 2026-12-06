"""The texture and light checks of a built map or prefab test (made-shells plan, stage S7, section 8.3: T1 to T5, L1
to L4), on the made pieces' drawn triangles, their texture coordinates (channel 0) and their lightmap coordinates,
set against the game's own pieces in the same map. Run from check.py, which reads the target. Every finding is to
judge but a lightmap chart over another or outside its rectangle (L1), which must be none.

- T1 stretch: each made triangle's texture repeats a unit along u and along v (the gradients of its coordinates over
  its face) against the same material's on the game's pieces of the map (their area-weighted middle; where no game
  piece of the map uses it, the made piece's own middle), and its stretch (how much more one way than the other)
  against theirs. One finding for a piece and material where over a tenth of its face is 1.5 times off any of them.
- T2 density across a seam: texels a unit (repeats a unit times the size of the material's colour texture) either
  side of each place where a made piece comes within 16 of another piece, the two within 15 per cent. Where a
  texture is not in the built package its size is not known, and the two sides are compared only if they share the
  material.
- T3 bands: a made triangle of a band sheet whose texture runs over one of its band lines, by the band catalogue
  (tools/bake/looks/bands.json, or --bands).
- T4 runs on: at every corner two made faces share (one place, one material, their normals within 20 degrees),
  the same texture coordinates, or a whole number of repeats apart; a jump is measured in world units on the face,
  the jumps within 48 of each other one finding.
- T5 repetition: a made face (one piece, one material, joined by its corners) more than 8 repeats long one way with
  nothing else (another piece, another skin) within 32 of it along those 8 repeats.
- L1 to L3 need a baked build (a quick one lights its made pieces evenly, with no lightmap of their own).
- L1 charts: a made piece's lightmap coordinates drawn into its rectangle: a texel whose middle lies in two charts,
  or a corner outside the rectangle (must be none); a texel the game's filter reads at a quarter or more for points
  of two charts (light bleeds from one to the other: the gutter between them is under a texel and a half).
- L2 texels a unit: each made piece's (lightmap area over world area) against the middle 80 per cent of the game's
  pieces in the map (twice over or under it), how evenly its charts take them, and its share of the map's texels.
- L3 (a baked build): brightness either side of a seam between a made piece and a game piece, from the two pieces'
  stored lightmap texels as the game reads them (colour times the summed directional values, EXP-17): the middle of
  the ratios along the seam over 1.5 either way.
- L4 sun: from every room tile's floor and every made face looking into a room, a ray toward each enabled dominant
  light (the sun or moon; the game draws it live with its shadow maps, it is not in the lightmaps) that meets
  nothing: sunlight on the inside of a closed room.
"""
import math
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import paths  # noqa: E402
paths.use('shapes', 'bake', 'upk', 'viewer')
import geometry  # noqa: E402
import check  # noqa: E402
from check import Finding, MUST, JUDGE  # noqa: E402

CODES = ('T1', 'T2', 'T3', 'T4', 'T5', 'L1', 'L2', 'L3', 'L4')
NAMES = dict(T1='texture stretch', T2='texture density', T3='bands', T4='texture runs on', T5='repetition',
             L1='lightmap charts', L2='lightmap texels', L3='light across seams', L4='sun inside')
STRETCH = 1.5           # T1: off by this factor either way
SHARE = 0.10            # T1: of a piece's face in one material
NEIGHBOUR = 1.15        # T2: the larger density over the smaller
SEAM = 16.0             # T2: a seam's reach
SMOOTH = 20.0           # T4: the most degrees between two faces' normals at a corner the texture runs on across
JUMP = 0.02             # T4: repeats; less is the same place in the texture
WELD = 0.05             # T4, L1: corners this near are one
REPEATS = 8.0           # T5
BREAK = 32.0            # T5: a thing this near a face breaks its run
L2_FACTOR = 2.0
L2_SPREAD = 1.5         # L2: a piece's 95th texels a unit over its 5th
L2_SHARE = 0.10         # L2: of the map's lightmap texels
L3_RATIO = 1.5
L3_NEAR = 4.0           # L3: seam points this near the game piece
L3_DARK = 0.02          # L3: both sides darker than this: no ratio
CLUSTER = 48.0


# ---------------------------------------------------------------- shared

def made_pieces(scene, own=None):
    """The made pieces among `own` (scene indices; all when None)."""
    keep = range(len(scene.pieces)) if own is None else own
    return [k for k in keep if scene.pieces[k].made and scene.pieces[k].kind != 'extra']


def game_mask(scene):
    """Each triangle: on one of the game's own pieces (neither made, nor a check's extra, nor scenery)."""
    game = np.array([not pc.made and pc.kind != 'extra' and not scenery(pc) for pc in scene.pieces] + [False], bool)
    return game[scene.owner]


def gradients(tris, uv):
    """Each triangle's gradients of u and of v over its face, (n, 3) each: repeats a unit, toward the way each grows
    fastest (NaN on a face of no area)."""
    e1, e2 = tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]
    a, b, c = (e1 * e1).sum(1), (e1 * e2).sum(1), (e2 * e2).sum(1)
    det = a * c - b * b
    out = []
    for k in (0, 1):
        f1, f2 = uv[:, 1, k] - uv[:, 0, k], uv[:, 2, k] - uv[:, 0, k]
        with np.errstate(divide='ignore', invalid='ignore'):
            x = (c * f1 - b * f2) / det
            y = (a * f2 - b * f1) / det
        out.append(x[:, None] * e1 + y[:, None] * e2)
    return out[0], out[1]


def densities(tris, uv):
    """Each triangle's texture: (repeats a unit along u, along v, stretch, density): its two principal stretches'
    larger over the smaller (inf where the texture folds to a line), and their geometric mean (the square root of
    the texture's area over the face's)."""
    gu, gv = gradients(np.asarray(tris, float), np.asarray(uv, float))
    du, dv = np.linalg.norm(gu, axis=1), np.linalg.norm(gv, axis=1)
    both = np.linalg.norm(np.cross(gu, gv), axis=1)
    s2 = du * du + dv * dv
    disc = np.sqrt(np.maximum(s2 * s2 - 4 * both * both, 0))
    big, small = np.sqrt((s2 + disc) / 2), np.sqrt(np.maximum((s2 - disc) / 2, 0))
    with np.errstate(divide='ignore', invalid='ignore'):
        stretch = np.where(small > 1e-12 * np.maximum(big, 1e-30), big / small, np.inf)
    return du, dv, stretch, np.sqrt(both)


def weighted_quantile(values, weights, q):
    """The area-weighted quantile `q` (0..1) of the finite values, NaN when there are none."""
    values, weights = np.asarray(values, float), np.asarray(weights, float)
    ok = np.isfinite(values) & (weights > 0)
    if not ok.any():
        return float('nan')
    v, w = values[ok], weights[ok]
    order = np.argsort(v)
    c = np.cumsum(w[order])
    return float(v[order][min(len(v) - 1, int(np.searchsorted(c, q * c[-1])))])


def samples(tris, spacing, cap, seed=0):
    """Points spread over triangles by area (one about every spacing squared, at most `cap`): (points (k, 3), the
    triangle each lies on (k,), its weights on that triangle's corners (k, 3)); the same every run."""
    tris = np.asarray(tris, float).reshape(-1, 3, 3)
    area = np.linalg.norm(np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]), axis=1) / 2
    total = float(area.sum())
    if total <= 0:
        return np.zeros((0, 3)), np.zeros(0, np.int64), np.zeros((0, 3))
    n = int(min(cap, max(len(tris), total / (spacing * spacing))))
    rng = np.random.default_rng(seed)
    which = rng.choice(len(tris), size=n, p=area / total)
    r1, r2 = rng.random(n), rng.random(n)
    s = np.sqrt(r1)
    w = np.stack([1 - s, s * (1 - r2), s * r2], 1)
    return (tris[which] * w[:, :, None]).sum(1), which, w


def barycentric(points, tris):
    """Each point's weights on its triangle's corners (the point taken onto the triangle's plane)."""
    a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
    v0, v1, v2 = b - a, c - a, points - a
    d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
    d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1)
    den = np.where(np.abs(d00 * d11 - d01 * d01) > 1e-12, d00 * d11 - d01 * d01, 1.0)
    v = (d11 * d20 - d01 * d21) / den
    w = (d00 * d21 - d01 * d20) / den
    return np.stack([1 - v - w, v, w], 1)


def neighbours_of(scene, k, reach, game_only=False):
    """The pieces whose boxes come within `reach` of piece k's (not k, not an extra)."""
    pk = scene.pieces[k]
    if pk.lo is None:
        return []
    out = []
    for j, pj in enumerate(scene.pieces):
        if j == k or pj.lo is None or pj.kind == 'extra' or (game_only and pj.made) or scenery(pj):
            continue
        gap = np.maximum(np.maximum(pj.lo - pk.hi, pk.lo - pj.hi), 0)
        if np.linalg.norm(gap) <= reach:
            out.append(j)
    return out


def seam_points(scene, a, b, reach, spacing=8.0, cap=800, grids=None):
    """Points on piece a within `reach` of piece b: dict(points, ta (a's triangle under each), wa (its weights), q
    (the nearest point of b), tb (b's triangle there), distance), or None where they come no nearer."""
    ta, tb = scene.of(a), scene.of(b)
    if not len(ta) or not len(tb):
        return None
    pts, which, w = samples(scene.tris[ta], spacing, cap, seed=a * 7919 + b)
    lo, hi = scene.pieces[b].lo - reach, scene.pieces[b].hi + reach
    near = ((pts >= lo) & (pts <= hi)).all(1)
    if not near.any():
        return None
    pts, which, w = pts[near], which[near], w[near]
    grids = {} if grids is None else grids
    if (a, b) not in grids:
        region = (scene.pieces[a].lo, scene.pieces[a].hi)
        near_a = tb[((scene.tris[tb].max(1) >= region[0] - reach)
                     & (scene.tris[tb].min(1) <= region[1] + reach)).all(1)]
        grids[(a, b)] = check.TriangleGrid(scene.tris[near_a], reach, cell=48.0, region=region)
    dist = grids[(a, b)].distances(pts)
    sel = dist <= reach
    if sel.sum() < 2:
        return None
    pts, which, w, dist = pts[sel], which[sel], w[sel], dist[sel]
    slo, shi = pts.min(0) - reach, pts.max(0) + reach
    tb_near = tb[((scene.tris[tb].min(1) <= shi) & (scene.tris[tb].max(1) >= slo)).all(1)]
    if not len(tb_near):
        return None
    q, k = np.zeros_like(pts), np.zeros(len(pts), np.int64)
    for start in range(0, len(pts), 256):
        _, q[start:start + 256], k[start:start + 256] = geometry.nearest_on_triangles(
            pts[start:start + 256], scene.tris[tb_near])
    return dict(points=pts, ta=ta[which], wa=w, q=q, tb=tb_near[k], distance=dist)


def _name(p, mat):
    return check._material_name(p, int(mat))


def clusters(points, reach=CLUSTER):
    """Points gathered into places: each a list of indices, the points within `reach` of the place's first."""
    points = np.asarray(points, float).reshape(-1, 3)
    left = list(range(len(points)))
    out = []
    while left:
        first = points[left[0]]
        d = np.linalg.norm(points[left] - first, axis=1)
        out.append([left[i] for i in np.nonzero(d <= reach)[0]])
        left = [left[i] for i in np.nonzero(d > reach)[0]]
    return out


# ---------------------------------------------------------------- T1 stretch

def t1_stretch(scene, made, p=None, stretch=STRETCH, share=SHARE):
    """T1: ([Finding], numbers)."""
    if scene.uv is None or not made:
        return [], {}
    du, dv, st, _ = densities(scene.tris, scene.uv)
    game = game_mask(scene)
    out, rows = [], []
    for k in made:
        tk = scene.of(k)
        for m in np.unique(scene.material[tk]):
            t = tk[scene.material[tk] == m]
            area = scene.area[t]
            if area.sum() <= 0:
                continue
            ref = np.nonzero(game & (scene.material == m))[0]
            if len(ref):
                ra = scene.area[ref]
                ru, rv = weighted_quantile(du[ref], ra, 0.5), weighted_quantile(dv[ref], ra, 0.5)
                rs = weighted_quantile(st[ref], ra, 0.5)
                basis, users = 'the game\'s pieces', len(np.unique(scene.owner[ref]))
            else:
                ru, rv, rs = weighted_quantile(du[t], area, 0.5), weighted_quantile(dv[t], area, 0.5), 1.0
                basis, users = 'its own middle (no game piece here uses it)', 0
            if not (ru > 0 and rv > 0):
                continue
            rs = rs if np.isfinite(rs) else 1.0
            with np.errstate(divide='ignore', invalid='ignore'):
                ratio_u, ratio_v = du[t] / ru, dv[t] / rv
                over = st[t] / max(rs, 1.0)
            off = ((ratio_u > stretch) | (ratio_u < 1 / stretch) | (ratio_v > stretch) | (ratio_v < 1 / stretch)
                   | ~np.isfinite(ratio_u) | ~np.isfinite(ratio_v) | (over > stretch) | ~np.isfinite(over))
            frac = float(area[off].sum() / area.sum())
            mu, mv = weighted_quantile(ratio_u, area, 0.5), weighted_quantile(ratio_v, area, 0.5)
            ms = weighted_quantile(st[t], area, 0.5)
            row = dict(piece=scene.pieces[k].label, material=_name(p, m), alongU=mu, alongV=mv, stretch=ms,
                       gameStretch=rs, basis=basis, gamePieces=users, offShare=frac)
            rows.append(row)
            if frac <= share:
                continue
            worst = t[off][np.argmax(area[off])]
            size = max((abs(math.log(x)) for x in (mu, mv, ms / max(rs, 1.0)) if x > 0 and np.isfinite(x)),
                       default=0.0)
            out.append(Finding('T1', JUDGE, 'texture stretch on %s, %s: along u %.2f and along v %.2f times %s, '
                               'stretch %.2f (theirs %.2f), %d%% of its face off by %.1f or more' % (
                                   scene.pieces[k].label, row['material'], mu, mv, basis, ms, rs, round(100 * frac),
                                   stretch), place=scene.centroid[worst], pieces=[scene.pieces[k].label],
                               size=math.exp(size), **row))
    return out, dict(pieces=rows)


# ---------------------------------------------------------------- T2 density across seams

def texture_size(p, mat, cache=None):
    """(width, height) in texels of a material's colour texture, found along its parents as the page finds it
    (export.diffuse_parameter), or None where the texture is not an export of this package or none reads as
    colour."""
    cache = {} if cache is None else cache
    if mat in cache:
        return cache[mat]
    cache[mat] = None
    if p is None or not mat:
        return None
    try:
        from export import diffuse_parameter
        names, current, seen = {}, int(mat), set()
        while current > 0 and current not in seen:
            seen.add(current)
            for row in p.structs(p.own(current, 'TextureParameterValues')):
                name = row.get(('ParameterName', 0), {}).get('value')
                tex = row.get(('ParameterValue', 0), {}).get('value', 0)
                if name is not None and tex and name not in names:
                    names[name] = tex
            for c in p.children.get(current, []):
                name, tex = p.own(c, 'ParameterName'), p.own(c, 'Texture', 0)
                if name and tex and name not in names:
                    names[name] = tex
            current = p.own(current, 'Parent', 0) or 0
        if not names:
            return None
        param = diffuse_parameter({k: p.name(v) for k, v in names.items()})
        tex = names.get(param) if param else None
        if not tex or tex < 0:
            return None
        w, h = p.own(tex, 'SizeX', 0) or 0, p.own(tex, 'SizeY', 0) or 0
        cache[mat] = (int(w), int(h)) if w and h else None
    except Exception:  # noqa: BLE001  a material the readers refuse: its size not known
        cache[mat] = None
    return cache[mat]


def t2_density(scene, made, p=None, reach=SEAM, limit=NEIGHBOUR):
    """T2: ([Finding], numbers)."""
    if scene.uv is None or not made:
        return [], {}
    du, dv, _, dens = densities(scene.tris, scene.uv)
    sizes, grids = {}, {}
    out, counted, unknown = [], 0, 0
    for a in made:
        for b in neighbours_of(scene, a, reach):
            got = seam_points(scene, a, b, reach, grids=grids)
            if got is None:
                continue
            ma = int(np.bincount(scene.material[got['ta']]).argmax())
            mb = int(np.bincount(scene.material[got['tb']]).argmax())
            sa, sb = texture_size(p, ma, sizes), texture_size(p, mb, sizes)
            if sa and sb:
                da = dens[got['ta']] * math.sqrt(sa[0] * sa[1])
                db = dens[got['tb']] * math.sqrt(sb[0] * sb[1])
                unit = 'texels'
            elif ma == mb:
                da, db, unit = dens[got['ta']], dens[got['tb']], 'repeats'
            else:
                unknown += 1
                continue
            counted += 1
            ok = np.isfinite(da) & np.isfinite(db) & (da > 0) & (db > 0)
            if ok.sum() < 2:
                continue
            ra, rb = float(np.median(da[ok])), float(np.median(db[ok]))
            ratio = ra / rb
            if max(ratio, 1 / ratio) <= limit:
                continue
            pa, pb = scene.pieces[a].label, scene.pieces[b].label
            place = got['points'][ok][len(got['points'][ok]) // 2]
            out.append(Finding('T2', JUDGE, 'texture density across the seam %s | %s: %.3g against %.3g %s a unit '
                               '(%.2f times), %s against %s' % (pa, pb, ra, rb, unit, ratio, _name(p, ma),
                                                                _name(p, mb)),
                               place=place, pieces=[pa, pb], size=max(ratio, 1 / ratio), ratio=ratio, unit=unit,
                               materials=[_name(p, ma), _name(p, mb)]))
    out.sort(key=lambda f: -f.size)
    return out, dict(seams=counted, sizeNotKnown=unknown, listed=len(out))


# ---------------------------------------------------------------- T3 bands

BANDS = Path(__file__).resolve().parents[1] / 'bake' / 'looks' / 'bands.json'


def catalogue(path=None):
    """The band catalogue (tools/bake/looks/bands.json, stage S4's measurer, or `path`) as {material's short name:
    dict(across 'u' or 'v', bands [(at0, at1)] sorted)}, for the materials the kits lay in bands; {} where it can't be
    read. A plain {name: [[a, b], ...]} or {name: {bands: [...]}} is taken too, its bands across v."""
    import json
    try:
        data = json.loads(Path(path or BANDS).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    out = {}
    if isinstance(data, dict) and isinstance(data.get('materials'), list):
        for m in data['materials']:
            if 'bands' not in m.get('kind', '') or not m.get('bands'):
                continue
            out[m['material'].split('.')[-1]] = dict(across=m.get('across') or 'v', bands=band_lines(m))
        return out
    for name, entry in (data or {}).items():
        out[name.split('.')[-1]] = dict(across='v', bands=band_lines(entry))
    return out


def band_lines(entry):
    """An entry's bands as [(a0, a1)] (0..1 across the texture), sorted: the entry a list of [a0, a1], or a dict whose
    'bands' lists them, each [a0, a1] or a dict with 'at' (or 'v', 'across') [a0, a1]."""
    rows = entry.get('bands', []) if isinstance(entry, dict) else entry
    out = []
    for r in rows or []:
        v = (r.get('at') or r.get('v') or r.get('across')) if isinstance(r, dict) else r
        if v is not None and len(v) >= 2:
            out.append((min(float(v[0]), float(v[1])), max(float(v[0]), float(v[1]))))
    return sorted(out)


def t3_bands(scene, made, bands, p=None, slack=0.004):
    """T3 ([Finding], numbers): each made triangle of a material the catalogue lays in bands (by its short name),
    its span across the bands (u or v as the catalogue says), taken into 0..1 by whole repeats, lies inside one of
    them. `bands`: catalogue()'s form, or a plain {name: bands} (across v)."""
    if scene.uv is None or not made or not bands:
        return [], {}
    if not all(isinstance(e, dict) and 'across' in e for e in bands.values()):
        bands = {k.split('.')[-1]: dict(across='v', bands=band_lines(e)) for k, e in bands.items()}
    out, checked = [], 0
    for k in made:
        tk = scene.of(k)
        for m in np.unique(scene.material[tk]):
            name = _name(p, m)
            entry = bands.get(name.split('.')[-1])
            if not entry or not entry['bands']:
                continue
            axis = 0 if entry['across'] == 'u' else 1
            t = tk[scene.material[tk] == m]
            checked += len(t)
            a = scene.uv[t][:, :, axis]
            lo = a.min(1)
            shift = np.floor(lo + slack)
            lo, hi = lo - shift, a.max(1) - shift
            inside = np.zeros(len(t), bool)
            for b0, b1 in entry['bands']:
                inside |= (lo >= b0 - slack) & (hi <= b1 + slack)
            bad = ~inside
            if not bad.any():
                continue
            area = scene.area[t]
            frac = float(area[bad].sum() / max(area.sum(), 1e-12))
            worst = t[bad][np.argmax(area[bad])]
            out.append(Finding('T3', JUDGE, '%s, %s: %d triangles (%d%% of its face) run over a band line of the '
                               'texture (its bands lie across %s)' % (scene.pieces[k].label, name, int(bad.sum()),
                                                                      round(100 * frac), 'uv'[axis]),
                               place=scene.centroid[worst], pieces=[scene.pieces[k].label], size=frac,
                               material=name, triangles=int(bad.sum())))
    return out, dict(triangles=checked)


# ---------------------------------------------------------------- T4 runs on

def t4_runs_on(scene, made, smooth=SMOOTH, jump=JUMP, weld=WELD):
    """T4: ([Finding], numbers)."""
    if scene.uv is None or not made:
        return [], {}
    tri = np.concatenate([scene.of(k) for k in made])
    if not len(tri):
        return [], {}
    du, dv, _, _ = densities(scene.tris[tri], scene.uv[tri])
    pos = scene.tris[tri].reshape(-1, 3)
    uv = scene.uv[tri].reshape(-1, 2)
    if scene.corner_normal is not None:
        nrm = scene.corner_normal[tri].reshape(-1, 3)
    else:
        nrm = np.repeat(scene.normal[tri], 3, 0)
    mat = np.repeat(scene.material[tri], 3)
    local = np.repeat(np.arange(len(tri)), 3)
    ids = geometry.weld(pos, weld)
    # one corner of each kind (place, material, texture place, normal): a mesh's shared vertex is one
    key = np.concatenate([ids[:, None], mat[:, None], np.round(uv * 1e4).astype(np.int64),
                          np.round(nrm * 100).astype(np.int64)], 1)
    _, first = np.unique(key, axis=0, return_index=True)
    order = first[np.lexsort((mat[first], ids[first]))]
    gid = ids[order]
    starts = np.nonzero(np.r_[True, gid[1:] != gid[:-1]])[0]
    ends = np.r_[starts[1:], len(order)]
    cos = math.cos(math.radians(smooth))
    found = []
    for s, e in zip(starts, ends):
        if e - s < 2:
            continue
        group = order[s:e]
        for i in range(len(group)):
            a = group[i]
            for b in group[i + 1:]:
                if mat[a] != mat[b] or float(np.dot(nrm[a], nrm[b])) < cos:
                    continue
                d = uv[a] - uv[b]
                off = np.abs(d - np.round(d))
                if off.max() <= jump:
                    continue
                ta = local[a]
                world = max(off[0] / du[ta] if du[ta] > 0 else 0.0, off[1] / dv[ta] if dv[ta] > 0 else 0.0)
                found.append((pos[a], float(off.max()), float(world), scene.owner[tri[ta]], scene.owner[tri[local[b]]]))
    out = []
    if found:
        groups = clusters([f[0] for f in found])
        for g in groups:
            rows = [found[i] for i in g]
            worst = max(rows, key=lambda r: r[2])
            names = sorted({scene.pieces[r[3]].label for r in rows} | {scene.pieces[r[4]].label for r in rows})
            out.append(Finding('T4', JUDGE, 'the texture jumps at %d corners of %s: up to %.2f repeats, %.1f units on '
                               'the face' % (len(rows), ' | '.join(names), worst[1], worst[2]), place=worst[0],
                               pieces=names, size=worst[2], repeats=worst[1], corners=len(rows)))
        out.sort(key=lambda f: -f.size)
    return out, dict(corners=len(found), places=len(out))


# ---------------------------------------------------------------- T5 repetition

def _joined(tris, weld=WELD):
    """Triangles joined by shared corners: a group id for each."""
    ids = geometry.weld(tris.reshape(-1, 3), weld).reshape(-1, 3)
    u = check._Union(int(ids.max()) + 1 if ids.size else 0)
    for a, b, c in ids:
        u.join(a, b)
        u.join(a, c)
    roots = np.array([u.find(int(i)) for i in ids[:, 0]], np.int64)
    _, group = np.unique(roots, return_inverse=True)
    return group.reshape(-1)


def t5_repetition(scene, made, p=None, repeats=REPEATS, near=BREAK):
    """T5: ([Finding], numbers)."""
    if scene.uv is None or not made:
        return [], {}
    out, faces = [], 0
    for k in made:
        tk = scene.of(k)
        pk = scene.pieces[k]
        lo, hi = pk.lo - near, pk.hi + near
        for m in np.unique(scene.material[tk]):
            t = tk[scene.material[tk] == m]
            other = np.nonzero(((scene.owner != k) | (scene.material != m)) & game_or_made(scene)
                               & (scene.tris.max(1) >= lo).all(1) & (scene.tris.min(1) <= hi).all(1))[0]
            grid = check.TriangleGrid(scene.tris[other], near, cell=64.0, region=(pk.lo, pk.hi)) if len(other) else None
            group = _joined(scene.tris[t])
            for g in np.unique(group):
                tg = t[group == g]
                pts, which, w = samples(scene.tris[tg], 16.0, 2000, seed=int(k * 31 + g))
                if len(pts) < 4:
                    continue
                faces += 1
                uvs = (scene.uv[tg][which] * w[:, :, None]).sum(1)
                broken = grid.distances(pts) <= near if grid is not None else np.zeros(len(pts), bool)
                for axis in (0, 1):
                    vals = uvs[:, axis]
                    if vals.max() - vals.min() <= repeats:
                        continue
                    stops = np.sort(np.r_[vals.min(), vals[broken], vals.max()])
                    gaps = np.diff(stops)
                    longest = int(np.argmax(gaps))
                    if gaps[longest] <= repeats:
                        continue
                    middle = (stops[longest] + stops[longest + 1]) / 2
                    at = pts[np.argmin(np.abs(vals - middle))]
                    out.append(Finding('T5', JUDGE, '%s, %s: %.0f repeats along %s with nothing within %.0f (the face '
                                       '%.0f repeats long)' % (pk.label, _name(p, m), gaps[longest], 'uv'[axis], near,
                                                               vals.max() - vals.min()),
                                       place=at, pieces=[pk.label], size=float(gaps[longest]), axis='uv'[axis],
                                       material=_name(p, m)))
    return out, dict(faces=faces)


def game_or_made(scene):
    """Each triangle: on a piece that is drawn (not a check's extra nor scenery round a stage)."""
    keep = np.array([pc.kind != 'extra' and not scenery(pc) for pc in scene.pieces] + [False], bool)
    return keep[scene.owner]


def scenery(pc):
    """A piece wider than geometry.BIG: scenery round a stage (a prefab test's sky dome), no neighbour."""
    return pc.lo is not None and float((pc.hi - pc.lo).max()) > geometry.BIG


# ---------------------------------------------------------------- L1 charts

def raster(tri, width, height, half=0.5):
    """The texels whose middles lie within `half` a texel (each way) of a triangle (m, 3, 2) of lightmap texel
    coordinates: 0.5 every texel it touches, 0 those whose middle it covers, 1 those the game's filter reads for it.
    (triangle indices, texel indices y * width + x), clipped to the rectangle."""
    tri = np.asarray(tri, float).reshape(-1, 3, 2)
    if not len(tri):
        return np.zeros(0, np.int64), np.zeros(0, np.int64)
    e1, e2 = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    sign = np.sign(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0])
    lo = np.clip(np.floor(tri.min(1) - half).astype(np.int64), 0, [width, height])
    hi = np.clip(np.ceil(tri.max(1) + half).astype(np.int64), 0, [width, height])
    nx, ny = hi[:, 0] - lo[:, 0], hi[:, 1] - lo[:, 1]
    count = np.where(sign != 0, nx * ny, 0)
    ti_all, tex_all = [], []
    chunk = np.r_[0, np.cumsum(count)]
    start = 0
    while start < len(tri):
        stop = int(np.searchsorted(chunk, chunk[start] + 4_000_000, side='right')) - 1
        stop = max(stop, start + 1)
        c = count[start:stop]
        ti = np.repeat(np.arange(start, stop), c)
        within = np.arange(int(c.sum())) - np.repeat(np.cumsum(c) - c, c)
        x = lo[ti, 0] + within % np.maximum(nx[ti], 1)
        y = lo[ti, 1] + within // np.maximum(nx[ti], 1)
        cx, cy = x + 0.5, y + 0.5
        # the texel's square grown by `half` against the triangle, on the five axes that part them (the square's two,
        # each edge's normal): exact, where the edges alone take too much past a sharp corner
        tlo, thi = tri[ti].min(1), tri[ti].max(1)
        keep = (cx > tlo[:, 0] - half) & (cx < thi[:, 0] + half) & (cy > tlo[:, 1] - half) & (cy < thi[:, 1] + half)
        for i, j in ((0, 1), (1, 2), (2, 0)):
            ax, ay = tri[ti, i, 0], tri[ti, i, 1]
            ex, ey = tri[ti, j, 0] - ax, tri[ti, j, 1] - ay
            f = sign[ti] * (ex * (cy - ay) - ey * (cx - ax))
            keep &= f + half * (np.abs(ex) + np.abs(ey)) > 1e-6 * (np.abs(ex) + np.abs(ey))
        ti_all.append(ti[keep])
        tex_all.append((y * width + x)[keep])
        start = stop
    return np.concatenate(ti_all), np.concatenate(tex_all)


def charts(pos, light, weld=WELD):
    """Triangles joined where they share a corner in the world and in the lightmap: a chart id for each."""
    key = np.concatenate([np.round(pos.reshape(-1, 3) / weld).astype(np.int64),
                          np.round(light.reshape(-1, 2) * 1000).astype(np.int64)], 1)
    _, ids = np.unique(key, axis=0, return_inverse=True)
    ids = ids.reshape(-1, 3)
    u = check._Union(int(ids.max()) + 1 if ids.size else 0)
    for a, b, c in ids:
        u.join(a, b)
        u.join(a, c)
    roots = np.array([u.find(int(i)) for i in ids[:, 0]], np.int64)
    _, chart = np.unique(roots, return_inverse=True)
    return chart.reshape(-1)


def l1_charts(scene, made, p):
    """L1: ([Finding], numbers)."""
    if scene.light is None or not made:
        return [], {}
    out, rows = [], []
    for k in made:
        pk = scene.pieces[k]
        for c in np.unique(scene.component[scene.of(k)]):
            t = np.nonzero((scene.owner == k) & (scene.component == c))[0]
            light = scene.light[t]
            if not np.isfinite(light).all():
                continue
            size = geometry.lightmap_size(p, int(c)) if p is not None and c else None
            if size is None:
                size = tuple(np.ceil(light.reshape(-1, 2).max(0)))
            w, h = int(round(size[0])), int(round(size[1]))
            outside = ((light < -1e-3) | (light > np.array([w, h]) + 1e-3)).any((1, 2))
            if outside.any():
                at = scene.centroid[t[outside][0]]
                out.append(Finding('L1', MUST, '%s: %d triangles have lightmap corners outside its %d by %d texels'
                                   % (pk.label, int(outside.sum()), w, h), place=at, pieces=[pk.label],
                                   size=float(outside.sum()), triangles=int(outside.sum())))
            chart = charts(scene.tris[t], light)
            # over one another: a texel whose middle lies inside two charts
            ti, tex = raster(light, w, h, half=0.0)
            pairs = np.unique(np.stack([tex, chart[ti]], 1), axis=0)
            per_texel = np.bincount(pairs[:, 0], minlength=w * h)
            over = per_texel >= 2
            # light bleeding across: a texel the game's filter reads at a quarter or more for points of two charts
            # (its middle within 0.75 of each, each way): the gutter between them under a texel and a half
            ti, tex = raster(light, w, h, half=0.75)
            reads = np.unique(np.stack([tex, chart[ti]], 1), axis=0)
            bleed = (np.bincount(reads[:, 0], minlength=w * h) >= 2) & ~over
            row = dict(piece=pk.label, component=int(c), rect=[w, h],
                       charts=int(chart.max() + 1) if len(chart) else 0,
                       covered=float((per_texel > 0).mean()) if w * h else 0.0, overlapTexels=int(over.sum()),
                       bleedTexels=int(bleed.sum()))
            rows.append(row)
            if over.any():
                texel = int(np.nonzero(over)[0][0])
                both = pairs[pairs[:, 0] == texel, 1]
                at = scene.centroid[t[chart == both[0]]].mean(0)
                out.append(Finding('L1', MUST, '%s: lightmap charts lie over one another on %d texels (charts %s)' % (
                    pk.label, int(over.sum()), ', '.join(str(int(x)) for x in both[:4])), place=at, pieces=[pk.label],
                    size=float(over.sum()), texels=int(over.sum())))
            elif bleed.any():
                texel = int(np.nonzero(bleed)[0][0])
                both = reads[reads[:, 0] == texel, 1]
                at = scene.centroid[t[chart == both[0]]].mean(0)
                out.append(Finding('L1', JUDGE, '%s: lightmap charts too close: the game reads %d texels for two of '
                                   'them, so light bleeds across (charts %s)' % (
                                       pk.label, int(bleed.sum()), ', '.join(str(int(x)) for x in both[:4])),
                                   place=at, pieces=[pk.label], size=float(bleed.sum()), texels=int(bleed.sum())))
    return out, dict(pieces=rows)


# ---------------------------------------------------------------- L2 texels a unit

def texels_a_unit(scene, tri=None):
    """Each triangle's lightmap texels a unit (the square root of its lightmap area over its world area), NaN
    where its piece has no lightmap texture."""
    tri = np.arange(len(scene.tris)) if tri is None else tri
    if scene.light is None:
        return np.full(len(tri), np.nan)
    lt = scene.light[tri]
    e1, e2 = lt[:, 1] - lt[:, 0], lt[:, 2] - lt[:, 0]
    area = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / 2
    with np.errstate(divide='ignore', invalid='ignore'):
        return np.sqrt(area / scene.area[tri])


def l2_texels(scene, made, p, factor=L2_FACTOR, spread=L2_SPREAD, share=L2_SHARE):
    """L2: ([Finding], numbers)."""
    if scene.light is None or not made:
        return [], {}
    dens = texels_a_unit(scene)
    game = np.nonzero(game_mask(scene) & np.isfinite(dens))[0]
    g10, g50, g90 = (weighted_quantile(dens[game], scene.area[game], q) for q in (0.1, 0.5, 0.9))
    total = 0.0
    sizes = {}
    for pc in scene.pieces:
        for c in pc.components:
            try:
                s = geometry.lightmap_size(p, c) if p is not None else None
            except Exception:  # noqa: BLE001
                s = None
            sizes[c] = s
            total += s[0] * s[1] if s else 0.0
    out, rows = [], []
    for k in made:
        t = scene.of(k)
        d, a = dens[t], scene.area[t]
        if not np.isfinite(d).any():
            continue
        mid, lo, hi = (weighted_quantile(d, a, q) for q in (0.5, 0.05, 0.95))
        texels = sum(sizes[c][0] * sizes[c][1] for c in scene.pieces[k].components if sizes.get(c))
        row = dict(piece=scene.pieces[k].label, texelsAUnit=mid, low=lo, high=hi, texels=int(texels),
                   share=texels / total if total else None, game=[g10, g50, g90])
        rows.append(row)
        label = scene.pieces[k].label
        place = (scene.pieces[k].lo + scene.pieces[k].hi) / 2
        if np.isfinite(g10) and (mid > g90 * factor or mid < g10 / factor):
            out.append(Finding('L2', JUDGE, '%s is lit at %.3f texels a unit; the game\'s pieces here %.3f to %.3f '
                               '(middle %.3f)' % (label, mid, g10, g90, g50), place=place, pieces=[label],
                               size=mid / g50 if g50 else None, **row))
        if lo > 0 and hi / lo > spread:
            out.append(Finding('L2', JUDGE, '%s: its charts are lit unevenly, %.3f to %.3f texels a unit' % (
                label, lo, hi), place=place, pieces=[label], size=hi / lo, **row))
        if total and texels / total > share:
            out.append(Finding('L2', JUDGE, '%s takes %d%% of the map\'s lightmap texels (%d of %d)' % (
                label, round(100 * texels / total), texels, total), place=place, pieces=[label],
                size=100 * texels / total, **row))
    return out, dict(pieces=rows, game=dict(p10=g10, p50=g50, p90=g90), mapTexels=int(total))


# ---------------------------------------------------------------- L3 light across seams

class StoredLight:
    """A built package's stored lightmap texels, read as the game reads them (lightmap_encode.decode: colour times
    the summed directional values, EXP-17), at a component's lightmap texel coordinates."""

    def __init__(self, p):
        self.p = p
        self.images, self.records = {}, {}

    def record(self, c):
        if c not in self.records:
            import lighting_records
            try:
                lm = lighting_records.component_record(self.p, int(c))['lods'][0]['lightmap']
                ok = lm.get('type') == 2 and len(lm.get('slots') or []) >= 2 and all(
                    s['index'] > 0 for s in lm['slots'][:2])
                self.records[c] = lm if ok else None
            except Exception:  # noqa: BLE001  no record that reads: no stored light
                self.records[c] = None
        return self.records[c]

    def image(self, tex):
        if tex not in self.images:
            from lightmap_textures import top_mip_rgb
            self.images[tex] = top_mip_rgb(self.p, tex)
        return self.images[tex]

    def brightness(self, c, texel):
        """The flat light (the mean of its colours) at each of a component's texel coordinates (k, 2), or None."""
        import lightmap_encode
        lm = self.record(c)
        if lm is None:
            return None
        nac, dmc = self.image(lm['slots'][0]['index']), self.image(lm['slots'][1]['index'])
        h, w = nac.shape[:2]
        bx, by = lm['coordinateBias']
        x = np.clip(np.floor(bx * w + texel[:, 0]).astype(np.int64), 0, w - 1)
        y = np.clip(np.floor(by * h + texel[:, 1]).astype(np.int64), 0, h - 1)
        colour, directional = lightmap_encode.decode(nac[y, x], dmc[y, x], lm['slots'][1]['scale'])
        return (colour * directional.sum(-1, keepdims=True)).mean(-1)


def l3_seams(scene, made, p, near=L3_NEAR, limit=L3_RATIO, dark_below=L3_DARK):
    """L3: ([Finding], numbers)."""
    if scene.light is None or not made or p is None:
        return [], {}
    light = StoredLight(p)
    out, rows, grids, dark = [], [], {}, 0
    for a in made:
        for b in neighbours_of(scene, a, near, game_only=True):
            got = seam_points(scene, a, b, near, spacing=6.0, cap=600, grids=grids)
            if got is None:
                continue
            ta, tb = got['ta'], got['tb']
            la = (scene.light[ta] * got['wa'][:, :, None]).sum(1)
            lb = (scene.light[tb] * barycentric(got['q'], scene.tris[tb])[:, :, None]).sum(1)
            va, vb = np.full(len(ta), np.nan), np.full(len(tb), np.nan)
            for c in np.unique(scene.component[ta]):
                sel = scene.component[ta] == c
                got_a = light.brightness(c, la[sel]) if np.isfinite(la[sel]).all() else None
                if got_a is not None:
                    va[sel] = got_a
            for c in np.unique(scene.component[tb]):
                sel = scene.component[tb] == c
                got_b = light.brightness(c, lb[sel]) if np.isfinite(lb[sel]).all() else None
                if got_b is not None:
                    vb[sel] = got_b
            ok = np.isfinite(va) & np.isfinite(vb) & (np.maximum(va, vb) > dark_below)
            if ok.sum() < 3:
                dark += int((np.isfinite(va) & np.isfinite(vb)).sum() >= 3)
                continue
            ratio = (va[ok] + 1e-3) / (vb[ok] + 1e-3)
            mid = float(np.median(ratio))
            pa, pb = scene.pieces[a].label, scene.pieces[b].label
            rows.append(dict(made=pa, game=pb, ratio=mid, samples=int(ok.sum()), made_light=float(np.median(va[ok])),
                             game_light=float(np.median(vb[ok]))))
            if max(mid, 1 / mid) <= limit:
                continue
            at = got['points'][ok][int(np.argmax(np.abs(np.log(ratio))))]
            out.append(Finding('L3', JUDGE, 'light across the seam %s | %s: the made side %.2f times as bright '
                               '(%.3f against %.3f)' % (pa, pb, mid, rows[-1]['made_light'], rows[-1]['game_light']),
                               place=at, pieces=[pa, pb], size=max(mid, 1 / mid), ratio=mid))
    out.sort(key=lambda f: -f.size)
    return out, dict(seams=rows, dark=dark)


# ---------------------------------------------------------------- L4 sun inside

def l4_sun(target, tiles, regions, made, lift=4.0, spacing=24.0):
    """L4: ([Finding], numbers)."""
    import shadowmaps
    lights = [dict(l, guid=g) for g, l in shadowmaps.dominant_lights(target.p).items() if l['enabled']]
    if not lights:
        return [], dict(lights=0)
    scene = target.scene
    rays = scene.rays()
    rooms = tiles.rooms()
    out = []
    numbers = dict(lights=len(lights), floorTiles=0, sunnyTiles=0, faces=0, sunnyFaces=0)
    for light in lights:
        to = np.asarray(light['toLight'], float)
        if to[2] <= 0:
            continue
        for room, region in zip(rooms, regions):
            pts = np.array([tiles.centre(t) for t in room['tiles']], float).reshape(-1, 3) + [0, 0, lift]
            numbers['floorTiles'] += len(pts)
            if not len(pts):
                continue
            got = rays.hit(pts, np.broadcast_to(to, pts.shape), far=1.0e5)
            sunny = got['triangle'] < 0
            numbers['sunnyTiles'] += int(sunny.sum())
            if sunny.any():
                out.append(Finding('L4', JUDGE, 'the sun (%s) reaches %d of the %d floor tiles of %s' % (
                    light['actor'].split('.')[-1], int(sunny.sum()), len(pts), room['name']),
                    place=pts[sunny].mean(0), pieces=[], size=float(sunny.sum()), tiles=int(sunny.sum()),
                    toward=pts[sunny].mean(0) + to * 400))
        for k in made:
            t = scene.of(k)
            facing = t[(scene.normal[t] @ to) > 0.05]
            if not len(facing):
                continue
            pts, which, _ = samples(scene.tris[facing], spacing, 1500, seed=k)
            n = scene.normal[facing][which]
            looks_in = np.zeros(len(pts), bool)
            for region in regions:
                looks_in |= check.inside_room(region, pts + n * 8.0, slack=2.0)
            if not looks_in.any():
                continue
            pts, n = pts[looks_in], n[looks_in]
            numbers['faces'] += len(pts)
            got = rays.hit(pts + n * 0.5, np.broadcast_to(to, pts.shape), far=1.0e5)
            sunny = got['triangle'] < 0
            numbers['sunnyFaces'] += int(sunny.sum())
            if sunny.any():
                label = scene.pieces[k].label
                out.append(Finding('L4', JUDGE, 'the sun (%s) lights the inside of %s at %d of %d places looked at' % (
                    light['actor'].split('.')[-1], label, int(sunny.sum()), len(pts)), place=pts[sunny].mean(0),
                    pieces=[label], size=float(sunny.sum()), toward=pts[sunny].mean(0) + to * 400))
    return out, numbers


# ---------------------------------------------------------------- all of them

def baked(target):
    """Whether the target's lighting was baked, as its build says: a prefab test by its test.json's quick, a map's
    build by its manifest.json's (beside its CookedPCConsole folder, tools/editor/build.py); a map with neither is
    taken as baked."""
    import json
    from pathlib import Path
    built = target.source['built'] if target.source else None
    folder = geometry.test_folder(built) if built else None
    if folder is not None:
        records = [folder / 'test.json']
    elif built:
        records = [Path(built).parent / 'manifest.json', Path(built).parent.parent / 'manifest.json']
    else:
        records = []
    for record in records:
        try:
            return not json.loads(record.read_text(encoding='utf-8')).get('quick', False)
        except (OSError, ValueError, AttributeError):
            continue
    return True


def run(target, tiles, regions, opts, wanted):
    """The T and L checks asked for: ([Finding], numbers). A check whose input is not there (a file it reads: the
    lighting texture cache L3 reads the stored light from) is skipped with a line in the target's notes, and the rest
    run; L1 to L3 are skipped so on a build whose lighting was not baked."""
    need = [c for c in CODES if wanted(c)]
    if not need:
        return [], {}
    scene = target.scene
    made = made_pieces(scene, target.own)
    out, numbers = [], dict(madePieces=len(made))
    notes = getattr(target, 'notes', None)
    notes = [] if notes is None else notes
    p = target.p

    def attempt(code, fn, *args):
        try:
            got, numbers[code] = fn(*args)
        except OSError as error:
            numbers[code] = dict(skipped='its input was not found: %s' % error)
            notes.append('%s skipped: its input was not found (%s)' % (code, error))
            return
        out.extend(got)
    if 'T1' in need:
        attempt('T1', t1_stretch, scene, made, p)
    if 'T2' in need:
        attempt('T2', t2_density, scene, made, p)
    if 'T3' in need:
        attempt('T3', lambda: t3_bands(scene, made, opts.get('bands') or catalogue(), p))
    if 'T4' in need:
        attempt('T4', t4_runs_on, scene, made)
    if 'T5' in need:
        attempt('T5', t5_repetition, scene, made, p)
    lit = opts.get('baked', baked(target))
    unlit = []
    for code, fn in (('L1', l1_charts), ('L2', l2_texels), ('L3', l3_seams)):
        if code not in need:
            continue
        if lit:
            attempt(code, fn, scene, made, p)
        else:
            numbers[code] = dict(skipped='a quick build: its lighting was not baked')
            unlit.append(code)
    if unlit:
        notes.append('%s skipped: a quick build, its lighting not baked (--quick, or its build says so)'
                     % ', '.join(unlit))
    if 'L4' in need:
        attempt('L4', l4_sun, target, tiles, regions, made)
    return out, numbers
