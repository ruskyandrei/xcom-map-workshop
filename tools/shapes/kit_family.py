"""A family's numbers (the made shells plan, 7.2, `kit`): what the game's own ship or building of a kit is made of, as
the yardstick a made thing is set beside (the fit checks, plan 8.5 F1). From a set of placed kit pieces (kit.Piece,
each with its world matrix and, where read, its textures and colours):

  module     the length the pieces' sides come in: of the candidates, the largest that most of the large pieces'
             level sides are a whole number of (MODULE_SHARE of them, within MODULE_SLACK), with each candidate's share
             and the commonest lengths
  heights    the large pieces' tops over the family's ground (its lowest point, or one given): the commonest, the
             wall top (the commonest top of the upright pieces) and the crest (the highest)
  radii      the curves of the large pieces' plans at half their height and of their sections across their run:
             each smooth stretch that turns by CURVE_TURN or more along CURVE_LENGTH or more, by its radius
  materials  each material's share of the surface, its colour, its texture and texels a unit (kit.density)
  details    the small pieces (no side longer than `detail`): by mesh, how many, how far apart they stand (the
             middle distance to the nearest of the same mesh), how high, and one every how many square units of the
             large pieces' surface; with `detailEvery` over all of them: how plain the family's surfaces are

  family(pieces, detail, ground)        the numbers
  read_family(p, building, box, ...)    the pieces of a map's building (its floors' lists and what stands in their
                                        boxes) or of a box, read from the install's map
  draw(result, pieces, path)            a plan of it: each piece's footprint, details as dots, the numbers beside
"""
from collections import Counter
import math
from pathlib import Path
import sys

import numpy as np

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))       # tools/paths.py
import paths  # noqa: E402

paths.use('shapes', 'bake', 'viewer', 'upk')
import kit  # noqa: E402

DETAIL = 128.0
MODULES = (16, 24, 32, 48, 64, 96, 128, 192, 256, 384)
MODULE_SHARE = 0.6
MODULE_SLACK = (4.0, 0.03)       # a length is a whole number of a module within 4 units or 3 per cent
LEAST_SIDE = 48.0                # sides shorter than this tell nothing of the module
CURVE_TURN = 20.0                # degrees
CURVE_LENGTH = 48.0
CURVE_SPREAD = 0.2               # a smooth stretch's radii within this share of their middle
CURVE_STEP = 8.0                 # a line is measured at points this far apart
CURVE_SPAN = 32.0                # ... each point's radius through the points this far before and after it


def _sides(piece):
    """The piece's extents along its own x, y and z, at its placing's scale."""
    lo, hi = piece.positions.min(axis=0), piece.positions.max(axis=0)
    scale = np.linalg.norm(piece.matrix[:3, :3], axis=0)
    return (hi - lo) * scale


def _world_box(piece):
    pos, _, _ = kit.framed(piece, 'world')
    return pos.min(axis=0), pos.max(axis=0)


def module_of(lengths, candidates=MODULES, share=MODULE_SHARE, slack=MODULE_SLACK):
    """(the module, its share, {candidate: share}) of a list of lengths: the largest candidate that `share` of them
    are a whole number of (at least one) within the slack; else the candidate with the most."""
    lengths = [float(v) for v in lengths if v >= LEAST_SIDE]
    if not lengths:
        return None, 0.0, {}
    shares = {}
    for m in candidates:
        ok = 0
        for v in lengths:
            n = max(1, round(v / m))
            if abs(v - n * m) <= max(slack[0], slack[1] * v):
                ok += 1
        shares[m] = round(ok / len(lengths), 3)
    good = [m for m in candidates if shares[m] >= share]
    best = max(good) if good else max(candidates, key=lambda m: (shares[m], m))
    return best, shares[best], shares


def curve_radii(points, closed, step=CURVE_STEP):
    """The smooth curved stretches of a line: [dict(radius, length, turn (degrees))], each where the line turns by
    CURVE_TURN or more along CURVE_LENGTH or more with its radii (measured at points `step` apart, each through the
    points CURVE_SPAN before and after it) within CURVE_SPREAD of their middle."""
    pts = np.asarray(points, float)
    if len(pts) < 3:
        return []
    d, total = kit._along(pts, closed)
    n = max(4, int(total // step))
    q = kit.resample(pts, closed, n)
    m = len(q)
    seg_len = total / (m if closed else m - 1)
    span = max(1, int(round(CURVE_SPAN / max(seg_len, 1e-9))))     # (a radius over points CURVE_SPAN either side:
    radius = np.full(m, np.inf)                                    # a game piece's chords are coarser than a step)
    turn = np.zeros(m)
    for k in range(m):
        if not closed and (k < span or k > m - 1 - span):
            continue
        a, b, c = q[(k - span) % m], q[k], q[(k + span) % m]
        ab, bc, ca = np.linalg.norm(b - a), np.linalg.norm(c - b), np.linalg.norm(a - c)
        area2 = np.linalg.norm(np.cross(b - a, c - a))
        if area2 > 1e-9:
            radius[k] = ab * bc * ca / (2 * area2)
        u, v = b - q[(k - 1) % m], q[(k + 1) % m] - b
        if np.linalg.norm(u) > 1e-9 and np.linalg.norm(v) > 1e-9:
            turn[k] = math.degrees(math.acos(max(-1.0, min(1.0, float(u @ v) / (np.linalg.norm(u) * np.linalg.norm(v))))))
    out = []
    k = 0
    seg = total / (m if closed else m - 1)
    while k < m:
        if not np.isfinite(radius[k]) or radius[k] > 20000:
            k += 1
            continue
        run = [k]
        j = k + 1
        while j < m and np.isfinite(radius[j]) and abs(radius[j] - np.median(radius[run])) <= CURVE_SPREAD * np.median(radius[run]):
            run.append(j)
            j += 1
        length = len(run) * seg
        turned = float(turn[run].sum())
        if length >= CURVE_LENGTH and turned >= CURVE_TURN:
            out.append(dict(radius=round(float(np.median(radius[run])), 1), length=round(length, 1),
                            turn=round(turned, 1)))
        k = j
    return out


def family(pieces, detail=DETAIL, ground=None):
    """The family's numbers (the module's notes) from placed pieces."""
    if not pieces:
        raise ValueError('a family of no pieces')
    boxes = [_world_box(pc) for pc in pieces]
    sides = [_sides(pc) for pc in pieces]
    large = [k for k, s in enumerate(sides) if s.max() > detail]
    small = [k for k, s in enumerate(sides) if s.max() <= detail]
    floor = float(min(b[0][2] for b in boxes)) if ground is None else float(ground)
    lengths = [float(v) for k in large for v in sides[k][:2]]
    module, share, shares = module_of(lengths)
    common = Counter(int(round(v / 4.0) * 4) for v in lengths if v >= LEAST_SIDE).most_common(8)
    tops = [float(boxes[k][1][2]) - floor for k in large]
    upright = [float(boxes[k][1][2]) - floor for k in large if sides[k][2] >= 0.5 * max(sides[k][0], sides[k][1])]
    tops_common = Counter(int(round(t / 8.0) * 8) for t in tops).most_common(8)
    wall = Counter(int(round(t / 8.0) * 8) for t in upright).most_common(1)
    radii = []
    for k in large:
        pc = pieces[k]
        if sides[k].max() < 192:
            continue
        mid = (boxes[k][0][2] + boxes[k][1][2]) / 2
        for c in kit.outline(pc, mid)['chains']:
            for r in curve_radii(c['points'], c['closed']):
                radii.append(dict(r, piece=pc.name, mesh=pc.mesh, where='plan'))
        lo, hi = pc.positions.min(axis=0), pc.positions.max(axis=0)
        run = 0 if hi[0] - lo[0] >= hi[1] - lo[1] else 1
        plane = '%s=%g' % ('xy'[run], (lo[run] + hi[run]) / 2)
        for c in kit.section(pc, plane, 'piece')['chains']:
            scale = float(np.linalg.norm(pc.matrix[:3, :3], axis=0).mean())
            for r in curve_radii(np.array(c['points']) * scale, c['closed']):
                radii.append(dict(r, piece=pc.name, mesh=pc.mesh, where='across'))
    radius_common = Counter(int(round(r['radius'] / 16.0) * 16) for r in radii).most_common(8)
    surface = {}
    colours, textures, texels = {}, {}, {}
    large_area = 0.0
    for k, pc in enumerate(pieces):
        d = kit.density(pc)
        for s in d['slots']:
            m = s['material'] or '(none)'
            surface[m] = surface.get(m, 0.0) + s['area']
            if k in large:
                large_area += s['area']
            if pc.colours.get(s['slot']) is not None:
                colours.setdefault(m, pc.colours[s['slot']])
            if s.get('texture'):
                textures.setdefault(m, s['texture'])
            if s.get('texelsPerUnit'):
                texels.setdefault(m, []).append((s['texelsPerUnit']['u'][1], s['texelsPerUnit']['v'][1], s['area']))
    total = sum(surface.values()) or 1.0
    materials = []
    for m, a in sorted(surface.items(), key=lambda kv: -kv[1]):
        rec = dict(material=m, share=round(a / total, 3), area=round(a, 1), colour=colours.get(m),
                   texture=textures.get(m))
        if m in texels:
            rows = np.array(texels[m], float)
            rec['texelsPerUnit'] = [round(float(np.average(rows[:, 0], weights=rows[:, 2])), 3),
                                    round(float(np.average(rows[:, 1], weights=rows[:, 2])), 3)]
        materials.append(rec)
    by_mesh = {}
    for k in small:
        by_mesh.setdefault(pieces[k].mesh, []).append(k)
    details = []
    for mesh, ks in sorted(by_mesh.items(), key=lambda kv: -len(kv[1])):
        centres = np.array([(boxes[k][0] + boxes[k][1]) / 2 for k in ks])
        if len(centres) > 1:
            dd = np.linalg.norm(centres[:, None, :] - centres[None, :, :], axis=2)
            np.fill_diagonal(dd, np.inf)
            apart = round(float(np.median(dd.min(axis=1))), 1)
        else:
            apart = None
        details.append(dict(mesh=mesh, count=len(ks), apart=apart,
                            height=round(float(np.median(centres[:, 2])) - floor, 1),
                            every=round(large_area / len(ks), 1) if large_area else None))
    return dict(pieces=len(pieces), large=len(large), small=len(small), ground=round(floor, 2),
                meshes=dict(Counter(pc.mesh for pc in pieces).most_common()),
                module=dict(module=module, share=share, shares=shares, commonLengths=common),
                heights=dict(common=tops_common, wallTop=wall[0][0] if wall else None,
                             crest=round(max(tops), 1) if tops else None),
                radii=dict(common=radius_common, curves=radii[:200]),
                materials=materials, surface=round(total, 1), largeSurface=round(large_area, 1),
                details=details, detailEvery=round(large_area / len(small), 1) if small and large_area else None)


def read_family(p, building=None, box=None, grow=48.0, info=True):
    """The pieces of map `p` (a viewer Package of the install's map) in a building (its name or number among the
    level's: its floors' lists and what stands in their boxes) or in a box ([x0, y0, z0, x1, y1, z1]): each read by
    kit.read_install (with kit.material_info where `info`): a piece that a floor lists, or whose world box lies
    wholly in a box grown by `grow` (so the map's ground and plants round it are left out)."""
    import geometry
    import lightmap_texels
    boxes, listed = [], set()
    if building is not None:
        found = geometry.buildings(p)
        b = next((x for x in found if x['name'] == str(building)), None)
        if b is None and str(building).isdigit() and int(building) < len(found):
            b = found[int(building)]
        if b is None:
            raise SystemExit('no building %s in %s (it has %s)' % (building, p.path.name,
                                                                   ', '.join(x['name'] for x in found) or 'none'))
        for f in b['floors']:
            boxes += [(lo, hi) for lo, hi in f['boxes']]
            listed |= set(f['residents'])
    if box is not None:
        boxes.append((np.array(box[:3], float), np.array(box[3:], float)))
    if not boxes:
        raise SystemExit('a family is a building or a box')
    level = p.by_name['TheWorld.PersistentLevel']
    pieces = []
    for a in range(1, len(p.exports) + 1):
        if p.exports[a - 1]['outer'] != level:
            continue
        comp = p.own(a, 'StaticMeshComponent') or p.own(a, 'FracturedStaticMeshComponent')
        mi = p.effective(comp, 'StaticMesh', 0) if comp else 0
        if not mi or mi < 0:
            continue
        try:
            m = lightmap_texels.world_matrix(p, comp)
        except ValueError:
            continue
        centre = m[:3, 3]
        if a not in listed and not any(np.all(centre >= lo - grow) and np.all(centre <= hi + grow) for lo, hi in boxes):
            continue
        try:
            pc = kit.read_install(p, p.name(a).split('.')[-1])
        except (SystemExit, Exception):  # noqa: BLE001  (a piece that does not read: left out)
            continue
        if a not in listed:
            # (one the floors don't list stands wholly in a box: the map's ground and plants round it are no part)
            wlo, whi = _world_box(pc)
            if not any(np.all(wlo >= lo - grow) and np.all(whi <= hi + grow) for lo, hi in boxes):
                continue
        if info:
            kit.material_info(p, pc)
        if len(pc.triangles):
            pieces.append(pc)
    return pieces


def draw(result, pieces, path, size=900):
    """A plan of the family into the PNG `path`: each large piece's footprint, coloured by its main material, each
    detail a dot, with the module, heights and plainness written beside."""
    from PIL import Image, ImageDraw
    boxes = [_world_box(pc) for pc in pieces]
    lo = np.min([b[0] for b in boxes], axis=0)
    hi = np.max([b[1] for b in boxes], axis=0)
    span = max(float((hi - lo)[:2].max()), 1.0)
    scale = (size - 40) / span
    img = Image.new('RGB', (size + 320, size), 'white')
    g = ImageDraw.Draw(img)
    mats = [m['material'] for m in result['materials']]

    def at(x, y):
        return (20 + (x - lo[0]) * scale, size - 20 - (y - lo[1]) * scale)
    for pc, (blo, bhi) in zip(pieces, boxes):
        side = _sides(pc).max()
        if side <= DETAIL:
            x, y = at((blo[0] + bhi[0]) / 2, (blo[1] + bhi[1]) / 2)
            g.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(200, 40, 40))
            continue
        main = Counter(pc.material(s) for s in pc.slots).most_common(1)[0][0]
        colour = kit.PALETTE[mats.index(main) % len(kit.PALETTE)] if main in mats else (128, 128, 128)
        x0, y0 = at(blo[0], blo[1])
        x1, y1 = at(bhi[0], bhi[1])
        g.rectangle([x0, y1, x1, y0], outline=colour, width=2)
    lines = ['%d pieces (%d large, %d details)' % (result['pieces'], result['large'], result['small']),
             'module %s (%.0f%%)' % (result['module']['module'], 100 * result['module']['share']),
             'wall top %s, crest %s' % (result['heights']['wallTop'], result['heights']['crest']),
             'radii %s' % ', '.join(str(r) for r, _ in result['radii']['common'][:5]),
             'a detail every %s sq units' % result['detailEvery'], '']
    for k, m in enumerate(result['materials'][:12]):
        lines.append('%d%% %s' % (round(100 * m['share']), m['material'].split('.')[-1]))
    for k, text in enumerate(lines):
        colour = 'black'
        if k >= 6 and k - 6 < len(result['materials']):
            colour = kit.PALETTE[(k - 6) % len(kit.PALETTE)]
        g.text((size + 10, 20 + 16 * k), text, fill=colour)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return path
