"""Does a made thing belong (made-shells plan, stage S7, section 8.5): numbers first, then eyes that are not the
maker's. Run from check.py, which reads the target; every finding is to judge.

- F1 against its kit (given a family's numbers, kit_family.family's JSON: `kit.py kit <map> <building|box>`): the
  made pieces' materials the family has not got; their level sides on the family's module (a share, against the
  family's MODULE_SHARE); their tops against the family's crest; and how plain they are: one of the game's small
  pieces (no side over kit_family.DETAIL) within 32 of a made surface every so many square units, against the
  family's `detailEvery` (more than twice as plain is a finding: a made surface is nearly always too plain).
- F2 side by side: sheets.pair (the same views of a made thing and the game's), run by hand for a brief.
- F3 a second pair of eyes: `brief()` writes the pictures under letters, the made one among the game's, with fixed
  questions for an agent that has seen none of the work, and keeps the key apart.
- F4 what was objected to before: OBJECTIONS, each tied to the checks that catch it; a report lists each with the
  findings of those checks.
- F5 where it stands: a made piece's lowest open edges that lie about level, with nothing under them within 2 (a gap
  under a hull, by rays straight down to whatever stands below, or a prefab stage's hidden ground), and the tiles under a
  made piece with less than HEADROOM over their middles (a soldier can't stand there: F-71, F-311), where the piece
  stands 24 or more over the ground there (a wall standing on it is not something to walk under). On a built map, the
  game's own rule too (F-313): the tiles under a made piece that an engine line finds a floor on but the map leaves
  without one, because the piece's collision fills the tile over it at its middle (`lost_floors`: the build's
  standing-room step, tile_build.py); where its drawing stands HEADROOM or more over them they must be none (its
  collision comes lower than it looks: a chord under an arch), and where nothing of it is drawn over their middles
  they are to judge (a tile the piece stands too near, as inside a tight curve).
- F6 natural ground: each made ground shape (role 'ground', found as ground_checks.grounds finds them) measured as
  kit_land measures the game's ground (its crest's and foot's longest straight run, its faces' slopes, its roughness
  at each grain, the slope bands of its drawn area), with the share of its steep faces painted toward the steep
  colour and of its level ones toward the level colour. Its straight runs longer than STRAIGHT are a finding (the
  first thing that gives made ground away), and, given a game piece's numbers (`--like`, kit_land.land's JSON):
  straight runs over LIKE_RUN times the game's, faces' slopes spread under half the game's, and a roughness at a grain
  off the game's by more than ROUGH_OFF times. Texture stretch on its steep faces and a pattern seen twice are T1's and
  T5's.
"""
import json
import math
from pathlib import Path
import random
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import paths  # noqa: E402
paths.use('shapes', 'bake', 'upk', 'viewer')
import geometry  # noqa: E402
from geometry import TILE  # noqa: E402
import check  # noqa: E402
from check import Finding, JUDGE, MUST  # noqa: E402

CODES = ('F1', 'F4', 'F5', 'F6')
NAMES = dict(F1='against its kit', F4='objected to before', F5='where it stands', F6='natural ground')
HEADROOM = 150.0        # F5: clear over a tile's middle a soldier needs (F-71)
STANDS = 24.0           # F5: a piece this low over the ground there stands on it
GAP = 2.0               # F5: a hull's edge this far over what is below is a gap
NEAR_DETAIL = 32.0      # F1: a small piece this near a made surface is a detail on it
PLAIN = 2.0             # F1: this many times plainer than the family is a finding
STRAIGHT = 288.0        # F6: a crest or foot running straight this far (three tiles) gives made ground away
LIKE_RUN = 1.5          # F6: straight runs this many times the game piece's
ROUGH_OFF = 2.0         # F6: a roughness this many times over or under the game piece's at a grain
PAINTED = 0.5           # F6: steep faces (over 45 degrees) or level ones (under 15) painted their colour under this share

# F4: what was objected to before, each with the checks that catch it (a new objection adds a line, and where no
# check catches it, a check)
OBJECTIONS = [
    dict(what='a piece through a wall into a room', checks=['G5']),
    dict(what='bare ground where a floor belongs', checks=['P1']),
    dict(what='a thing floating in an opening with no frame', checks=['G3', 'G4']),
    dict(what='a gap between a rim and a roof', checks=['G1', 'G4']),
    dict(what='a flat plate standing in for a roof', checks=['F1']),
    dict(what='a surface nothing like its neighbours', checks=['G4', 'T2', 'F1']),
    dict(what='a lip where a made roof meets a game shell (EXP-111, F-312)', checks=['G4']),
    dict(what='a curved surface lit in flat facets (EXP-111, F-309)', checks=['G7']),
    dict(what='a texture crushed into lines or moire (EXP-111)', checks=['T1', 'T5']),
    dict(what='a vault or overhang too low to walk under (EXP-111, F-311)', checks=['F5']),
    dict(what='a made shape blurred or blotched in its light (EXP-111, F-310)', checks=['L1', 'L2']),
    dict(what='made ground with long straight crests or feet, or even slopes', checks=['F6']),
]


def objections(findings, ran=None):
    """For each objection, the findings of its checks: [dict(what, checks, ran (whether any of its checks was run:
    `ran` the codes run, None all), mustBeNone, toJudge, first)]."""
    out = []
    for o in OBJECTIONS:
        mine = [f for f in findings if f.code in o['checks']]
        out.append(dict(what=o['what'], checks=o['checks'], ran=ran is None or any(c in ran for c in o['checks']),
                        mustBeNone=sum(f.list == check.MUST for f in mine),
                        toJudge=sum(f.list == JUDGE for f in mine), first=mine[0].what if mine else None))
    return out


# ---------------------------------------------------------------- F5 where it stands

def _down(rays, points, far=2000.0):
    got = rays.hit(points, np.broadcast_to([0.0, 0.0, -1.0], points.shape), far=far)
    return got['distance']


def lost_floors(m, world, tiles, made):
    """The game's standing-room step (tile_build.standing_room) asked of a built map: of `tiles`, those an engine line
    finds a floor on (tile_build.find_floor) that the map (`m`, a tile_links.Map or alike: flag, position, inside)
    leaves without one, the tile over it filled whole (occupied, not partly), with a piece named in `made` in that
    tile's middle box (tile_build.SMALL, the occupancy step's). A tile itself filled whole is left out: it loses its
    floor by the standing-room step's first rule (a tile inside a wall or a solid, as a thick wall's own tiles), not
    by the box over it. {name: [(tile, floor point)]}."""
    import tile_build
    import tile_links
    out = {}
    for t in tiles:
        t = tuple(int(v) for v in t)
        up = (t[0], t[1], t[2] + 1)
        if not (m.inside(t) and m.inside(up)) or m.flag(t) & tile_build.FLOOR or not tile_links.full(m.flag(up)):
            continue
        if tile_links.full(m.flag(t)) and not m.flag(t) & tile_build.RAMP:
            continue
        floor = tile_build.find_floor(world, m.position(t))
        if floor is None:
            continue
        box = m.position(up) + (0, 0, 16.0 + tile_build.LIFT)
        fill = {pc.name for pc, _ in world.overlaps(box, tile_build.SMALL, 'occupancy') if tile_build._occupies(pc)}
        for name in fill & set(made):
            out.setdefault(name, []).append((t, np.asarray(floor['loc'], float)))
    return out


def _tile_world(target):
    """(map, world) of the built map, or (None, None) where it has none or its tiles don't read."""
    if getattr(target, 'p', None) is None:
        return None, None
    try:
        import tile_links
        import tile_world
        return tile_links.Map(target.p), tile_world.World(target.p)
    except Exception:  # noqa: BLE001  a map whose tiles don't read: the rays alone
        return None, None


def f5_stands(target, made, gap=GAP, headroom=HEADROOM, stands=STANDS):
    """F5: ([Finding], numbers)."""
    scene = target.scene
    out, rows = [], []
    tm, tw = _tile_world(target) if made else (None, None)
    for k in made:
        pk = scene.pieces[k]
        t = scene.of(k)
        others = scene.subset([j for j in range(len(scene.pieces)) if j != k and not _scenery(scene.pieces[j])])
        rays = others.rays() if len(others.tris) else None
        ground = target.ground

        def below(points):
            d = _down(rays, points) if rays is not None else np.full(len(points), np.inf)
            if ground is not None:
                d = np.minimum(d, np.where(points[:, 2] >= ground, points[:, 2] - ground, np.inf))
            return d
        row = dict(piece=pk.label)
        # a gap under its lowest open edges
        segs = geometry.open_edges(scene.tris[t])[0]
        if len(segs):
            segs = np.asarray(segs, float).reshape(-1, 2, 3)
            low = pk.lo[2] + 24.0
            # its lowest edges that lie about level (an upright edge, a cut's or an end's, says nothing of a gap)
            rise = np.abs(segs[:, 1, 2] - segs[:, 0, 2])
            keep = (segs[:, :, 2].max(1) <= low) & (rise <= 0.5 * np.linalg.norm(segs[:, 1] - segs[:, 0], axis=1))
            if keep.any():
                s = segs[keep]
                length = np.linalg.norm(s[:, 1] - s[:, 0], axis=1)
                n = np.maximum(1, np.ceil(length / 8.0).astype(int))
                pts = np.concatenate([s[i, 0] + (s[i, 1] - s[i, 0]) * ((np.arange(n[i]) + 0.5) / n[i])[:, None]
                                      for i in range(len(s))])
                d = below(pts + [0, 0, -0.01])
                open_ = (d > gap) & (d < 400.0)
                row['edgeSamples'] = int(len(pts))
                row['gapSamples'] = int(open_.sum())
                if open_.sum() >= 3:
                    worst = int(np.argmax(np.where(open_, d, -1)))
                    out.append(Finding('F5', JUDGE, '%s: its lowest edges stand off what is under them at %d of %d '
                                       'places, up to %.1f (a gap under the hull)' % (
                                           pk.label, int(open_.sum()), len(pts), float(d[worst])),
                                       place=pts[worst], pieces=[pk.label], size=float(d[worst])))
        # headroom over the tiles under it
        corner = _corner(target)
        x0, y0 = math.floor((pk.lo[0] - corner[0]) / TILE), math.floor((pk.lo[1] - corner[1]) / TILE)
        x1, y1 = math.ceil((pk.hi[0] - corner[0]) / TILE), math.ceil((pk.hi[1] - corner[1]) / TILE)
        mids = np.array([[corner[0] + (i + 0.5) * TILE, corner[1] + (j + 0.5) * TILE, pk.hi[2] + 8.0]
                         for i in range(x0, x1) for j in range(y0, y1)], float).reshape(-1, 3)
        low, tiles = [], 0
        if len(mids):
            under = below(mids)
            floor_z = mids[:, 2] - under
            ok = np.isfinite(floor_z)
            mine = scene.subset([k]).rays()
            starts = np.stack([mids[:, 0], mids[:, 1], np.where(ok, floor_z, 0.0) + 8.0], 1)
            up = mine.hit(starts, np.broadcast_to([0.0, 0.0, 1.0], starts.shape), far=headroom)
            h = up['distance'] + 8.0
            # a ceiling over the tile: the ray up meets a face looking down at it (its front). From inside a wall
            # standing on the ground it meets the wall's top from behind; a face drawn both sides (two coincident
            # triangles) is looked at once more just past the first
            front = up['front'].copy()
            again = ok & (up['triangle'] >= 0) & ~front
            if again.any():
                more = mine.hit(starts[again] + [0, 0, 0.0] + np.stack([np.zeros(again.sum()), np.zeros(again.sum()),
                                                                          up['distance'][again] + 0.02], 1),
                                np.broadcast_to([0.0, 0.0, 1.0], (int(again.sum()), 3)), far=0.3)
                front[np.nonzero(again)[0]] = (more['triangle'] >= 0) & more['front']
            hit = ok & (up['triangle'] >= 0) & front
            tiles = int(hit.sum())
            bad = hit & (h >= stands) & (h < headroom)
            low = [(starts[i] - [0, 0, 8.0], float(h[i])) for i in np.nonzero(bad)[0]]
        row['tilesUnder'] = tiles
        row['lowTiles'] = len(low)
        if tm is not None:
            z0, z1 = tm.at(pk.lo)[2] - 3, tm.at(pk.hi)[2]
            under = [(i, j, z) for i in range(x0, x1) for j in range(y0, y1) for z in range(max(0, z0), z1 + 1)]
            lost = lost_floors(tm, tw, under, [pk.name]).get(pk.name, [])
            row['lostFloors'] = len(lost)
            if lost:
                pts = np.array([q for _, q in lost], float)
                mine = scene.subset([k]).rays()
                up = mine.hit(pts + [0, 0, 8.0], np.broadcast_to([0.0, 0.0, 1.0], pts.shape), far=1000.0)
                h = np.where(up['triangle'] >= 0, up['distance'] + 8.0, np.inf)
                # under its drawing, with room under it as drawn: a trap (must be none); beside it, nothing of it
                # over the tile's middle: a tile the piece stands too near (to judge)
                tall = np.isfinite(h) & (h >= headroom)
                beside = ~np.isfinite(h)
                if tall.any():
                    least = float(h[tall].min())
                    out.append(Finding('F5', MUST, '%s takes the floor from %d tiles under it though it is drawn %.0f '
                                       'or more over them: its collision fills the tile over each at its middle (the '
                                       'game\'s standing box, 40 wide, 124 to 156 over its level\'s base: F-313)' % (
                                           pk.label, int(tall.sum()), least),
                                       place=pts[tall].mean(0), pieces=[pk.label], size=least, tiles=int(tall.sum())))
                if beside.any():
                    out.append(Finding('F5', JUDGE, '%s stands within the game\'s standing box of %d tiles\' middles '
                                       'beside it (40 wide, 124 to 156 over its level\'s base: F-313): they get no '
                                       'floor' % (pk.label, int(beside.sum())),
                                       place=pts[beside].mean(0), pieces=[pk.label], tiles=int(beside.sum())))
        rows.append(row)
        if low:
            least = min(h for _, h in low)
            out.append(Finding('F5', JUDGE, '%s stands %.0f to %.0f over the middles of %d tiles under it, less than '
                               'the %.0f a soldier needs: they get no floor (F-71)' % (
                                   pk.label, least, max(h for _, h in low), len(low), headroom),
                               place=np.mean([p for p, _ in low], 0), pieces=[pk.label], size=least,
                               tiles=len(low)))
    return out, dict(pieces=rows)


def _scenery(pc):
    return pc.kind == 'extra' or (pc.lo is not None and float((pc.hi - pc.lo).max()) > geometry.BIG)


def _corner(target):
    """The tile grid's corner (the built map's), else the world's origin."""
    try:
        import tile_links
        return tile_links.Map(target.p).corner
    except Exception:  # noqa: BLE001  a map whose tiles don't read: whole tiles from the origin
        return np.zeros(3)


# ---------------------------------------------------------------- F6 natural ground

def _hex_colour(text):
    """A skin colour's 8 hex digits (the mesh's byte order) as 4 bytes, or None."""
    try:
        return np.frombuffer(bytes.fromhex(str(text)), np.uint8).astype(float) if len(str(text)) == 8 else None
    except ValueError:
        return None


def paint_shares(shell):
    """How a made ground's skins painted by slope came out: dict(steep (the share, by area, of its faces over 45
    degrees whose corners are nearer the steep colour than the level one), level (of its faces under 15 nearer the
    level colour), faces (how many faces were looked at)), or None where no skin is painted."""
    import made_shell
    paints = {k: s.get('paint') for k, s in enumerate(shell.get('skins') or []) if isinstance(s, dict) and s.get('paint')}
    if not paints:
        return None
    faces = made_shell.faces_of(shell)
    steep = [0.0, 0.0]
    level = [0.0, 0.0]
    n = 0
    for poly in faces.polys:
        paint = paints.get(poly.get('slot'))
        cols = poly.get('colours')
        if not paint or not cols:
            continue
        lv, st = _hex_colour(paint.get('level')), _hex_colour(paint.get('steep'))
        if lv is None or st is None:
            continue
        pts = np.asarray(poly['points'], float)
        cross = np.cross(pts[1] - pts[0], pts[2] - pts[0])
        area = float(np.linalg.norm(cross)) / 2
        if area <= 0:
            continue
        deg = math.degrees(math.acos(max(-1.0, min(1.0, abs(cross[2]) / (2 * area)))))
        c = np.mean([np.frombuffer(bytes(x), np.uint8).astype(float) for x in cols], 0)
        toward_steep = np.linalg.norm(c - st) < np.linalg.norm(c - lv)
        n += 1
        if deg > 45:
            steep[0] += area * toward_steep
            steep[1] += area
        elif deg < 15:
            level[0] += area * (not toward_steep)
            level[1] += area
    share = lambda v: round(v[0] / v[1], 3) if v[1] else None  # noqa: E731
    return dict(steep=share(steep), level=share(level), faces=n)


def ground_findings(label, m, paint, like=None, straight=STRAIGHT, place=None, pieces=()):
    """F6's findings for one made ground: its measure `m` (kit_land.measure), its `paint` (paint_shares), against
    a game piece's numbers `like` where given."""
    out = []
    runs = {k: v for k, v in (m.get('straight') or {}).items() if v}
    theirs = (like or {}).get('straight') or {}
    for edge, run in runs.items():
        limit = straight
        if theirs.get(edge):
            limit = max(limit, LIKE_RUN * float(theirs[edge]))
        if run > limit:
            out.append(Finding('F6', JUDGE, '%s: its %s runs straight for %.0f (%s): made ground shows itself by '
                               'its straight lines' % (label, edge, run, 'the game piece\'s %.0f' % theirs[edge]
                                                      if theirs.get(edge) else 'over %.0f' % straight),
                               place=place, pieces=list(pieces), size=float(run), edge=edge))
    if like:
        mine_s, their_s = (m.get('faces') or {}).get('slope'), (like.get('faces') or {}).get('slope')
        if mine_s and their_s and their_s.get('p90') is not None and mine_s.get('p90') is not None:
            spread, theirs_spread = mine_s['p90'] - mine_s['p10'], their_s['p90'] - their_s['p10']
            if theirs_spread > 0 and spread < 0.5 * theirs_spread:
                out.append(Finding('F6', JUDGE, '%s: its faces\' slopes are even, %.0f to %.0f degrees, where the '
                                   'game piece\'s run %.0f to %.0f' % (label, mine_s['p10'], mine_s['p90'],
                                                                       their_s['p10'], their_s['p90']),
                                   place=place, pieces=list(pieces), size=float(spread)))
        mine_r = ((m.get('roughness') or {}).get('faces') or {})
        their_r = ((like.get('roughness') or {}).get('faces') or {})
        for grain, v in mine_r.items():
            t = their_r.get(grain)
            if v is None or not t:
                continue
            if v > ROUGH_OFF * t or v < t / ROUGH_OFF:
                out.append(Finding('F6', JUDGE, '%s: its faces\' roughness at grain %s is %.2f, the game '
                                   'piece\'s %.2f' % (label, grain, v, t), place=place, pieces=list(pieces),
                                   size=float(v), grain=grain))
    if paint:
        for key, words in (('steep', 'steep faces toward the steep colour'),
                           ('level', 'level faces toward the level colour')):
            if paint.get(key) is not None and paint[key] < PAINTED:
                out.append(Finding('F6', JUDGE, '%s: only %.0f%% of its %s' % (label, 100 * paint[key], words),
                                   place=place, pieces=list(pieces), size=float(paint[key])))
    return out


def f6_ground(target, like=None, straight=STRAIGHT):
    """F6: ([Finding], numbers) for the target's made ground shapes, against a game piece's numbers `like` (kit_land
    .land's dict) where given."""
    import ground_checks
    import kit_land
    scene = target.scene
    found = [g for g in ground_checks.grounds(target) if g.piece]
    if not found:
        return [], {}
    line = target.ground
    if getattr(target, 'p', None) is not None:
        try:
            line = kit_land.level_line(target.p)['line']
        except Exception:  # noqa: BLE001  a map whose tiles don't read: its ground
            pass
    out, rows = [], []
    for g in found:
        tris = scene.tris[np.isin(scene.owner, g.piece)]
        if not len(tris):
            continue
        m = kit_land.measure(tris, line)
        label = ', '.join(scene.pieces[k].label for k in g.piece)
        place = tris.reshape(-1, 3).mean(0)
        row = dict(ground=g.label, piece=label, straight=m.get('straight'), faces=m.get('faces'),
                   roughness=m.get('roughness'), slopes=m.get('slopes'), paint=paint_shares(g.shell))
        rows.append(row)
        out += ground_findings(g.label, m, row['paint'], like, straight, place=place, pieces=[label])
    return out, dict(grounds=rows, like=(like or {}).get('piece'))


# ---------------------------------------------------------------- F1 against its kit

def f1_kit(target, made, family, detail=None, near=NEAR_DETAIL, plain=PLAIN):
    """F1 against a family's numbers (kit_family.family's dict): ([Finding], numbers)."""
    import kit_family
    scene = target.scene
    detail = detail or kit_family.DETAIL
    out = []
    if not made or not family:
        return out, {}
    names = {m['material'].split('.')[-1] for m in family.get('materials', [])}
    mats = {}
    for k in made:
        for m in np.unique(scene.material[scene.of(k)]):
            name = check._material_name(target.p, int(m)).split('.')[-1]
            mats.setdefault(name, []).append(scene.pieces[k].label)
    strange = {m: pcs for m, pcs in mats.items() if m not in names}
    for m, pcs in strange.items():
        out.append(Finding('F1', JUDGE, '%s draws %s, which the family\'s pieces do not' % (', '.join(sorted(set(pcs))),
                                                                                         m),
                           place=None, pieces=sorted(set(pcs)), material=m))
    module = (family.get('module') or {}).get('module')
    lengths = []
    for k in made:
        pk = scene.pieces[k]
        lengths += [float(v) for v in (pk.hi - pk.lo)[:2] if v >= kit_family.LEAST_SIDE]
    share = None
    if module and lengths:
        whole = [abs(v - module * round(v / module)) <= max(kit_family.MODULE_SLACK[0],
                                                             kit_family.MODULE_SLACK[1] * v) for v in lengths]
        share = sum(whole) / len(whole)
        if share < kit_family.MODULE_SHARE:
            out.append(Finding('F1', JUDGE, 'the made pieces\' sides are whole %ds for %d%% of them (the family\'s '
                               'own: %d%%)' % (module, round(100 * share), round(100 * family['module']['share'])),
                               pieces=[scene.pieces[k].label for k in made], size=share))
    crest = (family.get('heights') or {}).get('crest')
    ground = family.get('ground')
    if crest is not None:
        floor = target.ground if target.ground is not None else min(scene.pieces[k].lo[2] for k in made)
        for k in made:
            pk = scene.pieces[k]
            top = float(pk.hi[2] - floor)
            if top > crest + 32.0:
                out.append(Finding('F1', JUDGE, '%s stands %.0f high, over the family\'s crest of %.0f' % (
                    pk.label, top, crest), place=(pk.lo + pk.hi) / 2, pieces=[pk.label], size=top - crest))
    # how plain: the game's small pieces near the made surfaces, one every so many square units
    surface = float(sum(scene.area[scene.of(k)].sum() for k in made))
    small = [j for j, pc in enumerate(scene.pieces) if not pc.made and pc.lo is not None and not _scenery(pc)
             and float((pc.hi - pc.lo).max()) <= detail]
    grid = check.TriangleGrid(np.concatenate([scene.tris[scene.of(k)] for k in made]), near, cell=64.0)
    on = [j for j in small if np.isfinite(grid.distances(((scene.pieces[j].lo + scene.pieces[j].hi) / 2)[None]))[0]]
    every = surface / len(on) if on else math.inf
    kit_every = family.get('detailEvery')
    numbers = dict(materials=sorted(mats), strange=sorted(strange), module=module, onModule=share, surface=surface,
                   details=len(on), every=None if math.isinf(every) else every, familyEvery=kit_every)
    if kit_every and every > plain * kit_every:
        out.append(Finding('F1', JUDGE, 'the made surfaces are plain: %s against the family\'s one small piece every '
                           '%.0f square units' % ('no small piece near them' if not on else
                                                  'one small piece every %.0f' % every, kit_every),
                           pieces=[scene.pieces[k].label for k in made],
                           size=None if math.isinf(every) else every / kit_every))
    return out, numbers


# ---------------------------------------------------------------- F3 a second pair of eyes

QUESTIONS = [
    'Which of these pictures shows a thing that is not the game\'s own work, and what gives it away?',
    'In each picture, what looks unfinished, floating, cut off, out of scale, repeated or mismatched? Say where.',
    'Mark each place where two surfaces meet that you can see: good, plain or wrong, and why.',
    'Does any surface look flat where it should be curved, or lit in facets?',
    'Does any texture look stretched, crushed into lines, blurred or repeated in an obvious pattern?',
]


def brief(pictures, out, seed=None, title='a set of pictures'):
    """F3: copy `pictures` ([(path, is_made)]) into `out` under letters in a shuffled order and write `brief.md` (the
    fixed questions, the letters, nothing of which is made) and `key.json` (which letter is which, for whoever asks:
    keep it from the agent). Returns (brief path, key path)."""
    import shutil
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    order = list(pictures)
    random.Random(seed).shuffle(order)
    key, lines = {}, []
    for i, (path, made) in enumerate(order):
        letter = chr(ord('A') + i)
        name = '%s%s' % (letter, Path(path).suffix or '.png')
        shutil.copyfile(path, out / name)
        key[letter] = dict(source=str(path), made=bool(made))
        lines.append('- %s: `%s`' % (letter, name))
    text = ['# A second pair of eyes: %s' % title, '',
            'These pictures show pieces of a tactical game\'s maps, each from the game\'s own camera or close by. Some '
            'may be the game\'s own work and some may not. You have not seen how any of them was made; answer from '
            'the pictures alone, and say "can\'t tell" where you can\'t.', '', '## The pictures', ''] + lines + \
        ['', '## Questions', ''] + ['%d. %s' % (i + 1, q) for i, q in enumerate(QUESTIONS)] + \
        ['', 'Answer each question for each picture by its letter, in short lines.', '']
    (out / 'brief.md').write_text('\n'.join(text), encoding='utf-8', newline='\n')
    (out / 'key.json').write_text(json.dumps(key, indent=1), encoding='utf-8', newline='\n')
    return out / 'brief.md', out / 'key.json'


# ---------------------------------------------------------------- all of them

def run(target, opts, wanted):
    """The F checks asked for: ([Finding], numbers)."""
    need = [c for c in CODES if wanted(c)]
    out, numbers = [], {}
    made = [k for k in target.own if target.scene.pieces[k].made and target.scene.pieces[k].kind != 'extra']
    if 'F5' in need:
        got, numbers['F5'] = f5_stands(target, made)
        out += got
    if 'F1' in need and opts.get('family'):
        got, numbers['F1'] = f1_kit(target, made, opts['family'])
        out += got
    elif 'F1' in need:
        numbers['F1'] = dict(skipped="no family's numbers given (--family)")
    if 'F6' in need:
        got, numbers['F6'] = f6_ground(target, opts.get('like'))
        out += got
    return out, numbers
