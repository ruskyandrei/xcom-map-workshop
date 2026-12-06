"""Read-only audits A2 and A3 of the made shells plan (private/plans/todo/made-shells-plan.md, section 9), and the facts
stage S0 needs: the ship kits' materials as band sheets or tiling ones, with a first band catalogue (A2); a section
of every roof, wall and rim piece of the ship kits (A3); and the small scout's side shell, its open edges, what
closes each, and the dome's rim lying along its top: the line a made roof part carries on from (S0).

The kits are read in the maps that show each whole: the small scout in LSmallScout_River, the large scout in
LLrgScout_Hillside and CLrgScout_Stonewall, the overseer in COverseer_TheBarrens, the abductor in
LAbductor_FarmOutskirts, the big ships in LSupplyShip_ForestGrove and CBattleship_01, the alien base in AlienBase01
(the families by mesh name, as research/evidence/made-shells-collision.py names them). Each mesh of a kit placed in
those maps is read once (tools/shapes/kit.py read_install: gen_mesh.read, its slots' materials, its frame), from a
placing that neither mirrors nor scales it where there is one.

A2. For every material a kit's pieces draw, each of its triangles (area over 1 square unit) gives its texture
coordinates' gradients in the world (the world units one repeat of u and of v spans along the face) and the spans
of u and v over it. A material is:
  - 'tiles' where most of its area lies on triangles spanning more than 0.3 of the texture both ways;
  - 'bands along u' where its triangles span little of v (90 per cent of the area under 0.25) and more of u: strips
    laid on bands stacked in v, repeating along u; 'bands along v' the other way round;
  - 'mixed' otherwise.
Its bands are where its strips lie across the texture: its triangles spanning 0.25 or less of v (u for bands along
v) spread their area over the 256ths of v their interval covers (modulo 1), and a band is a run of 256ths holding a
quarter of an even spread's share or more (runs two apart joined); each band with its place (v from, to), its share
of the strips' area,
how tall it is in the world (its height in v times the world units a repeat of v spans, the middle over its
triangles), its repeat along the run (the world units a repeat of u spans, the middle), and whether its run lies
level or upright on the pieces (the share of its area whose u gradient is within 30 degrees of level). Its root
material (the Parent chain's last) is read from the map.

A3. Each kit piece at least 192 across or high whose name says roof, wall, wing, rim, cap, belly, skirt, arch,
ceiling, hull, shell or the like (not a damaged or crashed state, a door, a floor, glass or a field) is cut by
kit.section across its run (the plane square to the longer of its box's level sides, through the box's middle, in the
piece's frame) and by kit.outline at half its height: each chain's points (piece frame, a tenth of a unit), its
stretches with slot, material, length, the u and v they span and the band of the catalogue each lies on.

S0. The small scout's side shells (UFO_SmallScout.MeshesRev.SSWingStructRev: XComDestructibleActor_15 in
LSmallScout_River, and its mirrored partner XComDestructibleActor_16): the mesh's open edges as loops (its edges used
by one triangle, its points welded within 0.05), each with its length, its box and the pieces of the map whose
triangles lie within 6 units of most of its points; the dome (XComLevelActor_90, SSRoof): the run of its open rim
lying within 12 units of the shell's triangles, in the world and in the shell's frame, with its length; the shell's
sections across its run at local y 160, 200, 250 and 287, and the dome's at the same world planes, its first 250
units from the rim.

  python -B research/evidence/made-shells-kits.py [--kits "small scout" ...] [--output <file.json>] [--shots <folder>]

Prints the summary; --output writes the JSON; --shots draws each A3 section and the S0 cuts there (pictures stay out
of the repository). No game file is written.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import statistics
import struct
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
for folder in ('viewer', 'upk', 'bake', 'shapes'):
    sys.path.insert(0, str(ROOT / 'tools' / folder))
import kit  # noqa: E402
import lightmap_texels  # noqa: E402
from package import Package  # noqa: E402

KIT_MAPS = [('small scout', ['LSmallScout_River']), ('large scout', ['LLrgScout_Hillside', 'CLrgScout_Stonewall']),
            ('overseer', ['COverseer_TheBarrens']), ('abductor', ['LAbductor_FarmOutskirts']),
            ('big ships', ['LSupplyShip_ForestGrove', 'CBattleship_01']), ('alien base', ['AlienBase01'])]
FAMILY = {
    'small scout': re.compile(r'^UFO_SmallScout\.'),
    'large scout': re.compile(r'^UFO_LargeScout\.'),
    'overseer': re.compile(r'^UFO_EtherealScout\.'),
    'abductor': re.compile(r'^Abductor'),
    'big ships': re.compile(r'^(SupplyShip|AlienSupply|Battleship|alienBattleShip)', re.I),
    'alien base': re.compile(r'^(AlienBase|AlienColumn|AlienIndusFloor)', re.I),
}
MESH_COMPONENTS = ('StaticMeshComponent', 'FracturedStaticMeshComponent')
A3_NAMES = re.compile(r'Roof|Wall|Wing|Struct|Rim|Cap|Belly|Skirt|Arch|Ceil|Ciel|Hull|Shell|Body|FrontEnd|Nose|Dome|'
                      r'Corner|Casing|Side|Panel|Trim|Edge|Ext', re.I)
A3_NOT = re.compile(r'Destro|Crash|Door(?!way)|Floor|Glass|Field|Beam|Column|Platform|Gear|Launcher|Debris|Cover', re.I)
SIZE = 192
TILES_SPAN = 0.3
BAND_SPAN = 0.25
MERGE = 0.004       # a stretch lies on a band when its range is inside it within this
S0_MAP, S0_SHELL, S0_PARTNER, S0_DOME = 'LSmallScout_River', 'XComDestructibleActor_15', 'XComDestructibleActor_16', \
    'XComLevelActor_90'
S0_STATIONS = (160, 200, 250, 287)


# ---------------------------------------------------------------------------------------------------- reading
def placings(p, pattern):
    """{mesh name: [(actor short name, unmirrored and unscaled)]} of the persistent level's placings of meshes
    matching `pattern`."""
    level = p.by_name.get('TheWorld.PersistentLevel')
    out = defaultdict(list)
    for a in range(1, len(p.exports) + 1):
        if p.exports[a - 1]['outer'] != level:
            continue
        for c in p.children.get(a, []):
            if p.cls(c) not in MESH_COMPONENTS:
                continue
            mi = p.effective(c, 'StaticMesh', 0)
            if not mi or mi < 0 or not pattern.search(p.name(mi)):
                continue
            try:
                m = lightmap_texels.world_matrix(p, c)
            except ValueError:
                continue
            plain = np.allclose(np.linalg.norm(m[:3, :3], axis=0), 1, atol=1e-3) and np.linalg.det(m[:3, :3]) > 0
            out[p.name(mi)].append((p.name(a).split('.')[-1], bool(plain)))
    return out


def root_of(p, name):
    """The Parent chain of material `name` in the map, to its root."""
    chain, index = [name], p.by_name.get(name)
    seen = set()
    while index and index > 0 and index not in seen:
        seen.add(index)
        parent = p.own(index, 'Parent')
        if not parent:
            break
        chain.append(p.name(parent))
        index = parent if parent > 0 else None
    return chain


# ---------------------------------------------------------------------------------------------------- A2
def gradients(pos, uv, tris):
    """Each triangle's gradients of u and of v in the world (3-vectors) and its area."""
    A, B, C = pos[tris[:, 0]], pos[tris[:, 1]], pos[tris[:, 2]]
    e1, e2 = B - A, C - A
    d1, d2 = uv[tris[:, 1]] - uv[tris[:, 0]], uv[tris[:, 2]] - uv[tris[:, 0]]
    g11, g12, g22 = (e1 * e1).sum(1), (e1 * e2).sum(1), (e2 * e2).sum(1)
    det = g11 * g22 - g12 ** 2
    ok = det > 1e-9
    det = np.where(ok, det, 1.0)
    out = []
    for k in range(2):
        al = (g22 * d1[:, k] - g12 * d2[:, k]) / det
        be = (g11 * d2[:, k] - g12 * d1[:, k]) / det
        out.append(al[:, None] * e1 + be[:, None] * e2)
    return out[0], out[1], np.where(ok, 0.5 * np.sqrt(np.maximum(det, 0)), 0.0)


class Material:
    def __init__(self, name):
        self.name = name
        self.rows = []          # arrays per piece: area, |gu|, |gv|, gu level share, u0, u1, v0, v1
        self.pieces = Counter()
        self.kits = Counter()
        self.root = None

    def add(self, piece, kit_name, sel, gu, gv, area, uv):
        tri_uv = uv
        self.rows.append(np.column_stack([
            area[sel], np.linalg.norm(gu[sel], axis=1), np.linalg.norm(gv[sel], axis=1),
            np.abs(gu[sel][:, 2]) / np.maximum(np.linalg.norm(gu[sel], axis=1), 1e-12),
            tri_uv[sel][:, :, 0].min(1), tri_uv[sel][:, :, 0].max(1), tri_uv[sel][:, :, 1].min(1),
            tri_uv[sel][:, :, 1].max(1)]))
        self.pieces[piece.mesh] += float(area[sel].sum())
        self.kits[kit_name] += float(area[sel].sum())


def intervals(lo, hi):
    """Intervals [lo, hi] taken modulo 1, those crossing a whole number split in two: [(a, b, row)]."""
    out = []
    for k, (a, b) in enumerate(zip(lo, hi)):
        if b - a >= 1:
            out.append((0.0, 1.0, k))
            continue
        f = a - np.floor(a)
        g = f + (b - a)
        if g <= 1 + 1e-9:
            out.append((f, min(g, 1.0), k))
        else:
            out.append((f, 1.0, k))
            out.append((0.0, g - 1, k))
    return out


BINS = 256          # the texture's across axis in bins, for the bands' density
USED = 0.25         # a bin is used where its share of the strips' area is a quarter of an even spread's or more
GAP = 2             # used bins this far apart or nearer are one band


def density(ivs, area):
    """Each bin's share of the strips' area across the texture: a strip's area spread evenly over the bins its
    interval covers."""
    d = np.zeros(BINS)
    for a, b, k in ivs:
        k0, k1 = int(np.floor(a * BINS)), int(np.ceil(b * BINS))
        k1 = max(k1, k0 + 1)
        d[k0:min(k1, BINS)] += area[k] / (min(k1, BINS) - k0)
    return d / max(d.sum(), 1e-12)


def runs(used):
    """The runs of used bins, those GAP apart or nearer joined: [(first bin, past last)]."""
    out = []
    for k in np.flatnonzero(used):
        if out and k - out[-1][1] <= GAP:
            out[-1][1] = k + 1
        else:
            out.append([k, k + 1])
    return out


def band_record(M):
    """A2's record of a material (see the module's notes)."""
    if not M.rows:
        return None
    R = np.vstack(M.rows)
    area, nu, nv, level_u, u0, u1, v0, v1 = R.T
    total = float(area.sum())
    us, vs = u1 - u0, v1 - v0
    both = float(area[(us > TILES_SPAN) & (vs > TILES_SPAN)].sum()) / total

    def p90(spans):
        order = np.argsort(spans)
        cum = np.cumsum(area[order]) / total
        return float(spans[order][np.searchsorted(cum, 0.9)])
    if both > 0.5:
        kind = 'tiles'
    elif p90(vs) < BAND_SPAN and p90(us) > p90(vs):
        kind = 'bands along u'
    elif p90(us) < BAND_SPAN and p90(vs) > p90(us):
        kind = 'bands along v'
    else:
        kind = 'mixed'
    rec = dict(material=M.name, root=M.root[-1] if M.root else None, parents=M.root, kind=kind,
               area=round(total), kits={k: round(v) for k, v in M.kits.most_common()},
               pieces=len(M.pieces), mostOn=[m for m, _ in M.pieces.most_common(5)],
               bothWaysShare=round(both, 3), p90SpanU=round(p90(us), 3), p90SpanV=round(p90(vs), 3),
               worldPerRepeatU=round(float(np.median(1 / np.maximum(nu, 1e-9))), 1),
               worldPerRepeatV=round(float(np.median(1 / np.maximum(nv, 1e-9))), 1))
    if kind.startswith('bands'):
        across = (v0, v1) if kind == 'bands along u' else (u0, u1)
        n_along = nu if kind == 'bands along u' else nv
        n_across = nv if kind == 'bands along u' else nu
        level = level_u if kind == 'bands along u' else None
        strips = np.flatnonzero(across[1] - across[0] <= BAND_SPAN)
        ivs = [(a, b, strips[k]) for a, b, k in intervals(across[0][strips], across[1][strips])]
        d = density(ivs, area)
        bands = []
        for k0, k1 in runs(d >= USED / BINS):
            a, b = k0 / BINS, k1 / BINS
            rows = sorted({k for lo, hi, k in ivs if lo < b and hi > a})
            w = area[rows]
            share = float(d[k0:k1].sum())
            if share < 0.005:
                continue
            high = (b - a) / np.maximum(n_across[rows], 1e-9)
            band = dict(at=[round(a, 4), round(b, 4)], share=round(share, 3), triangles=len(rows),
                        worldHigh=round(float(np.median(high)), 1),
                        repeatAlong=round(float(np.median(1 / np.maximum(n_along[rows], 1e-9))), 1))
            if level is not None:
                band['runLevelShare'] = round(float(w[level[rows] < 0.5].sum() / max(w.sum(), 1e-12)), 3)
            bands.append(band)
        rec['across'] = 'v' if kind == 'bands along u' else 'u'
        rec['bands'] = bands
        rec['acrossCovered'] = round(sum(b['at'][1] - b['at'][0] for b in bands), 3)
        rec['stripShare'] = round(float(area[strips].sum()) / total, 3)
        rec['density64'] = [round(float(d[4 * k:4 * k + 4].sum()), 3) for k in range(64)]
    return rec


def band_of(rec, stretch):
    """The index of the catalogue band a stretch lies on (its v, or u, range taken modulo 1 inside a band), or None."""
    if not rec or 'bands' not in rec:
        return None
    lo, hi = stretch['v'] if rec['across'] == 'v' else stretch['u']
    f = lo - np.floor(lo)
    g = f + (hi - lo)
    for k, b in enumerate(rec['bands']):
        if b['at'][0] - MERGE <= f and g <= b['at'][1] + MERGE:
            return k
    return None


# ---------------------------------------------------------------------------------------------------- A3
def short_chain(c, places=1):
    return dict(closed=c['closed'], consistent=c['consistent'], length=round(c['length'], 1),
                points=[[round(v, places) for v in p] for p in c['points']],
                stretches=[dict(slot=s['slot'], material=s['material'], length=s['length'], points=s['points'],
                                u=s['u'], v=s['v']) for s in c['stretches']])


def cut_piece(piece, catalogue, shots=None, tag=''):
    lo, hi = piece.positions.min(0), piece.positions.max(0)
    run = 0 if hi[0] - lo[0] >= hi[1] - lo[1] else 1
    plane = '%s=%g' % ('xy'[run], round((lo[run] + hi[run]) / 2, 1))
    across = kit.section(piece, plane, 'piece')
    plan = kit.outline(piece, round((lo[2] + hi[2]) / 2, 1), 'piece')
    for r in (across, plan):
        for c in r['chains']:
            for s in c['stretches']:
                s['band'] = band_of(catalogue.get(s['material']), s)
    if shots:
        kit.draw(across, Path(shots) / ('a3-%s-%s-%s.png' % (tag, piece.mesh.split('.')[-1], plane.replace('=', ''))),
                 '%s %s across, piece frame %s' % (piece.source['map'], piece.mesh, plane))
    out = {}
    for key, r in (('across', across), ('plan', plan)):
        out[key] = dict(plane=r['plane']['label'], counts=r['counts'],
                        chains=[dict(short_chain(c), stretches=[dict(slot=s['slot'], material=s['material'],
                                                                    length=s['length'], points=s['points'], u=s['u'],
                                                                    v=s['v'], band=s['band'])
                                                               for s in c['stretches']]) for c in r['chains']])
    return out


# ---------------------------------------------------------------------------------------------------- S0
def open_loops(piece, weld=0.05):
    """The mesh's open edges as loops: [dict(closed, points (piece frame), slots)], edges used by one triangle."""
    keys = [tuple(int(round(v / weld)) for v in q) for q in piece.positions]
    ids = {}
    vid = np.array([ids.setdefault(k, len(ids)) for k in keys])
    rep = np.zeros((len(ids), 3))
    rep[vid] = piece.positions
    count, owner = Counter(), {}
    for t, (a, b, c) in enumerate(piece.triangles):
        for i, j in ((a, b), (b, c), (c, a)):
            count[tuple(sorted((vid[i], vid[j])))] += 1
            owner[(vid[i], vid[j])] = t
    bnd = [e for e in owner if count[tuple(sorted(e))] == 1]
    nxt = defaultdict(list)
    for e in bnd:
        nxt[e[0]].append(e)
    used, loops = set(), []
    for e in bnd:
        if e in used:
            continue
        chain = [e]
        used.add(e)
        cur = e[1]
        while cur != chain[0][0]:
            cand = [f for f in nxt[cur] if f not in used]
            if not cand:
                break
            used.add(cand[0])
            chain.append(cand[0])
            cur = cand[0][1]
        pts = np.array([rep[chain[0][0]]] + [rep[f[1]] for f in chain])
        loops.append(dict(closed=chain[-1][1] == chain[0][0], points=pts,
                          slots=dict(Counter(int(piece.slots[owner[f]]) for f in chain)),
                          nonManifold=sum(1 for v in count.values() if v > 2)))
    return loops


def point_triangles(q, A, B, C):
    """The distance from point q to each triangle (A, B, C rows)."""
    ab, ac, aq = B - A, C - A, q - A
    d1, d2 = (ab * aq).sum(1), (ac * aq).sum(1)
    bq, cq = q - B, q - C
    d3, d4 = (ab * bq).sum(1), (ac * bq).sum(1)
    d5, d6 = (ab * cq).sum(1), (ac * cq).sum(1)
    va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2
    den = va + vb + vc
    safe = np.where(np.abs(den) > 1e-12, den, 1.0)
    v, w = np.clip(vb / safe, 0, 1), np.clip(vc / safe, 0, 1)
    s = v + w
    over = s > 1
    v, w = np.where(over, v / np.where(over, s, 1), v), np.where(over, w / np.where(over, s, 1), w)
    return np.linalg.norm(A + ab * v[:, None] + ac * w[:, None] - q, axis=1)


def world_of(piece, pts):
    m = piece.matrix
    return pts @ m[:3, :3].T + m[:3, 3]


def length_of(pts):
    return float(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum()) if len(pts) > 1 else 0.0


def s0(p, shots=None):
    shell = kit.read_install(p, S0_SHELL)
    partner = kit.read_install(p, S0_PARTNER)
    dome = kit.read_install(p, S0_DOME)
    spos, stris, _ = kit.framed(shell, 'world')
    ST = spos[stris]
    centre = spos.mean(0)
    # the pieces near the shell, for what closes each open loop
    near = []
    level = p.by_name['TheWorld.PersistentLevel']
    for a in range(1, len(p.exports) + 1):
        if p.exports[a - 1]['outer'] != level:
            continue
        name = p.name(a).split('.')[-1]
        if name == S0_SHELL:
            continue
        comp = p.own(a, 'StaticMeshComponent') or p.own(a, 'FracturedStaticMeshComponent')
        mi = p.effective(comp, 'StaticMesh', 0) if comp else 0
        if not mi or mi < 0:
            continue
        b = struct.unpack_from('<7f', p.data, p.properties(mi)[1])
        try:
            m = lightmap_texels.world_matrix(p, comp)
        except ValueError:
            continue
        if np.linalg.norm(np.array(b[:3]) @ m[:3, :3].T + m[:3, 3] - centre) > b[6] + 500:
            continue
        pc = kit.read_install(p, name)
        pos, tris, _ = kit.framed(pc, 'world')
        near.append((name, pc.mesh, pos[tris]))
    loops = []
    for L in open_loops(shell):
        W = world_of(shell, L['points'])
        closers = []
        # the shell's own faces count too, but not those at the point itself
        own = []
        for q in W:
            far = np.linalg.norm(ST - q[None, None, :], axis=2).min(axis=1) > 0.5
            own.append(point_triangles(q, ST[far, 0], ST[far, 1], ST[far, 2]).min() if far.any() else np.inf)
        own = np.array(own)
        if (own < 6).mean() >= 0.2:
            closers.append(dict(actor=S0_SHELL + ' (its own other faces)', mesh=shell.mesh,
                                share=round(float((own < 6).mean()), 2), middle=round(float(np.median(own)), 1)))
        for name, mesh, T in near:
            d = np.array([point_triangles(q, T[:, 0], T[:, 1], T[:, 2]).min() for q in W])
            share = float((d < 6).mean())
            if share >= 0.2:
                closers.append(dict(actor=name, mesh=mesh, share=round(share, 2), middle=round(float(np.median(d)), 1)))
        loops.append(dict(closed=L['closed'], points=len(L['points']), length=round(length_of(L['points']), 1),
                          slots=L['slots'], box=[[round(v, 1) for v in L['points'].min(0)],
                                                 [round(v, 1) for v in L['points'].max(0)]],
                          boxWorld=[[round(v, 1) for v in W.min(0)], [round(v, 1) for v in W.max(0)]],
                          closedBy=sorted(closers, key=lambda c: -c['share']),
                          pointsPiece=[[round(v, 1) for v in q] for q in L['points']]))
    # the dome's rim along the shell: the longest run of its open edges' points lying on the shell
    rim = None
    for L in open_loops(dome):
        W = world_of(dome, L['points'])
        d = np.array([point_triangles(q, ST[:, 0], ST[:, 1], ST[:, 2]).min() for q in W])
        idx = np.flatnonzero(d < 12)
        if len(idx) < 3:
            continue
        # the longest run of consecutive points on the shell
        runs, start = [], idx[0]
        for k0, k1 in zip(idx, idx[1:]):
            if k1 != k0 + 1:
                runs.append((start, k0))
                start = k1
        runs.append((start, idx[-1]))
        a, b = max(runs, key=lambda r: r[1] - r[0])
        if rim is not None and b - a + 1 <= rim['run'][1] - rim['run'][0] + 1:
            continue
        pts = W[a:b + 1]
        inv = np.linalg.inv(shell.matrix)
        local = pts @ inv[:3, :3].T + inv[:3, 3]
        rim = dict(domeLoopPoints=len(W), run=[int(a), int(b)], length=round(length_of(pts), 1),
                   gap=dict(least=round(float(d[a:b + 1].min()), 1), middle=round(float(np.median(d[a:b + 1])), 1),
                            most=round(float(d[a:b + 1].max()), 1)),
                   world=[[round(v, 1) for v in q] for q in pts], piece=[[round(v, 1) for v in q] for q in local],
                   start=dict(world=[round(v, 1) for v in pts[0]], piece=[round(v, 1) for v in local[0]]),
                   end=dict(world=[round(v, 1) for v in pts[-1]], piece=[round(v, 1) for v in local[-1]]))
        # its part along the shell's straight run (local y up to 300; past it the shell turns toward +x)
        sl = local[local[:, 1] <= 300] if local[0][1] <= local[-1][1] else local[local[:, 1] <= 300][::-1]
        if len(sl) > 1:
            rim['alongStraightRun'] = dict(points=len(sl), length=round(length_of(sl), 1),
                                           piece=[[round(v, 1) for v in q] for q in sl],
                                           world=[[round(v, 1) for v in q] for q in world_of(shell, sl)])
    sections = []
    for y in S0_STATIONS:
        r = kit.section(shell, 'y=%g' % y, 'piece')
        wx = float((shell.matrix @ np.array([0, y, 0, 1.0]))[0])
        dr = kit.section(dome, 'x=%g' % round(wx, 2), 'world')
        dome_chains = []
        for c in dr['chains']:
            pts = np.array(c['points'])
            d = np.linalg.norm(pts[:, 1:] - np.array([shell.matrix[1, 3] - 120, 280])[None, :], axis=1)
            dome_chains.append((d.min(), c))
        dome_near = []
        if dome_chains:
            dmin, c = min(dome_chains, key=lambda x: x[0])
            # its first 250 units from the end nearer the shell
            pts = np.array(c['points'])
            flip = np.linalg.norm(pts[-1, 1:] - pts[0, 1:]) and \
                np.linalg.norm(world_to_piece(shell, pts[-1])[:2] - [100, y]) < \
                np.linalg.norm(world_to_piece(shell, pts[0])[:2] - [100, y])
            seq = pts[::-1] if flip else pts
            acc, keep = 0.0, [seq[0]]
            for q0, q1 in zip(seq, seq[1:]):
                acc += float(np.linalg.norm(q1 - q0))
                keep.append(q1)
                if acc > 250:
                    break
            keep = np.array(keep)
            dome_near = dict(world=[[round(v, 1) for v in q] for q in keep],
                             piece=[[round(v, 1) for v in q] for q in world_to_piece(shell, keep)],
                             stretches=[dict(slot=s['slot'], material=s['material'], length=s['length'], u=s['u'],
                                             v=s['v']) for s in c['stretches']][:6], reversed=bool(flip))
        sections.append(dict(stationPieceY=y, worldX=round(wx, 1), shell=dict(
            plane=r['plane']['label'], counts=r['counts'],
            chains=[dict(short_chain(c), world=[[round(v, 1) for v in q] for q in c['other']]) for c in r['chains']]),
            dome=dome_near))
        if shots:
            kit.draw(r, Path(shots) / ('s0-shell-y%g.png' % y), '%s %s %s piece frame y=%g' % (
                S0_MAP, S0_SHELL, shell.mesh, y))
    return dict(map=S0_MAP, shell=S0_SHELL, partner=S0_PARTNER, mesh=shell.mesh, dome=S0_DOME, domeMesh=dome.mesh,
                shellMatrix=[[round(v, 4) for v in row] for row in shell.matrix],
                partnerMatrix=[[round(v, 4) for v in row] for row in partner.matrix],
                shellBox=[[round(v, 1) for v in shell.positions.min(0)], [round(v, 1) for v in shell.positions.max(0)]],
                materials=shell.materials, openLoops=loops, domeRim=rim, sections=sections)


def world_to_piece(piece, pts):
    inv = np.linalg.inv(piece.matrix)
    return np.asarray(pts) @ inv[:3, :3].T + inv[:3, 3]


# ---------------------------------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--kits', nargs='*', help='kits to read (default: all): %s' % ', '.join(k for k, _ in KIT_MAPS))
    ap.add_argument('--output', type=Path)
    ap.add_argument('--shots', type=Path, help='draw the A3 sections and the S0 cuts into this folder')
    args = ap.parse_args()
    t0 = time.time()
    chosen = [(k, ms) for k, ms in KIT_MAPS if not args.kits or k in args.kits]
    materials, pieces, packages = {}, [], {}
    for kit_name, maps in chosen:
        seen = set()
        for name in maps:
            p = packages.get(name) or Package(kit.install_map(name))
            packages[name] = p
            for mesh, places in sorted(placings(p, FAMILY[kit_name]).items()):
                if mesh in seen:
                    continue
                seen.add(mesh)
                actor = next((a for a, plain in places if plain), places[0][0])
                piece = kit.read_install(p, actor)
                pos, tris, _ = kit.framed(piece, 'world')
                gu, gv, area = gradients(pos, piece.uv0, tris)
                uv = piece.uv0[tris]
                for slot in sorted(set(piece.slots.tolist())):
                    mat = piece.material(slot)
                    if not mat:
                        continue
                    if mat not in materials:
                        materials[mat] = Material(mat)
                        materials[mat].root = root_of(p, mat)
                    sel = (piece.slots == slot) & (area > 1)
                    if sel.any():
                        materials[mat].add(piece, kit_name, sel, gu, gv, area, uv)
                size = piece.positions.max(0) - piece.positions.min(0)
                pieces.append(dict(kit=kit_name, map=name, actor=actor, mesh=mesh, piece=piece,
                                   size=[round(float(v), 1) for v in size], placings=len(places)))
        print('%-12s %3d meshes %5.1fs' % (kit_name, len(seen), time.time() - t0), flush=True)
    catalogue = {m: band_record(M) for m, M in materials.items()}
    catalogue = {m: r for m, r in catalogue.items() if r}
    a3 = []
    for row in pieces:
        if max(row['size']) < SIZE or not A3_NAMES.search(row['mesh'].split('.')[-1]) or \
                A3_NOT.search(row['mesh'].split('.')[-1]):
            continue
        piece = row['piece']
        cut = cut_piece(piece, catalogue, args.shots, row['kit'].replace(' ', ''))
        a3.append(dict(kit=row['kit'], map=row['map'], actor=row['actor'], mesh=row['mesh'], size=row['size'],
                       materials=piece.materials, **cut))
    s0_block = s0(packages[S0_MAP], args.shots) if S0_MAP in packages else None
    kinds = Counter(r['kind'] for r in catalogue.values())
    result = dict(
        scope='Read-only: the ship kits\' and the alien base\'s pieces in %s; nothing written to the game' % ', '.join(
            '%s (%s)' % (k, ', '.join(ms)) for k, ms in chosen),
        seconds=round(time.time() - t0, 1),
        summary=dict(pieces=len(pieces), materials=len(catalogue), kinds=dict(kinds),
                     byKind={k: sorted(m for m, r in catalogue.items() if r['kind'] == k) for k in kinds},
                     a3Pieces=len(a3), a3ByKit=dict(Counter(r['kit'] for r in a3))),
        a2=dict(sorted(catalogue.items(), key=lambda kv: -kv[1]['area'])),
        a3=a3, s0=s0_block)
    print(json.dumps(result['summary'], indent=1))
    for m, r in list(result['a2'].items())[:12]:
        print('%-60s %-14s area %8d bands %s' % (m, r['kind'], r['area'], [(b['at'], b['share'], b['worldHigh'],
                                                                           b['repeatAlong']) for b in r.get('bands', [])][:6]))
    if args.output:
        args.output.write_text(json.dumps(result, indent=1, default=str) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
