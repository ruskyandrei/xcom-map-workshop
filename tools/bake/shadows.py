"""Shadows for the relight: how much of each light a texel sees through the map's static geometry (baker design,
section 4.7), traced with Embree (`pip install embreex`).

Shadow casters are the mesh components Lightmass lit, as the bake itself records them: static and fractured mesh
components whose LOD 0 carries a lightmap or shadow maps, unless they turn shadows off (`CastShadow` or
`bCastStaticShadow` false; debris components default to off, as `XComDebrisStaticMeshComponent` does in EW's
XComGame.upk) or are hidden in game. Their meshes are read from the map and moved to world space as
`lightmap_texels.py` does for receivers; materials are treated as opaque.

A light's visibility from a texel is the fraction of shadow rays that reach it. Point and spot lights are spheres of
their Lightmass source radius (each ray aims at a point on the sphere's disk as seen from the texel); a directional
light is a cone of its source angle. Samples are stratified on the disk and turned by a random angle per texel, so
the penumbra comes out as fine noise, not bands.
"""
import math
from pathlib import Path
import sys
import zlib

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'upk'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import lighting_records as lighting  # noqa: E402
import lightmap_texels  # noqa: E402

MESH_COMPONENTS = {'StaticMeshComponent', 'FracturedStaticMeshComponent', 'XComDebrisStaticMeshComponent'}
CAST_SHADOW_DEFAULT = {'XComDebrisStaticMeshComponent': False}   # EW's XComGame.upk class default; others True
# Ray starts from UDK's BaseLightmass.ini [DevOptions.StaticLightingSceneConstants]: off the surface by
# VisibilityNormalOffsetDistance (3) times the map's StaticLightingLevelScale (WorldInfo LightmassSettings; 0.5 in
# URB_Bar, so 1.5 units), then VisibilityRayOffsetDistance (0.1, scaled the same) along the ray. On the bar's
# pool-table floor this reproduces the original bake's rugs: those 1.33-1.35 units high leave the floor under them
# lit, those 1.85 and 2.8 units high leave it black. (Half a texel's half-diagonal, 1.46 units there, would fit too.)
NORMAL_OFFSET = 3.0
RAY_OFFSET = 0.1
FAR = 1.0e5          # how far a directional light's rays go


def is_caster(p, component):
    """Whether Lightmass would have used this component as a shadow caster (see the module notes)."""
    cls = p.cls(component)
    if cls not in MESH_COMPONENTS or not p.name(component).startswith('TheWorld.PersistentLevel.'):
        return False
    cast = p.effective(component, 'CastShadow')
    if cast is None:
        cast = CAST_SHADOW_DEFAULT.get(cls, True)
    if not cast or p.effective(component, 'bCastStaticShadow') is False:
        return False
    owner = p.exports[component - 1]['outer']
    hidden = p.effective(component, 'HiddenGame') or (owner > 0 and p.effective(owner, 'bHidden'))
    if hidden and not p.effective(component, 'bCastHiddenShadow'):
        return False
    if p.effective(component, 'StaticMesh', 0) <= 0:
        return False
    try:
        lods = lighting.component_record(p, component)['lods']
    except Exception:
        return False
    return bool(lods) and (lods[0]['lightmap']['type'] != 0 or bool(lods[0].get('shadowMaps')))


def caster_triangles(p, components=None, materials=False, pose=None, mesh=None):
    """World-space triangles (n, 3, 3) float32 of the casters and the component of each triangle; with `materials`,
    also each triangle's material export index. With `pose` (location, rotation), the components' actor stands there
    instead: a copy of it (lightmap_texels.world_matrix); with `mesh` (a mesh's path), the components draw that mesh
    instead of their own (a piece swapped in place, before: relight.py --swapped-in-place)."""
    swap = p.by_name[mesh] if mesh else None
    if components is None:
        components = [i for i in range(1, len(p.exports) + 1) if is_caster(p, i)]
    cache = {}
    tris, owners, mats = [], [], []
    for ci in components:
        mi = swap or p.effective(ci, 'StaticMesh', 0)
        if mi not in cache:
            cache[mi] = lightmap_texels.component_mesh(p, ci, mesh=swap)
        m = cache[mi]
        m3 = lightmap_texels.world_matrix(p, ci, *(pose or (None, None)))
        world = m['positions'][m['triangles']] @ m3[:3, :3].T + m3[:3, 3]
        # UE3 winds front faces so that cross(v1 - v0, v2 - v0) points into the surface (75,789 of 75,793 triangles
        # of the bar's first 200 casters disagree with their vertex normals); Embree's geometric normal is that
        # cross product. Reverse the winding so it points out, unless a mirrored transform has already reversed it.
        if np.linalg.det(m3[:3, :3]) > 0:
            world = world[:, ::-1]
        tris.append(world.astype(np.float32))
        owners.append(np.full(len(world), ci, np.int32))
        if materials:
            mats.append(lightmap_texels.triangle_materials(p, ci, m))
    if not tris:
        empty = (np.zeros((0, 3, 3), np.float32), np.zeros(0, np.int32))
        return empty + ((np.zeros(0, np.int64),) if materials else ())
    out = (np.concatenate(tris), np.concatenate(owners))
    return out + ((np.concatenate(mats),) if materials else ())


class Occluder:
    """Embree scene of triangles; answers whether segments are blocked, and what a ray meets first (first_hit).
    `owners` (optional): each triangle's piece (caster_triangles' second array, or any number a triangle), which
    first_hit hands back with the triangle."""

    def __init__(self, triangles, owners=None):
        from embreex import rtcore_scene
        from embreex.mesh_construction import TriangleMesh
        self.scene = rtcore_scene.EmbreeScene()
        self.count = len(triangles)
        self.owners = None if owners is None else np.asarray(owners)
        if self.owners is not None and len(self.owners) != self.count:
            raise ValueError('%d owners for %d triangles' % (len(self.owners), self.count))
        if self.count:
            TriangleMesh(self.scene, np.ascontiguousarray(triangles, np.float32))

    def blocked(self, origins, targets, chunk=4_000_000):
        """True where the segment origin -> target hits a triangle (the target end shortened by a hair)."""
        origins = np.asarray(origins, np.float64)
        d = np.asarray(targets, np.float64) - origins
        length = np.linalg.norm(d, axis=1)
        out = np.zeros(len(origins), bool)
        if not self.count:
            return out
        ok = length > 1e-6
        if ok.all():
            dirs = d
            dirs /= length[:, None]
        else:
            dirs = np.zeros_like(d)
            dirs[ok] = d[ok] / length[ok, None]
        for k in range(0, len(origins), chunk):
            s = slice(k, k + chunk)
            res = self.scene.run(origins[s].astype(np.float32), dirs[s].astype(np.float32),
                                 dists=(length[s] * (1 - 1e-4)).astype(np.float32), query='OCCLUDED')
            out[s] = (np.asarray(res) != -1) & ok[s]
        return out

    def first_hit(self, origins, directions, far=FAR, chunk=2_000_000):
        """What each ray from `origins` along `directions` (any length but zero) meets first within `far`: dict of
        arrays, one entry a ray: triangle (its index, -1 where none), piece (its owner, -1 where none or no owners
        were given), distance (inf where none), front (True where the ray met the triangle's front: its normal, as
        caster_triangles winds it, cross(v1 - v0, v2 - v0), against the ray; False on a miss or a back), point (the
        place met; the ray's end at `far` where none)."""
        origins = np.asarray(origins, np.float64).reshape(-1, 3)
        d = np.broadcast_to(np.asarray(directions, np.float64), origins.shape)
        length = np.linalg.norm(d, axis=1)
        if (length < 1e-12).any():
            raise ValueError('a ray with no direction')
        dirs = d / length[:, None]
        n = len(origins)
        tri = np.full(n, -1, np.int64)
        dist = np.full(n, np.inf)
        front = np.zeros(n, bool)
        if self.count:
            for k in range(0, n, chunk):
                s = slice(k, k + chunk)
                res = self.scene.run(np.ascontiguousarray(origins[s], np.float32),
                                     np.ascontiguousarray(dirs[s], np.float32),
                                     dists=np.full(len(origins[s]), far, np.float32), output=1)
                prim = np.asarray(res['primID'], np.int64)
                hit = prim >= 0
                tri[s] = prim
                dist[s] = np.where(hit, np.asarray(res['tfar'], np.float64), np.inf)
                ng = np.asarray(res['Ng'], np.float64)
                front[s] = hit & (np.einsum('ij,ij->i', ng, dirs[s]) < 0)
        piece = np.full(n, -1, np.int64)
        if self.owners is not None:
            piece[tri >= 0] = self.owners[tri[tri >= 0]]
        point = origins + dirs * np.where(np.isfinite(dist), dist, far)[:, None]
        return dict(triangle=tri, piece=piece, distance=dist, front=front, point=point)


PASS_STEP = 0.01        # how far past a passed triangle a ray goes on (both of two coincident faces are passed)
PASSES = 64             # the most triangles of its own piece a ray passes; one still going after them is not blocked


class Passing:
    """An Occluder's view that lets rays through the triangles of some pieces (`owners`, numbers of the occluder's
    owners array): what the game's bake does for a fracturing piece's inside faces, which take their direct light as
    though their own piece were not there (F-830). `blocked` answers as Occluder.blocked for every other triangle; a
    ray that meets a passed one goes on from just past it (PASS_STEP), at most PASSES times."""

    def __init__(self, occluder, owners):
        if occluder.owners is None:
            raise ValueError('a Passing view needs an occluder built with its triangles\' owners')
        self.occluder, self.count = occluder, occluder.count
        self.passed = np.isin(occluder.owners, np.asarray(list(owners)))

    def blocked(self, origins, targets, chunk=4_000_000):
        origins = np.asarray(origins, np.float64)
        d = np.asarray(targets, np.float64) - origins
        length = np.linalg.norm(d, axis=1)
        out = np.zeros(len(origins), bool)
        if not self.count:
            return out
        dirs = np.zeros_like(d)
        ok = length > 1e-6
        dirs[ok] = d[ok] / length[ok, None]
        start, left = origins.copy(), length * (1 - 1e-4)
        todo = np.flatnonzero(ok)
        for _ in range(PASSES):
            if not len(todo):
                break
            hits = []
            for k in range(0, len(todo), chunk):
                s = todo[k:k + chunk]
                res = self.occluder.scene.run(start[s].astype(np.float32), dirs[s].astype(np.float32),
                                              dists=left[s].astype(np.float32), output=1)
                hits.append((np.asarray(res['primID'], np.int64), np.asarray(res['tfar'], np.float64)))
            prim = np.concatenate([h[0] for h in hits])
            far = np.concatenate([h[1] for h in hits])
            hit = prim >= 0
            through = np.zeros(len(todo), bool)
            through[hit] = self.passed[prim[hit]]
            out[todo[hit & ~through]] = True
            on, step = todo[through], far[through] + PASS_STEP
            start[on] += dirs[on] * step[:, None]
            left[on] -= step
            todo = on[left[on] > 0]
        return out


def disk_samples(count):
    """`count` stratified points in the unit disk (concentric rings), as (count, 2)."""
    n = max(1, int(round(math.sqrt(count))))
    pts = []
    for i in range(n):
        for j in range(n):
            r = math.sqrt((i + 0.5) / n)
            a = 2 * math.pi * (j + 0.5 * (i % 2)) / n
            pts.append((r * math.cos(a), r * math.sin(a)))
    return np.array(pts[:count] if len(pts) >= count else pts)


def point_turns(world, seed=0):
    """A pseudo-random angle (0-2 pi) per point, from a hash of its position (to 1/64 unit) and `seed`: the same
    point always gets the same angle, whatever else is in the batch, so a relight before and after an edit samples
    identically wherever the edit does not reach."""
    q = np.round(np.asarray(world, float).reshape(-1, 3) * 64).astype(np.int64).astype(np.uint64)
    with np.errstate(over='ignore'):
        h = (q[:, 0] * np.uint64(0x9E3779B97F4A7C15)) ^ (q[:, 1] * np.uint64(0xC2B2AE3D27D4EB4F)) \
            ^ (q[:, 2] * np.uint64(0x165667B19E3779F9)) ^ (np.uint64(seed & 0xFFFFFFFF) * np.uint64(0x27D4EB2F165667C5))
        h ^= h >> np.uint64(29)
        h *= np.uint64(0xBF58476D1CE4E5B9)
        h ^= h >> np.uint64(32)
    return (h >> np.uint64(40)).astype(np.float64) / float(1 << 24) * 2 * math.pi


def light_seed(light):
    """A seed that names a light (its kind, place or direction), so its shadow samples do not depend on which other
    lights are in the list."""
    key = (light['kind'], tuple(np.round(light.get('location', light.get('toLight', (0, 0, 0))), 3)),
           light.get('component', ''))
    return zlib.crc32(repr(key).encode())


def light_visibility(occluder, light, world, normals, samples=16, seed=0, level_scale=1.0):
    """Fraction (n,) of `light` each texel sees. `light` is a codec light dict (lightmap_encode.py); `level_scale` is
    the map's StaticLightingLevelScale, which scales the ray start offsets. Each texel's sample pattern is turned by
    `point_turns(world, seed)`."""
    n = len(world)
    if n == 0:
        return np.zeros(0)
    origin = np.asarray(world, float) + NORMAL_OFFSET * level_scale * np.asarray(normals, float)
    disk = disk_samples(samples)
    k = len(disk)
    turn = point_turns(world, seed)
    if light['kind'] == 'directional':
        axis = np.broadcast_to(np.asarray(light['toLight'], float), (n, 3))
        radius = np.full(n, math.tan(math.radians(light.get('lightSourceAngle', 3.0))) * FAR)
        centre = origin + axis * FAR
    else:
        centre = np.broadcast_to(np.asarray(light['location'], float), (n, 3))
        axis = centre - origin
        axis = axis / np.maximum(np.linalg.norm(axis, axis=1, keepdims=True), 1e-9)
        radius = np.full(n, float(light.get('lightSourceRadius', 100.0)))
    # an orthonormal pair across the axis
    helper = np.where(np.abs(axis[:, 2:3]) < 0.9, [[0.0, 0.0, 1.0]], [[1.0, 0.0, 0.0]])
    u = np.cross(axis, helper)
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    v = np.cross(axis, u)
    c, s = np.cos(turn)[:, None], np.sin(turn)[:, None]
    u, v = c * u + s * v, -s * u + c * v
    seen = np.zeros(n)
    sphere = light['kind'] != 'directional'
    # A single call can trace several disk positions. Keep the ray order
    # and the scalar lifts of the original disk, and cap temporary arrays.
    size = max(1, 32768 // n)
    for i in range(0, k, size):
        points = disk[i:i + size]
        dx, dy = points[:, 0, None, None], points[:, 1, None, None]
        # Point and spot lights sample the sphere's near half. Directional
        # lights sample the disk of the cone.
        lift = (np.array([-math.sqrt(max(0.0, 1 - x * x - y * y)) for x, y in points])[:, None, None]
                if sphere else 0.)
        target = centre + radius[:, None] * (dx * u + dy * v + lift * axis)
        d = target - origin
        offset = RAY_OFFSET * level_scale * d
        # Bounce visibility starts at the surface. A zero offset divided
        # by a positive length is the same zero, including its sign.
        if level_scale:
            offset /= np.maximum(np.linalg.norm(d, axis=2, keepdims=True), 1e-9)
        start = origin + offset
        blocked = occluder.blocked(start.reshape(-1, 3), target.reshape(-1, 3))
        seen += (~blocked).reshape(-1, n).sum(axis=0)
    return seen / k
