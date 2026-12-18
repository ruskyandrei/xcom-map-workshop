"""A placed model's mesh, indexed (the asset library plan, 6.3): its corners' tangent frames and the mesh written in
gen_mesh's form with each corner the mesh keeps once, where made_mesh.assemble (the made shapes', whose meshes stay as
they are, byte for byte) writes every face's corners of its own.

Tangents (`frames`): a triangle whose primitive in the file gives TANGENT takes the file's (placed as a direction
under the placement's scale, its sign turned where the scale mirrors: model_file and made_model.placed), made square
to its corner's normal. Elsewhere a face's tangent is the direction u grows along it (made_mesh.tangent_frame's rule)
with its binormal's sign; the corners that meet in place, normal, texture coordinates and sign (a smooth surface,
continuous in its texture, of one handedness) share the area-weighted mean of their faces' tangents, so no seam shows
where the faces of a curved surface meet, and a corner where the handedness flips is two corners.

Joining (`assemble`): a corner is kept once in its section where everything the mesh stores of it is the same:
its position (as single floats), its tangent and normal with its sign (packed bytes), its colour, its texture
coordinates and its lightmap coordinates (half floats, after the charts are packed). Hard edges (other normals),
texture seams (other coordinates), light chart seams and the faces of a back drawn twice (other normals) stay apart.
The triangles' indices, the sections' bounds and the collision (k-DOP) triangles are made from the joined corners
together. `pre_keys` gives the corners' identities before packing (their chart and place in it standing for their
lightmap coordinates), so a cut's corners can be counted before its rectangle is packed: what packing joins on top
of them only lowers the count.

    frames(p)                       dict(face (n, 3) the faces' normals, tangent (n, 3, 3), sign (n, 3), keep (n,))
    pre_keys(p, frames, island, cuv)
                                    (n, 3) an id a corner, equal where nothing but packing could tell them apart
    corners(keys, first, end)       the corners triangles first..end come to
    assemble(p, frames, first, end, island, lows, origins, rect, density, template, slots, guid, colour)
                                    dict(mesh, fragments, lightmapRect, counts (vertices, triangles, corners: 3 a
                                    triangle), lm (the triangles' lightmap coordinates, for the check))
    lightmap_coords(tris, island, lows, origins, rect, density, cuv)
                                    (n, 3, 2) the lightmap coordinates assemble writes, the one rule of them
"""
import struct

import numpy as np

import gen_mesh

FLAT = 1e-12


def _unit(v):
    length = np.linalg.norm(v, axis=-1, keepdims=True)
    return np.where(length > FLAT, v / np.where(length > FLAT, length, 1.0), 0.0)


def _packed(v):
    """Directions (..., 3) as made_mesh._packed's bytes (each component round(x * 127.5 + 127.5) in 0..255)."""
    return np.clip(np.rint(np.asarray(v) * 127.5 + 127.5), 0, 255).astype(np.uint8)


def frames(p):
    """The corners' tangent frames (the module's notes)."""
    pos, nrm, uvs = p['positions'], p['normals'], p['uvs']
    n = len(pos)
    e1, e2 = pos[:, 1] - pos[:, 0], pos[:, 2] - pos[:, 0]
    face = np.cross(e1, e2)
    length = np.linalg.norm(face, axis=1)
    keep = length >= FLAT
    face = _unit(face)
    flip = (face * nrm.sum(1)).sum(1) < 0               # (the face's normal on its corners' side, as made_model's was)
    face[flip] = -face[flip]
    du1, dv1 = uvs[:, 1, 0] - uvs[:, 0, 0], uvs[:, 1, 1] - uvs[:, 0, 1]
    du2, dv2 = uvs[:, 2, 0] - uvs[:, 0, 0], uvs[:, 2, 1] - uvs[:, 0, 1]
    det = du1 * dv2 - du2 * dv1
    good = np.abs(det) >= FLAT
    r = np.where(good, 1.0 / np.where(good, det, 1.0), 0.0)
    t = (e1 * dv2[:, None] - e2 * dv1[:, None]) * r[:, None]
    b = (e2 * du1[:, None] - e1 * du2[:, None]) * r[:, None]
    t = _unit(t - face * (face * t).sum(1, keepdims=True))
    # (no texture direction: a tangent square to the normal, as tangent_frame's)
    fallback = np.where(np.abs(face[:, 2:3]) < 0.9, np.cross([[0.0, 0.0, 1.0]], face), [[1.0, 0.0, 0.0]])
    fallback = _unit(fallback)
    t = np.where(good[:, None] & (np.linalg.norm(t, axis=1, keepdims=True) > 0.5), t, fallback)
    fsign = np.where(good, np.where((np.cross(face, t) * b).sum(1) >= 0, 1.0, -1.0), 1.0)
    # each corner: its face's tangent square to the corner's normal, its sign against the face's binormal
    tk = _unit(t[:, None, :] - nrm * (nrm * t[:, None, :]).sum(2, keepdims=True))
    tk = np.where(np.linalg.norm(tk, axis=2, keepdims=True) > 0.5, tk, t[:, None, :])
    bk = np.cross(face, t) * fsign[:, None]
    sign = np.where((np.cross(nrm, tk) * bk[:, None, :]).sum(2) >= 0, 1.0, -1.0)
    # smooth: the corners that meet in place, normal, texture coordinates and sign share their faces' mean tangent
    weight = (length / 2)[:, None, None] * np.ones((1, 3, 1))
    key = np.concatenate([np.rint(pos / 1e-3), np.rint(nrm * 1e5), np.rint(uvs / 1e-6), sign[:, :, None]], 2)
    flat = key.reshape(n * 3, -1).astype(np.int64)
    if n:
        _, group = np.unique(flat, axis=0, return_inverse=True)
        group = group.reshape(-1)
        total = np.zeros((group.max() + 1, 3))
        np.add.at(total, group, (t[:, None, :] * weight).reshape(n * 3, 3))
        mean = total[group].reshape(n, 3, 3)
        smooth = _unit(mean - nrm * (nrm * mean).sum(2, keepdims=True))
        tk = np.where(np.linalg.norm(smooth, axis=2, keepdims=True) > 0.5, smooth, tk)
    given = p.get('tangents')
    have = (p.get('given') or {}).get('tangents')
    if given is not None and have is not None and have.any():
        gt = _unit(given[:, :, :3] - nrm * (nrm * given[:, :, :3]).sum(2, keepdims=True))
        use = have[:, None] & (np.linalg.norm(gt, axis=2) > 0.5)
        tk = np.where(use[:, :, None], gt, tk)
        sign = np.where(use, np.where(given[:, :, 3] < 0, -1.0, 1.0), sign)
    return dict(face=face, tangent=tk, sign=sign, keep=keep)


def _stored(p, f):
    """Each corner as the mesh stores it, but for its lightmap coordinates: (n, 3) rows of bytes."""
    n = len(p['positions'])
    pos = np.ascontiguousarray(p['positions'], np.float32).view(np.uint8).reshape(n, 3, 12)
    tan = np.concatenate([_packed(f['tangent']), np.full((n, 3, 1), 0x80, np.uint8)], 2)
    nrm = np.concatenate([_packed(p['normals']), np.where(f['sign'] > 0, 0xFF, 0x00).astype(np.uint8)[:, :, None]], 2)
    uv = np.ascontiguousarray(p['uvs'], np.float16).view(np.uint8).reshape(n, 3, 4)
    slot = np.repeat(np.asarray(p['slot'], np.int64)[:, None], 3, 1).astype('<i4').view(np.uint8).reshape(n, 3, 4)
    return np.concatenate([pos, tan, nrm, uv, slot], 2)


def pre_keys(p, f, island, cuv):
    """(n, 3) an id a corner (the module's notes): what it stores, its chart and its place in the chart."""
    n = len(p['positions'])
    if not n:
        return np.zeros((0, 3), np.int64)
    rows = np.concatenate([_stored(p, f), np.repeat(np.asarray(island, '<i8')[:, None], 3, 1).view(np.uint8).reshape(n, 3, 8),
                           np.ascontiguousarray(cuv, '<f8').view(np.uint8).reshape(n, 3, 16)], 2)
    flat = np.ascontiguousarray(rows.reshape(n * 3, -1))
    _, ids = np.unique(flat.view(np.dtype((np.void, flat.shape[1]))).reshape(-1), return_inverse=True)
    return ids.reshape(n, 3)


def corners(keys, first, end, keep=None):
    """How many corners triangles first..end come to (the distinct ids among them, triangles of no area left out)."""
    k = keys[first:end]
    if keep is not None:
        k = k[keep[first:end]]
    return int(len(np.unique(k))) if len(k) else 0


def lightmap_coords(tris, island, lows, origins, rect, density, cuv):
    """(n, 3, 2) the lightmap coordinates of the triangles `tris` (their corners in order, in 0..1 of the rectangle
    `rect`), before the half-float rounding the mesh stores them with: each corner's place in its chart (`cuv`, chart
    units) from the chart's low corner `lows`, at `density` texels a unit, from the chart's place `origins`. The one
    rule: assemble writes these, and the page's light layout (tools/viewer/model_light.py) reads the same."""
    n = len(tris)
    isl = np.asarray(island)[tris]
    lo = np.array([lows[int(i)] for i in isl]).reshape(n, 1, 2) if n else np.zeros((0, 1, 2))
    at = np.array([origins[int(i)] for i in isl]).reshape(n, 1, 2) if n else np.zeros((0, 1, 2))
    return at + (cuv[tris] - lo) * density / np.array(rect, np.float64)


def assemble(p, f, first, end, island, lows, origins, rect, density, template, slots, guid, colour, cuv):
    """One mesh of triangles first..end (the module's notes), on the decoded plain mesh `template` (frac_slab's
    two-channel layout): its charts' low corners `lows` ({chart: (s0, t0)}, chart units) and their places in the
    rectangle `origins` ({chart: (u0, v0)} in 0..1 of `rect`) at `density` texels a unit."""
    tris = np.arange(first, end)
    tris = tris[f['keep'][first:end]]
    n = len(tris)
    pos = p['positions'][tris]
    face = f['face'][tris]
    isl = np.asarray(island)[tris]
    lm = lightmap_coords(tris, island, lows, origins, rect, density, cuv)
    stored = np.concatenate([_stored(p, f)[tris], np.ascontiguousarray(lm, np.float16).view(np.uint8).reshape(n, 3, 4)], 2)
    slot = np.asarray(p['slot'])[tris]
    # (the corners in section order, each section's triangles in their own order)
    order = np.argsort(slot, kind='stable')
    stored, slot_sorted = stored[order], slot[order]
    flat = np.ascontiguousarray(stored.reshape(n * 3, -1))
    void = flat.view(np.dtype((np.void, flat.shape[1]))).reshape(-1)
    _, first_seen, inverse = np.unique(void, return_index=True, return_inverse=True)
    # number the kept corners by where they first come (section by section, as the triangles run)
    rank = np.empty(len(first_seen), np.int64)
    rank[np.argsort(first_seen)] = np.arange(len(first_seen))
    index = rank[inverse].reshape(n, 3)
    rows = flat[np.sort(first_seen)]
    # UE3's front faces: cross(b - a, c - a) against the outward normal (made_mesh.assemble's rule)
    p_sorted, f_sorted = pos[order], face[order]
    front = (np.cross(p_sorted[:, 1] - p_sorted[:, 0], p_sorted[:, 2] - p_sorted[:, 0]) * f_sorted).sum(1) > 0
    tri_index = np.where(front[:, None], index[:, [0, 2, 1]], index)
    positions = [tuple(map(float, v)) for v in rows[:, 0:12].copy().view('<f4').reshape(-1, 3)]
    vertices = []
    uv0 = rows[:, 20:24].copy().view('<f2').reshape(-1, 2).astype(np.float64)
    uv1 = rows[:, 28:32].copy().view('<f2').reshape(-1, 2).astype(np.float64)
    for k in range(len(rows)):
        vertices.append((bytes(rows[k, 12:16]), bytes(rows[k, 16:20]), [tuple(uv0[k]), tuple(uv1[k])]))
    colours = [colour] * len(rows)
    indices, kdop, sections = [], [], []
    bounds = np.searchsorted(slot_sorted, np.arange(slots + 1))
    for s in range(slots):
        a, b = int(bounds[s]), int(bounds[s + 1])
        start = len(indices)
        mine = tri_index[a:b]
        indices += mine.reshape(-1).tolist()
        value = gen_mesh.kdop_value(s, 0, 0)
        kdop += [(int(x), int(y), int(z), value) for x, y, z in mine]
        lo_v = int(mine.min()) if len(mine) else 0
        hi_v = int(mine.max()) if len(mine) else 0
        sections.append(dict(material=0, collision=1, oldCollision=1, shadow=1, first=start, triangles=b - a,
                             minVertex=lo_v, maxVertex=hi_v, slot=s, fragments=[], platform=0))
    nv = len(positions)
    if nv > 65535:
        raise ValueError('a model of %d vertices: more than 16-bit indices hold' % nv)
    lod = dict(template['lods'][0])
    lod.update(sections=sections, positionHead=[12, nv], positionStride=12, positions=positions,
               vertexHead=nv, vertices=vertices, colourHead=[4, nv], colourArray=(4, nv), colours=colours,
               vertexCount=nv, indices=(2, indices), wireframe=(2, []), adjacency=(2, []))
    if lod['texcoords'] != 2 or lod['fullUVs']:
        raise ValueError('the template\'s vertex layout is not two half-float channels')
    mesh = dict(template)
    mesh.pop('at', None)
    mesh.pop('start', None)
    mesh['bounds'] = gen_mesh.bounds_of(positions)
    mesh['kdop'] = gen_mesh.kdop_tree(positions, kdop)
    mesh['lods'] = [lod]
    tail = dict(template['tail'])
    tail['guid'] = guid
    mesh['tail'] = tail
    mesh['fractured'] = None
    box = [v for k in range(3) for v in (min(q[k] for q in positions), max(q[k] for q in positions))] if positions else [0.0] * 6
    return dict(mesh=mesh, fragments=[dict(box=box)], lightmapRect=list(rect),
                counts=dict(fragments=1, vertices=nv, triangles=len(indices) // 3, charts=len(set(isl.tolist())),
                            corners=3 * n), lm=lm, triangles=tris)


__all__ = ['assemble', 'corners', 'frames', 'lightmap_coords', 'pre_keys']
