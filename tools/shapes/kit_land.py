"""The game's ground read as ground, for an agent that makes it (the made shells plan, section 7.2: the kit's `heights`
and `land`; kit.py holds the rest of the kit tools and the readers this module takes its pieces from).

  heights <map> <x0> <x1> <y0> <y1> [--step 32]   the map's own ground under a box as heights on a grid: rays
                                                  straight down against its collision (tile_world, what the battle
                                                  stands on) and against its drawn triangles (what is seen), and
                                                  where its levels lie (level_line); <map> a map of the install, or a
                                                  built map's package (a .upk file: the ground a generator's meet()
                                                  lays a shape to, read off a build with the base map's high ground
                                                  cleared)
  land <map> <actor> [--cache]                    a piece of the game's ground read as ground (measure): its tops and
                                                  their levels, its faces' profiles, slopes, how rough it is at each
                                                  grain, how straight its crest and foot run, and its collision against
                                                  its drawn top under the tile middles

The measures are made on triangles in the world (measure), so a made ground built into a map is read by the same
numbers as the game's own (F6, and rough's `like`). They are audit A7's
(research/evidence/made-shells-high-ground.py), made here for one piece or one made shape: a top-down height field of
the drawn triangles on an 8-unit grid (CELL), its slope read over 24 units (SMOOTH); tops are the connected areas
under 10 degrees (LEVEL_DEG) whose heights lie within 12 of each other, half a tile large or more, the main one the
highest of two tiles or more; a face's profile is sampled outward from the main top's edge every 4 units to the foot,
at points along the edge about 48 apart: the drop 16 out (the lip), the run from 10% to 90% of its drop, the mean
slope over that run, and where between them half the drop is reached; roughness is the distance to the plane fitted
within each grain (8, 32 and 96), root mean square, at seeded points of the tops and of the faces (over 45 degrees);
straightness the longest run of the crest's or foot's cells within 8 of one line. A7 found on the game's plateau
pieces: tops on whole levels, a one-level face dropping 80% of its height in 12 to 18 units with a lip of about 3.5,
faces rough 3.5 at a grain of 32 and 14 at 96, no straight run of crest or foot longer than about 450 units
(research/made-shells-ground-audits.md).

What it can't tell: anything under an overhang (the field is seen from above), a ramp's walking line (its hull's),
the painted colours (the paint catalogue's, tools/bake/looks/paint.json, audit A8), and what stands at a foot or crest
(A7's dressing numbers are land.py's DRESS)."""
import argparse
import json
import math
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import paths  # noqa: E402
paths.use('shapes', 'bake', 'viewer', 'upk')
import kit  # noqa: E402

TILE, LEVEL = 96.0, 64.0
CELL = 8.0
SMOOTH = 24.0
LEVEL_DEG = 10.0
FLOOR_DEG = 45.0
TOP_SPREAD = 12.0           # heights within this of each other are one top
GRAINS = (8.0, 32.0, 96.0)
SAMPLE = 4.0
SEED = 845
STRAIGHT = 8.0              # crest or foot cells within this of one line are one straight run
PROFILE_EVERY = 48.0
SLOPE_BANDS = (0, 10, 20, 30, 45, 60, 75, 90, 181)
DRAWN_FROM = 8192.0         # heights: the drawn rays start this far over the level line (under the sky dome)


# ---------------------------------------------------------------------------------------------------- the field
def triangles_of(piece):
    """A kit.Piece's triangles in the world: (n, 3, 3)."""
    pos = np.c_[piece.positions, np.ones(len(piece.positions))] @ piece.matrix.T
    return pos[:, :3][piece.triangles]


def field(tris, cell=CELL):
    """The highest drawn point over each cell of a grid from above: dict(lo (x, y), cell, H (rows, columns; nan where
    nothing is drawn), slope (degrees, read over SMOOTH; nan off the footprint), foot (bool))."""
    from scipy import ndimage
    tris = np.asarray(tris, float).reshape(-1, 3, 3)
    lo = tris[:, :, :2].reshape(-1, 2).min(0) - cell
    hi = tris[:, :, :2].reshape(-1, 2).max(0) + cell
    shape = (int(math.ceil((hi[1] - lo[1]) / cell)), int(math.ceil((hi[0] - lo[0]) / cell)))
    H = np.full(shape, np.nan)
    xs = lo[0] + (np.arange(shape[1]) + 0.5) * cell
    ys = lo[1] + (np.arange(shape[0]) + 0.5) * cell
    for a, b, c in tris:
        x0, x1 = min(a[0], b[0], c[0]), max(a[0], b[0], c[0])
        y0, y1 = min(a[1], b[1], c[1]), max(a[1], b[1], c[1])
        i0, i1 = np.searchsorted(xs, x0), np.searchsorted(xs, x1, 'right')
        j0, j1 = np.searchsorted(ys, y0), np.searchsorted(ys, y1, 'right')
        if i0 >= i1 or j0 >= j1:
            continue
        d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(d) < 1e-9:
            continue
        X, Y = np.meshgrid(xs[i0:i1], ys[j0:j1])
        u = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / d
        v = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / d
        w = 1 - u - v
        inside = (u >= -1e-9) & (v >= -1e-9) & (w >= -1e-9)
        z = u * a[2] + v * b[2] + w * c[2]
        block = H[j0:j1, i0:i1]
        better = inside & (np.isnan(block) | (z > block))
        block[better] = z[better]
    foot = np.isfinite(H)
    near = ndimage.distance_transform_edt(~foot, return_distances=False, return_indices=True)
    full = np.where(foot, H, np.nan)[tuple(near)]
    smooth = ndimage.gaussian_filter(full, SMOOTH / cell / 2)
    gy, gx = np.gradient(smooth, cell)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    slope[~foot] = np.nan
    return dict(lo=lo, cell=cell, H=H, slope=slope, foot=foot)


def tops(f, least_tiles=0.5):
    """The field's tops: [dict(tiles (its area in tiles), height (median), spread (5th to 95th percentile), sd, mask)],
    highest first."""
    from scipy import ndimage
    flat = f['foot'] & (f['slope'] < LEVEL_DEG)
    labels, n = ndimage.label(flat)
    out = []
    cell_tiles = (f['cell'] / TILE) ** 2
    for k in range(1, n + 1):
        mask = labels == k
        hs = f['H'][mask]
        # (a terrace a rock breaks is one top: heights within TOP_SPREAD of the area's median)
        med = float(np.median(hs))
        keep = mask & (np.abs(f['H'] - med) <= TOP_SPREAD)
        if keep.sum() * cell_tiles < least_tiles:
            continue
        hk = f['H'][keep]
        out.append(dict(tiles=round(float(keep.sum() * cell_tiles), 2), height=round(float(np.median(hk)), 2),
                        spread=[round(float(np.percentile(hk, 5)), 2), round(float(np.percentile(hk, 95)), 2)],
                        sd=round(float(hk.std()), 2), mask=keep))
    out.sort(key=lambda t: -t['height'])
    return out


def main_top(f, ts):
    big = [t for t in ts if t['tiles'] >= 2.0]
    return big[0] if big else (ts[0] if ts else None)


def _edge_cells(mask):
    from scipy import ndimage
    return mask & ~ndimage.binary_erosion(mask)


def profiles(f, top):
    """The faces below a top's edge: [dict(at (x, y), lip (the drop 16 out), run (10% to 90% of its drop), slope (mean
    over that run, degrees), halfway (where between them half the drop is reached, 0 to 1), drop)], and a summary."""
    from scipy import ndimage
    H, cell, lo = f['H'], f['cell'], f['lo']
    edge = _edge_cells(top['mask'])
    js, iz = np.nonzero(edge)
    if not len(js):
        return [], {}
    pts = np.c_[lo[0] + (iz + 0.5) * cell, lo[1] + (js + 0.5) * cell]
    # outward: away from the top's middle cells, by the distance from the top
    dist = ndimage.distance_transform_edt(~top['mask'])
    gy, gx = np.gradient(dist)
    order = np.argsort(np.arctan2(pts[:, 1] - pts[:, 1].mean(), pts[:, 0] - pts[:, 0].mean()))
    picked, last = [], None
    for k in order:
        if last is None or math.dist(pts[k], pts[last]) >= PROFILE_EVERY:
            picked.append(k)
            last = k
    out = []
    for k in picked:
        j, i = js[k], iz[k]
        d = np.array([gx[j, i], gy[j, i]])
        if np.linalg.norm(d) < 1e-9:
            continue
        d /= np.linalg.norm(d)
        z0 = H[j, i]
        samples = []
        for s in np.arange(0, 512, SAMPLE):
            x, y = pts[k] + d * s
            ii, jj = int((x - lo[0]) // cell), int((y - lo[1]) // cell)
            if not (0 <= jj < H.shape[0] and 0 <= ii < H.shape[1]) or not np.isfinite(H[jj, ii]):
                break
            z = H[jj, ii]
            if samples and z > samples[-1][1] + 2.0:
                break                                   # (it climbs again: another top)
            samples.append((s, z))
        if len(samples) < 4:
            continue
        drops = np.array([z0 - z for _, z in samples])
        whole = drops.max()
        if whole < 16:
            continue
        runs = np.array([s for s, _ in samples])

        def at(share):
            return float(np.interp(share * whole, np.maximum.accumulate(drops), runs))
        r10, r50, r90 = at(0.1), at(0.5), at(0.9)
        lip = float(np.interp(16.0, runs, drops))
        out.append(dict(at=[round(float(v), 1) for v in pts[k]], drop=round(float(whole), 1), lip=round(lip, 2),
                        run=round(r90 - r10, 1), slope=round(math.degrees(math.atan2(0.8 * whole, max(r90 - r10, 1e-6))), 1),
                        halfway=round((r50 - r10) / max(r90 - r10, 1e-6), 2)))
    summary = {}
    for key in ('drop', 'lip', 'run', 'slope', 'halfway'):
        vals = [p[key] for p in out]
        if vals:
            summary[key] = dict(median=round(float(np.median(vals)), 2), p10=round(float(np.percentile(vals, 10)), 2),
                                p90=round(float(np.percentile(vals, 90)), 2))
    return out, summary


def roughness(tris, seed=SEED, spacing=SAMPLE, cap=60000):
    """{tops | faces: {grain: rms}}: the distance to the plane fitted within each grain, at seeded points spread over
    the triangles by area (tops: faces under LEVEL_DEG; faces: over FLOOR_DEG)."""
    from scipy.spatial import cKDTree
    tris = np.asarray(tris, float).reshape(-1, 3, 3)
    cross = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    area = np.linalg.norm(cross, axis=1) / 2
    keep = area > 1e-9
    tris, cross, area = tris[keep], cross[keep], area[keep]
    if not len(tris):
        return dict(tops=None, faces=None)
    nz = cross[:, 2] / np.maximum(2 * area, 1e-12)
    rng = np.random.default_rng(seed)
    n = int(min(cap, max(1000, area.sum() / spacing ** 2)))
    pick = rng.choice(len(tris), size=n, p=area / area.sum())
    r1, r2 = rng.random(n), rng.random(n)
    s = np.sqrt(r1)
    pts = ((1 - s)[:, None] * tris[pick, 0] + (s * (1 - r2))[:, None] * tris[pick, 1]
           + (s * r2)[:, None] * tris[pick, 2])
    pnz = nz[pick]
    tree = cKDTree(pts)
    out = {}
    for name, sel in (('tops', pnz >= math.cos(math.radians(LEVEL_DEG))),
                      ('faces', np.abs(pnz) <= math.cos(math.radians(FLOOR_DEG)))):
        idx = np.nonzero(sel)[0]
        if len(idx) < 50:
            out[name] = None
            continue
        centres = rng.choice(idx, size=min(1500, len(idx)), replace=False)
        rec = {}
        for grain in GRAINS:
            devs = []
            for k, near in zip(centres, tree.query_ball_point(pts[centres], grain)):
                if len(near) < 6:
                    continue
                q = pts[near]
                cen = q.mean(0)
                _, _, vt = np.linalg.svd(q - cen, full_matrices=False)
                devs.append(abs(float((pts[k] - cen) @ vt[2])))
            rec['%g' % grain] = round(float(np.sqrt(np.mean(np.square(devs)))), 2) if devs else None
        out[name] = rec
    return out


def slopes(tris):
    """The drawn area's share in each band of slope (degrees; over 90 faces down). A ground faces up on the whole: a
    mesh whose faces, by area, look down is wound the other way (UE3's front faces, as kit.Piece reads them) and is
    turned round first."""
    tris = np.asarray(tris, float).reshape(-1, 3, 3)
    cross = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    if cross[:, 2].sum() < 0:
        cross = -cross
    area = np.linalg.norm(cross, axis=1) / 2
    deg = np.degrees(np.arccos(np.clip(cross[:, 2] / np.maximum(2 * area, 1e-12), -1, 1)))
    total = area.sum() or 1.0
    return {'%d-%d' % (a, b) if b <= 90 else 'overhang': round(float(area[(deg >= a) & (deg < b)].sum() / total), 3)
            for a, b in zip(SLOPE_BANDS, SLOPE_BANDS[1:])}


def longest_straight(points, tolerance=STRAIGHT, gap=16.0):
    """The longest run of `points` (n, 2: a crest's or foot's cells, in order round it) that stays within `tolerance`
    of one line with no gap over `gap`: its length."""
    pts = np.asarray(points, float).reshape(-1, 2)
    n = len(pts)
    if n < 2:
        return 0.0
    best = 0.0
    k = 0
    while k < n - 1:
        j = k + 1
        while j < n and np.linalg.norm(pts[j] - pts[j - 1]) <= gap:
            a, b = pts[k], pts[j]
            d = b - a
            ll = np.linalg.norm(d)
            if ll > 1e-9:
                seg = pts[k:j + 1] - a
                off = np.abs(seg[:, 0] * d[1] - seg[:, 1] * d[0]) / ll
                if off.max() > tolerance:
                    break
            j += 1
        best = max(best, float(np.linalg.norm(pts[j - 1] - pts[k])))
        k = max(k + 1, j - 1)
    return best


def ring_of(mask, f):
    """A mask's edge cells as world points in order round it (by angle about its middle)."""
    js, iz = np.nonzero(_edge_cells(mask))
    if not len(js):
        return np.zeros((0, 2))
    pts = np.c_[f['lo'][0] + (iz + 0.5) * f['cell'], f['lo'][1] + (js + 0.5) * f['cell']]
    c = pts.mean(0)
    return pts[np.argsort(np.arctan2(pts[:, 1] - c[1], pts[:, 0] - c[0]))]


def measure(tris, line=None):
    """A ground's drawn triangles (n, 3, 3), in the world, read as ground: dict(size, tops (their heights, over the
    level line `line` as levels and the rest when given), main (the main top), faces (profiles' summary), roughness,
    straight (the longest straight run of the main top's crest and of the footprint's edge), slopes)."""
    tris = np.asarray(tris, float).reshape(-1, 3, 3)
    f = field(tris)
    ts = tops(f)
    main = main_top(f, ts)
    out = dict(size=[round(float(v), 1) for v in np.ptp(tris.reshape(-1, 3), axis=0)], triangles=int(len(tris)))
    out['tops'] = [dict({k: v for k, v in t.items() if k != 'mask'},
                        **({'levels': _levels(t['height'], line)} if line is not None else {})) for t in ts]
    out['main'] = None if main is None else dict({k: v for k, v in main.items() if k != 'mask'},
                                                 **({'levels': _levels(main['height'], line)} if line is not None else {}))
    if main is not None:
        _, out['faces'] = profiles(f, main)
        out['straight'] = dict(crest=round(longest_straight(ring_of(main['mask'], f)), 1),
                               foot=round(longest_straight(ring_of(f['foot'], f)), 1))
    else:
        out['faces'], out['straight'] = {}, {}
    out['roughness'] = roughness(tris)
    out['slopes'] = slopes(tris)
    return out


def _levels(height, line):
    k = round((height - line) / LEVEL)
    return dict(levels=int(k), off=round(height - line - k * LEVEL, 2))


# ---------------------------------------------------------------------------------------------------- the map's ground
def level_line(p, tiles=None):
    """Where a map's levels lie: dict(corner (its tile grid's corner height, the game's level 0), ground (its
    commonest floor height on the bottom level), line (ground, the height tops are whole levels over), off (ground
    over the corner, less whole levels)). A map's levels can start a little off a whole 64 over its corner (A7: the
    ground 1 over it on most maps, 17 on DLC2_3_Furies), so the line is read, not assumed."""
    import tile_links
    m = tiles if tiles is not None else tile_links.Map(p)
    cz = float(m.corner[2])
    zs = [rec['loc'][2] for t, rec in m.floor.items() if t[2] == 0]
    if not zs:
        return dict(corner=cz, ground=cz, line=cz, off=0.0)
    vals, counts = np.unique(np.round(zs), return_counts=True)
    ground = float(vals[np.argmax(counts)])
    return dict(corner=cz, ground=ground, line=ground, off=round((ground - cz) % LEVEL, 2))


def heights(p, box, step=32.0, drawn=True, world=None, scene=None):
    """The map's ground under `box` ([x0, x1, y0, y1], world) on a grid `step` apart: rays straight down from over
    everything against its collision (tile_world.World: what the battle stands on) and, with `drawn`, from DRAWN_FROM
    over its level line against its drawn triangles (geometry.read_scene: what is seen; from higher they met the sky
    dome). dict(x0, y0, step, columns, rows, collision [row][column]
    (None where nothing), drawn, line (level_line))."""
    import tile_world
    x0, x1, y0, y1 = (float(v) for v in box)
    cols = int(math.floor((x1 - x0) / step)) + 1
    rows = int(math.floor((y1 - y0) / step)) + 1
    w = world if world is not None else tile_world.World(p)
    top, bottom = 1.0e5, -1.0e5
    col = []
    for j in range(rows):
        row = []
        for i in range(cols):
            x, y = x0 + i * step, y0 + j * step
            hit = w.trace((x, y, top), (x, y, bottom), kind='engine')
            row.append(None if hit is None else round(float(hit['location'][2]), 2))
        col.append(row)
    out = dict(x0=x0, y0=y0, step=step, columns=cols, rows=rows, collision=col, line=level_line(p))
    if drawn:
        import geometry
        sc = scene if scene is not None else geometry.read_scene(p)
        # (the drawn rays start under the sky: from over everything they met the sky dome's inside first)
        start = out['line']['line'] + DRAWN_FROM
        origins = np.array([[x0 + i * step, y0 + j * step, start] for j in range(rows) for i in range(cols)], float)
        got = sc.rays().hit(origins, np.tile([0.0, 0.0, -1.0], (len(origins), 1)), far=start - bottom)
        z = np.where(got['triangle'] >= 0, start - got['distance'], np.nan)
        out['drawn'] = [[None if not np.isfinite(z[j * cols + i]) else round(float(z[j * cols + i]), 2)
                         for i in range(cols)] for j in range(rows)]
    return out


def height_at(h, x, y, which='collision'):
    """The map's ground at (x, y) from heights (the nearest grid point's), or None."""
    i = int(round((x - h['x0']) / h['step']))
    j = int(round((y - h['y0']) / h['step']))
    if not (0 <= i < h['columns'] and 0 <= j < h['rows']):
        return None
    return h[which][j][i]


# ---------------------------------------------------------------------------------------------------- a game piece
def land(piece, p=None, line=None):
    """A game piece of ground (a kit.Piece) read as ground: measure() of its triangles, with its map's level line when
    `p` (the open package it was read from) is given or `line` is, and, read from the install, its collision against
    its drawn top under the tile middles over its standable ground (gap: drawn less collision)."""
    tris = triangles_of(piece)
    ll = line
    if ll is None and p is not None:
        ll = level_line(p)['line']
    out = dict(piece=piece.name, mesh=piece.mesh, map=(piece.source or {}).get('map'), line=ll,
               **measure(tris, ll))
    if p is not None:
        try:
            out['collision'] = _collision_gap(p, piece, tris)
        except Exception as error:  # noqa: BLE001  a piece whose collision does not read says why
            out['collision'] = dict(error=str(error))
    return out


def _collision_gap(p, piece, tris):
    import tile_links
    import tile_world
    w = tile_world.World(p)
    m = tile_links.Map(p)
    lo, hi = tris.reshape(-1, 3).min(0), tris.reshape(-1, 3).max(0)
    f = field(tris)
    gaps = []
    a, b = m.at(lo), m.at(hi)
    for i in range(a[0], b[0] + 1):
        for j in range(a[1], b[1] + 1):
            x, y = m.corner[0] + TILE * i + TILE / 2, m.corner[1] + TILE * j + TILE / 2
            ii, jj = int((x - f['lo'][0]) // f['cell']), int((y - f['lo'][1]) // f['cell'])
            if not (0 <= jj < f['H'].shape[0] and 0 <= ii < f['H'].shape[1]) or not np.isfinite(f['H'][jj, ii]):
                continue
            if f['slope'][jj, ii] >= FLOOR_DEG:
                continue
            z = f['H'][jj, ii]
            hit = w.trace((x, y, z + 64), (x, y, z - 64), kind='engine')
            if hit is not None:
                gaps.append(float(z - hit['location'][2]))
    if not gaps:
        return dict(tiles=0)
    g = np.abs(gaps)
    return dict(tiles=len(gaps), median=round(float(np.median(gaps)), 2), p90=round(float(np.percentile(g, 90)), 2),
                over4=round(float((g > 4).mean()), 3))


# ---------------------------------------------------------------------------------------------------- command line
def map_package(name):
    """A map's package: a .upk file given by its path (a built map), else the install's map of that name."""
    if name.lower().endswith('.upk') and Path(name).is_file():
        return Path(name)
    return kit.install_map(name)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='what', required=True)
    h = sub.add_parser('heights', help="the map's ground under a box, by rays")
    h.add_argument('map')
    h.add_argument('box', nargs=4, type=float, metavar=('X0', 'X1', 'Y0', 'Y1'))
    h.add_argument('--step', type=float, default=32.0)
    h.add_argument('--no-drawn', action='store_true', help='rays against collision only')
    g = sub.add_parser('land', help='a piece of the game\'s ground read as ground')
    g.add_argument('map')
    g.add_argument('actor')
    g.add_argument('--cache', action='store_true', help="the cache's newest export, not the install's map")
    for s in (h, g):
        s.add_argument('--out', type=Path, help='write the JSON here, not to the screen')
    args = ap.parse_args(argv)
    from package import Package
    if args.what == 'heights':
        result = heights(Package(map_package(args.map)), args.box, args.step, drawn=not args.no_drawn)
    elif args.cache:
        import settings
        result = land(kit.read_cache(kit.cache_generation(settings.load_settings()['cache'], args.map), args.actor))
    else:
        p = Package(kit.install_map(args.map))
        result = land(kit.read_install(p, args.actor), p)
    text = json.dumps(result, indent=1)
    if args.out:
        args.out.write_text(text + '\n', encoding='utf-8', newline='\n')
    else:
        print(text)


if __name__ == '__main__':
    main()
