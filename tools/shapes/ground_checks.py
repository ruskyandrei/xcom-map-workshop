"""The ground role's play checks on a built map's tiles (the made shells plan, section 8.4: P8 to P12), for the made
shapes of `role: 'ground'` a built map or prefab test holds. Run from check.py with the rest (play_checks.py's Tiles
reads the map's floors and links); grounds() finds the made ground shapes from the document the map was built from
and each one's piece in the built map (its mesh is named for its numbers, made_shell.mesh_name).

- P8 levels: every top (a plate's top, a level area of a rough part) and landing (a sweep's floor where its path
  keeps one height) reads as a floor on its level over all of its tiles (must be none: a tile with no floor, or on
  another level, or a floor of its own under the top, inside its solid: the tile build filled none of those tiles);
  a tile whose middle lies within LIP of the top's edge is judged apart (its floor is the collision's, whose outline
  is simplified by its tolerance).
- P9 ways up: by the game's links (tile_links.Predictor, typed links counted), a soldier's walk and a jumping alien's
  from the ground round it: with the ramp every top is reached (must be none: a top no one reaches); with the ramp's
  tiles taken out, no top is reached by any link (must be none, named with the link and its two tiles; a ground with
  no ramp is reached or not as its maker means, so what reaches it is to judge); a ramp tile
  with no floor, and a tile whose middle meets a face too steep to stand on (its collision there steeper than 45
  degrees: no floor), must be none; each ramp's clear width in tiles and grade, from its numbers.
- P10 feet: under every floor tile's middle on a made ground, its collision against its drawn ground no more than FEET
  apart (must be none); and no step within a tile (to judge).
- P11 slopes: a plan of its level, sloped and steep tiles: a top's tile read sloped (must be none: no cover there,
  F-81), cover standing on a sloped tile, a run of sloped ramp tiles longer than a move with no level one (to judge).
- P12 edges: along each made ground's foot (its faces' and surfaces' bottom edge, from its numbers), its height
  against the map's own ground there: a ledge over FEET (must be none), the map's ground showing through inside its
  foot (to judge). (Whether a face meant to hide what is behind it does is the sheets' to show.)

The predictor is the offline answer; what the game does is experiment E11's to show (F-129, F-301)."""
import json
import math
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import paths  # noqa: E402
paths.use('shapes', 'bake', 'upk', 'viewer')
from geometry import LEVEL, TILE  # noqa: E402

FLOOR, SLOPED_BIT = 0x2000, 0x4000
FEET = 4.0              # P10 and P12: units
LEVEL_SLACK = 8.0       # P8: a floor this near a top's height is on its level
LIP = 12.0              # P8: a tile middle this near a top's edge is judged apart (the collision's tolerance)
STEEP = 45.0
MOVE = 7                # P11: tiles, a soldier's move near enough
STEP = 12.0             # P10: a step within a tile larger than this, between samples 16 apart


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


class Ground:
    """A made ground shape in a built map: label, piece (its scene index, or None), actor (its export), shell (its
    numbers), place (world location), rows (the record's turned axes, made_shell.rotator), tops [dict(outline (world
    plan), z, kind 'top' | 'landing' | 'level')], ramps [dict(floor (world plan), low, high, grade, width)], feet
    [world plan rings], footprint (a world plan ring round it all)."""

    def __init__(self, label, shell, place, rotation):
        import made_shell
        self.label, self.shell = label, shell
        self.place = np.asarray(place, float)
        self.rows = np.array(made_shell.rotator([v * 360.0 / 65536 for v in rotation]), float)
        self.piece = self.actor = None
        self.tops, self.ramps, self.feet = [], [], []
        self.footprint = []
        self._read()

    def world(self, p):
        p = np.asarray(p, float)
        return self.place + p[0] * self.rows[0] + p[1] * self.rows[1] + p[2] * self.rows[2]

    def _read(self):
        import made_shell
        import made_shell_sweep
        import made_shell_surface
        import outline
        crest_all = []
        for k, part in enumerate(self.shell['parts']):
            point, _ = made_shell.placer(part)

            def w(q):
                return self.world(point(q))
            if part['kind'] == 'plate':
                ring = [w((x, y, part['z1'])) for x, y in outline.counter_clockwise(
                    [tuple(p[:2]) for p in part['outline']])]
                z = float(np.mean([r[2] for r in ring]))
                self.tops.append(dict(outline=[(r[0], r[1]) for r in ring], z=z, kind='top', part=k))
                crest_all += [(r[0], r[1]) for r in ring]
            elif part['kind'] == 'surface':
                ring = made_shell_surface._dense(part['outline'], 1.5)
                g = made_shell_surface.Grid(part)
                pts = [w((x, y, g.height(x, y))) for x, y in ring]
                reach = max(o for o, _ in made_shell_surface.edge_points(part))
                offs = made_shell_surface.mitres(ring)
                # (a surface's edge reaches z0 at its foot)
                foot = [w((x + ox * reach, y + oy * reach, g.z0)) for (x, y), (ox, oy) in zip(ring, offs)]
                self.feet.append([tuple(map(float, q)) for q in foot])
                crest_all += [(q[0], q[1]) for q in pts] + [(q[0], q[1]) for q in foot]
            elif part['kind'] == 'sweep':
                path = made_shell_sweep.Path(part['path'], 1.5)
                prof = part['profile']['points']
                foot_uv = min(prof, key=lambda q: q[1])
                foot = [w(path.joint(i, tuple(foot_uv[:2]))) for i in range(len(path.points))]
                if part['path'].get('closed'):
                    self.feet.append([tuple(map(float, q)) for q in foot])
                crest_all += [(q[0], q[1]) for q in foot]
                self._ramp(part, path, w)
            rough = part.get('rough') or {}
            for area in rough.get('level') or []:
                if _num(area.get('z0')) and area.get('z0') == area.get('z1'):
                    ring = [self.world((x, y, area['z0'])) for x, y in area['outline']]
                    self.tops.append(dict(outline=[(r[0], r[1]) for r in ring], z=float(ring[0][2]), kind='level',
                                          part=k))
        if crest_all:
            from scipy.spatial import ConvexHull
            pts = np.array(crest_all)
            try:
                hull = ConvexHull(pts)
                self.footprint = [tuple(pts[v]) for v in hull.vertices]
            except Exception:  # noqa: BLE001  (points in a line: no footprint)
                self.footprint = []
        # (a level area the same as a plate's top is that top)
        seen, tops = set(), []
        for t in self.tops:
            key = (round(t['z'], 1), tuple(sorted((round(x), round(y)) for x, y in t['outline'])))
            if key not in seen:
                seen.add(key)
                tops.append(t)
        self.tops = tops

    def _ramp(self, part, path, w):
        """A sweep's floor: its profile's highest flat stretch along each run; a run that keeps one height a landing,
        a climbing one a ramp's."""
        prof = [tuple(p[:2]) for p in part['profile']['points']]
        top = max(v for _, v in prof)
        flats = [(a, b) for a, b in zip(prof, prof[1:]) if abs(a[1] - top) < 1e-6 and abs(b[1] - top) < 1e-6
                 and abs(a[0] - b[0]) > 1e-6]
        if not flats:
            return
        a, b = flats[0]
        u0, u1 = sorted((a[0], b[0]))
        floor, climbs, low, high, plan, rise = [], False, math.inf, -math.inf, 0.0, 0.0
        for r in path.runs:
            quad = [w(path.joint(r['a'], (u0, top))), w(path.joint(r['b'], (u0, top))),
                    w(path.joint(r['b'], (u1, top))), w(path.joint(r['a'], (u1, top)))]
            za, zb = quad[0][2], quad[1][2]
            low, high = min(low, za, zb), max(high, za, zb)
            if abs(za - zb) < 0.01:
                self.tops.append(dict(outline=[(q[0], q[1]) for q in quad], z=float(za), kind='landing'))
            else:
                climbs = True
                plan += math.hypot(quad[1][0] - quad[0][0], quad[1][1] - quad[0][1])
                rise += abs(zb - za)
            floor.append([(q[0], q[1]) for q in quad])
        if climbs:
            self.ramps.append(dict(floor=floor, low=low, high=high, width=round((u1 - u0) / TILE, 2),
                                   grade=round(math.degrees(math.atan2(rise, max(plan, 1e-6))), 1)))


def grounds(target):
    """The made ground shapes of a target, from the document it was built from: [Ground], each with its piece in the
    built map's scene where one draws its mesh. A shape placed more than once draws one mesh with an actor for each
    record: each record takes, of the pieces drawing each of its meshes, the one whose actor stands nearest its place."""
    import made_shell
    import geometry
    source = (target.source or {}).get('source')
    if not source:
        return []
    doc = json.loads(Path(source).read_text(encoding='utf-8'))
    records = list(doc.get('pieces') or []) + list(doc.get('added') or [])
    shift = target.shift if target.shift is not None and str(doc.get('schema', '')).endswith('/prefab') else None
    out = []
    by_mesh = geometry.mesh_pieces(target.scene)

    def nearest(candidates, place):
        if len(candidates) == 1:
            return candidates[0]
        return min(candidates, key=lambda k: float(np.linalg.norm(np.asarray(
            target.p.effective(target.scene.pieces[k].actor, 'Location', [0.0, 0.0, 0.0]), float) - place)))
    for rec in records:
        g = rec.get('generated') or {}
        if g.get('kind') != 'shell' or (g.get('shell') or {}).get('role') != 'ground':
            continue
        place = np.asarray(rec.get('location', [0, 0, 0]), float) + (shift if shift is not None else 0)
        ground = Ground(rec.get('label') or rec.get('actor', '?').split('.')[-1], g['shell'], place,
                        rec.get('rotation', [0, 0, 0]))
        try:
            names = geometry.shell_mesh_names(g['shell'])
        except made_shell.ShellError:
            names = []
        hits = [nearest(by_mesh[nm], place) for nm in names if nm in by_mesh]
        if hits:
            ground.piece = hits
            ground.actor = {target.scene.pieces[h].actor for h in hits}
        out.append(ground)
    return out


# ---------------------------------------------------------------------------------------------------- helpers
def _inside(q, ring):
    import outline
    return outline.inside(q, ring)


def _edge_distance(q, ring):
    import outline
    return min(outline._distance_to_segment(q, a, b) for a, b in zip(ring, ring[1:] + ring[:1]))


def _middle(tiles, t):
    m = tiles.m
    return (m.corner[0] + TILE * t[0] + TILE / 2, m.corner[1] + TILE * t[1] + TILE / 2)


def _columns(tiles, ring):
    """The tile columns (x, y) whose middles lie inside a world plan ring, with their middles."""
    m = tiles.m
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    i0, i1 = int(math.floor((min(xs) - m.corner[0]) / TILE)), int(math.floor((max(xs) - m.corner[0]) / TILE))
    j0, j1 = int(math.floor((min(ys) - m.corner[1]) / TILE)), int(math.floor((max(ys) - m.corner[1]) / TILE))
    out = []
    for i in range(i0, i1 + 1):
        for j in range(j0, j1 + 1):
            q = (m.corner[0] + TILE * i + TILE / 2, m.corner[1] + TILE * j + TILE / 2)
            if _inside(q, ring):
                out.append(((i, j), q))
    return out


def _floors_in(tiles, column):
    """The floor tiles of a column: [(tile, floor z)]."""
    return sorted(((t, float(loc[2])) for t, loc in tiles.floors.items() if (t[0], t[1]) == column), key=lambda r: r[1])


def _flag(tiles, t):
    return tiles.m.flag(t)


def _down(world, x, y, z_from=1.0e5, z_to=-1.0e5):
    hit = world.trace((x, y, z_from), (x, y, z_to), kind='engine')
    return hit


# ---------------------------------------------------------------------------------------------------- P8 levels
def p8_levels(tiles, grounds_):
    """P8: ([Finding], numbers, {ground label: {tile: top index}} of the tiles read on each top)."""
    from check import Finding, MUST, JUDGE
    out, numbers, on_tops = [], [], {}
    for g in grounds_:
        mine = on_tops.setdefault(g.label, {})
        for k, top in enumerate(g.tops):
            cols = _columns(tiles, top['outline'])
            good, none_, other, lip, inside = [], [], [], [], []
            for col, q in cols:
                floors = _floors_in(tiles, col)
                at = sorted([(abs(z - top['z']), t) for t, z in floors if abs(z - top['z']) <= LEVEL_SLACK])
                near_edge = _edge_distance(q, top['outline']) < LIP
                # (a floor of its own a level or more under the top: inside its solid)
                under = [(t, z) for t, z in floors if z < top['z'] - LEVEL / 2
                         and tiles.m.floor[t].get('actor') in (g.actor or ())]
                if under:
                    inside.append((col, q, under))
                if at:
                    good.append(at[0][1])
                    mine[at[0][1]] = k
                    continue
                elsewhere = [(t, z) for t, z in floors if abs(z - top['z']) < LEVEL]
                (lip if near_edge else (other if elsewhere else none_)).append((col, q, elsewhere))
            for what, rows, list_ in (('no floor', none_, MUST), ('a floor on another level', other, MUST),
                                      ('a floor inside it, under its top (the tile build fills none of them)', inside,
                                       MUST),
                                      ('no floor at its level, its middle within %g of the edge' % LIP, lip, JUDGE)):
                if not rows:
                    continue
                pts = np.array([[q[0], q[1], top['z']] for _, q, _ in rows])
                where = ', '.join('(%d, %d)%s' % (c[0], c[1], (' at %.0f' % e[0][1]) if e else '') for c, _, e in rows[:6])
                out.append(Finding('P8', list_, '%s: %d tile%s of its %s at %.0f %s %s: %s' % (
                    g.label, len(rows), '' if len(rows) == 1 else 's', top['kind'], top['z'],
                    'reads' if len(rows) == 1 else 'read', what, where), place=pts.mean(0), pieces=[g.label],
                    size=float(np.ptp(pts[:, :2], axis=0).max()) + TILE, tiles=len(rows)))
            numbers.append(dict(ground=g.label, kind=top['kind'], z=round(top['z'], 1), tiles=len(cols),
                                level=len(good), noFloor=len(none_), otherLevel=len(other), lip=len(lip),
                                inside=len(inside)))
    return out, numbers, on_tops


# ---------------------------------------------------------------------------------------------------- P9 ways up
def ramp_tiles(tiles, g):
    """The floor tiles whose middles lie on a ground's ramps' floors."""
    out = set()
    for r in g.ramps:
        for quad in r['floor']:
            for col, _ in _columns(tiles, quad):
                for t, z in _floors_in(tiles, col):
                    if r['low'] - LEVEL_SLACK <= z <= r['high'] + LEVEL_SLACK:
                        out.add(t)
    return out


def p9_ways(tiles, links, grounds_, on_tops):
    """P9: ([Finding], numbers)."""
    from check import Finding, MUST, JUDGE
    import play_checks as pc
    out, numbers = [], []
    made_actors = set().union(*[g.actor or set() for g in grounds_]) if grounds_ else set()
    all_tops = {t for d in on_tops.values() for t in d}
    zs = [loc[2] for t, loc in tiles.floors.items() if tiles.m.floor[t].get('actor') not in made_actors]
    base = min(zs) if zs else None
    starts = [t for t, loc in tiles.floors.items() if base is not None and loc[2] <= base + LEVEL / 2
              and tiles.m.floor[t].get('actor') not in made_actors and t not in all_tops]
    for g in grounds_:
        tops = set(on_tops.get(g.label, {}))
        ramp = ramp_tiles(tiles, g)
        rec = dict(ground=g.label, tops=len(tops), rampTiles=len(ramp),
                   ramps=[dict(width=r['width'], grade=r['grade']) for r in g.ramps])
        if not tops:
            numbers.append(rec)
            continue
        for kinds, who in ((pc.SOLDIER, 'a soldier'), (pc.JUMPER, 'an alien that jumps')):
            reached = pc.walk(links, starts, kinds)
            if g.ramps:
                lost = [t for t in tops if t not in reached]
                rec['notReached' if kinds is pc.SOLDIER else 'notReachedByJumper'] = len(lost)
                if lost and kinds is pc.SOLDIER:
                    pts = np.array([tiles.centre(t) for t in lost])
                    out.append(Finding('P9', MUST, '%s: %d tile%s of its tops %s reaches from the ground, ramp and all' % (
                        g.label, len(lost), '' if len(lost) == 1 else 's', 'no soldier'), place=pts.mean(0),
                        pieces=[g.label], tiles=len(lost)))
            # the ramp taken out: no top reached by any link
            cut = {t: [l for l in ls if tuple(l['to']) not in ramp] for t, ls in links.items() if t not in ramp}
            without = pc.walk(cut, [s for s in starts if s not in ramp], kinds)
            up = [t for t in tops if t in without]
            if up:
                first = None
                for t in up:
                    for a, b, k in pc.way(without, t):
                        if b in tops and a not in tops:
                            first = (a, b, k)
                            break
                    if first:
                        break
                pts = np.array([tiles.centre(t) for t in up])
                link = '%s from %s to %s' % (pc.LINK_NAMES[first[2]], first[0], first[1]) if first else 'links'
                # (with a ramp, the ramp is the way up: any other must be none; with none, whether its top is meant to
                # be reached is the maker's to say, and how the game climbs it E11's to show)
                if g.ramps:
                    words = '%s: with its ramp taken out, %s still reaches %d tile%s of its tops, by %s' % (
                        g.label, who, len(up), '' if len(up) == 1 else 's', link)
                else:
                    words = '%s: it has no ramp, and %s reaches %d tile%s of its tops, by %s' % (
                        g.label, who, len(up), '' if len(up) == 1 else 's', link)
                out.append(Finding('P9', MUST if g.ramps else JUDGE, words, place=pts.mean(0), pieces=[g.label],
                                   tiles=len(up), link=None if not first else [list(first[0]), list(first[1])],
                                   linkKind=None if not first else pc.LINK_NAMES[first[2]]))
            rec['upWithoutRamp' if kinds is pc.SOLDIER else 'upWithoutRampByJumper'] = len(up)
        numbers.append(rec)
    out += _ramp_floors(tiles, grounds_)
    out += _face_middles(tiles, grounds_)
    return out, numbers


def _ramp_floors(tiles, grounds_):
    from check import Finding, MUST
    out = []
    w = tiles.world()
    for g in grounds_:
        for r in g.ramps:
            lost = []
            for quad in r['floor']:
                for col, q in _columns(tiles, quad):
                    hit = _down(w, q[0], q[1], r['high'] + LEVEL, r['low'] - LEVEL)
                    if hit is None:
                        continue
                    z = float(hit['location'][2])
                    if not any(abs(fz - z) <= LEVEL_SLACK for _, fz in _floors_in(tiles, col)):
                        lost.append((col, q, z))
            if lost:
                pts = np.array([[q[0], q[1], z] for _, q, z in lost])
                out.append(Finding('P9', MUST, '%s: %d tile%s of its ramp %s no floor: %s' % (
                    g.label, len(lost), '' if len(lost) == 1 else 's', 'has' if len(lost) == 1 else 'have',
                    ', '.join('(%d, %d)' % c for c, _, _ in lost[:6])), place=pts.mean(0), pieces=[g.label],
                    tiles=len(lost)))
    return out


def _face_middles(tiles, grounds_):
    """Tile middles within a ground's footprint whose collision there is steeper than STEEP (a face: no floor)."""
    from check import Finding, MUST
    out = []
    w = tiles.world()
    for g in grounds_:
        if not g.footprint or not g.actor:
            continue
        steep = []
        for col, q in _columns(tiles, g.footprint):
            hit = _down(w, q[0], q[1])
            if hit is None or getattr(hit['piece'], 'actor', None) not in g.actor:
                continue
            n = np.asarray(hit['normal'], float)
            deg = math.degrees(math.acos(min(1.0, abs(float(n[2])) / max(np.linalg.norm(n), 1e-12))))
            if deg > STEEP:
                steep.append((col, q, float(hit['location'][2]), deg))
        if steep:
            pts = np.array([[q[0], q[1], z] for _, q, z, _ in steep])
            out.append(Finding('P9', MUST, '%s: %d tile middle%s meet%s a face too steep to stand on (no floor there): %s'
                               % (g.label, len(steep), '' if len(steep) == 1 else 's', 's' if len(steep) == 1 else '',
                                  ', '.join('(%d, %d) %d degrees' % (c[0], c[1], d) for c, _, _, d in steep[:6])),
                               place=pts.mean(0), pieces=[g.label], tiles=len(steep)))
    return out


# ---------------------------------------------------------------------------------------------------- P10 feet
def p10_feet(tiles, scene, grounds_):
    """P10: ([Finding], numbers)."""
    from check import Finding, MUST, JUDGE
    out, numbers = [], []
    w = tiles.world()
    for g in grounds_:
        if not g.piece:
            continue
        drawn = scene.subset(g.piece).rays()
        mine = [t for t, rec in tiles.m.floor.items() if t in tiles.floors and rec.get('actor') in g.actor]
        gaps, bad, stepped = [], [], []
        for t in mine:
            x, y = _middle(tiles, t)
            z = float(tiles.floors[t][2])
            got = drawn.hit(np.array([[x, y, z + 2 * LEVEL]]), np.array([[0.0, 0.0, -1.0]]), far=4 * LEVEL)
            if got['triangle'][0] < 0:
                continue
            dz = float(z + 2 * LEVEL - got['distance'][0])
            hit = _down(w, x, y, z + 2 * LEVEL, z - 2 * LEVEL)
            cz = float(hit['location'][2]) if hit is not None else z
            gaps.append(dz - cz)
            if abs(dz - cz) > FEET:
                bad.append((t, x, y, dz, cz))
            # a step within the tile: the drawn ground at points 16 apart over its inner 64 square
            xs = np.arange(-32, 33, 16.0)
            pts = np.array([[x + a, y + b, z + 2 * LEVEL] for b in xs for a in xs])
            hs = drawn.hit(pts, np.tile([0.0, 0.0, -1.0], (len(pts), 1)), far=4 * LEVEL)
            hz = np.where(hs['triangle'] >= 0, z + 2 * LEVEL - hs['distance'], np.nan).reshape(len(xs), len(xs))
            jump = np.nanmax(np.concatenate([np.abs(np.diff(hz, axis=0)).ravel(), np.abs(np.diff(hz, axis=1)).ravel()]))
            if np.isfinite(jump) and jump > STEP:
                stepped.append((t, x, y, z, float(jump)))
        if bad:
            pts = np.array([[x, y, d] for _, x, y, d, _ in bad])
            out.append(Finding('P10', MUST, '%s: under %d floor tile%s its collision lies more than %g from its drawn '
                               'ground (a soldier floats or sinks): most %.1f' % (
                                   g.label, len(bad), '' if len(bad) == 1 else 's', FEET,
                                   max(abs(d - c) for *_, d, c in bad)), place=pts.mean(0), pieces=[g.label],
                               tiles=len(bad)))
        if stepped:
            pts = np.array([[x, y, z] for _, x, y, z, _ in stepped])
            out.append(Finding('P10', JUDGE, '%s: %d floor tile%s with a step in its drawn ground (over %g between '
                               'points 16 apart): most %.1f' % (g.label, len(stepped), '' if len(stepped) == 1 else 's',
                                                                 STEP, max(s[-1] for s in stepped)),
                               place=pts.mean(0), pieces=[g.label], tiles=len(stepped)))
        g_abs = np.abs(gaps) if gaps else np.zeros(0)
        numbers.append(dict(ground=g.label, tiles=len(gaps),
                            median=round(float(np.median(gaps)), 2) if gaps else None,
                            most=round(float(g_abs.max()), 2) if gaps else None, over=len(bad)))
    return out, numbers


# ---------------------------------------------------------------------------------------------------- P11 slopes
def p11_slopes(tiles, scene, grounds_, on_tops, target):
    """P11: ([Finding], numbers)."""
    from check import Finding, MUST, JUDGE
    out, numbers = [], []
    w = tiles.world()
    ground_pieces = set().union(*[set(g.piece or []) for g in grounds_]) if grounds_ else set()
    for g in grounds_:
        level, sloped, steep = [], [], []
        for col, q in _columns(tiles, g.footprint) if g.footprint else []:
            floors = [(t, z) for t, z in _floors_in(tiles, col) if tiles.m.floor[t].get('actor') in (g.actor or ())]
            if not floors:
                hit = _down(w, q[0], q[1])
                if hit is not None and getattr(hit['piece'], 'actor', None) in (g.actor or ()):
                    steep.append(col)
                continue
            for t, _ in floors:
                (sloped if _flag(tiles, t) & SLOPED_BIT else level).append(t)
        tops = on_tops.get(g.label, {})
        tilted = [t for t in tops if _flag(tiles, t) & SLOPED_BIT]
        if tilted:
            pts = np.array([tiles.centre(t) for t in tilted])
            out.append(Finding('P11', MUST, '%s: %d tile%s of its tops read sloped: no cover there (F-81)' % (
                g.label, len(tilted), '' if len(tilted) == 1 else 's'), place=pts.mean(0), pieces=[g.label],
                tiles=len(tilted)))
        # cover standing on a sloped tile: another piece of the target over a sloped tile's middle, its foot near it
        for t in sloped:
            x, y = _middle(tiles, t)
            z = float(tiles.floors[t][2])
            for k, pc in enumerate(scene.pieces):
                if k in ground_pieces or pc.lo is None:
                    continue
                if pc.lo[0] <= x <= pc.hi[0] and pc.lo[1] <= y <= pc.hi[1] and abs(pc.lo[2] - z) < 24 \
                        and pc.hi[2] - pc.lo[2] > 32:
                    out.append(Finding('P11', JUDGE, '%s stands on a sloped tile %s of %s: it gives no cover there '
                                       '(F-81)' % (pc.label, tuple(t), g.label), place=(x, y, z), pieces=[pc.label]))
        ramp = ramp_tiles(tiles, g)
        runs = _sloped_runs([t for t in ramp], tiles)
        for chain in runs:
            if len(chain) > MOVE:
                pts = np.array([tiles.centre(t) for t in chain])
                out.append(Finding('P11', JUDGE, '%s: a run of %d sloped ramp tiles with no level one: longer than a '
                                   'move' % (g.label, len(chain)), place=pts.mean(0), pieces=[g.label], tiles=len(chain)))
        numbers.append(dict(ground=g.label, level=len(level), sloped=len(sloped), steep=len(steep),
                            topsSloped=len(tilted)))
    return out, numbers


def _sloped_runs(ramp, tiles):
    """The ramp's sloped tiles gathered into runs that touch: [[tile]] (a level tile breaks a run)."""
    sloped = {t for t in ramp if _flag(tiles, t) & SLOPED_BIT}
    seen, out = set(), []
    for t in sorted(sloped):
        if t in seen:
            continue
        group, stack = [], [t]
        seen.add(t)
        while stack:
            a = stack.pop()
            group.append(a)
            for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (1, 0, 1), (-1, 0, 1), (0, 1, 1),
                               (0, -1, 1), (1, 0, -1), (-1, 0, -1), (0, 1, -1), (0, -1, -1)):
                n = (a[0] + dx, a[1] + dy, a[2] + dz)
                if n in sloped and n not in seen:
                    seen.add(n)
                    stack.append(n)
        # its length: the longest stretch across it in tiles
        xs, ys = [p[0] for p in group], [p[1] for p in group]
        length = max(max(xs) - min(xs), max(ys) - min(ys)) + 1
        out.append(sorted(group)[:length] if length < len(group) else sorted(group))
    return out


# ---------------------------------------------------------------------------------------------------- P12 edges
def p12_edges(target, scene, grounds_, step=24.0):
    """P12: ([Finding], numbers)."""
    from check import Finding, MUST, JUDGE
    out, numbers = [], []
    ground_pieces = set().union(*[set(g.piece or []) for g in grounds_]) if grounds_ else set()
    others = [k for k in range(len(scene.pieces)) if k not in ground_pieces]
    base_rays = scene.subset(others).rays() if others else None
    for g in grounds_:
        if not g.piece:
            continue
        mine = scene.subset(g.piece).rays()
        ledges, through, samples = [], [], 0
        # (the foot is the shape's own bottom edge, from its numbers: a rough face keeps its open edges where they
        # are, and a face that leans out over its foot would hide its bottom from a ray down)
        for ring in g.feet:
            if len(ring) < 3:
                continue
            for k in range(len(ring)):
                a, b = ring[k], ring[(k + 1) % len(ring)]
                n = max(1, int(math.ceil(math.dist(a[:2], b[:2]) / step)))
                for s in range(n):
                    f = s / n
                    p = tuple(a[i] + (b[i] - a[i]) * f for i in range(3))
                    base_z = _ray_z(base_rays, p[:2]) if base_rays is not None else None
                    if base_z is None and target.ground is not None:
                        base_z = float(target.ground)
                    if base_z is None:
                        continue
                    samples += 1
                    if p[2] - base_z > FEET:
                        ledges.append((p[:2], p[2], base_z))
        for top in g.tops:
            for col, q in _columns_plain(top['outline'], step * 2):
                bz = _ray_z(base_rays, q) if base_rays is not None else None
                mz = _ray_z(mine, q)
                if bz is not None and mz is not None and bz > mz + 0.5:
                    through.append((q, bz, mz))
        if ledges:
            pts = np.array([[p[0], p[1], m] for p, m, _ in ledges])
            out.append(Finding('P12', MUST, '%s: its foot stands over the ground it meets by more than %g at %d of %d '
                               'places (most %.1f): a ledge or a gap' % (
                                   g.label, FEET, len(ledges), samples, max(m - b for _, m, b in ledges)),
                               place=pts.mean(0), pieces=[g.label], places=len(ledges)))
        if through:
            pts = np.array([[q[0], q[1], b] for q, b, _ in through])
            out.append(Finding('P12', JUDGE, '%s: the map\'s ground shows through its top at %d places (most %.1f over '
                               'it)' % (g.label, len(through), max(b - m for _, b, m in through)), place=pts.mean(0),
                               pieces=[g.label], places=len(through)))
        numbers.append(dict(ground=g.label, footSamples=samples, ledges=len(ledges), through=len(through)))
    return out, numbers


def _ray_z(rays, q, top=1.0e5):
    got = rays.hit(np.array([[q[0], q[1], top]]), np.array([[0.0, 0.0, -1.0]]), far=2 * top)
    return None if got['triangle'][0] < 0 else float(top - got['distance'][0])


def _columns_plain(ring, spacing):
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    out = []
    for x in np.arange(min(xs) + spacing / 2, max(xs), spacing):
        for y in np.arange(min(ys) + spacing / 2, max(ys), spacing):
            if _inside((x, y), ring):
                out.append((None, (float(x), float(y))))
    return out


# ---------------------------------------------------------------------------------------------------- all of them
CODES = ('P8', 'P9', 'P10', 'P11', 'P12')


def run(target, tiles, scene, wanted):
    """The ground checks asked for: ([Finding], numbers). `scene`: the target's own pieces' scene (check.py's)."""
    need = [c for c in CODES if wanted(c)]
    if not need:
        return [], {}
    found = grounds(target)
    if not found:
        return [], {}
    # (the grounds' pieces as indices of `scene`, the target's own: check.py passes its subset)
    remap = {old: new for new, old in enumerate(target.own)}
    for g in found:
        if g.piece:
            g.piece = [remap[k] for k in g.piece if k in remap] or None
    numbers = dict(grounds=[dict(label=g.label, tops=len(g.tops), ramps=len(g.ramps), piece=bool(g.piece))
                            for g in found])
    out = []
    p8, numbers['P8'], on_tops = p8_levels(tiles, found)
    if 'P8' in need:
        out += p8
    if 'P9' in need:
        got, numbers['P9'] = p9_ways(tiles, tiles.links(), found, on_tops)
        out += got
    if 'P10' in need:
        got, numbers['P10'] = p10_feet(tiles, scene, found)
        out += got
    if 'P11' in need:
        got, numbers['P11'] = p11_slopes(tiles, scene, found, on_tops, target)
        out += got
    if 'P12' in need:
        got, numbers['P12'] = p12_edges(target, scene, found)
        out += got
    return out, numbers
