"""Per-texel geometry of a map component's lightmap: world position and tangent frame at every texel centre of its
atlas rectangle (baker design, section 4.7).

The component's static mesh is read in game space (Z up). Its lightmap UVs (the mesh's LightMapCoordinateIndex
channel) map into the atlas through the lightmap record's coordinate scale and bias; each triangle is rasterised there
and the texels whose centres fall inside it take the interpolated position, normal, tangent and binormal sign, moved
to world space by the actor's and the component's transforms (as the viewer's exporter builds them). The frame is
made orthonormal per texel: binormal = (normal x tangent) * sign, the UE3 convention EXP-18 confirmed on UDK's
template floor (tangent +X, sign -1, binormal -Y).
"""
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'viewer'))
from export_math import multiply, transform  # noqa: E402
from mesh import read_mesh  # noqa: E402


def world_matrix(p, component, location=None, rotation=None, size=None):
    """4 x 4 game-space local-to-world matrix of a component (actor transform times component transform). With
    `location` and `rotation`, its actor stands there instead (a copy at a new pose keeps the actor's scale and the
    component's own transform, as XComMapEdCopier's copies do). `size`: a copy's multiplier over the actor's scale,
    axis by axis in its own axes (a project's sizeBy, research/editor-contracts.md section 19), as the Build writes it
    into the clone's DrawScale3D."""
    actor = p.exports[component - 1]['outer']
    for flag in ('AbsoluteTranslation', 'AbsoluteRotation', 'AbsoluteScale'):
        if p.effective(component, flag, False):
            raise ValueError(f'unsupported {flag} on {p.name(component)}')
    scale = [v * p.effective(actor, 'DrawScale', 1) for v in p.effective(actor, 'DrawScale3D', [1, 1, 1])]
    if size is not None:
        scale = [v * float(k) for v, k in zip(scale, size)]
    cscale = [v * p.effective(component, 'Scale', 1) for v in p.effective(component, 'Scale3D', [1, 1, 1])]
    am = transform(p.effective(actor, 'Location', [0, 0, 0]) if location is None else location,
                   p.effective(actor, 'Rotation', [0, 0, 0]) if rotation is None else rotation, scale)
    cm = transform(p.effective(component, 'Translation', [0, 0, 0]), p.effective(component, 'Rotation', [0, 0, 0]),
                   cscale)
    return np.array(multiply(am, cm), float)


def placed_bounds(p, mesh, positions, matrix):
    """Two extrema of the actual transformed vertices, not the corners of
    the local box. Moving a mesh translates its extrema by exactly the same
    amount as its vertices. Cache only the linear transform on this package.
    """
    linear = matrix[:3, :3]
    if not hasattr(p, '_mesh_extrema'):
        p._mesh_extrema = {}
    cache = p._mesh_extrema
    key = mesh, linear.tobytes()
    if key not in cache:
        rotated = positions @ linear.T
        if not len(rotated):
            return rotated
        if len(cache) >= 8192:
            cache.clear()
        cache[key] = np.array([[column.min(), column.max()] for column in rotated.T]).T
    return cache[key] + matrix[:3, 3]


def component_mesh(p, component, mesh=None):
    """Game-space vertex arrays of the component's static mesh (or of the mesh export `mesh` in its place): positions,
    normals, tangents, binormal signs, lightmap UVs, triangle indices. `uv` is None for a mesh without the UV channel its LightMapCoordinateIndex names
    (CLrgScout_Stonewall's CemeteryFoliage.Meshes.VineTop_2: one channel, index 1, lit per vertex): it still casts
    shadows and has a box, and only `rasterise` refuses it."""
    mi = mesh or p.effective(component, 'StaticMesh', 0)
    if mi <= 0:
        raise ValueError(f'{p.name(component)} has no static mesh in this package')
    m = read_mesh(p, mi)
    channel = p.effective(mi, 'LightMapCoordinateIndex', 0)
    swap = [0, 2, 1]        # read_mesh gives glTF order (x, z, y); game space is (x, y, z)
    pos = np.array(m['positions'], float).reshape(-1, 3)[:, swap]
    nrm = np.array(m['normals'], float).reshape(-1, 3)[:, swap]
    tan4 = np.array(m['tangents'], float).reshape(-1, 4)
    tan = tan4[:, swap]
    sign = np.where(-tan4[:, 3] < 0, -1.0, 1.0)     # read_mesh stores -TangentZ.W as the glTF tangent w
    uv = np.array(m['uvs'][channel], float).reshape(-1, 2) if 0 <= channel < len(m['uvs']) else None
    tris = np.array(m['indices'], np.int64).reshape(-1, 3)
    return dict(mesh=p.name(mi), channel=channel, positions=pos, normals=nrm, tangents=tan, signs=sign, uv=uv,
                triangles=tris, sections=m['sections'])


def triangle_materials(p, component, mesh):
    """Material export index of each triangle: the component's override for the section's slot, else the mesh's."""
    overrides = p.refs(p.effective(component, 'Materials')) if p.effective(component, 'Materials') else []
    out = np.zeros(len(mesh['triangles']), np.int64)
    for s in mesh['sections']:
        slot = s['slot']
        mat = overrides[slot] if 0 <= slot < len(overrides) and overrides[slot] > 0 else s['material']
        out[s['first'] // 3:(s['first'] + s['count']) // 3] = mat
    return out


def inside_triangles(p, component, mesh):
    """Which triangles of the component's mesh (component_mesh's arrays) are a fracturing mesh's inside faces, the
    faces a break shows: (n,) bool over its triangles, the section its interior index names (gen_mesh's
    fractured['interior'], UE3's InteriorElementIndex: a section index, whose slot is the same number in every mesh of
    the game's that has one). None for a plain mesh, and for a fracturing mesh whose index is past its sections or
    names an empty one (the game's slabs and glass save it so: they have no inside faces)."""
    mi = p.effective(component, 'StaticMesh', 0)
    if mi <= 0 or p.cls(mi) != 'FracturedStaticMesh':
        return None
    import gen_mesh
    k = gen_mesh.read(p, mi)['fractured']['interior']
    sections = mesh['sections']
    if not 0 <= k < len(sections) or not sections[k]['count']:
        return None
    out = np.zeros(len(mesh['triangles']), bool)
    out[sections[k]['first'] // 3:(sections[k]['first'] + sections[k]['count']) // 3] = True
    return out


def rect_bounds(lightmap, width, height):
    """The texel bounds (x0, y0, x1, y1), half-open, of a lightmap record's rectangle in a width x height atlas."""
    (sx, sy), (bx, by) = lightmap['coordinateScale'], lightmap['coordinateBias']
    return (int(np.floor(bx * width + 1e-6)), int(np.floor(by * height + 1e-6)),
            int(np.ceil((bx + sx) * width - 1e-6)), int(np.ceil((by + sy) * height - 1e-6)))


def moved_rect(source, source_size, record, size):
    """Whether the lightmap or shadow-map record `record` over a texture of `size` (width, height) reads the texels
    `source` reads over one of `source_size`, moved by whole texels: a copy's own texture of the box of its source's
    (lightmap_textures.moved_record), or a whole clone (moved by none). The rectangle the same size in texels, its
    corner a whole number of texels away. (Records hold 32-bit floats and the sizes are powers of two: these sums are
    exact.)"""
    for k in (0, 1):
        if source['coordinateScale'][k] * source_size[k] != record['coordinateScale'][k] * size[k]:
            return False
        moved = source['coordinateBias'][k] * source_size[k] - record['coordinateBias'][k] * size[k]
        if moved != int(moved):
            return False
    return True


# Candidate texels per batch. Keep the scratch arrays bounded even for a single large triangle.
RASTER_BATCH = 65536


def _raster_triangles(uv, triangles, rect):
    """Last containing triangle and its weights, in raster order. The edge tolerance and
    arithmetic are the same at shared edges as within a triangle."""
    x0, y0, x1, y1 = rect
    owner = np.full((y1 - y0, x1 - x0), -1, np.int64)
    if not len(triangles):
        return owner, np.empty((0, 3))
    pa, pb, pc = uv[triangles].transpose(1, 0, 2)
    lo = np.maximum(np.floor(np.minimum(np.minimum(pa, pb), pc)), [x0, y0]).astype(np.int64)
    hi = np.minimum(np.ceil(np.maximum(np.maximum(pa, pb), pc)), [x1 - 1, y1 - 1]).astype(np.int64)
    ax, ay = (pa - pc).T
    bx, by = (pb - pc).T
    det = by * ax - bx * ay
    width, height = np.maximum(hi - lo + 1, 0).T
    # Concatenate the integer bounding rectangles logically. A batch can cross triangle
    # boundaries or cut a large rectangle into strips without changing its texel coordinates.
    counts = width * height
    counts[np.abs(det) < 1e-12] = 0
    ends = np.cumsum(counts)
    starts = ends - counts

    def weights(t, x, y):
        dx, dy = x - pc[t, 0], y - pc[t, 1]
        a = (by[t] * dx - bx[t] * dy) / det[t]
        b = (ax[t] * dy - ay[t] * dx) / det[t]
        return a, b, 1 - a - b

    for start in range(0, int(ends[-1]), RASTER_BATCH):
        seq = np.arange(start, min(start + RASTER_BATCH, ends[-1]))
        t = np.searchsorted(ends, seq, side='right')
        row, col = np.divmod(seq - starts[t], width[t])
        gx, gy = col + lo[t, 0], row + lo[t, 1]
        a, b, c = weights(t, gx, gy)
        inside = (a >= -1e-6) & (b >= -1e-6) & (c >= -1e-6)
        # Several triangles can own a texel. Repeated fancy assignment has no defined
        # order, while maximum.at always selects the last triangle in the index buffer.
        np.maximum.at(owner, (gy[inside] - y0, gx[inside] - x0), t[inside])
    iy, ix = np.nonzero(owner >= 0)
    return owner, np.stack(weights(owner[iy, ix], ix + x0, iy + y0), 1)


def rasterise(mesh, matrix, lightmap, size, *, normals_only=False):
    """Texels of the atlas (size = [width, height]) whose centres lie on the mesh, inside the component's rectangle.

    Returns dict(px, py (atlas texel coordinates), world (n, 3), frames (n, 3, 3) rows tangent/binormal/normal,
    triangle (n,) the mesh triangle each texel lies on, rect (x0, y0, x1, y1) the rectangle's texel bounds,
    half-open). Shadow rays need only the surface normals (normals_only returns normals in place of frames)."""
    if mesh['uv'] is None:
        raise ValueError(f'{mesh["mesh"]} has no UV channel {mesh["channel"]}')
    width, height = size
    (sx, sy), (bx, by) = lightmap['coordinateScale'], lightmap['coordinateBias']
    x0, y0, x1, y1 = rect_bounds(lightmap, width, height)
    # texel centres sit at integer coordinates in this space
    px_uv = np.stack([(bx + sx * mesh['uv'][:, 0]) * width - 0.5, (by + sy * mesh['uv'][:, 1]) * height - 0.5], 1)
    owner, w = _raster_triangles(px_uv, mesh['triangles'], (x0, y0, x1, y1))
    iy, ix = np.nonzero(owner >= 0)
    tri = mesh['triangles'][owner[iy, ix]]

    def interp(attr):
        return np.einsum('nk,nkd->nd', w, attr[tri])

    m3 = matrix[:3, :3]
    normal_m = np.linalg.inv(m3).T
    handed = np.sign(np.linalg.det(m3))
    world = interp(mesh['positions']) @ m3.T + matrix[:3, 3]
    n = interp(mesh['normals']) @ normal_m.T
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    if normals_only:
        return dict(px=ix + x0, py=iy + y0, world=world, normals=n, triangle=owner[iy, ix], rect=(x0, y0, x1, y1))
    t = interp(mesh['tangents']) @ m3.T
    sign = mesh['signs'][tri[:, 0]] * handed
    t -= (t * n).sum(1, keepdims=True) * n
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-12)
    b = np.cross(n, t) * sign[:, None]
    return dict(px=ix + x0, py=iy + y0, world=world, frames=np.stack([t, b, n], 1), triangle=owner[iy, ix],
                rect=(x0, y0, x1, y1))


def dilate(values, mask, passes=4):
    """Spread values (h, w, c) from masked texels into unmasked neighbours, `passes` texels deep (each new texel is
    the mean of its masked 8-neighbours). Returns (values, grown mask)."""
    values = values.copy()
    mask = mask.copy()
    h, w = mask.shape
    for _ in range(passes):
        acc = np.zeros_like(values)
        cnt = np.zeros((h, w))
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                src = np.zeros((h, w), bool)
                sv = np.zeros_like(values)
                ys, yd = slice(max(0, dy), h + min(0, dy)), slice(max(0, -dy), h + min(0, -dy))
                xs, xd = slice(max(0, dx), w + min(0, dx)), slice(max(0, -dx), w + min(0, -dx))
                src[yd, xd] = mask[ys, xs]
                sv[yd, xd] = values[ys, xs]
                acc += sv * src[..., None]
                cnt += src
        grow = ~mask & (cnt > 0)
        if not grow.any():
            break
        values[grow] = acc[grow] / cnt[grow][:, None]
        mask = mask | grow
    return values, mask
