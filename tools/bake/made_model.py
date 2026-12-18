"""A placed model's meshes and collision (the asset library plan, 6.2 to 6.5, 6.7 and 7.2): a made piece of kind
`model`, a model of the user's assets (tools/viewer/asset_store.py) at its asset's size and pivot (asset_model.geometry)
under the placement's own signed scale.

    placed(geo, scale)          the geometry with the placement's scale baked in: positions times the three factors,
                                normals by the inverse transpose (each over its factor, unit length again), and where
                                the scale mirrors (an odd count of negative factors) two corners of each triangle
                                swapped, so every triangle still faces its normals' side. The actor and its component
                                stand at scale one: the engine loses a box's collision under an uneven scale (F-319), so
                                no scale of the placement is left for it. Translation and rotation stay on the actor.
    layout(geo, scale, density) the meshes it is made as, in its triangles' order (the file's parts one after another):
                                one mesh while every corner and the charts' lightmap fit, else as many as the real limits
                                need (MAX_VERTICES corners, MAX_TEXELS texels a side, F-437), cut between triangles,
                                each mesh's charts its own share: dict(cuts [(first, end)], boxes [(lo, hi)] in the
                                mesh's frame, box (the whole's), rects [(w, h)], counts)
    solids(geo, scale, mode)    the collision: for mode `hulls`, a convex hull round each of the model's parts (its
                                drawing nodes), made from the corners farthest out in HULL_POINTS directions, which sits
                                inside the part's true hull and touches it there (the proof's rule, kept for this
                                stage); `none` nothing. `boxes` and `given` are made in a later stage: the Build makes
                                hulls for them, with a note. Each solid is given to the one mesh its middle is in.
    build(geo, scale, density, mode, template, cut, key)
                                one mesh (gen_mesh's form, a plain static mesh, a section a material slot) on the donor's
                                decoded mesh `template` (default_template() for none), with its solids, lightmap
                                rectangle and counts, as made_shell.build gives a made shape's
    variant_key(...)            what makes one mesh variant: the asset's content digest, the signed scale, the collision
                                mode, the light density and this module's version. Equal keys share their meshes and
                                textures; each placement and cut still gets its own component, light and actor.
    mesh_name(asset, key, cut)  the mesh's name in the made pieces' package (frac_walls.PACKAGE, XComMapEdGeo): bounded,
                                of letters, digits and _, with the key's digest, so two assets of one name never share
                                one, and the same asset at two sizes is two meshes

The lightmap: a chart for each island of the model's unwrap (model_file.islands: the triangles of one part joined through
a shared texture coordinate), laid at its own size in the world (its triangles' area on the model over their area in the
texture), packed by made_mesh.pack_rect with the made shapes' margins (the proof's charts, kept for this stage: a second
UV set and checked fallbacks are the next stage's). A chart one triangle's share of which can't fit MAX_TEXELS is refused
with the triangle and the remedy (a lower light density).
"""
import collections
import hashlib
import json
import math
import threading

import numpy as np

import frac_slab
import hulls
import made_mesh
import made_shell
import model_file

MODEL_VERSION = 1           # the Build's request of kind model (frac_walls.MODEL_VERSIONS); raised when what it makes changes
MAX_VERTICES = 65535        # a mesh's most corners (every index buffer in the game is 16-bit: F-388)
MAX_TEXELS = 1022           # a mesh's lightmap rectangle's longest side, inside its own texture of 1,024 with its texel ring
HULL_POINTS = 32            # a part's hull's most corners
COLLISION_MODES = ('hulls', 'boxes', 'given', 'none')
NAME_ID = 24                # the most of an asset's id a mesh's name keeps
MARGIN = made_shell.RECIPE['lightmap']['margin']
BLOCK = made_shell.RECIPE['lightmap']['block']
KEPT = 8                    # layouts kept in memory (a build's variants come one after another)
_KEPT = collections.OrderedDict()
_LOCK = threading.Lock()


class ModelBuildError(ValueError):
    """What a model can't be made as, with `code` and words that say what to do."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def variant_key(digest, scale, mode, density):
    """The canonical text of one mesh variant (the module's notes)."""
    return json.dumps([MODEL_VERSION, digest, [round(float(v), 6) for v in scale], mode, round(float(density), 6)],
                      separators=(',', ':'))


def key_digest(key):
    return hashlib.sha256(key.encode('utf-8')).hexdigest()


def mesh_name(asset, key, cut=None):
    """The mesh's name (the module's notes); `cut` (k, n) of a model made as n meshes."""
    stem = ''.join(c if c.isalnum() else '_' for c in str(asset)[:NAME_ID])
    name = 'Model_%s_%s' % (stem, key_digest(key)[:12])
    return name + ('_%dof%d' % (cut[0] + 1, cut[1]) if cut and cut[1] > 1 else '')


def mirrors(scale):
    return sum(1 for v in scale if v < 0) % 2 == 1


def placed(geo, scale):
    """The geometry under the placement's signed scale (the module's notes): dict(positions, normals, uvs, part,
    slot), `slot` each triangle's index among the asset's slots."""
    s = np.asarray(scale, np.float64)
    positions = geo['positions'] * s
    normals = geo['normals'] / s
    length = np.linalg.norm(normals, axis=2, keepdims=True)
    normals = np.where(length > 1e-12, normals / np.where(length > 1e-12, length, 1.0), 0.0)
    uvs = geo['uvs']
    if mirrors(scale):
        order = [0, 2, 1]
        positions, normals, uvs = positions[:, order], normals[:, order], uvs[:, order]
    slots = list(geo['slots'])
    slot = np.array([slots.index(int(m)) for m in geo['material']], np.int64) if len(geo['material']) else np.zeros(0, np.int64)
    return dict(positions=positions, normals=normals, uvs=uvs, part=np.asarray(geo['part']), slot=slot,
                parts=list(geo['parts']), slots=slots)


def _charts(p):
    """(island of each triangle, [(u0, v0, unit, width, height)] an island, each triangle's chart coordinates in world
    units (n, 3, 2)): each island laid at its own size in the world (the module's notes)."""
    points, uvs = p['positions'], p['uvs']
    island, count = model_file.islands(dict(uvs=uvs, part=p['part']))
    a3 = np.linalg.norm(np.cross(points[:, 1] - points[:, 0], points[:, 2] - points[:, 0]), axis=1) / 2
    e1, e2 = uvs[:, 1] - uvs[:, 0], uvs[:, 2] - uvs[:, 0]
    a2 = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / 2
    whole = math.sqrt(float(a3.sum()) / max(float(a2.sum()), 1e-12))
    s3, s2 = np.bincount(island, a3, count), np.bincount(island, a2, count)
    unit = np.where(s2 > 1e-10, np.sqrt(s3 / np.maximum(s2, 1e-10)), whole)
    lo = np.full((count, 2), np.inf)
    for k in range(3):
        np.minimum.at(lo, island, uvs[:, k])
    cuv = (uvs - lo[island][:, None, :]) * unit[island][:, None, None]
    return island, unit, lo, cuv


def _corners(points):
    """Each triangle's corners as made_mesh.assemble writes it: three, or four where a corner lies on the line of its
    neighbours (made_mesh.collinear_corner: then it is fanned from its centre)."""
    n = len(points)
    out = np.full(n, 3, np.int64)
    for k in range(3):
        a, b, c = points[:, k - 1], points[:, k], points[:, (k + 1) % 3]
        cr = np.linalg.norm(np.cross(b - a, c - b), axis=1)
        limit = 1e-6 * np.maximum(1.0, np.linalg.norm(a - b, axis=1) * np.linalg.norm(b - c, axis=1))
        out[cr < limit] = 4
    return out


def _share(island, cuv, first, end):
    """The charts of triangles first..end, each cut down to their share: {island: [w, h, 1.0]} and each island's low
    corner {island: (s0, t0)}."""
    isl = island[first:end]
    c = cuv[first:end]
    ids, inverse = np.unique(isl, return_inverse=True)
    lo = np.full((len(ids), 2), np.inf)
    hi = np.full((len(ids), 2), -np.inf)
    for k in range(3):
        np.minimum.at(lo, inverse, c[:, k])
        np.maximum.at(hi, inverse, c[:, k])
    size = np.maximum(hi - lo, 1e-3)
    charts = {int(i): [float(size[j, 0]), float(size[j, 1]), 1.0] for j, i in enumerate(ids)}
    lows = {int(i): (float(lo[j, 0]), float(lo[j, 1])) for j, i in enumerate(ids)}
    return charts, lows


def _rect(island, cuv, first, end, density):
    charts, _ = _share(island, cuv, first, end)
    return made_mesh.pack_rect(charts, density, MARGIN, BLOCK)[1]


def layout(geo, scale, density, key=None):
    """The meshes the model is made as (the module's notes), kept by `key` (variant_key) for the build that asks for
    them again. ModelBuildError where one triangle's chart alone can't fit."""
    if key is not None:
        with _LOCK:
            held = _KEPT.get(key)
            if held is not None:
                _KEPT.move_to_end(key)
                return held
    p = placed(geo, scale)
    island, unit, lows, cuv = _charts(p)
    corners = _corners(p['positions'])
    cum = np.concatenate([[0], np.cumsum(corners)])
    n = len(corners)

    def fits(first, end):
        if cum[end] - cum[first] > MAX_VERTICES:
            return False
        return max(_rect(island, cuv, first, end, density)) <= MAX_TEXELS
    cuts = []
    first = 0
    if n and fits(0, n):
        cuts = [(0, n)]
    else:
        while first < n:
            if not fits(first, first + 1):
                raise ModelBuildError('model-lightmap', 'its triangle %d (of part %s) takes more than %d lightmap texels a '
                                      'side at the light density %g: lower the asset\'s light density' % (
                                          first, p['parts'][int(p['part'][first])] if p['parts'] else '?', MAX_TEXELS,
                                          density))
            # (the largest end that fits: doubled, then halved back)
            good, step = first + 1, 1
            while good + step <= n and fits(first, good + step):
                good += step
                step *= 2
            while step > 1:
                step //= 2
                if good + step <= n and fits(first, good + step):
                    good += step
            cuts.append((first, good))
            first = good
    boxes = []
    for a, b in cuts:
        pts = p['positions'][a:b].reshape(-1, 3)
        boxes.append(([float(v) for v in pts.min(0)], [float(v) for v in pts.max(0)]))
    flat = p['positions'].reshape(-1, 3)
    out = dict(cuts=cuts, boxes=boxes, box=([float(v) for v in flat.min(0)], [float(v) for v in flat.max(0)]),
               rects=[_rect(island, cuv, a, b, density) for a, b in cuts],
               counts=dict(triangles=n, vertices=int(cum[-1]), charts=int(island.max() + 1) if n else 0,
                           meshes=len(cuts)),
               placed=p, island=island, cuv=cuv)
    if key is not None:
        with _LOCK:
            _KEPT[key] = out
            while len(_KEPT) > KEPT:
                _KEPT.popitem(last=False)
    return out


def local_box(geo, scale, density, cut=None, key=None):
    """[x0, x1, y0, y1, z0, z1] the model (with `cut` (k, n), its k-th mesh) stands in, in its mesh's frame."""
    lay = layout(geo, scale, density, key)
    lo, hi = lay['boxes'][cut[0]] if cut else lay['box']
    return [v for k in range(3) for v in (lo[k], hi[k])]


def _directions(n):
    """About n directions spread evenly over the sphere (a spiral), the six axes first (the proof's)."""
    out = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    golden = math.pi * (3 - math.sqrt(5))
    for k in range(n - 6):
        z = 1 - 2 * (k + 0.5) / (n - 6)
        r = math.sqrt(max(0.0, 1 - z * z))
        out.append((r * math.cos(golden * k), r * math.sin(golden * k), z))
    return np.array(out, np.float64)


def solids(geo, scale, mode):
    """(elements, notes): the collision as frac_walls.body_setup_boxes takes it (hulls.hull_element's fields) by the
    asset's collision mode (the module's notes), and a note for each part that has none and why."""
    if mode == 'none':
        return [], []
    notes = []
    if mode in ('boxes', 'given'):
        notes.append(dict(code='model-collision-mode', words='its collision mode %s is made in a later stage of the '
                          'editor: the Build makes a hull round each of its parts' % mode))
    p = placed(geo, scale)
    directions = _directions(HULL_POINTS)
    out = []
    for k, name in enumerate(p['parts']):
        pts = p['positions'][p['part'] == k].reshape(-1, 3)
        if len(pts) < 4:
            notes.append(dict(code='model-part-flat', words='its part %s has too few corners for a hull: it has no '
                              'collision' % name))
            continue
        picked = np.unique(np.argmax(pts @ directions.T, axis=0))
        corners = np.unique(np.round(pts[picked], 2), axis=0)
        try:
            out.append(hulls.hull_element([tuple(map(float, c)) for c in corners]))
        except ValueError:
            notes.append(dict(code='model-part-flat', words='its part %s is flat (its corners make no solid): it has no '
                              'collision' % name))
    return out, notes


def default_template():
    return made_shell.default_template()


def _faces(lay, first, end):
    """made_mesh.Faces of triangles first..end, each chart its share (the module's notes)."""
    p, island, cuv = lay['placed'], lay['island'], lay['cuv']
    charts, lows = _share(island, cuv, first, end)
    faces = made_mesh.Faces()
    for key, (w, h, d) in charts.items():
        faces.chart(key, w, h, d)
    pos, nrm, uvs, slot = p['positions'], p['normals'], p['uvs'], p['slot']
    for t in range(first, end):
        pts = [tuple(map(float, v)) for v in pos[t]]
        ns = [tuple(map(float, v)) for v in nrm[t]]
        n = np.cross(pos[t][1] - pos[t][0], pos[t][2] - pos[t][0])
        length = float(np.linalg.norm(n))
        if length < 1e-12:
            continue
        n = n / length
        if float(np.dot(n, nrm[t].sum(0))) < 0:
            n = -n
        i = int(island[t])
        s0, t0 = lows[i]
        faces.add(pts, tuple(map(float, n)), int(slot[t]), 0, [tuple(map(float, v)) for v in uvs[t]], i,
                  [(float(a - s0), float(b - t0)) for a, b in cuv[t]], normals=ns)
    return faces


def build(geo, scale, density, mode, template=None, cut=None, key=None):
    """One mesh of the model (the module's notes): dict(mesh, solids, lightmapRect, counts, notes, slots)."""
    lay = layout(geo, scale, density, key)
    k, n = cut if cut else (0, 1)
    if n != len(lay['cuts']):
        raise ModelBuildError('model-cut', 'the model is made as %d meshes, not the %d its cut says: compile it again'
                              % (len(lay['cuts']), n))
    first, end = lay['cuts'][k]
    faces = _faces(lay, first, end)
    template = frac_slab.two_channels(template or default_template())
    R = dict(made_shell.RECIPE, lightmap=dict(made_shell.RECIPE['lightmap'], density=float(density)))
    pts = [pt for poly in faces.polys for pt in poly['points']]
    centre = tuple((min(q[j] for q in pts) + max(q[j] for q in pts)) / 2 for j in range(3))
    guid = hashlib.md5(('model|%s|%d/%d' % (key or variant_key('', scale, mode, density), k, n)).encode()).digest()
    try:
        out = made_mesh.assemble(faces, [dict(centre=centre, neighbours=[], dims=[])], template, R, guid,
                                 slots=len(lay['placed']['slots']), what='a model')
    except ValueError as error:
        raise ModelBuildError('model-vertices', str(error))
    elements, notes = solids(geo, scale, mode)
    out['solids'] = made_shell._shared(elements, lay['boxes'])[k] if n > 1 else elements
    out['notes'] = notes
    out['slots'] = len(lay['placed']['slots'])
    return out


__all__ = ['MODEL_VERSION', 'MAX_VERTICES', 'MAX_TEXELS', 'HULL_POINTS', 'ModelBuildError', 'build', 'key_digest',
           'layout', 'local_box', 'mesh_name', 'mirrors', 'placed', 'solids', 'variant_key']
