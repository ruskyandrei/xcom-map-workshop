"""A built map's or a prefab test's drawn shape as the shape checks read it (made-shells plan, stage S2): its pieces'
triangles in the world, each with its piece, material and texture coordinates; rays that say what they met; open
edges; the building floors with their boxes and lists.

What is drawn is the checks' own rule, not the bake's: every mesh component of the persistent level's actors that
the game shows, whatever it does with shadows. A component hidden in game (HiddenGame, or its actor bHidden) is left
out though it may cast a hidden shadow; a piece with shadows off is kept though the bake's casters
(shadows.is_caster) leave it out. Static and fracturing meshes go through shadows.caster_triangles with that list;
a fracturing mesh's interior section (the faces the game draws only where a fragment has broken off) and fragments
hidden by the game's visibility mask are dropped. Skeletal meshes (the doors) are read in their reference pose,
which is a door shut. Debris components are left out: they show only after a piece breaks.

  read_scene(p, include=None)     a level's drawn pieces as a Scene (include: a predicate on the actor's export)
  Scene                           triangles (front: cross(v1 - v0, v2 - v0), caster_triangles' winding), owners,
                                  materials, texture coordinates, two-sided and see-through flags, pieces with boxes
  Scene.made_up(...)              a scene of given triangles (a test's)
  Rays(scene)                     first hits (shadows.Occluder.first_hit), answering with the piece and the side met
  open_edges(tris)                a mesh's open edges, its corners welded by position
  even_directions(n)              n directions spread evenly over the sphere (a Fibonacci lattice)
  Envelope(boxes, grow)           a union of boxes grown, whether points are in it, and where a ray first leaves it
  buildings(p)                    the level's buildings: each floor's boxes and the actors its list holds
  load(built, source=None)        what the checks look at: a Target (the scene, the building's own pieces, its
                                  floors, a prefab test's shift into prefab space)
"""
import json
import math
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import paths  # noqa: E402
paths.use('bake', 'upk', 'viewer')

TILE, LEVEL = 96.0, 64.0
STATIC = ('StaticMeshComponent', 'FracturedStaticMeshComponent', 'XComMapEdMeshComponent')
SKELETAL = ('SkeletalMeshComponent',)
MADE_PACKAGE = 'XComMapEdGeo.'          # the package a Build's made meshes are written in
SEE_THROUGH = ('BLEND_Translucent', 'BLEND_Additive', 'BLEND_Modulate', 'BLEND_AlphaComposite')
WELD = 0.05                              # corners nearer than this are one when finding open edges


class Piece:
    """One actor's drawn part: name (its actor's short name, or a label for a made-up or added piece), actor (its
    export, 0 for none), cls, meshes (paths), made (a mesh the Build made from numbers), lo, hi (its triangles' box),
    label (a name with its first mesh), kind ('static', 'skeletal', 'extra')."""
    __slots__ = ('name', 'actor', 'cls', 'meshes', 'made', 'lo', 'hi', 'label', 'kind', 'components')

    def __init__(self, name, actor=0, cls='', meshes=(), made=False, kind='static'):
        self.name, self.actor, self.cls, self.meshes, self.made, self.kind = name, actor, cls, list(meshes), made, kind
        self.lo = self.hi = None
        self.components = []
        mesh = self.meshes[0].split('.')[-1] if self.meshes else ''
        self.label = '%s (%s)' % (name, mesh) if mesh and mesh != name else name

    def __repr__(self):
        return 'Piece(%s)' % self.label


class Scene:
    """Drawn triangles with their pieces. tris (n, 3, 3) world corners; owner (n,) the piece of each, an index into
    `pieces`; material (n,) its material's export (0: none); uv (n, 3, 2) texture coordinates of channel 0, or None;
    two_sided (n,) bool; see_through (n,) bool (a translucent or additive material); light (n, 3, 2) the corners in
    lightmap texels (NaN where a piece has no lightmap texture), or None; corner_normal (n, 3, 3) the mesh's own
    normals at the corners, in the world, or None; component (n,) the drawn component's export (0: none or not
    known)."""

    def __init__(self, tris, owner, pieces, material=None, uv=None, two_sided=None, see_through=None, light=None,
                 corner_normal=None, component=None):
        self.tris = np.asarray(tris, np.float64).reshape(-1, 3, 3)
        n = len(self.tris)
        self.light = None if light is None else np.asarray(light, np.float64).reshape(n, 3, 2)
        self.corner_normal = None if corner_normal is None else np.asarray(corner_normal, np.float64).reshape(n, 3, 3)
        self.owner = np.asarray(owner, np.int64).reshape(n)
        self.pieces = list(pieces)
        self.material = np.zeros(n, np.int64) if material is None else np.asarray(material, np.int64).reshape(n)
        self.uv = None if uv is None else np.asarray(uv, np.float64).reshape(n, 3, 2)
        self.two_sided = np.zeros(n, bool) if two_sided is None else np.asarray(two_sided, bool).reshape(n)
        self.see_through = np.zeros(n, bool) if see_through is None else np.asarray(see_through, bool).reshape(n)
        self.component = np.zeros(n, np.int64) if component is None else np.asarray(component, np.int64).reshape(n)
        cross = np.cross(self.tris[:, 1] - self.tris[:, 0], self.tris[:, 2] - self.tris[:, 0])
        length = np.linalg.norm(cross, axis=1)
        self.area = length / 2
        self.normal = cross / np.maximum(length, 1e-12)[:, None]
        self.centroid = self.tris.mean(1)
        for k, pc in enumerate(self.pieces):
            mine = self.owner == k
            if mine.any():
                pts = self.tris[mine].reshape(-1, 3)
                pc.lo, pc.hi = pts.min(0), pts.max(0)
        self._rays = None

    @classmethod
    def made_up(cls, parts, two_sided=(), see_through=()):
        """A scene of given pieces: parts is [(name, triangles (k, 3, 3))] or {name: triangles}; the names in
        `two_sided` and `see_through` are drawn so. Each piece counts as made (a test's own shape)."""
        items = list(parts.items()) if isinstance(parts, dict) else list(parts)
        tris, owner, pieces, two, see = [], [], [], [], []
        for k, (name, t) in enumerate(items):
            t = np.asarray(t, np.float64).reshape(-1, 3, 3)
            tris.append(t)
            owner.append(np.full(len(t), k))
            pieces.append(Piece(name, cls='XComLevelActor', made=True, kind='static'))
            two.append(np.full(len(t), name in two_sided))
            see.append(np.full(len(t), name in see_through))
        if not tris:
            return cls(np.zeros((0, 3, 3)), np.zeros(0), [])
        return cls(np.concatenate(tris), np.concatenate(owner), pieces, two_sided=np.concatenate(two),
                   see_through=np.concatenate(see))

    def subset(self, keep):
        """The scene of the pieces `keep` (indices or a predicate on a Piece), renumbered."""
        if callable(keep):
            keep = [k for k, pc in enumerate(self.pieces) if keep(pc)]
        keep = sorted(set(int(k) for k in keep))
        remap = np.full(len(self.pieces) + 1, -1, np.int64)
        remap[keep] = np.arange(len(keep))
        mask = np.isin(self.owner, keep)

        def cut(a):
            return None if a is None else a[mask]
        return Scene(self.tris[mask], remap[self.owner[mask]], [_copy_piece(self.pieces[k]) for k in keep],
                     material=self.material[mask], uv=cut(self.uv), two_sided=self.two_sided[mask],
                     see_through=self.see_through[mask], light=cut(self.light), corner_normal=cut(self.corner_normal),
                     component=self.component[mask])

    def with_extra(self, name, tris, two_sided=True):
        """This scene and one more piece of `tris` (an implied ground, a declared opening), kind 'extra'."""
        tris = np.asarray(tris, np.float64).reshape(-1, 3, 3)
        pc = Piece(name, cls='', kind='extra')
        k = len(tris)

        def more(a, fill):
            return None if a is None else np.concatenate([a, np.full((k,) + a.shape[1:], fill)])
        normals = None
        if self.corner_normal is not None:
            n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
            n = n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
            normals = np.concatenate([self.corner_normal, np.repeat(n[:, None, :], 3, 1)])
        return Scene(np.concatenate([self.tris, tris]),
                     np.concatenate([self.owner, np.full(k, len(self.pieces))]),
                     [_copy_piece(p) for p in self.pieces] + [pc],
                     material=np.concatenate([self.material, np.zeros(k, np.int64)]), uv=more(self.uv, 0.0),
                     two_sided=np.concatenate([self.two_sided, np.full(k, two_sided)]),
                     see_through=np.concatenate([self.see_through, np.zeros(k, bool)]),
                     light=more(self.light, np.nan), corner_normal=normals,
                     component=np.concatenate([self.component, np.zeros(k, np.int64)]))

    def of(self, piece):
        """The triangle indices of piece `piece` (its index)."""
        return np.nonzero(self.owner == piece)[0]

    def index(self, name):
        """The index of the piece called `name` (its name or label), or None."""
        return next((k for k, pc in enumerate(self.pieces) if name in (pc.name, pc.label)), None)

    def rays(self):
        if self._rays is None:
            self._rays = Rays(self)
        return self._rays

    def box(self):
        if not len(self.tris):
            return np.zeros(3), np.zeros(3)
        pts = self.tris.reshape(-1, 3)
        return pts.min(0), pts.max(0)


def _copy_piece(pc):
    out = Piece(pc.name, pc.actor, pc.cls, pc.meshes, pc.made, pc.kind)
    out.label, out.components = pc.label, list(pc.components)
    return out


class Rays:
    """First hits against a scene's triangles: hit(origins, directions, far) is shadows.Occluder.first_hit's answer
    with each hit's two-sidedness and see-through flag beside it."""

    def __init__(self, scene):
        import shadows
        self.scene = scene
        self.occluder = shadows.Occluder(np.ascontiguousarray(scene.tris, np.float32), owners=scene.owner)

    def hit(self, origins, directions, far=1.0e5):
        got = self.occluder.first_hit(origins, directions, far=far)
        t = got['triangle']
        ok = t >= 0
        got['two_sided'] = np.zeros(len(t), bool)
        got['see_through'] = np.zeros(len(t), bool)
        got['two_sided'][ok] = self.scene.two_sided[t[ok]]
        got['see_through'][ok] = self.scene.see_through[t[ok]]
        return got

    def seen(self, origins, targets, margin=1.0):
        """Whether each target is in sight of its origin: nothing met before the target, short of it by `margin`."""
        origins = np.asarray(origins, float).reshape(-1, 3)
        targets = np.asarray(targets, float).reshape(-1, 3)
        d = targets - origins
        length = np.linalg.norm(d, axis=1)
        ok = length > margin
        out = np.zeros(len(origins), bool)
        if ok.any():
            got = self.occluder.first_hit(origins[ok], d[ok], far=1.0e7)
            out[ok] = got['distance'] >= length[ok] - margin
        return out


# ---------------------------------------------------------------- directions, envelopes, open edges

def even_directions(n):
    """n unit directions spread evenly over the sphere (a Fibonacci lattice): about sqrt(4 pi / n) radians apart."""
    i = np.arange(n) + 0.5
    z = 1 - 2 * i / n
    r = np.sqrt(np.maximum(0.0, 1 - z * z))
    a = math.pi * (1 + 5 ** 0.5) * i
    return np.stack([r * np.cos(a), r * np.sin(a), z], 1)


def spacing(n):
    """The angle (radians) between neighbouring directions of even_directions(n)."""
    return math.sqrt(4 * math.pi / n)


class Envelope:
    """A union of boxes [(lo, hi)] grown by `grow` (x, y, z) on every side."""

    def __init__(self, boxes, grow=(TILE, TILE, LEVEL)):
        g = np.asarray(grow, float)
        self.lo = np.array([np.asarray(lo, float) - g for lo, _ in boxes]).reshape(-1, 3)
        self.hi = np.array([np.asarray(hi, float) + g for _, hi in boxes]).reshape(-1, 3)

    def contains(self, points, slack=0.0):
        pts = np.asarray(points, float).reshape(-1, 1, 3)
        inside = ((pts >= self.lo[None] - slack) & (pts <= self.hi[None] + slack)).all(2)
        return inside.any(1)

    def exit(self, origins, directions):
        """How far along each ray it first stands outside every box: 0 for a ray that starts outside."""
        o = np.asarray(origins, float).reshape(-1, 1, 3)
        d = np.broadcast_to(np.asarray(directions, float), (o.shape[0], 3)).reshape(-1, 1, 3)
        with np.errstate(divide='ignore', invalid='ignore'):
            inv = 1.0 / d
            t1 = (self.lo[None] - o) * inv
            t2 = (self.hi[None] - o) * inv
        tn = np.where(np.isnan(t1), -np.inf, np.minimum(t1, t2))
        tf = np.where(np.isnan(t1), np.inf, np.maximum(t1, t2))
        # an axis the ray runs along: inside the slab for all t or for none
        flat = d == 0
        inside_slab = (o >= self.lo[None]) & (o <= self.hi[None])
        tn = np.where(flat, np.where(inside_slab, -np.inf, np.inf), tn)
        tf = np.where(flat, np.where(inside_slab, np.inf, -np.inf), tf)
        enter = tn.max(2)
        leave = tf.min(2)
        valid = leave >= np.maximum(enter, 0.0)
        cur = np.zeros(o.shape[0])
        started = (valid & (enter <= 1e-9)).any(1)
        cur[~started] = 0.0
        for _ in range(self.lo.shape[0]):
            reach = np.where(valid & (enter <= cur[:, None] + 1e-6) & (leave > cur[:, None]), leave, -np.inf).max(1)
            moved = started & (reach > cur)
            if not moved.any():
                break
            cur = np.where(moved, reach, cur)
        return np.where(started, cur, 0.0)


def weld(points, tolerance=WELD):
    """An id for each point, the same for points in one cell of `tolerance`."""
    key = np.round(np.asarray(points, float) / tolerance).astype(np.int64)
    _, ids = np.unique(key, axis=0, return_inverse=True)
    return ids.reshape(-1)


def open_edges(tris, tolerance=WELD):
    """A mesh's open edges: the edges one triangle alone uses once its corners are welded by position. Returns
    (segments (k, 2, 3), the triangle of each (k,), how many edges three or more triangles share)."""
    tris = np.asarray(tris, float).reshape(-1, 3, 3)
    if not len(tris):
        return np.zeros((0, 2, 3)), np.zeros(0, np.int64), 0
    ids = weld(tris.reshape(-1, 3), tolerance).reshape(-1, 3)
    good = (ids[:, 0] != ids[:, 1]) & (ids[:, 1] != ids[:, 2]) & (ids[:, 0] != ids[:, 2])
    pairs, owner, ends = [], [], []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        e = np.stack([ids[:, a], ids[:, b]], 1)
        pairs.append(np.sort(e, 1)[good])
        owner.append(np.nonzero(good)[0])
        ends.append(np.stack([tris[:, a], tris[:, b]], 1)[good])
    pairs, owner, ends = np.concatenate(pairs), np.concatenate(owner), np.concatenate(ends)
    _, inverse, counts = np.unique(pairs, axis=0, return_inverse=True, return_counts=True)
    inverse = inverse.reshape(-1)
    once = counts[inverse] == 1
    return ends[once], owner[once], int((counts > 2).sum())


def runs(segments, tolerance=WELD):
    """Open edges joined end to end: a list of index arrays into `segments`, each one run (a loop or a line)."""
    segments = np.asarray(segments, float).reshape(-1, 2, 3)
    if not len(segments):
        return []
    ids = weld(segments.reshape(-1, 3), tolerance).reshape(-1, 2)
    parent = list(range(len(segments)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    first = {}
    for k, (a, b) in enumerate(ids):
        for v in (a, b):
            if v in first:
                ra, rb = find(k), find(first[v])
                if ra != rb:
                    parent[ra] = rb
            else:
                first[v] = k
    groups = {}
    for k in range(len(segments)):
        groups.setdefault(find(k), []).append(k)
    return [np.array(g) for g in groups.values()]


def nearest_on_triangles(points, tris):
    """Each point's distance to the nearest of `tris` and that nearest point: (distance (n,), point (n, 3), triangle
    (n,)). Brute force over the triangles: for small sets (an edge against what lies within reach)."""
    points = np.asarray(points, float).reshape(-1, 3)
    tris = np.asarray(tris, float).reshape(-1, 3, 3)
    if not len(tris):
        return np.full(len(points), np.inf), np.zeros_like(points), np.full(len(points), -1)
    best = np.full(len(points), np.inf)
    where = np.zeros_like(points)
    which = np.full(len(points), -1)
    for start in range(0, len(tris), 2048):
        t = tris[start:start + 2048]
        q = closest_point(points[:, None, :], t[None, :, 0], t[None, :, 1], t[None, :, 2])
        d = np.linalg.norm(q - points[:, None, :], axis=2)
        k = d.argmin(1)
        dk = d[np.arange(len(points)), k]
        better = dk < best
        best[better] = dk[better]
        where[better] = q[np.arange(len(points)), k][better]
        which[better] = start + k[better]
    return best, where, which


def closest_point(p, a, b, c):
    """The closest point of triangle abc to p (broadcast arrays of shape (..., 3)); Ericson's region test."""
    ab, ac, ap = b - a, c - a, p - a
    d1 = (ab * ap).sum(-1)
    d2 = (ac * ap).sum(-1)
    bp = p - b
    d3 = (ab * bp).sum(-1)
    d4 = (ac * bp).sum(-1)
    cp = p - c
    d5 = (ab * cp).sum(-1)
    d6 = (ac * cp).sum(-1)
    va = d3 * d6 - d5 * d4
    vb = d5 * d2 - d1 * d6
    vc = d1 * d4 - d3 * d2
    with np.errstate(divide='ignore', invalid='ignore'):
        denom = 1.0 / (va + vb + vc)
        v = vb * denom
        w = vc * denom
        inner = a + ab * v[..., None] + ac * w[..., None]
        t_ab = d1 / (d1 - d3)
        t_ac = d2 / (d2 - d6)
        t_bc = (d4 - d3) / ((d4 - d3) + (d5 - d6))
    out = inner
    out = np.where(((va <= 0) & (d4 - d3 >= 0) & (d5 - d6 >= 0))[..., None], b + (c - b) * np.nan_to_num(t_bc)[..., None], out)
    out = np.where(((vb <= 0) & (d2 >= 0) & (d6 <= 0))[..., None], a + ac * np.nan_to_num(t_ac)[..., None], out)
    out = np.where(((vc <= 0) & (d1 >= 0) & (d3 <= 0))[..., None], a + ab * np.nan_to_num(t_ab)[..., None], out)
    out = np.where(((d6 >= 0) & (d5 <= d6))[..., None], c, out)
    out = np.where(((d3 >= 0) & (d4 <= d3))[..., None], b, out)
    out = np.where(((d1 <= 0) & (d2 <= 0))[..., None], a, out)
    out = np.where(np.isfinite(out), out, a)
    return out


def box_triangles(lo, hi):
    """The twelve triangles of a box's faces (fronts outward)."""
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    c = np.array([[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0],
                  [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], float)
    quads = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    out = []
    for a, b, cc, d in quads:
        out += [[c[a], c[b], c[cc]], [c[a], c[cc], c[d]]]
    return np.array(out)


def quad(a, b, c, d):
    """Two triangles of the quad abcd (its front by abc's winding)."""
    return np.array([[a, b, c], [a, c, d]], float)


# ---------------------------------------------------------------- reading a level

def drawn_components(p, resolver=None):
    """The checks' rule for what is drawn: [(actor, component, 'static' or 'skeletal')] for each mesh component of
    the persistent level's actors that the game shows (see the module's notes)."""
    import native_copy
    import tile_world
    rv = resolver or tile_world.Resolver(p)
    out = []
    for a in native_copy.level_actors(p):
        if a <= 0:
            continue
        cls = p.cls(a)
        if cls.endswith('Volume') or cls == 'WorldInfo':
            continue
        if rv.value(a, 'bHidden', False):
            continue
        stack = list(p.children.get(a, []))
        while stack:
            c = stack.pop()
            stack.extend(p.children.get(c, []))
            ccls = p.cls(c)
            if ccls in STATIC:
                mi, kind = p.effective(c, 'StaticMesh', 0) or 0, 'static'
            elif ccls in SKELETAL:
                mi, kind = p.effective(c, 'SkeletalMesh', 0) or 0, 'skeletal'
            else:
                continue
            if mi <= 0 or rv.value(c, 'HiddenGame', False):
                continue
            out.append((a, c, kind))
    return out


def material_flags(p, mat, cache=None):
    """(two-sided, see-through) of a material export as drawn: its own or its parents' (a material instance's
    Parent chain to its Material). A material the package only names reads as (False, False)."""
    cache = {} if cache is None else cache
    if mat in cache:
        return cache[mat]
    seen, m, out = set(), mat, (False, False)
    while m and m > 0 and m not in seen:
        seen.add(m)
        cls = p.cls(m)
        if cls == 'Material':
            two = bool(p.own(m, 'TwoSided', False))
            blend = p.own(m, 'BlendMode', 'BLEND_Opaque')
            out = (two, isinstance(blend, str) and blend in SEE_THROUGH)
            break
        m = p.own(m, 'Parent', 0) or 0
    cache[mat] = out
    return out


def _static_masks(p, components):
    """For each static component, a mask of its mesh's triangles the game draws: a fracturing mesh's interior
    section out, and painted holes only on components that allow chunk removal."""
    import gen_mesh
    import lightmap_texels
    import struct
    from mesh import fragment_mask, fragment_visibility
    from package import FormatError
    meshes, out = {}, []
    for c in components:
        mi = p.effective(c, 'StaticMesh', 0)
        if mi not in meshes:
            m = lightmap_texels.component_mesh(p, c)
            interior = -1
            if p.cls(mi) == 'FracturedStaticMesh':
                try:
                    interior = gen_mesh.read(p, mi)['fractured']['interior']
                except (ValueError, KeyError, struct.error):
                    interior = -1
            meshes[mi] = (m, interior)
        m, interior = meshes[mi]
        n = len(m['triangles'])
        keep = np.ones(n, bool)
        for k, s in enumerate(m['sections']):
            if k == interior:
                keep[s['first'] // 3:(s['first'] + s['count']) // 3] = False
        _, visible = fragment_visibility(p, c)
        if visible:
            try:
                mask = fragment_mask(visible)
            except FormatError:
                mask = None
            if mask is not None:
                for s in m['sections']:
                    if len(s['fragments']) != len(mask):
                        continue
                    for on, (first, tris) in zip(mask, s['fragments']):
                        if not on:
                            keep[first // 3:first // 3 + tris] = False
        out.append(keep)
    return out


def lightmap_size(p, component):
    """A static component's lightmap rectangle in texels (width, height): its record's share of its atlas texture
    (coordinate scale times the texture's size), or None for a component with no lightmap texture (lit by vertex,
    or not lit)."""
    import lighting_records
    try:
        lm = lighting_records.component_record(p, component)['lods'][0]['lightmap']
    except Exception:  # noqa: BLE001  no record that reads: no lightmap to measure
        return None
    if lm.get('type') != 2 or not lm.get('slots'):
        return None
    tex = lm['slots'][0]['index']
    if tex <= 0:
        return None
    size = (p.own(tex, 'SizeX', 0) or 0, p.own(tex, 'SizeY', 0) or 0)
    if not size[0] or not size[1]:
        return None
    return (abs(lm['coordinateScale'][0]) * size[0], abs(lm['coordinateScale'][1]) * size[1])


def _static_corners(p, components):
    """Each static component's per-corner data, wound as caster_triangles winds its corners: (texture coordinates of
    channel 0, the corners in lightmap texels (NaN without a lightmap texture), the mesh's normals in the world)."""
    import lightmap_texels
    from mesh import read_mesh
    meshes, out = {}, []
    for c in components:
        mi = p.effective(c, 'StaticMesh', 0)
        if mi not in meshes:
            m = read_mesh(p, mi)
            cm = lightmap_texels.component_mesh(p, c)
            tris = cm['triangles']
            uv = np.array(m['uvs'][0], float).reshape(-1, 2) if m['uvs'] else np.zeros((len(cm['positions']), 2))
            light = cm['uv'][tris] if cm['uv'] is not None else np.full((len(tris), 3, 2), np.nan)
            meshes[mi] = (uv[tris], light, cm['normals'][tris])
        uv, light, normals = meshes[mi]
        m3 = lightmap_texels.world_matrix(p, c)
        size = lightmap_size(p, c)
        texels = light * np.array(size, float) if size else np.full(light.shape, np.nan)
        rot = m3[:3, :3]
        world_n = normals @ np.linalg.inv(rot)      # (the inverse transpose, applied to row vectors)
        world_n = world_n / np.maximum(np.linalg.norm(world_n, axis=2, keepdims=True), 1e-12)
        if np.linalg.det(rot) > 0:
            uv, texels, world_n = uv[:, ::-1], texels[:, ::-1], world_n[:, ::-1]
        out.append((uv, texels, world_n))
    return out


def _skeletal(p, c):
    """A skeletal component's triangles in its reference pose (world, wound as caster_triangles winds), their
    materials and texture coordinates."""
    import lightmap_texels
    from skeletal import read_skeletal
    mi = p.effective(c, 'SkeletalMesh', 0)
    m = read_skeletal(p, mi)
    pos = np.array(m['positions'], float).reshape(-1, 3)[:, [0, 2, 1]]
    tris = np.array(m['indices'], np.int64).reshape(-1, 3)
    m3 = lightmap_texels.world_matrix(p, c)
    world = pos[tris] @ m3[:3, :3].T + m3[:3, 3]
    uv = np.array(m['uvs'][0], float).reshape(-1, 2)[tris] if m['uvs'] else np.zeros((len(tris), 3, 2))
    normals = np.array(m['normals'], float).reshape(-1, 3)[:, [0, 2, 1]][tris] @ np.linalg.inv(m3[:3, :3])
    normals = normals / np.maximum(np.linalg.norm(normals, axis=2, keepdims=True), 1e-12)
    if np.linalg.det(m3[:3, :3]) > 0:
        world, uv, normals = world[:, ::-1], uv[:, ::-1], normals[:, ::-1]
    overrides = p.refs(p.effective(c, 'Materials')) if p.effective(c, 'Materials') else []
    mats = np.zeros(len(tris), np.int64)
    for s in m['sections']:
        slot = s['slot']
        mat = overrides[slot] if 0 <= slot < len(overrides) and overrides[slot] > 0 else s['material']
        mats[s['first'] // 3:(s['first'] + s['count']) // 3] = mat
    return world, mats, uv, normals, p.name(mi)


def read_scene(p, include=None, resolver=None, notes=None):
    """A level's drawn pieces as a Scene, one piece an actor (all its drawn components). `include(actor)`: only
    those actors. `notes` (a list): what could not be read, one line each."""
    import shadows
    import tile_world
    rv = resolver or tile_world.Resolver(p)
    notes = [] if notes is None else notes
    comps = [(a, c, k) for a, c, k in drawn_components(p, rv) if include is None or include(a)]
    statics, static_actor = [], []
    for a, c, k in comps:
        if k == 'static':
            statics.append(c)
            static_actor.append(a)
    pieces, index = [], {}

    def piece_of(a):
        if a not in index:
            index[a] = len(pieces)
            pieces.append(Piece(p.name(a).split('.')[-1], a, p.cls(a)))
        return index[a]
    tris, owner, mats, uvs, lights, normals, comp = [], [], [], [], [], [], []
    readable = []
    import lightmap_texels
    for a, c in zip(static_actor, statics):
        try:
            lightmap_texels.component_mesh(p, c)
            readable.append((a, c))
        except Exception as error:  # noqa: BLE001  a mesh the readers refuse is said and left out
            notes.append('%s: its mesh was not read (%s)' % (p.name(c), error))
    if readable:
        comp_list = [c for _, c in readable]
        t, comp_of, m = shadows.caster_triangles(p, comp_list, materials=True)
        masks = _static_masks(p, comp_list)
        corners = _static_corners(p, comp_list)
        start = 0
        for (a, c), keep, (uv, light, normal) in zip(readable, masks, corners):
            n = len(keep)
            sl = slice(start, start + n)
            if (comp_of[sl] != c).any():
                raise ValueError('caster_triangles gave %s its triangles out of order' % p.name(c))
            k = piece_of(a)
            tris.append(t[sl][keep])
            owner.append(np.full(int(keep.sum()), k))
            mats.append(m[sl][keep])
            uvs.append(uv[keep])
            lights.append(light[keep])
            normals.append(normal[keep])
            comp.append(np.full(int(keep.sum()), c))
            pc = pieces[k]
            pc.components.append(c)
            mesh = p.name(p.effective(c, 'StaticMesh', 0))
            if mesh not in pc.meshes:
                pc.meshes.append(mesh)
            start += n
    for a, c, k in comps:
        if k != 'skeletal':
            continue
        try:
            world, m, uv, normal, mesh = _skeletal(p, c)
        except Exception as error:  # noqa: BLE001
            notes.append('%s: its skeletal mesh was not read (%s)' % (p.name(c), error))
            continue
        i = piece_of(a)
        pc = pieces[i]
        pc.kind = 'skeletal' if not pc.components else pc.kind
        pc.components.append(c)
        if mesh not in pc.meshes:
            pc.meshes.append(mesh)
        tris.append(world)
        owner.append(np.full(len(world), i))
        mats.append(m)
        uvs.append(uv)
        lights.append(np.full((len(world), 3, 2), np.nan))
        normals.append(normal)
        comp.append(np.full(len(world), c))
    for pc in pieces:
        pc.made = any(m.startswith(MADE_PACKAGE) for m in pc.meshes)
        mesh = pc.meshes[0].split('.')[-1] if pc.meshes else ''
        pc.label = '%s (%s)' % (pc.name, mesh) if mesh else pc.name
    if not tris:
        return Scene(np.zeros((0, 3, 3)), np.zeros(0), pieces)
    material = np.concatenate(mats)
    cache = {}
    flags = np.array([material_flags(p, int(x), cache) for x in material], bool).reshape(-1, 2)
    all_tris = np.concatenate(tris)
    # a face drawn on both sides as two triangles back to back (a made profile's sides 2) is two-sided as a material
    # that draws both sides is: a ray meets either of the two first
    return Scene(all_tris, np.concatenate(owner), pieces, material=material, uv=np.concatenate(uvs),
                 two_sided=flags[:, 0] | doubled(all_tris), see_through=flags[:, 1], light=np.concatenate(lights),
                 corner_normal=np.concatenate(normals), component=np.concatenate(comp))


def doubled(tris, digits=2):
    """(n,) bool: the triangles with a twin at the same three corners facing the other way (a face drawn on both
    sides as two triangles), corners compared rounded to `digits` places."""
    tris = np.asarray(tris, float).reshape(-1, 3, 3)
    out = np.zeros(len(tris), bool)
    if not len(tris):
        return out
    r = np.round(tris, digits)
    order = np.lexsort((r[:, :, 2], r[:, :, 1], r[:, :, 0]))       # each triangle's corners sorted
    keyed = np.take_along_axis(r, order[:, :, None], axis=1).reshape(len(r), 9)
    normal = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    groups = {}
    for i, key in enumerate(map(bytes, keyed)):
        groups.setdefault(key, []).append(i)
    for idx in groups.values():
        if len(idx) < 2:
            continue
        n = normal[idx]
        opposite = (n @ n.T) < 0
        out[np.array(idx)[opposite.any(1)]] = True
    return out


def buildings(p):
    """The level's buildings: [dict(export, name, floors: [dict(boxes: [(lo, hi)], residents: set of actor
    exports)])], each floor's boxes its floor volumes' world boxes and its residents its list (m_aCachedActors)."""
    import scene_metadata
    level = p.by_name.get('TheWorld.PersistentLevel')
    out = []
    for i in range(1, len(p.exports) + 1):
        if p.cls(i) != 'XComBuildingVolume' or p.exports[i - 1]['outer'] != level:
            continue
        floors = []
        for floor in p.structs(p.own(i, 'Floors')):
            listed = floor.get(('FloorVolumes', 0), {}).get('value')
            boxes = []
            for v in (p.refs(listed) if listed else []):
                if v > 0:
                    b = scene_metadata.volume_bounds(p, v)
                    if b:
                        boxes.append((np.array(b['min'], float), np.array(b['max'], float)))
            cached = floor.get(('m_aCachedActors', 0), {}).get('value')
            residents = {e[('ResidentActor', 0)]['value'] for e in p.structs(cached)} if cached else set()
            residents.discard(0)
            floors.append(dict(boxes=boxes, residents=residents))
        out.append(dict(export=i, name=p.name(i).split('.')[-1], floors=floors))
    return out


# ---------------------------------------------------------------- what the checks look at

BIG = 20000.0       # a piece wider than this is scenery round a stage (a prefab test's sky dome), never a prefab's own


class Target:
    """What the checks look at. p: the built package; scene: every drawn piece of its level; own: the scene indices
    of the building's own pieces (a prefab's pieces, or what its floors list, or those given); floors: the building's
    floors, lowest first, [dict(boxes [(lo, hi)], pieces: set of scene indices)]; boxes: every floor box; shift: a
    prefab test's shift (prefab space is the world less it), else None; ground: the height of a ground the stage
    hides (a prefab test's), else None; region: (lo, hi), the prefab's placed bounds or the boxes' box; name; notes."""

    def __init__(self, p, scene, own, floors, shift=None, ground=None, region=None, name='', notes=None, source=None):
        self.p, self.scene, self.own, self.floors = p, scene, sorted(own), floors
        self.boxes = [b for f in floors for b in f['boxes']]
        self.shift = None if shift is None else np.asarray(shift, float)
        self.ground, self.name, self.notes, self.source = ground, name, list(notes or []), source
        self.in_map = False     # (a project's made shapes in a map: its own pieces round them close and hide them)
        if region is None and self.boxes:
            region = (np.min([lo for lo, _ in self.boxes], 0), np.max([hi for _, hi in self.boxes], 0))
        if region is None:
            region = scene.subset(self.own).box() if self.own else (np.zeros(3), np.zeros(3))
        self.region = region

    def local(self, point):
        """A world point in the prefab's own space (as its builder shows it), or the point itself."""
        point = np.asarray(point, float)
        return point - self.shift if self.shift is not None else point


def _box6(b):
    """A box saved as [x0, y0, z0, x1, y1, z1] as (lo, hi)."""
    return np.array(b[:3], float), np.array(b[3:], float)


def _same_boxes(a, b, slack=2.0):
    """Whether every box of `a` has one in `b` within `slack` on each side."""
    return bool(a) and all(any(np.abs(lo - lo2).max() <= slack and np.abs(hi - hi2).max() <= slack for lo2, hi2 in b)
                           for lo, hi in a)


def test_folder(built):
    """The prefab test folder a built package or folder belongs to (its test.json beside project.json), or None."""
    built = Path(built)
    for folder in ([built] if built.is_dir() else []) + list(built.parents)[:4]:
        if (folder / 'test.json').is_file() and (folder / 'project.json').is_file():
            return folder
    return None


def built_package(built):
    """The package of a built map: the file given, or a prefab test folder's built map."""
    built = Path(built)
    if built.is_file():
        return built
    test = json.loads((built / 'test.json').read_text(encoding='utf-8'))
    variant = test['variant']
    import settings
    return built / 'artifacts' / variant / settings.COOKED / (variant + '.upk')


def load(built, source=None, pieces=None, notes=None):
    """A Target for a built map (a package, or a prefab test folder) and what it was built from (a project, a prefab
    test's project, or a prefab document of a prefab test; found beside a prefab test's package when not given).
    `pieces`: actor names whose pieces are the building's own, in place of the rule."""
    from package import Package
    notes = [] if notes is None else notes
    folder = test_folder(built)
    upk = built_package(built)
    if source is None and folder is not None:
        source = folder / 'project.json'
    doc = json.loads(Path(source).read_text(encoding='utf-8')) if source else None
    test = json.loads((folder / 'test.json').read_text(encoding='utf-8')) if folder is not None else None
    p = Package(upk)
    scene = read_scene(p, notes=notes)
    by_actor = {pc.actor: k for k, pc in enumerate(scene.pieces)}
    placement = (test or {}).get('placement') or {}
    shift = placement.get('translation')
    prefab_doc = bool(doc) and str(doc.get('schema', '')).endswith('/prefab')
    is_prefab = prefab_doc or (bool(doc) and 'prefabTest' in doc)
    built_buildings = buildings(p)
    floors = match_buildings((doc or {}).get('buildings') or [], built_buildings, by_actor,
                             shift if prefab_doc else None, notes)
    if doc is None:
        for index, bb in enumerate(built_buildings):
            if any(f['residents'] for f in bb['floors']):
                floors += [dict(boxes=f['boxes'], pieces={by_actor[a] for a in f['residents'] if a in by_actor},
                                building=bb['name'], buildingIndex=index) for f in bb['floors']]
    region = None
    if pieces:
        names = set(pieces)
        own = {k for k, pc in enumerate(scene.pieces) if pc.name in names or pc.label in names}
    elif is_prefab and placement.get('bounds'):
        lo, hi = _box6(placement['bounds'])
        region = (lo, hi)
        g = np.array([TILE, TILE, LEVEL])
        own = set()
        for k, pc in enumerate(scene.pieces):
            if pc.lo is None or (pc.hi - pc.lo).max() > BIG:
                continue
            centre = (pc.lo + pc.hi) / 2
            if ((centre >= lo - g) & (centre <= hi + g)).all():
                own.add(k)
    else:
        own = set().union(*(f['pieces'] for f in floors)) if floors else set()
    in_map = False
    if doc is not None and not is_prefab and not pieces:
        # (a project's made shapes are its own too: in a map with no building of the project's they are all it has to
        # check, and the region and the tiles were the origin's with none; the map's pieces round them close and hide
        # them, as a prefab stage's ground does: in_map)
        made = project_shells(scene, doc)
        if made:
            own = set(own) | made
            in_map = True
    name = (doc or {}).get('name') or Path(upk).stem
    target = Target(p, scene, own, floors, shift=shift if is_prefab else None,
                    ground=float(shift[2]) if is_prefab and shift else None, region=region, name=name, notes=notes,
                    source=dict(built=str(upk), source=str(source) if source else None, prefabTest=bool(folder)))
    target.in_map = in_map
    return target


def written_boxes(building, shift=None):
    """A project's or prefab's building record's floor boxes as the Build writes its floor volumes: [[(lo, hi)] a
    floor], moved by `shift` (a prefab document's boxes into its test map). A building made from nothing with
    cursorFloors has each volume buildings.DEEP under its box (F-281; tools/bake/buildings.py make); a map's building
    edited in place (`replaces`) keeps its boxes; one deleted has none."""
    import buildings as building_volumes
    if building.get('deleted'):
        return []
    deep = building_volumes.DEEP if building.get('cursorFloors') is True and building.get('replaces') is None else 0.0
    down = np.array([0.0, 0.0, deep])
    out = []
    for f in building.get('floors') or []:
        boxes = [(lo - down, hi - down) for lo, hi in (_box6(x) for x in f.get('boxes') or [])]
        if shift is not None:
            boxes = [(lo + shift, hi + shift) for lo, hi in boxes]
        out.append(boxes)
    return out


def match_buildings(records, built, by_actor, shift=None, notes=None):
    """The floors of a document's building records (`records`) in the built map: each record matched to the built
    building ({floors: [dict(boxes, residents)]}, buildings()) whose floors' boxes are those the Build writes for it
    (written_boxes), its floors with their lists as scene indices (`by_actor`: actor export to scene index); one with
    no match keeps its written boxes with no lists, said in `notes`. A deleted record has no floors to match; a built
    building is matched once (two records of the same boxes take two buildings, each its own list).
    [dict(boxes, pieces, building, buildingIndex)], lowest first within each building. Names can repeat."""
    notes = [] if notes is None else notes
    floors, used = [], set()
    for index, b in enumerate(records):
        if b.get('deleted'):
            continue
        name = b.get('name') or 'building'
        want = written_boxes(b, None if shift is None else np.asarray(shift, float))
        match = next((k for k, bb in enumerate(built) if k not in used and bb['floors'] and len(bb['floors']) == len(want)
                      and all(_same_boxes(w, f['boxes']) for w, f in zip(want, bb['floors']))), None)
        if match is not None:
            used.add(match)
            match = built[match]
        if match is None:
            notes.append('building %s: no building of the built map has its floor boxes; its boxes are used with '
                         'no floor lists' % name)
            floors += [dict(boxes=w, pieces=set(), building=name, buildingIndex=index) for w in want]
            continue
        floors += [dict(boxes=f['boxes'], pieces={by_actor[a] for a in f['residents'] if a in by_actor},
                        building=name, buildingIndex=index) for f in match['floors']]
    return floors


def floor_stacks(floors):
    """Each building's floors, lowest first, keeping the report's flat floor indices."""
    stacks = {}
    for k, floor in enumerate(floors):
        key = floor.get('buildingIndex', floor.get('building'))
        stacks.setdefault(key, []).append(k)
    return list(stacks.values())


def shell_mesh_names(shell):
    """The names of a made shape's meshes in a built map (made_shell.mesh_name, one a cut where it is made as several)."""
    import made_shell
    n = made_shell.cut_count(shell)
    if n <= 1:
        return [made_shell.mesh_name(shell)]
    return [made_shell.mesh_name(dict(shell, cut=[i, n])) for i in range(n)]


def mesh_pieces(scene):
    """{a mesh's short name: [the scene index of every piece that draws it]}: a made shape placed twice draws one mesh
    (named for its numbers) with two actors, each standing where its record puts it."""
    by_mesh = {}
    for k, pc in enumerate(scene.pieces):
        for m in pc.meshes:
            by_mesh.setdefault(m.split('.')[-1], []).append(k)
    return by_mesh


def project_shells(scene, doc):
    """The scene indices of a project's or prefab's made shapes (its records of kind shell), found by their meshes'
    names: the Build names their actors anew (a copy's actor name is not kept). Every piece that draws one of them:
    a shape placed twice is two pieces of one mesh."""
    import made_shell
    by_mesh = mesh_pieces(scene)
    out = set()
    for rec in list(doc.get('added') or []) + list(doc.get('pieces') or []):
        g = rec.get('generated') or {}
        if g.get('kind') != 'shell':
            continue
        try:
            names = shell_mesh_names(g['shell'])
        except made_shell.ShellError:
            continue
        out |= {k for n in names for k in by_mesh.get(n, ())}
    return out
