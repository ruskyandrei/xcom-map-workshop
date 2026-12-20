"""Rough (made shells plan, 3.1 and 3.3): any part of a made shape made uneven after it is shaped, as rock is: its faces
cut finer to a grain and its points moved by a seeded pattern of given depths, in layers (large swells, small chips).

  rough  {seed     0 to SEEDS - 1: the same numbers always give the same points
          layers   [{grain, depth} ...] (1 to MAX_LAYERS): each a pattern whose features are about `grain` units
                   across (GRAINS), moving a point up to about `depth` units (0 to MAX_DEPTH) along its normal
          shading  'smooth' (the default: a corner's normal shared by its faces under CREASE apart, as the game's rock
                   pieces share theirs: RockPlateau_Piece09 has 1,252 corners for 1,104 points, where a face each
                   its own normal would need 6,213) or 'flat' (each face its own normal: lit in facets)
          level    [{outline: [[x, y] ...], z0?, z1?} ...]: areas not moved (a top stays a true floor): a point
                   inside an outline or on it (in plan, the record's frame), between z0 and z1 where given}

Everything is in the record's frame, so parts that share points move them alike. The faces are cut into triangles,
each edge longer than the finest grain's half (CUT_SHARE, never under FINEST) split at its middle, again until none
is; an edge is split by its own length alone, so two faces that share an edge share its new points too (a part cut
beside a part rough at the same grain has no crack). Beside a part cut finer (a top rough at a grain of 96 against
its face at 32), the finer part's points stand on the coarser's edge: conform splits each rough triangle at the points
of the shape's open edges that lie along its own open edges, so the two meet point for point (S8's high ground: the
top's crest edges 26 to 41 long against its face's 10 to 14, T-junctions the game draws as a broken line of sky along
the crest). A point moves along its normal there (the mean of its faces',
by area) by the layers' pattern, summed: value noise on a lattice of `grain`, each lattice point's value from a hash of
its place, the seed and the layer, joined smoothly (quintic) between. Not moved: points of a level area, and the
part's own open edges (where it meets another part, the ground or its own end), so a rough face keeps meeting a top,
a plate's edge and the ground; the pattern comes in smoothly over a distance from them (fade_run: one and a half
times the layers' depths summed, FADE_LEAST at least, measured along the edges), so a point moves no further than it
is from a still edge and no blade stands up beside it. And a face under a level area's top never rises through it: a point within
fade_run of the area's outline in plan, at or under its top, is moved no higher than the top (S8's high ground: a
cliff's lip points 3 units out from its crest, moved half the pattern's depth up their nearly upright normals, stood
up to 15 units over the top as grey blades, a sawtooth crest and a dashed rim).

Rough is for the eye: a shape's collision is made from its parts before they are rough (made_shell_land.py and the
other modes), and the game reads its tiles off collision (F-83), so a rough top's tiles keep their level. What the
pattern changes there is where the drawn ground lies against the collision a soldier stands on: up to its depths,
summed, which check P10 holds to FEET (4). top_words says so for a part with no level area whose depths pass FEET or
whose pattern can tilt a level face past the sloped-tile limit, SLOPED (10 degrees, F-81: drawn sloped, read level;
SLOPE_GAIN: the steepest a layer makes a level face is about SLOPE_GAIN x depth / grain)."""
import math

import numpy as np

import made_shell_profile as prof
import outline

SEEDS = 2 ** 31
MAX_LAYERS = 4
GRAINS = (4.0, 1024.0)
MAX_DEPTH = 256.0
CUT_SHARE = 0.5             # faces are cut to edges no longer than this share of the finest grain
FINEST = 4.0                # and never finer than this
FADE_LEAST = 8.0            # the pattern comes in over FADE_GAIN times its depths summed, and no less than this, from
FADE_GAIN = 1.5             # a point not moved (smoothstep's steepest is 1.5: so a point moves no further than it is
#                             from such a point)
MAX_TRIANGLES = 250000      # a rough part cut finer than this is refused, counted before (made_shell.LIMITS' triangles)
KEEP_AREA = 0.25            # a face the pattern would crush under this share of its area (or turn over) has its
UNFOLD_ROUNDS = 8           # corners' moves halved, up to this many times (the surface folding over itself)
LEVEL_SLACK = 0.05          # a point this near a level area's outline (or its heights) is in it
SLOPE_GAIN = 3.0            # the steepest slope a layer gives a level face, as gain x depth / grain (measured on 3,000
#                             units square: 2.8 at the 99th percentile, 3.6 at most)
SLOPED = 10.0               # a floor tile steeper than this is sloped: no cover on it (F-81)
FEET = 4.0                  # P10: the drawn ground within this of the collision under a tile's middle
CREASE = 60.0               # smooth shading: faces whose first normals are further apart than this keep a crease
SHADING = 'smooth'          # a rough part's shading left out


def _num(v):
    return prof._num(v)


def check(rough, what):
    """A part's `rough` checked (made_shell_profile.ProfileError)."""
    if not isinstance(rough, dict) or set(rough) - {'seed', 'layers', 'shading', 'level'}:
        raise prof.ProfileError('rough', "%s: its rough is {seed, layers, shading, level}" % what)
    seed = rough.get('seed', 0)
    if not (isinstance(seed, int) and not isinstance(seed, bool) and 0 <= seed < SEEDS):
        raise prof.ProfileError('rough', '%s: its rough seed is a whole number, 0 to %d' % (what, SEEDS - 1))
    layers = rough.get('layers')
    if not (isinstance(layers, list) and 1 <= len(layers) <= MAX_LAYERS):
        raise prof.ProfileError('rough', '%s: its rough has 1 to %d layers [{grain, depth}]' % (what, MAX_LAYERS))
    for k, layer in enumerate(layers):
        if not (isinstance(layer, dict) and set(layer) == {'grain', 'depth'} and _num(layer['grain'])
                and _num(layer['depth']) and GRAINS[0] <= layer['grain'] <= GRAINS[1]
                and 0 <= layer['depth'] <= MAX_DEPTH):
            raise prof.ProfileError('rough', '%s: its rough layer %d is {grain %g to %g, depth 0 to %g}'
                                    % (what, k, GRAINS[0], GRAINS[1], MAX_DEPTH))
    if rough.get('shading', SHADING) not in ('flat', 'smooth'):
        raise prof.ProfileError('rough', "%s: its rough shading is 'flat' or 'smooth'" % what)
    level = rough.get('level', [])
    if not isinstance(level, list):
        raise prof.ProfileError('rough', '%s: its rough level is a list of areas {outline, z0?, z1?}' % what)
    for k, area in enumerate(level):
        if not (isinstance(area, dict) and 'outline' in area and not set(area) - {'outline', 'z0', 'z1'}):
            raise prof.ProfileError('rough', '%s: its level area %d is {outline, z0?, z1?}' % (what, k))
        line = area['outline']
        if not (isinstance(line, list) and len(line) >= 3 and all(isinstance(p, list) and len(p) == 2
                                                                  and _num(p[0]) and _num(p[1]) for p in line)):
            raise prof.ProfileError('rough', '%s: its level area %d has an outline of 3 or more points [x, y]'
                                    % (what, k))
        for key in ('z0', 'z1'):
            if key in area and not _num(area[key]):
                raise prof.ProfileError('rough', '%s: its level area %d\'s %s is a number' % (what, k, key))


# ---------------------------------------------------------------------------------------------------- the pattern
_M1 = np.uint64(0xBF58476D1CE4E5B9)
_M2 = np.uint64(0x94D049BB133111EB)
_PRIMES = (np.uint64(0x8DA6B343), np.uint64(0xD8163841), np.uint64(0xCB1AB31F))


def _mix(h):
    h = h ^ (h >> np.uint64(30))
    h = h * _M1
    h = h ^ (h >> np.uint64(27))
    h = h * _M2
    return h ^ (h >> np.uint64(31))


def _lattice(ix, iy, iz, key):
    """Each lattice point's value, -1 to 1, from its place and the layer's key (splitmix64's mixing)."""
    with np.errstate(over='ignore'):
        h = (ix.astype(np.int64).astype(np.uint64) * _PRIMES[0] + iy.astype(np.int64).astype(np.uint64) * _PRIMES[1]
             + iz.astype(np.int64).astype(np.uint64) * _PRIMES[2] + key)
        h = _mix(h)
    return (h >> np.uint64(11)).astype(np.float64) * (2.0 / 2 ** 53) - 1.0


def _fade(t):
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def layer_key(seed, layer):
    with np.errstate(over='ignore'):
        return _mix(np.uint64(seed) * np.uint64(0x9E3779B97F4A7C15) + np.uint64(layer + 1))


def noise(points, grain, key):
    """The pattern at points (n, 3): value noise on a lattice `grain` apart, -1 to 1."""
    p = np.asarray(points, np.float64) / float(grain)
    base = np.floor(p)
    f = p - base
    w = _fade(f)
    ix, iy, iz = (base[:, k].astype(np.int64) for k in range(3))
    out = np.zeros(len(p))
    for dx in (0, 1):
        wx = w[:, 0] if dx else 1.0 - w[:, 0]
        for dy in (0, 1):
            wy = w[:, 1] if dy else 1.0 - w[:, 1]
            for dz in (0, 1):
                wz = w[:, 2] if dz else 1.0 - w[:, 2]
                out += wx * wy * wz * _lattice(ix + dx, iy + dy, iz + dz, key)
    return out


def pattern(points, rough):
    """How far each point (n, 3) moves along its normal: the layers' patterns, each times its depth, summed."""
    pts = np.asarray(points, np.float64).reshape(-1, 3)
    out = np.zeros(len(pts))
    seed = int(rough.get('seed', 0))
    for k, layer in enumerate(rough['layers']):
        if layer['depth']:
            out += float(layer['depth']) * noise(pts, float(layer['grain']), layer_key(seed, k))
    return out


# ---------------------------------------------------------------------------------------------------- cutting finer
def target(rough):
    """The longest edge a rough part keeps."""
    return max(FINEST, CUT_SHARE * min(float(layer['grain']) for layer in rough['layers']))


def size(rough, triangles, area):
    """About how many triangles a rough part comes to, from its numbers with nothing made (made_shell.limits_problem):
    its faces' own (`triangles`) and its surface (`area`) over the triangles cutting it finer leaves at its grain
    (about target() squared over 16 each: a right triangle halved across its long side until that is under the target
    keeps a long side over half of it). Its numbers unchecked, `triangles`."""
    layers = rough.get('layers') if isinstance(rough, dict) and isinstance(rough.get('layers'), list) else []
    grains = [float(g['grain']) for g in layers if isinstance(g, dict) and _num(g.get('grain'))
              and GRAINS[0] <= g['grain'] <= GRAINS[1]]
    if not grains:
        return triangles
    t = max(FINEST, CUT_SHARE * min(grains))
    return triangles + 16.0 * area / (t * t)


def _key(p):
    return (round(p[0], 4), round(p[1], 4), round(p[2], 4))


def _triangulated(polys, interpolate=False):
    """Each polygon as triangles carrying its attributes: [dict(p, n, uv, cuv, c) of 3 corners, poly (the source)]."""
    out = []
    for poly in polys:
        pts = poly['points']
        n = len(pts)
        corners = [dict(p=pts[k], n=poly['normals'][k] if poly.get('normals') else None, uv=tuple(poly['uv0'][k]),
                        cuv=tuple(poly['cuv'][k]), c=poly['colours'][k] if poly.get('colours') else None)
                   for k in range(n)]
        if n == 3:
            fan = [(corners[0], corners[1], corners[2])]
        else:
            # (fanned from the polygon's middle, so a corner on a straight run keeps its edges)
            mid = _mean_corner(corners, interpolate)
            fan = [(mid, corners[k], corners[(k + 1) % n]) for k in range(n)]
        for tri in fan:
            out.append(dict(c=list(tri), poly=poly))
    return out


def _mean_corner(corners, interpolate=False):
    n = len(corners)

    def mean(key, size):
        return tuple(sum(c[key][i] for c in corners) / n for i in range(size))
    normal = None
    if corners[0]['n'] is not None:
        v = mean('n', 3)
        ll = math.sqrt(sum(x * x for x in v)) or 1.0
        normal = tuple(x / ll for x in v)
    colour = mean('c', 4) if interpolate else corners[0]['c']
    return dict(p=mean('p', 3), n=normal, uv=mean('uv', 2), cuv=mean('cuv', 2), c=colour)


def _middle(a, b, at, interpolate=False):
    """The corner halfway along an edge (its point the edge's own, `at`), its attributes between a's and b's."""
    def half(x, y):
        return tuple((x[i] + y[i]) / 2 for i in range(len(x)))
    normal = None
    if a['n'] is not None and b['n'] is not None:
        v = half(a['n'], b['n'])
        ll = math.sqrt(sum(x * x for x in v)) or 1.0
        normal = tuple(x / ll for x in v)
    colour = half(a['c'], b['c']) if interpolate else a['c']
    return dict(p=at, n=normal, uv=half(a['uv'], b['uv']), cuv=half(a['cuv'], b['cuv']), c=colour)


def refine(tris, longest, interpolate=False):
    """The triangles cut until no edge is longer than `longest`, each always across its longest edge first (longest
    edge bisection: the triangles keep their shape as they get smaller, and two triangles that share an edge cut it
    alike)."""
    mids = {}

    def length(c, k):
        return math.dist(c[k]['p'], c[(k + 1) % 3]['p'])

    def edge(c, k):
        return frozenset((_key(c[k]['p']), _key(c[(k + 1) % 3]['p'])))

    def longest_edge(c):
        return max(range(3), key=lambda k: (length(c, k), sorted(edge(c, k))))
    for _ in range(64):
        marked = {edge(t['c'], longest_edge(t['c'])) for t in tris if max(length(t['c'], k) for k in range(3)) > longest}
        if not marked:
            return tris
        # (a triangle with any edge cut is cut across its longest too: no triangle split off a short side)
        while True:
            more = set()
            for t in tris:
                c = t['c']
                if any(edge(c, k) in marked for k in range(3)):
                    e = edge(c, longest_edge(c))
                    if e not in marked:
                        more.add(e)
            if not more:
                break
            marked |= more
        # (a triangle is cut into one more for each of its edges marked: counted before any is made)
        coming = sum(1 + sum(1 for k in range(3) if edge(t['c'], k) in marked) for t in tris)
        if coming > MAX_TRIANGLES:
            raise prof.ProfileError('rough', 'a rough part cut finer than %d triangles: make its grain larger or the '
                                    'part smaller' % MAX_TRIANGLES)

        def split(c):
            cut = [k for k in range(3) if edge(c, k) in marked]
            if not cut:
                return [c]
            k = max(cut, key=lambda i: (length(c, i), sorted(edge(c, i))))
            key = edge(c, k)
            if key not in mids:
                a, b = sorted((c[k]['p'], c[(k + 1) % 3]['p']))
                mids[key] = tuple((a[i] + b[i]) / 2 for i in range(3))
            m = _middle(c[k], c[(k + 1) % 3], mids[key], interpolate)
            return split([c[k], m, c[(k + 2) % 3]]) + split([m, c[(k + 1) % 3], c[(k + 2) % 3]])
        out = []
        for t in tris:
            out += [t] if not any(edge(t['c'], k) in marked for k in range(3)) else                 [dict(t, c=list(x)) for x in split(t['c'])]
        tris = out
        if len(tris) > MAX_TRIANGLES:
            raise prof.ProfileError('rough', 'a rough part cut finer than %d triangles: make its grain larger or the part '
                                    'smaller' % MAX_TRIANGLES)
    return tris


ON_EDGE = 0.01              # conform: a point this near an open edge, between its ends, stands on it
MERGE = 0.05                # and one this near an end of it, or the last point taken, is taken as that one


def conform(polys, eligible):
    """The polygons with each triangle of `eligible` (indices: a rough part's) split where a point of the shape's open
    edges stands on one of its own open edges (between its ends, within ON_EDGE): fanned from its middle through its
    corners and those points, their attributes taken along the edge, so parts cut to different grains meet point for
    point. Returns the new list (the others as they were)."""
    eligible = set(eligible)
    count = {}
    for poly in polys:
        pts = poly['points']
        for k in range(len(pts)):
            e = frozenset((_key(pts[k]), _key(pts[(k + 1) % len(pts)])))
            count[e] = count.get(e, 0) + 1
    ends = {}
    for e, n in count.items():
        if n == 1:
            for key in e:
                ends[key] = key
    if not ends:
        return polys
    cell = 8.0
    grid = {}
    for key in ends:
        grid.setdefault((int(math.floor(key[0] / cell)), int(math.floor(key[1] / cell)), int(math.floor(key[2] / cell))),
                        []).append(key)

    def on(a, b):
        """The open edges' points standing on the edge a-b, as (t, point) in order along it."""
        ab = [b[i] - a[i] for i in range(3)]
        ll = sum(v * v for v in ab)
        if ll < 1e-12:
            return []
        lo = [int(math.floor((min(a[i], b[i]) - ON_EDGE) / cell)) for i in range(3)]
        hi = [int(math.floor((max(a[i], b[i]) + ON_EDGE) / cell)) for i in range(3)]
        found = []
        for i in range(lo[0], hi[0] + 1):
            for j in range(lo[1], hi[1] + 1):
                for k in range(lo[2], hi[2] + 1):
                    for q in grid.get((i, j, k), ()):
                        t = sum((q[m] - a[m]) * ab[m] for m in range(3)) / ll
                        if t <= 1e-6 or t >= 1 - 1e-6:
                            continue
                        d = math.sqrt(sum((a[m] + ab[m] * t - q[m]) ** 2 for m in range(3)))
                        if d <= ON_EDGE and min(math.dist(q, a), math.dist(q, b)) > MERGE:
                            found.append((t, q))
        kept = []
        for t, q in sorted(found):
            # (a point nearer than MERGE to the last one kept is taken as it: no sliver between the two)
            if not kept or math.dist(q, kept[-1][1]) > MERGE:
                kept.append((t, q))
        return kept

    def lerp(x, y, t):
        return tuple(x[i] + (y[i] - x[i]) * t for i in range(len(x)))
    out = []
    for index, poly in enumerate(polys):
        pts = poly['points']
        if index not in eligible or len(pts) != 3:
            out.append(poly)
            continue
        normals = poly.get('normals')
        colours = poly.get('colours')
        corners = [dict(p=tuple(pts[k]), n=tuple(normals[k]) if normals else None, uv=tuple(poly['uv0'][k]),
                        cuv=tuple(poly['cuv'][k]), c=colours[k] if colours else None) for k in range(3)]
        ring = []
        for k in range(3):
            a, b = corners[k], corners[(k + 1) % 3]
            ring.append(a)
            if count.get(frozenset((_key(a['p']), _key(b['p'])))) != 1:
                continue
            for t, q in on(a['p'], b['p']):
                n = None
                if a['n'] is not None and b['n'] is not None:
                    v = lerp(a['n'], b['n'], t)
                    ll = math.sqrt(sum(x * x for x in v)) or 1.0
                    n = tuple(x / ll for x in v)
                ring.append(dict(p=tuple(float(v) for v in q), n=n, uv=lerp(a['uv'], b['uv'], t),
                                 cuv=lerp(a['cuv'], b['cuv'], t), c=a['c'] if t < 0.5 else b['c']))
        if len(ring) == 3:
            out.append(poly)
            continue
        mid = _mean_corner(corners)
        for k in range(len(ring)):
            tri = (mid, ring[k], ring[(k + 1) % len(ring)])
            new = dict(poly, points=[c['p'] for c in tri], uv0=[c['uv'] for c in tri], cuv=[c['cuv'] for c in tri])
            if normals:
                new['normals'] = [c['n'] for c in tri]
            if colours:
                new['colours'] = [c['c'] for c in tri]
            out.append(new)
    return out


# ---------------------------------------------------------------------------------------------------- moving the points
def _level(points, areas):
    """Which points (n, 3) lie in a level area."""
    pts = np.asarray(points, np.float64).reshape(-1, 3)
    out = np.zeros(len(pts), bool)
    for area in areas or []:
        ring = [(float(x), float(y)) for x, y in area['outline']]
        z0 = float(area.get('z0', -math.inf)) - LEVEL_SLACK
        z1 = float(area.get('z1', math.inf)) + LEVEL_SLACK
        for k, p in enumerate(pts):
            if out[k] or not (z0 <= p[2] <= z1):
                continue
            q = (p[0], p[1])
            if outline.inside(q, ring) or any(outline._distance_to_segment(q, a, b) <= LEVEL_SLACK
                                             for a, b in zip(ring, ring[1:] + ring[:1])):
                out[k] = True
    return out


def roughen(polys, rough):
    """A part's polygons (made_mesh.Faces' polys, in the record's frame) made rough: the new polygons, triangles each
    with the source's slot, chart, cut and the rest, their corners cut finer and moved."""
    tris = refine(_triangulated(polys), target(rough))
    keys = {}
    corner_key = []
    for t in tris:
        row = []
        for c in t['c']:
            k = _key(c['p'])
            if k not in keys:
                keys[k] = len(keys)
            row.append(keys[k])
        corner_key.append(row)
    n = len(keys)
    points = np.zeros((n, 3))
    for t, row in zip(tris, corner_key):
        for c, k in zip(t['c'], row):
            points[k] = c['p']
    # each point's normal: its faces', by area, as they are before they move
    first = np.array([_tri_normal([c['p'] for c in t['c']]) for t in tris]).reshape(-1, 3)
    area = np.linalg.norm(first, axis=1)
    unit_first = first / np.maximum(area, 1e-12)[:, None]
    normals = np.zeros((n, 3))
    edges = {}
    for i, row in enumerate(corner_key):
        for k in range(3):
            normals[row[k]] += first[i]
            e = (min(row[k], row[(k + 1) % 3]), max(row[k], row[(k + 1) % 3]))
            edges[e] = edges.get(e, 0) + 1
    normals /= np.maximum(np.linalg.norm(normals, axis=1), 1e-12)[:, None]
    # not moved: the part's open edges and its level areas; the pattern comes in over fade_run units from them, and a
    # face under a level top is held under it
    still = np.zeros(n, bool)
    for (a, b), count in edges.items():
        if count == 1:
            still[a] = still[b] = True
    still |= _level(points, rough.get('level'))
    run = fade_run(rough)
    weight = _fade_weights(points, edges, still, run)
    move = held_under(points, normals, pattern(points, rough) * weight, rough.get('level'), run)
    move = unfolded(points, normals, move, corner_key, first)
    moved = points + normals * move[:, None]
    smooth = rough.get('shading', SHADING) == 'smooth'
    new_normals = np.array([_tri_normal([moved[k] for k in row]) for row in corner_key]).reshape(-1, 3)
    unit_new = new_normals / np.maximum(np.linalg.norm(new_normals, axis=1), 1e-12)[:, None]
    shared = {}
    if smooth:
        for i, row in enumerate(corner_key):
            for k in row:
                shared.setdefault(k, []).append(i)
    out = []
    for i, (t, row) in enumerate(zip(tris, corner_key)):
        src = t['poly']
        pts = [tuple(float(v) for v in moved[k]) for k in row]
        nf = unit_new[i] if np.linalg.norm(new_normals[i]) > 1e-12 else unit_first[i]
        if float(np.dot(nf, unit_first[i])) < 0 and np.linalg.norm(first[i]) > 1e-12:
            nf = unit_first[i]          # (a face the pattern turned over keeps its first facing)
        # (mapNormal: the face's facing before the rough, which box mapping lays its texture by, so the triangles of
        # one face share a side and a rough face reads as one rock, not a checker: made_shell_skin.box_uv)
        poly = dict(src, points=pts, normal=tuple(float(v) for v in nf), uv0=[c['uv'] for c in t['c']],
                    cuv=[c['cuv'] for c in t['c']], mapNormal=tuple(src.get('mapNormal', src['normal'])))
        poly.pop('normals', None)
        if t['c'][0]['c'] is not None:
            poly['colours'] = [c['c'] for c in t['c']]
        if smooth:
            ns = []
            for k in row:
                acc = np.zeros(3)
                for j in shared[k]:
                    if float(np.dot(unit_first[j], unit_first[i])) >= math.cos(math.radians(CREASE)):
                        acc += new_normals[j]
                ll = np.linalg.norm(acc)
                ns.append(tuple(float(v) for v in (acc / ll if ll > 1e-12 else nf)))
            poly['normals'] = ns
        out.append(poly)
    return out


def unfolded(points, normals, move, rows, first, keep=KEEP_AREA, rounds=UNFOLD_ROUNDS):
    """The points' moves along their normals, halved at the corners of each face they would turn over or crush to
    under `keep` of its area (measured across its first facing), round by round: a pattern deeper than its faces are
    wide, or one at a crease folding in, would lay the surface over itself."""
    rows = np.asarray(rows, np.int64).reshape(-1, 3)
    first = np.asarray(first, np.float64).reshape(-1, 3)
    size = np.linalg.norm(first, axis=1)
    unit = first / np.maximum(size, 1e-12)[:, None]
    move = np.array(move, np.float64)
    for _ in range(rounds):
        p = (points + normals * move[:, None])[rows]
        now = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]) / 2.0
        bad = ((now * unit).sum(1) < keep * size) & (size > 1e-12)
        if not bad.any():
            break
        move[np.unique(rows[bad])] *= 0.5
    return move


def _tri_normal(p):
    a, b, c = (np.asarray(x, np.float64) for x in p)
    return np.cross(b - a, c - a) / 2.0


def fade_run(rough):
    """How far (units, along the surface) the pattern takes to come in from a point that is not moved: FADE_GAIN times
    its layers' depths summed, FADE_LEAST at least, so a point moves no further than it is from such a point."""
    return max(FADE_LEAST, FADE_GAIN * depth(rough))


def _fade_weights(points, edges, still, run):
    """Each point's share of its move: 0 where it is not moved, rising smoothly (smoothstep) to 1 at `run` units from
    such points, the distance measured along the edges (the nearest still point's, by a search that stops at `run`)."""
    import heapq
    n = len(points)
    weight = np.ones(n)
    if not still.any():
        return weight
    near = [[] for _ in range(n)]
    for a, b in edges:
        d = float(np.linalg.norm(points[a] - points[b]))
        near[a].append((b, d))
        near[b].append((a, d))
    dist = np.full(n, math.inf)
    heap = [(0.0, k) for k in np.flatnonzero(still)]
    for _, k in heap:
        dist[k] = 0.0
    heapq.heapify(heap)
    while heap:
        d, k = heapq.heappop(heap)
        if d > dist[k] or d >= run:
            continue
        for j, step in near[k]:
            e = d + step
            if e < dist[j]:
                dist[j] = e
                heapq.heappush(heap, (e, j))
    t = np.clip(dist / float(run), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def held_under(points, normals, move, areas, reach):
    """The moves cut so that no point under a level area's top, within `reach` of its outline in plan (or inside it),
    ends over that top: a rough face below a top never rises through it. A point already over the top is left as it
    is; the move keeps its direction (along the normal), only its length is cut."""
    pts = np.asarray(points, np.float64).reshape(-1, 3)
    move = np.array(move, np.float64)
    for area in areas or []:
        if 'z1' not in area:
            continue
        top = float(area['z1'])
        ring = np.array([(float(x), float(y)) for x, y in area['outline']], np.float64)
        lo, hi = ring.min(0) - reach, ring.max(0) + reach
        nz = normals[:, 2]
        rise = nz * move
        cand = np.flatnonzero((pts[:, 2] <= top + LEVEL_SLACK) & (rise > top - pts[:, 2]) & (np.abs(nz) > 1e-9)
                              & (pts[:, 0] >= lo[0]) & (pts[:, 0] <= hi[0]) & (pts[:, 1] >= lo[1]) & (pts[:, 1] <= hi[1]))
        if not len(cand):
            continue
        q = pts[cand, :2]
        a, b = ring, np.roll(ring, -1, axis=0)
        ab = b - a
        t = np.clip((((q[:, None, :] - a[None]) * ab[None]).sum(2)) / np.maximum((ab * ab).sum(1), 1e-12)[None], 0, 1)
        near_pt = a[None] + t[:, :, None] * ab[None]
        d = np.sqrt(((q[:, None, :] - near_pt) ** 2).sum(2)).min(1)
        for i, k in enumerate(cand):
            if d[i] <= reach or outline.inside(tuple(q[i]), [tuple(p) for p in ring]):
                move[k] = (top - pts[k, 2]) / nz[k]
    return move


# ---------------------------------------------------------------------------------------------------- words
def steepest(rough):
    """About how steep (degrees) the pattern can make a level face."""
    gain = sum(SLOPE_GAIN * float(layer['depth']) / float(layer['grain']) for layer in rough['layers'])
    return math.degrees(math.atan(gain))


def depth(rough):
    """The most the pattern moves a point: its layers' depths, summed."""
    return sum(float(layer['depth']) for layer in rough['layers'])


def top_words(part, index):
    """A line for a rough part with no level area whose pattern may lift its drawn top off its collision by more than
    FEET, or tilt a level face of it past SLOPED, or None."""
    rough = part.get('rough')
    if not rough or rough.get('level'):
        return None
    deg, most = steepest(rough), depth(rough)
    if deg <= SLOPED and most <= FEET:
        return None
    said = []
    if most > FEET:
        said.append('its drawn ground moves up to %g units off its collision, so a soldier standing on it may float or '
                    'sink by as much (P10 allows %g)' % (round(most, 1), FEET))
    if deg > SLOPED:
        said.append('a level face of it may be drawn tilted by up to about %d degrees, though its tiles read level (its '
                    'collision is made before it is rough)' % round(deg))
    return 'part %d is rough with no level area: %s; a top meant to be stood on has a level area' % (
        index, '; '.join(said))
