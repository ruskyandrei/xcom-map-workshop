"""Read-only audit A7 of the made shells plan (private/plans/todo/made-shells-plan.md, sections 2, 6.8, 7.2 and 9): the
game's high ground read as shapes, the plan's `land` reader run by hand. Nothing in the game: it reads the install's
base map packages (the pieces, their collision, the map's baked tiles) and writes one JSON file.

The pieces (by their mesh's name; `FAMILIES`): RockPlateaus.Meshes.RockPlateau_Piece01 to 10 (plateau), their mud
(MudPlateaus.Meshes.RockPlateauMud_PieceNN) and stone (StoneyPlateaus.Meshes.StoneyPlateau_PieceNN) twins, the tall
pieces (RockPlateau_TallPieceNN and the mud ones), rockBlockingPlateform1 to 3 (blocking) and BranchRamp_A, B and C
(ramp), wherever a base map's persistent level lists an actor whose static mesh component draws one.

Each mesh is read once (tools/viewer/mesh.py read_mesh, LOD 0) at each scale it is placed at, in its own frame:

  size, tops   a top-down height field of the drawn triangles on an 8-unit grid (`CELL`); its slope from the field
               smoothed over 24 units; tops are the connected areas of it under 10 degrees (`LEVEL_DEG`), those whose
               heights lie within 12 of each other one top (a terrace a rock breaks is one level), at least half a
               tile large, each with its area in tiles, its height (median) and spread (5th to 95th percentile, the
               standard deviation) and the share of its cells whose own face reads over 10 degrees; the main top is
               the highest at least two tiles large
  slopes       the drawn area by face slope (from each triangle's normal; over 90 is an overhang)
  profiles     the faces below every top's edge, at points along it about 48 apart: the field sampled outward every 4
               units to the piece's foot (its footprint's edge) or to a lower top (a terrace), and left out where it
               climbs; for each, the drop 8 and 16 units out (the crest's lip), the run to a drop of 32, 64 and 128 and
               to 10%, 50% and 90% of its whole drop, the mean slope over the middle 80% of the drop, where between
               its 10% and 90% points it is half down (`halfway`: over a half, it falls faster near its foot), the
               steepest 16 units, its drop in half levels; summarised as medians and 10th/90th percentiles, with the
               share of profiles that are cliffs (mean slope 60 or more) and banks (under 45). A field from above can't
               see under an overhang (the slopes table gives its area)
  ramp         (the ramp family) its walkable cells (smoothed slope under 45 degrees, 8 or more over its bottom):
               their main axis, the grade along it (a line fitted to height against the axis: rise per run, degrees),
               its length and its clear width across (5th to 95th percentile across the axis in its middle half)
  straight     the longest straight run of the main top's crest and of the footprint's edge (`longest_straight`: edge
               cells within 8 units of one line with no gap over 16), and each outline's length (its edge count
               times the cell times pi / 4)
  roughness    the surface sampled every 4 units by area; at 1,500 seeded points of the tops (normal under 10
               degrees) and of the faces (over 45), the distance to the plane fitted to the samples within 8, 32 and
               96 units (`GRAINS`): its root mean square and 90th percentile; the mesh's median edge length beside it
  mapping      UV channel 0 per slot: world units per UV unit (the singular values of each triangle's UV-to-world map:
               the scale, their geometric mean, and the stretch, their ratio) on tops and on steep faces; the share of
               the area mapped planar from above (each triangle's UV as an affine map of its x and y within 10% of
               the slot's median map), in all, on tops and on steep faces, and as a box (the same on the plane its
               normal faces most); with neither over 80% in all, the UVs are modelled
  collision    its BodySetup's convex and box elements (tools/bake/tile_world.py MeshCollision) and the mesh's
               UseSimpleBoxCollision and UseSimpleLineCollision; the elements' top surface on the same grid against
               the drawn one: the share of the drawn footprint with collision under it, and on standable cells (drawn
               slope under 45) the gap drawn minus collision (median, 90th percentile of its size, share over 4 units)

Each placing (an actor and its component), in the world:

  where        map, actor, class, mesh, scale, turn (yaw; a placing tilted more than a degree is marked and its tile
               reads skipped), the materials its slots draw
  flags        tools/viewer/piece_flags.py resolve and roles (walking, cover, sight, floor, mouse), the raw settings
               (bCanStepUpOn, bPathColliding, bIgnoreForCover, ...), and whether it collides
  levels       its tops' heights over the map's tile corner (the game's WorldBounds.Min z: levels are 64 apart from
               it) as levels and the remainder, and over the ground at its foot (the highest baked floor under its
               top's height less 32 in the tile columns within 144 units outside its footprint: median and spread)
  tiles        from the map's bake (tools/bake/tile_links.py Map): the share of its tile columns inside the map's tile
               grid (pieces outside it are scenery), the floor tiles that name it as their floor, the share sloped
               (bit 0x4000) and with cover bits, their floors' slopes; under every tile middle over its standable drawn
               top, the drawn height, its collision's top and the baked floor: drawn minus collision and floor minus
               collision (median, 90th percentile of the size, share over 4)
  links        the baked links into its top tiles from tiles 24 or more lower that are not its own, by traversal type
               (with the rise each climbs: least, median, most) and by what they come from (a ramp piece, another
               high-ground piece, anything else)
  paint        its vertex colours (the component's painted override, else the mesh's colour stream, else none: white)
               by vertex slope (area-weighted face normals), per slot's material: area, mean RGBA and the share over
               half per channel in each slope band, and a sparse histogram (colours to eighths) the paint audit reads
  dressing     every other listed piece within 192 of its footprint, by where it stands: on the crest (on the main
               top within 96 of its edge), on the top, on a face, at the foot (outside the footprint within 128, under
               the top less 32); counted by kind (patch, rubble, grass, bush, tree, rock, high ground, other; `DRESS`,
               by the mesh's name) with the mesh names, how far in from the crest and out from the foot each kind
               stands, and the spacing along the crest and the foot (the outline's length over the count)

The output: per map its level line (its tile corner's height, the commonest baked floor of its bottom level, over the
corner); per family the placings summarised (counts, classes, flags, levels, the tile reads, at every scale and at
scale 1 alone, links, dressing) with its meshes' shape numbers; per mesh and scale its measures; per material its paint
by slope; and each placing on one line (`compact`: its place, roles as letters, walking, cover, sight, floor, mouse,
capital for on, its top, grid share, floor tiles, the drawn-against-collision gap, links up, paint source, dressing
counts). What it cannot tell: the battle's own rebuild of the tiles (the bake is read, F-83's traces are not run
again), pieces in streamed levels, anything a texture's pixels say (the paint audit, made-shells-paint.py, reads the
shaders and textures). No game file is written.

  python -B research/evidence/made-shells-high-ground.py [--maps CLrgScout_DeepWoods ...] [--output <file.json>]
         [--verbose]
"""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import re
import struct
import sys
import time

import numpy as np
from scipy import ndimage
from scipy.spatial import ConvexHull, cKDTree
from scipy.spatial import QhullError

ROOT = Path(__file__).resolve().parents[2]
for folder in ('viewer', 'upk', 'lab', 'bake'):
    sys.path.insert(0, str(ROOT / 'tools' / folder))
import lightmap_texels  # noqa: E402
import material_programs  # noqa: E402
import native_copy  # noqa: E402
import piece_flags  # noqa: E402
import tile_links  # noqa: E402
import tile_world  # noqa: E402
from mesh import read_mesh  # noqa: E402
from package import Package, FormatError  # noqa: E402

FAMILIES = [
    ('blocking', re.compile(r'^rockBlockingPlateform\d+$')),
    ('tall', re.compile(r'^RockPlateau(?:Mud)?_TallPiece\d+$')),
    ('plateau-mud', re.compile(r'^RockPlateauMud_Piece\d+$')),
    ('plateau-stone', re.compile(r'^StoneyPlateau_Piece\d+$')),
    ('plateau', re.compile(r'^RockPlateau_Piece\d+$')),
    ('ramp', re.compile(r'^BranchRamp_[A-Z]$')),
]
DRESS = [
    ('patch', re.compile(r'plane|decal|skid|charring|scorch|puddle', re.I)),
    ('rubble', re.compile(r'rubble|debris|wreck', re.I)),
    ('grass', re.compile(r'grass|weed|reed|clover|flower|cattail', re.I)),
    ('bush', re.compile(r'bush|shrub|fern|hedge|foliage|ivy|vine|plant|leaves', re.I)),
    ('tree', re.compile(r'tree|pine|trunk|stump|log(?!o)|branch|bark|root|birch|oak|maple|splinter', re.I)),
    ('rock', re.compile(r'rock|boulder|stone|pebble|cliff|crag|gravel', re.I)),
]
CELL = 8.0              # the height field's cell
TILE, LEVEL = 96.0, 64.0
LEVEL_DEG = 10.0        # a floor gives cover under this (F-81)
FLOOR_DEG = 45.0        # a floor ends about here
SMOOTH = 24.0           # the slope of the field is read over this
GRAINS = (8.0, 32.0, 96.0)
SAMPLE = 4.0            # roughness samples' spacing
SEED = 845
SLOPE_BANDS = (0, 10, 20, 30, 45, 60, 75, 90, 181)
QUANT = 8               # the paint histogram's steps per channel
NEAR_PIECES = 192.0
CREST_BAND, FOOT_BAND = 96.0, 128.0
RING = 144.0            # the ground at the foot is read in tile columns this far out
GAP = 4.0               # P10's limit: collision and the drawn ground within this


def family_of(mesh_name):
    short = mesh_name.rsplit('.', 1)[-1]
    for fam, rx in FAMILIES:
        if rx.match(short):
            return fam
    return None


def dress_kind(mesh_name):
    if family_of(mesh_name):
        return 'high ground'
    short = mesh_name.rsplit('.', 1)[-1]
    package = mesh_name.split('.', 1)[0]
    for kind, rx in DRESS:
        if rx.search(short) or rx.search(package):
            return kind
    return 'other'


def pct(values, q):
    values = np.asarray(values, float)
    values = values[np.isfinite(values)]
    return round(float(np.percentile(values, q)), 1) if len(values) else None


def stats(values, size=False):
    """median, 10th and 90th percentile (of the size when `size`), count."""
    v = np.asarray(values, float)
    v = v[np.isfinite(v)]
    if not len(v):
        return None
    if size:
        a = np.abs(v)
        return dict(median=round(float(np.median(v)), 1), p90size=round(float(np.percentile(a, 90)), 1),
                    over4=round(float((a > GAP).mean()), 3), n=int(len(v)))
    return dict(median=round(float(np.median(v)), 1), p10=round(float(np.percentile(v, 10)), 1),
                p90=round(float(np.percentile(v, 90)), 1), n=int(len(v)))


# ---------------------------------------------------------------------------------------------------- geometry
def face_normals(pos, tris, mirrored=False):
    a, b, c = pos[tris[:, 0]], pos[tris[:, 1]], pos[tris[:, 2]]
    cross = np.cross(c - a, b - a)            # UE3's front: its corners clockwise (ground-audit.py)
    length = np.linalg.norm(cross, axis=1)
    n = cross / np.maximum(length, 1e-12)[:, None]
    return (-n if mirrored else n), length / 2


def slope_deg(nz):
    return np.degrees(np.arccos(np.clip(nz, -1.0, 1.0)))


def raster(pos, tris, cell, lo, shape):
    """A top-down z-buffer: the highest point of the triangles over each cell's middle (-inf none), the triangle."""
    ny, nx = shape
    z = np.full(shape, -np.inf)
    f = np.full(shape, -1, np.int64)
    a, b, c = pos[tris[:, 0]], pos[tris[:, 1]], pos[tris[:, 2]]
    d = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
    xs = np.stack([a[:, 0], b[:, 0], c[:, 0]], 1)
    ys = np.stack([a[:, 1], b[:, 1], c[:, 1]], 1)
    i0 = np.maximum(np.ceil((xs.min(1) - lo[0]) / cell - 0.5).astype(int), 0)
    i1 = np.minimum(np.floor((xs.max(1) - lo[0]) / cell - 0.5).astype(int), nx - 1)
    j0 = np.maximum(np.ceil((ys.min(1) - lo[1]) / cell - 0.5).astype(int), 0)
    j1 = np.minimum(np.floor((ys.max(1) - lo[1]) / cell - 0.5).astype(int), ny - 1)
    for k in np.nonzero((np.abs(d) > 1e-9) & (i1 >= i0) & (j1 >= j0))[0]:
        X, Y = np.meshgrid(lo[0] + (np.arange(i0[k], i1[k] + 1) + 0.5) * cell,
                           lo[1] + (np.arange(j0[k], j1[k] + 1) + 0.5) * cell)
        w1 = ((X - a[k, 0]) * (c[k, 1] - a[k, 1]) - (c[k, 0] - a[k, 0]) * (Y - a[k, 1])) / d[k]
        w2 = ((b[k, 0] - a[k, 0]) * (Y - a[k, 1]) - (X - a[k, 0]) * (b[k, 1] - a[k, 1])) / d[k]
        w0 = 1 - w1 - w2
        inside = (w0 >= -1e-7) & (w1 >= -1e-7) & (w2 >= -1e-7)
        zz = w0 * a[k, 2] + w1 * b[k, 2] + w2 * c[k, 2]
        sz = z[j0[k]:j1[k] + 1, i0[k]:i1[k] + 1]
        sf = f[j0[k]:j1[k] + 1, i0[k]:i1[k] + 1]
        better = inside & (zz > sz)
        sz[better] = zz[better]
        sf[better] = k
    return z, f


def hull_planes(verts):
    try:
        return ConvexHull(verts).equations
    except (QhullError, ValueError):
        return None


def hull_top(eqs, pts):
    """The top (and bottom) of a convex solid (its planes n.x + d <= 0) over each xy point; nan where it is not."""
    n, d = eqs[:, :3], eqs[:, 3]
    val = pts @ n[:, :2].T + d                 # (P, m)
    vertical = np.abs(n[:, 2]) < 1e-6
    ok = (val[:, vertical] <= 1e-3).all(1) if vertical.any() else np.ones(len(pts), bool)
    up, down = n[:, 2] > 1e-6, n[:, 2] < -1e-6
    top = (-val[:, up] / n[up, 2]).min(1) if up.any() else np.full(len(pts), np.inf)
    bottom = (-val[:, down] / n[down, 2]).max(1) if down.any() else np.full(len(pts), -np.inf)
    ok &= top >= bottom - 1e-3
    return np.where(ok, top, np.nan), np.where(ok, bottom, np.nan)


def collision_field(solids, matrix, lo, shape, cell):
    """The top of a mesh's collision elements (in the frame `matrix` takes them to) over a grid: -inf where none."""
    ny, nx = shape
    X, Y = np.meshgrid(lo[0] + (np.arange(nx) + 0.5) * cell, lo[1] + (np.arange(ny) + 0.5) * cell)
    pts = np.stack([X.ravel(), Y.ravel()], 1)
    best = np.full(len(pts), -np.inf)
    for verts, _faces, _edges, _box in solids:
        w = verts @ matrix[:3, :3].T + matrix[:3, 3]
        eqs = hull_planes(w)
        if eqs is None:
            continue
        lo_e, hi_e = w[:, :2].min(0), w[:, :2].max(0)
        sel = (pts[:, 0] >= lo_e[0]) & (pts[:, 0] <= hi_e[0]) & (pts[:, 1] >= lo_e[1]) & (pts[:, 1] <= hi_e[1])
        if not sel.any():
            continue
        top, _ = hull_top(eqs, pts[sel])
        cur = best[sel]
        best[sel] = np.where(np.isfinite(top) & (top > cur), top, cur)
    return best.reshape(shape)


def boundary(mask):
    """The mask's edge cells (in it, with a 4-neighbour out of it) and its outline's length in cells (pi / 4 of its
    cell edges between in and out)."""
    m = np.pad(mask, 1)
    inner = m[1:-1, 1:-1]
    out = (~m[:-2, 1:-1]) | (~m[2:, 1:-1]) | (~m[1:-1, :-2]) | (~m[1:-1, 2:])
    edges = (m[1:, :] != m[:-1, :]).sum() + (m[:, 1:] != m[:, :-1]).sum()
    return inner & out, float(edges) * math.pi / 4


def longest_straight(points, tol=8.0, gap=16.0, step=2.0):
    """The longest run of points lying within `tol` of one line with no gap along it over `gap`."""
    if len(points) < 2:
        return 0.0
    best = 0.0
    for ang in np.radians(np.arange(0.0, 180.0, step)):
        s = points @ np.array([math.cos(ang), math.sin(ang)])
        t = points @ np.array([-math.sin(ang), math.cos(ang)])
        for off in (0.0, tol):
            bins = np.floor((t + off) / (2 * tol))
            order = np.lexsort((s, bins))
            sb, bb = s[order], bins[order]
            brk = np.ones(len(sb), bool)
            brk[1:] = (bb[1:] != bb[:-1]) | (np.diff(sb) > gap)
            starts = np.nonzero(brk)[0]
            ends = np.r_[starts[1:] - 1, len(sb) - 1]
            if len(starts):
                best = max(best, float((sb[ends] - sb[starts]).max()))
    return round(best, 1)


def area_samples(pos, tris, normal, area, spacing, cap=90000, seed=SEED):
    """Points spread over the triangles by area (about one a spacing squared), with their triangle's normal z."""
    rng = np.random.default_rng(seed)
    total = area.sum()
    n = int(min(cap, max(1000, total / spacing ** 2)))
    pick = rng.choice(len(tris), size=n, p=area / total)
    r1, r2 = rng.random(n), rng.random(n)
    s = np.sqrt(r1)
    a, b, c = pos[tris[pick, 0]], pos[tris[pick, 1]], pos[tris[pick, 2]]
    pts = (1 - s)[:, None] * a + (s * (1 - r2))[:, None] * b + (s * r2)[:, None] * c
    return pts, normal[pick, 2]


def roughness(pts, nz, seed=SEED):
    """{tops | faces: {grain: dict(rms, p90, n)}}: distance to the plane fitted within each grain, at seeded points."""
    rng = np.random.default_rng(seed)
    tree = cKDTree(pts)
    out = {}
    for name, sel in (('tops', nz >= math.cos(math.radians(LEVEL_DEG))),
                      ('faces', nz <= math.cos(math.radians(FLOOR_DEG)))):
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
            devs = np.array(devs)
            rec['%g' % grain] = dict(rms=round(float(np.sqrt((devs ** 2).mean())), 2) if len(devs) else None,
                                     p90=round(float(np.percentile(devs, 90)), 2) if len(devs) else None,
                                     n=int(len(devs)))
        out[name] = rec
    return out


def uv_mapping(pos, uv, tris, normal, area):
    """How UV channel 0 lies on the triangles: scale and stretch on tops and steep faces, and the share of the area
    mapped planar from above and as a box."""
    p0, p1, p2 = pos[tris[:, 0]], pos[tris[:, 1]], pos[tris[:, 2]]
    t0, t1, t2 = uv[tris[:, 0]], uv[tris[:, 1]], uv[tris[:, 2]]
    E = np.stack([p1 - p0, p2 - p0], 2)                 # (t, 3, 2)
    T = np.stack([t1 - t0, t2 - t0], 2)                 # (t, 2, 2)
    det = T[:, 0, 0] * T[:, 1, 1] - T[:, 0, 1] * T[:, 1, 0]
    ok = (np.abs(det) > 1e-12) & (area > 1e-6)
    Tinv = np.zeros_like(T)
    Tinv[ok, 0, 0], Tinv[ok, 1, 1] = T[ok, 1, 1] / det[ok], T[ok, 0, 0] / det[ok]
    Tinv[ok, 0, 1], Tinv[ok, 1, 0] = -T[ok, 0, 1] / det[ok], -T[ok, 1, 0] / det[ok]
    J = np.einsum('tij,tjk->tik', E, Tinv)            # UV to world (t, 3, 2)
    sv = np.linalg.svd(J[ok], compute_uv=False)        # (n, 2) world units per UV unit
    scale = np.sqrt(sv[:, 0] * sv[:, 1])
    stretch = sv[:, 0] / np.maximum(sv[:, 1], 1e-9)
    slope = slope_deg(normal[ok, 2])
    w = area[ok]

    def wmed(v, sel):
        if not sel.any():
            return None
        order = np.argsort(v[sel])
        cw = np.cumsum(w[sel][order]) / w[sel].sum()
        return round(float(v[sel][order][min(np.searchsorted(cw, 0.5), len(order) - 1)]), 2)
    tops, steep = slope < LEVEL_DEG, slope > FLOOR_DEG

    def affine_near(groups):
        """Per triangle: whether its UV is the same affine map of its plane's two axes as its group's median."""
        near_all = np.zeros(len(tris), bool)
        for keep, (ia, ib) in groups:
            sel = np.nonzero(keep & ok)[0]
            if len(sel) < 3:
                continue
            P = np.stack([E[sel][:, ia, :], E[sel][:, ib, :]], 1)       # (n, 2, 2): plane axes by the two edges
            pdet = P[:, 0, 0] * P[:, 1, 1] - P[:, 0, 1] * P[:, 1, 0]
            fine = np.abs(pdet) > 1e-6 * np.maximum(area[sel], 1e-9)
            if fine.sum() < 3:
                continue
            Pinv = np.zeros_like(P)
            Pinv[fine, 0, 0], Pinv[fine, 1, 1] = P[fine, 1, 1] / pdet[fine], P[fine, 0, 0] / pdet[fine]
            Pinv[fine, 0, 1], Pinv[fine, 1, 0] = -P[fine, 0, 1] / pdet[fine], -P[fine, 1, 0] / pdet[fine]
            A = np.einsum('tij,tjk->tik', T[sel], Pinv)               # plane to UV (n, 2, 2)
            med = np.median(A[fine], axis=0)
            size = np.linalg.norm(med)
            near_all[sel] = fine & (np.linalg.norm(A - med, axis=(1, 2)) <= 0.1 * max(size, 1e-12))
        return near_all

    def share(near, sel):
        sel = sel & ok
        return round(float(area[near & sel].sum()) / max(float(area[sel].sum()), 1e-9), 3) if sel.any() else None
    every = np.ones(len(tris), bool)
    dom = np.argmax(np.abs(normal), 1)
    planar = affine_near([(every, (0, 1))])
    box = affine_near([(dom == 0, (1, 2)), (dom == 1, (0, 2)), (dom == 2, (0, 1))])
    tops_t = slope_deg(normal[:, 2]) < LEVEL_DEG
    steep_t = slope_deg(normal[:, 2]) > FLOOR_DEG
    p_all, b_all = share(planar, every), share(box, every)
    kind = 'planar from above' if p_all >= 0.8 else 'box' if b_all >= 0.8 else 'modelled'
    return dict(kind=kind, planarShare=p_all, planarTops=share(planar, tops_t), planarSteep=share(planar, steep_t),
                boxShare=b_all, boxSteep=share(box, steep_t),
                scaleTops=wmed(scale, tops), scaleSteep=wmed(scale, steep),
                stretchTops=wmed(stretch, tops), stretchSteep=wmed(stretch, steep),
                uvRange=[round(float(np.ptp(uv[:, 0])), 2), round(float(np.ptp(uv[:, 1])), 2)])


# ---------------------------------------------------------------------------------------------------- one mesh
class MeshShape:
    """A mesh's LOD 0 in its own frame at a scale: arrays, and the measures of its shape (`measure`)."""

    def __init__(self, p, mi, scale):
        m = read_mesh(p, mi)
        swap = [0, 2, 1]                        # read_mesh gives glTF order (x, z, y)
        self.name = p.name(mi)
        self.family = family_of(self.name)
        self.scale = tuple(round(v, 4) for v in scale)
        self.pos = np.array(m['positions'], float).reshape(-1, 3)[:, swap] * np.array(self.scale)
        self.tris = np.array(m['indices'], np.int64).reshape(-1, 3)
        self.mirrored = float(np.prod(np.sign(self.scale))) < 0
        self.normal, self.area = face_normals(self.pos, self.tris, self.mirrored)
        self.uvs = [np.array(u, float).reshape(-1, 2) for u in m['uvs']]
        self.colours = (np.round(np.array(m['colors'], float).reshape(-1, 4) * 255).astype(np.uint8)
                        if m['colors'] else None)
        self.slot = np.full(len(self.tris), -1)
        self.section_material = {}
        for s in m['sections']:
            self.slot[s['first'] // 3:(s['first'] + s['count']) // 3] = s['slot']
            self.section_material[s['slot']] = p.name(s['material']) if s['material'] else None
        self.lm_channel = p.effective(mi, 'LightMapCoordinateIndex', 1)
        self.collision = tile_world.MeshCollision(p, mi)
        # vertex normals and areas (area-weighted faces)
        vn = np.zeros_like(self.pos)
        va = np.zeros(len(self.pos))
        for k in range(3):
            np.add.at(vn, self.tris[:, k], self.normal * self.area[:, None])
            np.add.at(va, self.tris[:, k], self.area / 3)
        self.vnormal = vn / np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None]
        self.varea = va
        self.vslot = np.full(len(self.pos), -1)
        for k in range(3):
            self.vslot[self.tris[:, k]] = self.slot
        # the height field
        lo = self.pos[:, :2].min(0) - CELL
        hi = self.pos[:, :2].max(0) + CELL
        self.lo = lo
        self.shape = (int(math.ceil((hi[1] - lo[1]) / CELL)), int(math.ceil((hi[0] - lo[0]) / CELL)))
        self.H, self.F = raster(self.pos, self.tris, CELL, lo, self.shape)
        self.foot = np.isfinite(self.H)
        filled = np.where(self.foot, self.H, np.nan)
        # the slope over SMOOTH: the field smoothed (outside the footprint, its nearest height), then its gradient
        near_idx = ndimage.distance_transform_edt(~self.foot, return_distances=False, return_indices=True)
        full = filled[tuple(near_idx)]
        sm = ndimage.gaussian_filter(full, SMOOTH / CELL / 2)
        gy, gx = np.gradient(sm, CELL)
        self.slope = np.degrees(np.arctan(np.hypot(gx, gy)))
        self.slope[~self.foot] = np.nan
        self.measures = None

    def outside_at(self, local_xy):
        """How far local xy points lie outside the footprint (0 on it; inf beyond the padded grid)."""
        if not hasattr(self, '_outside'):
            self._pad = int(max(RING, FOOT_BAND) / CELL) + 2
            self._outside = ndimage.distance_transform_edt(~np.pad(self.foot, self._pad)) * CELL
        i = np.floor((local_xy[:, 0] - self.lo[0]) / CELL).astype(int) + self._pad
        j = np.floor((local_xy[:, 1] - self.lo[1]) / CELL).astype(int) + self._pad
        ok = (i >= 0) & (i < self._outside.shape[1]) & (j >= 0) & (j < self._outside.shape[0])
        out = np.full(len(local_xy), np.inf)
        out[ok] = self._outside[j[ok], i[ok]]
        return out

    def frame_cell(self, local_xy):
        """Grid indices (j, i) of local xy points, and whether each is on the grid."""
        i = np.floor((local_xy[:, 0] - self.lo[0]) / CELL).astype(int)
        j = np.floor((local_xy[:, 1] - self.lo[1]) / CELL).astype(int)
        ok = (i >= 0) & (i < self.shape[1]) & (j >= 0) & (j < self.shape[0])
        return j, i, ok

    def measure(self):
        if self.measures is not None:
            return self.measures
        pos, tris, normal, area = self.pos, self.tris, self.normal, self.area
        size = np.ptp(pos, 0)
        out = dict(mesh=self.name, family=self.family, scale=list(self.scale), vertices=len(pos), triangles=len(tris),
                   size=[round(float(v), 1) for v in size], zRange=[round(float(pos[:, 2].min()), 1),
                                                                    round(float(pos[:, 2].max()), 1)],
                   tilesAcross=[round(float(size[0] / TILE), 1), round(float(size[1] / TILE), 1)],
                   uvChannels=len(self.uvs), lightmapChannel=self.lm_channel,
                   colourStream=self.colours is not None,
                   slots={str(k): v for k, v in sorted(self.section_material.items())})
        edges = np.concatenate([np.linalg.norm(pos[tris[:, a]] - pos[tris[:, b]], axis=1)
                                for a, b in ((0, 1), (1, 2), (2, 0))])
        out['edgeLength'] = dict(median=round(float(np.median(edges)), 1), p10=round(float(np.percentile(edges, 10)), 1),
                                 p90=round(float(np.percentile(edges, 90)), 1))
        # slopes by area
        sl = slope_deg(normal[:, 2])
        total = float(area.sum())
        out['slopeArea'] = {('%d-%d' % (a, b) if b <= 90 else 'overhang'): round(float(area[(sl >= a) & (sl < b)].sum())
                                                                                   / total, 3)
                            for a, b in zip(SLOPE_BANDS[:-1], SLOPE_BANDS[1:])}
        out['footprintTiles'] = round(float(self.foot.sum()) * CELL * CELL / TILE ** 2, 1)
        out['tops'], top_mask = self._tops()
        out['profiles'] = self._profiles(top_mask) if self.top_masks else None
        if self.family == 'ramp':
            out['ramp'] = self._ramp()
        # straightness
        fb, flen = boundary(self.foot)
        out['footOutline'] = dict(length=round(flen * CELL, 1),
                                  longestStraight=longest_straight(self._cell_xy(fb)))
        if top_mask is not None:
            cb, clen = boundary(top_mask)
            # the crest: the main top's edge cells that face down (not where the top meets the grid's edge)
            out['crestOutline'] = dict(length=round(clen * CELL, 1),
                                       longestStraight=longest_straight(self._cell_xy(cb)))
            out['crestOutline']['straightShare'] = round(out['crestOutline']['longestStraight']
                                                         / max(out['crestOutline']['length'], 1e-9), 3)
        out['footOutline']['straightShare'] = round(out['footOutline']['longestStraight']
                                                    / max(out['footOutline']['length'], 1e-9), 3)
        # roughness
        pts, nz = area_samples(pos, tris, normal, area, SAMPLE)
        out['roughness'] = roughness(pts, nz)
        # mapping per slot
        out['mapping'] = {}
        if self.uvs:
            for slot in sorted(self.section_material):
                sel = self.slot == slot
                if sel.sum() >= 3:
                    out['mapping'][str(slot)] = uv_mapping(pos, self.uvs[0], tris[sel], normal[sel], area[sel])
        # collision
        mc = self.collision
        out['collision'] = dict(bodySetup=bool(mc.body_setup), elements=len(mc.solids),
                                convex=sum(1 for s in mc.solids if not s[3]), boxes=sum(1 for s in mc.solids if s[3]),
                                skipped=mc.skipped, simpleBox=mc.simple_box, simpleLine=mc.simple_line)
        if mc.solids:
            S = np.diag(self.scale + (1.0,))
            C = collision_field(mc.solids, S, self.lo, self.shape, CELL)
            self.C = C
            has = np.isfinite(C)
            out['collision']['footprintCovered'] = round(float((has & self.foot).sum()) / max(int(self.foot.sum()), 1), 3)
            out['collision']['outsideDrawn'] = round(float((has & ~self.foot).sum()) / max(int(has.sum()), 1), 3)
            both = self.foot & has
            gap = np.full(self.shape, np.nan)
            gap[both] = self.H[both] - C[both]
            out['collision']['standable'] = stats(gap[both & (self.slope < FLOOR_DEG)], size=True)
            out['collision']['level'] = stats(gap[both & (self.slope < LEVEL_DEG)], size=True)
            out['collision']['steep'] = stats(gap[both & (self.slope >= FLOOR_DEG)], size=True)
        else:
            self.C = np.full(self.shape, -np.inf)
        self.measures = out
        return out

    def _cell_xy(self, mask):
        j, i = np.nonzero(mask)
        return np.stack([self.lo[0] + (i + 0.5) * CELL, self.lo[1] + (j + 0.5) * CELL], 1)

    def _tops(self):
        """The level areas, gathered into tops by height: connected areas under 10 degrees whose heights lie within
        12 of each other's are one top (a terrace broken by a rock is still one level)."""
        level = self.foot & (self.slope < LEVEL_DEG)
        lab, n = ndimage.label(level, structure=np.ones((3, 3)))
        parts = []
        for k in range(1, n + 1):
            cells = lab == k
            if cells.sum() * CELL * CELL / TILE ** 2 >= 0.1:
                parts.append((float(np.median(self.H[cells])), k, int(cells.sum())))
        parts.sort()
        groups = []
        for z, k, size in parts:
            if groups and z - groups[-1]['zs'][-1] <= 12:
                groups[-1]['labels'].append(k)
                groups[-1]['zs'].append(z)
            else:
                groups.append(dict(labels=[k], zs=[z]))
        tops = []
        zmax = float(self.H[self.foot].max())
        self.top_masks = []
        for g in groups:
            cells = np.isin(lab, g['labels'])
            area_tiles = float(cells.sum()) * CELL * CELL / TILE ** 2
            if area_tiles < 0.5:
                continue
            z = self.H[cells]
            # the share of the top's cells whose own face reads over 10 degrees (rough within a level top)
            f = self.F[cells]
            raw = slope_deg(self.normal[f[f >= 0], 2])
            tops.append(dict(areaTiles=round(area_tiles, 1), z=round(float(np.median(z)), 1),
                             spread=[round(float(np.percentile(z, 5)), 1), round(float(np.percentile(z, 95)), 1)],
                             std=round(float(z.std()), 1), facesOver10=round(float((raw > LEVEL_DEG).mean()), 3),
                             belowMax=round(zmax - float(np.median(z)), 1), parts=len(g['labels'])))
            self.top_masks.append(cells)
        order = sorted(range(len(tops)), key=lambda q: -tops[q]['z'])
        tops = [tops[q] for q in order]
        self.top_masks = [self.top_masks[q] for q in order]
        # the main top: the highest at least two tiles large, else the largest
        main = next((q for q, t in enumerate(tops) if t['areaTiles'] >= 2), None)
        if main is None and tops:
            main = max(range(len(tops)), key=lambda q: tops[q]['areaTiles'])
        if main is not None:
            tops[main]['main'] = True
        self.top_mask = self.top_masks[main] if main is not None else None
        self.main_top = tops[main] if main is not None else None
        self.tops_found = tops
        return tops, self.top_mask

    def _profiles(self, top):
        """Sections of the faces down from every top's edge: each runs outward from an edge point to the piece's
        foot (its footprint's edge) or to a lower top (a terrace), and is left out where it climbs instead."""
        owner = np.full(self.shape, -1)
        for q, mask in enumerate(self.top_masks):
            owner[mask] = q
        profiles = []
        for q, mask in enumerate(self.top_masks):
            z_top = float(np.median(self.H[mask]))
            dist = ndimage.gaussian_filter(mask.astype(float), 1.5)
            gy, gx = np.gradient(dist)
            edge, _ = boundary(mask)
            j, i = np.nonzero(edge)
            keys = {}               # edge points about 48 apart
            for jj, ii in zip(j, i):
                keys.setdefault((int(jj * CELL // 48), int(ii * CELL // 48)), (jj, ii))
            for jj, ii in keys.values():
                d = np.array([-gx[jj, ii], -gy[jj, ii]])
                if np.linalg.norm(d) < 1e-6:
                    continue
                d /= np.linalg.norm(d)
                x0 = self.lo[0] + (ii + 0.5) * CELL
                y0 = self.lo[1] + (jj + 0.5) * CELL
                ds, hs, end = [], [], 'foot'
                for step in np.arange(0.0, 640.0, 4.0):
                    x, y = x0 + d[0] * step, y0 + d[1] * step
                    ci, cj = int((x - self.lo[0]) // CELL), int((y - self.lo[1]) // CELL)
                    if not (0 <= ci < self.shape[1] and 0 <= cj < self.shape[0]) or not self.foot[cj, ci]:
                        break
                    h = float(self.H[cj, ci])
                    if h > z_top + 8:
                        end = 'climbs'
                        break
                    o = owner[cj, ci]
                    ds.append(step)
                    hs.append(h)
                    if o >= 0 and o != q and h < z_top - 16:
                        end = 'terrace'
                        break
                if end == 'climbs' or len(ds) < 3:
                    continue
                ds, hs = np.array(ds), np.array(hs)
                low = int(np.argmin(hs))
                ds, drop = ds[:low + 1], z_top - hs[:low + 1]
                whole = float(drop[-1])
                if whole < 16:
                    continue
                rec = dict(drop=whole, run=float(ds[-1]), end=end, top=q)
                for v in (8, 16):
                    rec['at%d' % v] = float(drop[np.searchsorted(ds, v)]) if v <= ds[-1] else None
                for h in (32, 64, 128):
                    k = np.nonzero(drop >= h)[0]
                    rec['run%d' % h] = float(ds[k[0]]) if len(k) else None
                for share in (10, 50, 90):
                    k = np.nonzero(drop >= share / 100.0 * whole)[0]
                    rec['run%dpct' % share] = float(ds[k[0]])
                span = rec['run90pct'] - rec['run10pct']
                rec['meanSlope'] = math.degrees(math.atan(0.8 * whole / span)) if span > 0 else 90.0
                # where the face is steepest: the 50% point's place between the 10% and 90% points (under a half:
                # the face falls fastest near its top; over: near its foot)
                rec['halfway'] = (rec['run50pct'] - rec['run10pct']) / span if span > 0 else 0.5
                win = []
                for k in range(len(ds)):
                    k2 = np.searchsorted(ds, ds[k] + 16)
                    if k2 < len(ds):
                        win.append(math.degrees(math.atan((drop[k2] - drop[k]) / max(ds[k2] - ds[k], 1e-9))))
                rec['steepest16'] = max(win) if win else 90.0
                profiles.append(rec)
        if not profiles:
            return None
        main = [r for r in profiles if self.main_top is not None and r['top'] == self.tops_found.index(self.main_top)]
        out = dict(count=len(profiles), mainTop=len(main), ends=dict(Counter(r['end'] for r in profiles)))
        for key in ('drop', 'run', 'meanSlope', 'steepest16', 'halfway', 'run10pct', 'run50pct', 'run90pct',
                    'run32', 'run64', 'run128', 'at8', 'at16'):
            out[key] = stats([r[key] if r.get(key) is not None else np.nan for r in profiles])
        ms = np.array([r['meanSlope'] for r in profiles])
        out['cliffShare'] = round(float((ms >= 60).mean()), 3)
        out['bankShare'] = round(float((ms < 45).mean()), 3)
        out['meanSlopeHistogram'] = {('%d-%d' % (a, b)): round(float(((ms >= a) & (ms < b)).mean()), 3)
                                     for a, b in ((0, 30), (30, 45), (45, 60), (60, 75), (75, 91))}
        # the drop each profile makes, in levels: a face is one level, two, or a terrace's step
        out['dropLevels'] = dict(Counter(int(round(r['drop'] / LEVEL * 2)) / 2 for r in profiles).most_common(6))
        return out

    def _ramp(self):
        bottom = float(self.H[self.foot].min())
        walk = self.foot & (self.slope < FLOOR_DEG) & (self.H > bottom + 8)
        if walk.sum() < 10:
            return None
        xy = self._cell_xy(walk)
        z = self.H[walk]
        cen = xy.mean(0)
        _, _, vt = np.linalg.svd(xy - cen, full_matrices=False)
        axis = vt[0]
        s = (xy - cen) @ axis
        t = (xy - cen) @ np.array([-axis[1], axis[0]])
        a, b = np.polyfit(s, z, 1)
        if a < 0:
            a, s, t = -a, -s, -t
        lo_s, hi_s = np.percentile(s, 2), np.percentile(s, 98)
        mid = (s > lo_s + 0.25 * (hi_s - lo_s)) & (s < hi_s - 0.25 * (hi_s - lo_s))
        widths = []
        for k in np.arange(lo_s, hi_s, 16.0):
            band = mid & (s >= k) & (s < k + 16)
            if band.sum() >= 3:
                widths.append(float(np.percentile(t[band], 95) - np.percentile(t[band], 5)) + CELL)
        # the walking line: median height in 16-unit bins along the axis, and its steepest bin step
        line = []
        for k in np.arange(lo_s, hi_s, 16.0):
            band = (s >= k) & (s < k + 16)
            if band.sum():
                line.append((k, float(np.median(z[band]))))
        steps = [math.degrees(math.atan(abs(line[q + 1][1] - line[q][1]) / 16.0)) for q in range(len(line) - 1)]
        return dict(grade=round(float(a), 3), gradeDeg=round(math.degrees(math.atan(a)), 1),
                    length=round(float(hi_s - lo_s), 1), rise=round(float(a * (hi_s - lo_s)), 1),
                    width=round(float(np.median(widths)), 1) if widths else None,
                    widthTiles=round(float(np.median(widths)) / TILE, 2) if widths else None,
                    steepestBin=round(max(steps), 1) if steps else None,
                    topZ=round(float(z.max()), 1), walkTiles=round(float(walk.sum()) * CELL * CELL / TILE ** 2, 1))


# ---------------------------------------------------------------------------------------------------- one map
def components(p, actor):
    stack = list(p.children.get(actor, []))
    while stack:
        c = stack.pop()
        stack.extend(p.children.get(c, []))
        if p.cls(c) in ('StaticMeshComponent', 'XComMapEdMeshComponent') and (p.effective(c, 'StaticMesh', 0) or 0) > 0:
            yield c


def mesh_box(p, mi, matrix):
    ox, oy, oz, ex, ey, ez, _ = p.native(mi).unpack('7f')
    corners = np.array([[ox + sx * ex, oy + sy * ey, oz + sz * ez] for sx in (-1, 1) for sy in (-1, 1)
                        for sz in (-1, 1)]) @ matrix[:3, :3].T + matrix[:3, 3]
    return corners.min(0), corners.max(0)


def scale_of(m):
    return [float(np.linalg.norm(m[:3, k])) * (1 if k < 2 or np.linalg.det(m[:3, :3]) >= 0 else -1) for k in range(3)]


def yaw_tilt(m):
    """(yaw in degrees, tilt in degrees: how far the piece's own up leans from the world's)."""
    r = m[:3, :3] / np.maximum(np.linalg.norm(m[:3, :3], axis=0), 1e-12)
    yaw = math.degrees(math.atan2(r[1, 0], r[0, 0]))
    tilt = math.degrees(math.acos(max(-1.0, min(1.0, abs(r[2, 2])))))
    return round(yaw, 1), round(tilt, 2)


def paint_bins(colours, slope, varea):
    """{band: dict(area, mean [r, g, b, a], over half [r, g, b, a])} and the sparse histogram [[band, r, g, b, a,
    area], ...] (channels in eighths)."""
    bands = {}
    hist = Counter()
    c = colours.astype(float) / 255.0
    band_idx = np.digitize(slope, SLOPE_BANDS[1:-1])
    q = np.round(c * QUANT).astype(int)
    for k in range(len(SLOPE_BANDS) - 1):
        sel = band_idx == k
        if not sel.any():
            continue
        w = varea[sel]
        if w.sum() <= 0:
            continue
        a, b = SLOPE_BANDS[k], SLOPE_BANDS[k + 1]
        name = '%d-%d' % (a, b) if b <= 90 else 'overhang'
        bands[name] = dict(area=round(float(w.sum())),
                           mean=[round(float((c[sel, ch] * w).sum() / w.sum()), 3) for ch in range(4)],
                           overHalf=[round(float(w[c[sel, ch] >= 0.5].sum() / w.sum()), 3) for ch in range(4)])
        for row, ww in zip(q[sel], w):
            hist[(k,) + tuple(int(v) for v in row)] += float(ww)
    return bands, hist


class Audit:
    def __init__(self, verbose=False):
        self.shapes = {}                # (mesh name, scale) -> MeshShape
        self.placings = []
        self.paint = defaultdict(lambda: dict(bands=defaultdict(lambda: dict(area=0.0, sums=np.zeros(4),
                                                                            over=np.zeros(4))),
                                              hist=Counter(), placings=0, painted=0, stream=0, white=0,
                                              pieces=Counter(), maps=Counter()))
        self.errors = []
        self.maps_read = []
        self.map_info = {}
        self.verbose = verbose

    def shape(self, p, mi, scale):
        key = (p.name(mi), tuple(round(v, 3) for v in scale))
        if key not in self.shapes:
            self.shapes[key] = MeshShape(p, mi, scale)
            self.shapes[key].measure()
        return self.shapes[key]

    def run_map(self, name, path):
        t0 = time.time()
        p = Package(path)
        listed = [a for a in native_copy.level_actors(p) if a > 0]
        found = []
        others = []
        for a in listed:
            for c in components(p, a):
                mi = p.effective(c, 'StaticMesh', 0)
                if mi <= 0 or p.cls(mi) != 'StaticMesh':
                    continue
                try:
                    m = lightmap_texels.world_matrix(p, c)
                except (ValueError, KeyError, IndexError):
                    continue
                fam = family_of(p.name(mi))
                lo, hi = mesh_box(p, mi, m)
                others.append(dict(actor=a, mesh=p.name(mi), lo=lo, hi=hi, family=fam))
                if fam:
                    found.append((a, c, mi, m))
        if not found:
            return
        self.maps_read.append(name)
        try:
            tm = tile_links.Map(p)
        except (ValueError, KeyError, FormatError, struct.error) as err:
            tm = None
            self.errors.append('%s: tiles unread (%s)' % (name, err))
        columns = defaultdict(list)
        if tm is not None:
            for t, rec in tm.floor.items():
                columns[(t[0], t[1])].append((t[2], rec))
        ground_mode = None
        if tm is not None:
            z0 = [rec['loc'][2] for t, rec in tm.floor.items() if t[2] == 0]
            if z0:
                vals, counts = np.unique(np.round(np.array(z0) / 2) * 2, return_counts=True)
                ground_mode = float(vals[np.argmax(counts)])
        corner = tm.corner if tm is not None else None
        if tm is not None:
            # the map's level line: its tile corner's height, and its commonest floor on the bottom level over it
            self.map_info[name] = dict(cornerZ=round(float(corner[2]), 2), dims=list(tm.dims),
                                       groundMode=ground_mode,
                                       groundOverCorner=round(ground_mode - corner[2], 1) if ground_mode is not None
                                       else None, pieces=len(found))
        try:
            resolver = tile_world.Resolver(p)
        except ValueError:
            resolver = None
        families = {o['actor']: o['family'] for o in others if o['family']}
        for a, c, mi, m in found:
            try:
                rec = self.placing(p, name, a, c, mi, m, tm, columns, corner, ground_mode, others, families, resolver)
            except (ValueError, KeyError, IndexError, FormatError, struct.error) as err:
                self.errors.append('%s %s: %s: %s' % (name, p.name(a), type(err).__name__, err))
                continue
            self.placings.append(rec)
        if self.verbose:
            print('%-28s %5.1fs  %3d pieces, %d meshes so far' % (name, time.time() - t0, len(found), len(self.shapes)),
                  flush=True)

    def placing(self, p, map_name, a, c, mi, m, tm, columns, corner, ground_mode, others, families, resolver):
        scale = scale_of(m)
        shape = self.shape(p, mi, scale)
        meas = shape.measure()
        yaw, tilt = yaw_tilt(m)
        overrides = p.refs(p.effective(c, 'Materials')) if p.effective(c, 'Materials') else []
        slot_mats = {}
        for slot, base in shape.section_material.items():
            ref = overrides[slot] if slot < len(overrides) and overrides[slot] else 0
            slot_mats[slot] = p.name(ref) if ref else base
        rec = dict(map=map_name, actor=p.name(a).split('.')[-1], cls=p.cls(a), mesh=shape.name, family=shape.family,
                   location=[round(float(v), 1) for v in m[:3, 3]], yaw=yaw, tilt=tilt,
                   scale=[round(v, 3) for v in scale], materials={str(k): v for k, v in sorted(slot_mats.items())})
        # flags
        res = piece_flags.resolve(p, a)
        collides = piece_flags.collides(p, a)
        rec['flags'] = dict(raw=res['raw'], roles={k: v['state'] for k, v in piece_flags.roles(
            res['cls'], res['raw'], dict(collides=collides, bodySetup=bool(shape.collision.body_setup))).items()},
            collides=collides)
        if resolver is not None:
            rec['flags']['component'] = {k: resolver.value(c, k, None) for k in
                                         ('CollideActors', 'BlockActors', 'BlockZeroExtent', 'BlockNonZeroExtent',
                                          'BlockRigidBody')}
            rec['flags']['actor'] = {k: resolver.value(a, k, None) for k in
                                     ('bCollideActors', 'bBlockActors', 'bWorldGeometry', 'bCanClimbOnto',
                                      'bCanClimbOver', 'bUseRigidBodyCollisionForCover', 'CoverForceFlag',
                                      'CoverIgnoreFlag')}
        # the world frame of the local grid (no tilt: a column of the world is a column of the mesh)
        R = m[:3, :3] / np.array(shape.scale)[None, :]
        inv_r = np.linalg.inv(R)
        tz = m[2, 3]

        def to_local(xy):
            d = np.c_[xy - m[:2, 3], np.zeros(len(xy))]
            return (d @ inv_r.T)[:, :2]
        # tops over the level line and the ground at the foot
        tops = []
        for t in meas['tops']:
            tops.append(dict(areaTiles=t['areaTiles'], z=round(float(t['z'] + tz), 1), main=t.get('main', False)))
        top_z = max((t['z'] for t in tops if t['main']), default=None)
        if top_z is None:
            top_z = float(shape.H[shape.foot].max() + tz)
        rec['topZ'] = round(top_z, 1)
        if corner is not None:
            for t in tops:
                over = t['z'] - corner[2]
                t['overCorner'] = round(over, 1)
                t['levels'] = round(over / LEVEL, 2)
                t['remainder'] = round(over - LEVEL * round(over / LEVEL), 1)
        rec['tops'] = tops
        rec['groundMode'] = ground_mode
        if tm is not None and tilt <= 1.0:
            lo, hi = mesh_box(p, mi, m)
            tx0 = int(math.floor((lo[0] - RING - corner[0]) / TILE))
            tx1 = int(math.floor((hi[0] + RING - corner[0]) / TILE))
            ty0 = int(math.floor((lo[1] - RING - corner[1]) / TILE))
            ty1 = int(math.floor((hi[1] + RING - corner[1]) / TILE))
            cols = [(x, y) for x in range(tx0, tx1 + 1) for y in range(ty0, ty1 + 1)]
            mids = np.array([[corner[0] + TILE * x + TILE / 2, corner[1] + TILE * y + TILE / 2] for x, y in cols])
            loc = to_local(mids)
            j, i, ok = shape.frame_cell(loc)
            away = shape.outside_at(loc)
            ring, under = [], []
            for k, col in enumerate(cols):
                if ok[k] and shape.foot[j[k], i[k]]:
                    under.append((col, j[k], i[k]))
                elif 0 < away[k] <= RING:
                    ring.append(col)
            grounds = []
            for col in ring:
                below = [rec_f['loc'][2] for _, rec_f in columns.get(col, ()) if rec_f['loc'][2] < top_z - 32]
                if below:
                    grounds.append(max(below))
            if grounds:
                g = float(np.median(grounds))
                rec['ground'] = dict(median=round(g, 1), p10=pct(grounds, 10), p90=pct(grounds, 90), columns=len(grounds))
                rec['topOverGround'] = round(top_z - g, 1)
                rec['levelsOverGround'] = round((top_z - g) / LEVEL, 2)
            # under each tile middle over the drawn piece: drawn, collision, the baked floor
            drawn_c, floor_c, n_stand, n_level = [], [], 0, 0
            for col, jj, ii in under:
                if not (shape.slope[jj, ii] < FLOOR_DEG):
                    continue
                n_stand += 1
                zd = float(shape.H[jj, ii] + tz)
                zc = float(shape.C[jj, ii] + tz) if np.isfinite(shape.C[jj, ii]) else np.nan
                if np.isfinite(zc):
                    drawn_c.append(zd - zc)
                fl = [rec_f for _, rec_f in columns.get(col, ()) if rec_f['actor'] == a]
                if fl:
                    zf = min(fl, key=lambda r: abs(r['loc'][2] - zd))['loc'][2]
                    if np.isfinite(zc):
                        floor_c.append(zf - zc)
                if shape.slope[jj, ii] < LEVEL_DEG:
                    n_level += 1
            in_grid = sum(1 for col, _, _ in under if 0 <= col[0] < tm.dims[0] and 0 <= col[1] < tm.dims[1])
            rec['inGrid'] = round(in_grid / max(len(under), 1), 3)
            rec['underTiles'] = dict(middles=len(under), standable=n_stand, level=n_level,
                                     drawnMinusCollision=stats(drawn_c, size=True),
                                     floorMinusCollision=stats(floor_c, size=True))
            # the floor tiles that name it
            own = [(t, f) for t, f in tm.floor.items() if f['actor'] == a]
            if own:
                slopes = [slope_deg(f['normal'][2]) for _, f in own]
                ramp = sum(1 for t, _ in own if tm.flag(t) & tile_links.RAMP)
                cover = sum(1 for t, _ in own if tm.cov(t) & 0xF)
                heights = Counter(int(round((f['loc'][2] - corner[2]) / 4.0)) * 4 for _, f in own)
                rec['floorTiles'] = dict(count=len(own), sloped=round(ramp / len(own), 3),
                                         withCover=round(cover / len(own), 3),
                                         slopes=stats(slopes),
                                         heightsOverCorner=dict(heights.most_common(4)))
                # links into its top from lower tiles that are not its own
                mine = {t for t, _ in own}
                by_type, by_source, rises = Counter(), Counter(), defaultdict(list)
                for t, f in tm.floor.items():
                    if t in mine:
                        continue
                    for link in f['links']:
                        to = tuple(link['to'])
                        if to not in mine:
                            continue
                        dz = tm.floor[to]['loc'][2] - f['loc'][2] if to in tm.floor else 0
                        if dz < 24:
                            continue
                        kind = tile_links.NAMES.get(tuple(link['types']), 'types %s' % link['types'])
                        by_type[kind] += 1
                        rises[kind].append(dz)
                        src = families.get(f['actor'])
                        by_source['ramp' if src == 'ramp' else 'high ground' if src else 'other'] += 1
                rec['linksUp'] = dict(byType=dict(by_type), bySource=dict(by_source),
                                      rise={k: [round(min(v), 1), round(float(np.median(v)), 1), round(max(v), 1)]
                                            for k, v in rises.items()})
            else:
                rec['floorTiles'] = dict(count=0)
        # paint by slope, per slot's material
        painted = material_programs.painted_colours(p, c, len(shape.pos))
        if painted is not None:
            cols_rgba = np.frombuffer(painted, np.uint8).reshape(-1, 4)
            source = 'painted'
        elif shape.colours is not None:
            cols_rgba = shape.colours
            source = 'stream'
        else:
            cols_rgba = np.full((len(shape.pos), 4), 255, np.uint8)
            source = 'none'
        rec['paintSource'] = source
        vn = shape.vnormal @ R.T
        vslope = slope_deg(vn[:, 2])
        rec['paint'] = {}
        for slot, mat in slot_mats.items():
            sel = shape.vslot == slot
            if not sel.any() or not mat:
                continue
            bands, hist = paint_bins(cols_rgba[sel], vslope[sel], shape.varea[sel])
            rec['paint'][str(slot)] = bands
            agg = self.paint[mat]
            agg['placings'] += 1
            agg[{'painted': 'painted', 'stream': 'stream', 'none': 'white'}[source]] += 1
            agg['pieces'][shape.name.rsplit('.', 1)[-1]] += 1
            agg['maps'][map_name] += 1
            for name, b in bands.items():
                ab = agg['bands'][name]
                ab['area'] += b['area']
                ab['sums'] += np.array(b['mean']) * b['area']
                ab['over'] += np.array(b['overHalf']) * b['area']
            agg['hist'].update(hist)
        # dressing
        rec['dressing'] = self.dressing(shape, m, a, top_z, rec.get('ground', {}).get('median'), others, to_local, tilt)
        return rec

    def dressing(self, shape, m, actor, top_z, ground, others, to_local, tilt):
        # (the grid is in the scaled frame: its distances are world units)
        pos_w = shape.pos @ (m[:3, :3] / np.array(shape.scale)[None, :]).T + m[:3, 3]
        lo, hi = pos_w.min(0), pos_w.max(0)
        inside_d = ndimage.distance_transform_edt(shape.top_mask) * CELL if shape.top_mask is not None else None
        counts = defaultdict(Counter)
        names = defaultdict(Counter)
        dists = defaultdict(lambda: defaultdict(list))     # crest: in from the top's edge; foot: out from the footprint
        tz = m[2, 3]
        for o in others:
            if o['actor'] == actor:
                continue
            cx, cy = (o['lo'][0] + o['hi'][0]) / 2, (o['lo'][1] + o['hi'][1]) / 2
            cz = (o['lo'][2] + o['hi'][2]) / 2
            if cx < lo[0] - NEAR_PIECES or cx > hi[0] + NEAR_PIECES or cy < lo[1] - NEAR_PIECES or \
                    cy > hi[1] + NEAR_PIECES:
                continue
            l = to_local(np.array([[cx, cy]]))
            j, i, ok = shape.frame_cell(l)
            j, i, ok = int(j[0]), int(i[0]), bool(ok[0])
            where, dist = None, None
            if ok and shape.foot[j, i]:
                hz = float(shape.H[j, i] + tz)
                if shape.top_mask is not None and shape.top_mask[j, i] and abs(o['lo'][2] - hz) < 64:
                    where = 'crest' if inside_d[j, i] <= CREST_BAND else 'top'
                    dist = float(inside_d[j, i])
                elif abs(cz - hz) < 96 and o['lo'][2] > (ground if ground is not None else -1e9) + 24:
                    where = 'face'
                elif ground is not None and o['lo'][2] < ground + 48:
                    where, dist = 'foot', 0.0
            else:
                d = float(shape.outside_at(l)[0])
                if d <= FOOT_BAND and (ground is None or o['lo'][2] < ground + 48) and o['lo'][2] < top_z - 32:
                    where, dist = 'foot', float(d)
            if where:
                kind = dress_kind(o['mesh'])
                counts[where][kind] += 1
                names[where][o['mesh'].rsplit('.', 1)[-1]] += 1
                if dist is not None and where in ('crest', 'foot'):
                    dists[where][kind].append(round(dist))
        meas = shape.measures
        crest_len = (meas.get('crestOutline') or {}).get('length')
        foot_len = meas['footOutline']['length']
        out = dict(counts={w: dict(c) for w, c in counts.items()},
                   names={w: dict(c.most_common(8)) for w, c in names.items()},
                   distances={w: {k: v for k, v in d.items()} for w, d in dists.items()})
        n_crest = sum(v for k, v in counts['crest'].items() if k != 'high ground')
        n_foot = sum(v for k, v in counts['foot'].items() if k != 'high ground')
        out['crestSpacing'] = round(crest_len / n_crest, 1) if crest_len and n_crest else None
        out['footSpacing'] = round(foot_len / n_foot, 1) if n_foot else None
        if tilt > 1.0:
            out['note'] = 'tilted %.1f degrees: read in the piece\'s own columns' % tilt
        return out


# ---------------------------------------------------------------------------------------------------- summary
def summarise(audit):
    by_mesh = defaultdict(list)
    for r in audit.placings:
        by_mesh[r['mesh']].append(r)
    meshes = {}
    for (name, scale), shape in sorted(audit.shapes.items()):
        rows = [r for r in by_mesh[name] if tuple(round(v, 3) for v in r['scale']) == scale]
        meas = dict(shape.measures)
        meas['placings'] = len(rows)
        meas['maps'] = dict(Counter(r['map'] for r in rows).most_common())
        meshes['%s @ %s' % (name.rsplit('.', 1)[-1], 'x'.join('%g' % v for v in scale))] = meas
    families = {}
    for fam, _ in FAMILIES:
        rows = [r for r in audit.placings if r['family'] == fam]
        if not rows:
            continue
        shapes = [s.measures for s in audit.shapes.values() if s.family == fam]
        out = dict(placings=len(rows), maps=len({r['map'] for r in rows}),
                   meshes=dict(Counter(r['mesh'].rsplit('.', 1)[-1] for r in rows).most_common()),
                   classes=dict(Counter(r['cls'] for r in rows)),
                   scales=dict(Counter('x'.join('%g' % v for v in r['scale']) for r in rows).most_common(5)),
                   tilted=sum(1 for r in rows if r['tilt'] > 1.0))
        out['roles'] = {role: dict(Counter(r['flags']['roles'][role] for r in rows)) for role in piece_flags.ROLES}
        out['raw'] = {k: dict(Counter(str(r['flags']['raw'].get(k)) for r in rows))
                      for k in ('bCanStepUpOn', 'bPathColliding', 'bIgnoreForCover', 'bAlwaysConsiderForCover',
                                'bBlockUnitVisibility')}
        out['collides'] = dict(Counter(str(r['flags']['collides']) for r in rows))
        rem = [t['remainder'] for r in rows for t in r['tops'] if t.get('main') and 'remainder' in t]
        out['topRemainderOverCorner'] = dict(Counter(int(round(v)) for v in rem).most_common(8))
        lv = [r['levelsOverGround'] for r in rows if 'levelsOverGround' in r]
        out['levelsOverGround'] = stats(lv)
        out['topOverGround'] = stats([r['topOverGround'] for r in rows if 'topOverGround' in r])
        out['topOverGroundHistogram'] = dict(Counter(int(round(r['topOverGround'] / 16.0)) * 16 for r in rows
                                                     if 'topOverGround' in r).most_common(10))
        def under(sel):
            dc = [r['underTiles']['drawnMinusCollision'] for r in sel
                  if r.get('underTiles', {}).get('drawnMinusCollision')]
            fc = [r['underTiles']['floorMinusCollision'] for r in sel
                  if r.get('underTiles', {}).get('floorMinusCollision')]
            return dict(placings=len(dc), middles=sum(d['n'] for d in dc),
                        drawnMinusCollisionMedian=stats([d['median'] for d in dc]),
                        drawnMinusCollisionOver4=round(sum(d['over4'] * d['n'] for d in dc)
                                                       / max(sum(d['n'] for d in dc), 1), 3),
                        drawnMinusCollisionP90Size=stats([d['p90size'] for d in dc]),
                        floorMinusCollisionMedian=stats([d['median'] for d in fc]),
                        floorMinusCollisionOver4=round(sum(d['over4'] * d['n'] for d in fc)
                                                       / max(sum(d['n'] for d in fc), 1), 3))
        out['underTiles'] = under(rows)
        out['underTilesAtScale1'] = under([r for r in rows if all(abs(v - 1) < 1e-3 for v in r['scale'])])
        out['componentFlags'] = dict(Counter(' '.join('%s=%s' % kv for kv in sorted(
            (r['flags'].get('component') or {}).items())) for r in rows).most_common(4))
        out['actorFlags'] = {k: dict(Counter(str((r['flags'].get('actor') or {}).get(k)) for r in rows))
                             for k in ('bCanClimbOnto', 'bCanClimbOver', 'bWorldGeometry', 'CoverForceFlag')}
        ft = [r['floorTiles'] for r in rows if r.get('floorTiles')]
        n_ft = sum(f['count'] for f in ft)
        out['floorTiles'] = dict(placingsWithFloors=sum(1 for f in ft if f['count']), tiles=n_ft,
                                 sloped=round(sum(f.get('sloped', 0) * f['count'] for f in ft) / max(n_ft, 1), 3),
                                 withCover=round(sum(f.get('withCover', 0) * f['count'] for f in ft) / max(n_ft, 1), 3))
        links_t, links_s, rise = Counter(), Counter(), defaultdict(list)
        for r in rows:
            links_t.update((r.get('linksUp') or {}).get('byType', {}))
            links_s.update((r.get('linksUp') or {}).get('bySource', {}))
            for k, v in ((r.get('linksUp') or {}).get('rise') or {}).items():
                rise[k].append(v)
        out['inGrid'] = dict(whole=sum(1 for r in rows if r.get('inGrid', 0) >= 0.9),
                             part=sum(1 for r in rows if 0 < r.get('inGrid', 0) < 0.9),
                             out=sum(1 for r in rows if r.get('inGrid', 0) == 0))
        out['linksUp'] = dict(byType=dict(links_t), bySource=dict(links_s),
                              rise={k: [min(x[0] for x in v), round(float(np.median([x[1] for x in v])), 1),
                                        max(x[2] for x in v)] for k, v in rise.items()},
                              placingsReachedByTypedLink=sum(1 for r in rows if any(
                                  k != 'plain' for k in (r.get('linksUp') or {}).get('byType', {}))))
        dress = defaultdict(Counter)
        dress_names = defaultdict(Counter)
        for r in rows:
            for w, c in r['dressing']['counts'].items():
                dress[w].update(c)
            for w, c in r['dressing']['names'].items():
                dress_names[w].update(c)
        dist_all = defaultdict(lambda: defaultdict(list))
        for r in rows:
            for w, d in (r['dressing'].get('distances') or {}).items():
                for k, v in d.items():
                    dist_all[w][k] += v
        out['dressing'] = dict(counts={w: dict(c.most_common()) for w, c in dress.items()},
                               distances={w: {k: stats(v) for k, v in d.items()} for w, d in dist_all.items()},
                               perPlacing={w: round(sum(c.values()) / len(rows), 2) for w, c in dress.items()},
                               names={w: dict(c.most_common(10)) for w, c in dress_names.items()},
                               crestSpacing=stats([r['dressing']['crestSpacing'] for r in rows
                                                   if r['dressing'].get('crestSpacing')]),
                               footSpacing=stats([r['dressing']['footSpacing'] for r in rows
                                                  if r['dressing'].get('footSpacing')]))
        out['paintSources'] = dict(Counter(r['paintSource'] for r in rows))
        # shape numbers across the family's meshes
        def col(path):
            vals = []
            for s in shapes:
                v = s
                for k in path:
                    v = v.get(k) if isinstance(v, dict) else None
                    if v is None:
                        break
                if isinstance(v, (int, float)):
                    vals.append(v)
            return stats(vals)
        out['shape'] = dict(
            meshes=len(shapes), height=stats([s['size'][2] for s in shapes]),
            across=stats([max(s['size'][:2]) for s in shapes]), triangles=stats([s['triangles'] for s in shapes]),
            edgeLength=stats([s['edgeLength']['median'] for s in shapes]),
            mainTopTiles=stats([t['areaTiles'] for s in shapes for t in s['tops'] if t.get('main')]),
            mainTopStd=stats([t['std'] for s in shapes for t in s['tops'] if t.get('main')]),
            mainTopFacesOver10=stats([t['facesOver10'] for s in shapes for t in s['tops'] if t.get('main')]),
            profileMeanSlope=col(['profiles', 'meanSlope', 'median']),
            profileSteepest16=col(['profiles', 'steepest16', 'median']),
            profileRun64=col(['profiles', 'run64', 'median']),
            profileRun10to90=stats([s['profiles']['run90pct']['median'] - s['profiles']['run10pct']['median']
                                    for s in shapes if s.get('profiles')]),
            profileHalfway=col(['profiles', 'halfway', 'median']),
            profileLip16=col(['profiles', 'at16', 'median']),
            profileDrop=col(['profiles', 'drop', 'median']),
            cliffShare=col(['profiles', 'cliffShare']), bankShare=col(['profiles', 'bankShare']),
            crestStraight=col(['crestOutline', 'longestStraight']), crestLength=col(['crestOutline', 'length']),
            footStraight=col(['footOutline', 'longestStraight']), footLength=col(['footOutline', 'length']),
            collisionElements=stats([s['collision']['elements'] for s in shapes]),
            collisionStandableMedian=col(['collision', 'standable', 'median']),
            collisionStandableOver4=col(['collision', 'standable', 'over4']),
            collisionCovered=col(['collision', 'footprintCovered']))
        for part in ('tops', 'faces'):
            for g in GRAINS:
                out['shape']['rough_%s_%g' % (part, g)] = col(['roughness', part, '%g' % g, 'rms'])
        mapping = Counter()
        slots = [mp for s in shapes for mp in s['mapping'].values()]
        for mp in slots:
            mapping[mp['kind']] += 1
        out['shape']['mapping'] = dict(kinds=dict(mapping), **{
            k: stats([mp[k] for mp in slots if mp.get(k) is not None])
            for k in ('planarTops', 'planarSteep', 'boxSteep', 'scaleTops', 'scaleSteep', 'stretchTops',
                      'stretchSteep')})
        out['shape']['slopeArea'] = {band: stats([s['slopeArea'].get(band, 0) for s in shapes])['median']
                                     for band in shapes[0]['slopeArea']} if shapes else None
        if fam == 'ramp':
            out['shape']['ramps'] = {s['mesh'].rsplit('.', 1)[-1]: s.get('ramp') for s in shapes}
        families[fam] = out
    paint = {}
    for mat, agg in sorted(audit.paint.items()):
        bands = {}
        for name in sorted(agg['bands'], key=lambda b: SLOPE_BANDS.index(int(b.split('-')[0])) if b[0].isdigit()
                           else 99):
            b = agg['bands'][name]
            if b['area'] <= 0:
                continue
            bands[name] = dict(area=round(b['area']), mean=[round(float(v), 3) for v in b['sums'] / b['area']],
                               overHalf=[round(float(v), 3) for v in b['over'] / b['area']])
        paint[mat] = dict(placings=agg['placings'], painted=agg['painted'], stream=agg['stream'], white=agg['white'],
                          pieces=dict(agg['pieces'].most_common()), maps=dict(agg['maps'].most_common()), bands=bands,
                          histogram=[list(k) + [round(v, 1)] for k, v in sorted(agg['hist'].items())])
    return meshes, families, paint


def compact(r):
    """A placing's record as the output keeps it: one line of its main numbers (the families hold the rest)."""
    under = r.get('underTiles') or {}
    floors = r.get('floorTiles') or {}
    main = next((t for t in r['tops'] if t.get('main')), {})
    return dict(
        map=r['map'], actor=r['actor'], cls=r['cls'], mesh=r['mesh'].rsplit('.', 1)[-1], family=r['family'],
        location=r['location'], yaw=r['yaw'], tilt=r['tilt'], scale=r['scale'],
        materials=sorted({v.rsplit('.', 1)[-1] for v in r['materials'].values() if v}),
        roles=''.join(k[0].upper() if v == 'on' else k[0] if v == 'off' else '-' for k, v in r['flags']['roles'].items()),
        stepUp=r['flags']['raw'].get('bCanStepUpOn'), collides=r['flags']['collides'],
        topZ=r['topZ'], topOverCorner=main.get('overCorner'), topOverGround=r.get('topOverGround'),
        inGrid=r.get('inGrid'), floorTiles=floors.get('count'), sloped=floors.get('sloped'),
        withCover=floors.get('withCover'),
        drawnMinusCollision=[(under.get('drawnMinusCollision') or {}).get(k) for k in ('median', 'p90size', 'n')],
        linksUp=(r.get('linksUp') or {}).get('byType'), paint=r['paintSource'],
        dressing={w: sum(c.values()) for w, c in r['dressing']['counts'].items()})


def dump(value, depth=0, open_to=3, flat=('placings',)):
    """JSON with the outer `open_to` levels one item a line and everything deeper on one line; the lists named in
    `flat` one item a line whatever their depth."""
    if depth >= open_to or not isinstance(value, (dict, list)) or not value:
        return json.dumps(value, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o))
    pad, inner = ' ' * depth, ' ' * (depth + 1)
    if isinstance(value, dict):
        rows = ['%s%s: %s' % (inner, json.dumps(k), dump(v, depth + 1, depth + 2 if k in flat else open_to, flat))
                for k, v in value.items()]
        return '{\n%s\n%s}' % (',\n'.join(rows), pad)
    return '[\n%s\n%s]' % (',\n'.join(inner + dump(v, depth + 1, open_to) for v in value), pad)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--maps', nargs='*', help='map names (default: every base map the install lists)')
    ap.add_argument('--output', type=Path)
    ap.add_argument('--verbose', action='store_true')
    args = ap.parse_args()
    import library
    import settings
    game, _ = settings.game_install(settings.load_settings())
    if game is None:
        raise SystemExit('the game install is not set (python tools/viewer/viewer.py settings)')
    maps = [(n, Path(path)) for n, role, path in library.donors(game) if role == 'base']
    if args.maps:
        want = {m.casefold() for m in args.maps}
        maps = [(n, path) for n, path in maps if n.casefold() in want]
    t0 = time.time()
    audit = Audit(args.verbose)
    for name, path in maps:
        try:
            audit.run_map(name, path)
        except (ValueError, KeyError, FormatError, struct.error, OSError) as err:
            audit.errors.append('%s: %s: %s' % (name, type(err).__name__, err))
    meshes, families, paint = summarise(audit)
    result = dict(
        scope='Read-only: %d base maps of the install read, %d place high-ground pieces; their persistent levels\' '
              'listed actors; nothing written to the game' % (len(maps), len(audit.maps_read)),
        seconds=round(time.time() - t0, 1),
        constants=dict(cell=CELL, levelDeg=LEVEL_DEG, floorDeg=FLOOR_DEG, smooth=SMOOTH, grains=GRAINS,
                       slopeBands=SLOPE_BANDS, quant=QUANT, crestBand=CREST_BAND, footBand=FOOT_BAND, ring=RING),
        mapsRead=audit.maps_read, maps=audit.map_info, errors=audit.errors,
        families=families, meshes=meshes, paint=paint,
        placings=[compact(r) for r in audit.placings])
    for fam, f in families.items():
        print('%-14s placings %4d maps %2d  levels over ground %s  remainder %s' % (
            fam, f['placings'], f['maps'], f['levelsOverGround'], f['topRemainderOverCorner']))
    if audit.errors:
        print('errors:', len(audit.errors))
        for e in audit.errors[:10]:
            print('  ', e)
    if args.output:
        args.output.write_text(dump(result) + '\n', encoding='utf-8', newline='\n')
        print('written', args.output)


if __name__ == '__main__':
    main()
