"""A placed model's meshes and collision (the asset library plan, 6.2 to 6.5, 6.7 and 7.2): a made piece of kind
`model`, a model of the user's assets (tools/viewer/asset_store.py) at its asset's size and pivot (asset_model.geometry)
under the placement's own signed scale.

    placed(geo, scale)          the geometry with the placement's scale baked in: positions times the three factors,
                                normals by the inverse transpose (each over its factor, unit length again), the file's
                                tangents as directions (times the factors) with their sign turned where the scale
                                mirrors, and where it mirrors (an odd count of negative factors) two corners of each
                                triangle swapped, so every triangle still faces its normals' side. The actor and its component
                                stand at scale one: the engine loses a box's collision under an uneven scale (F-319), so
                                no scale of the placement is left for it. Translation and rotation stay on the actor.
    layout(geo, scale, density, key, charts)
                                the meshes it is made as, in its triangles' order (the file's parts one after another):
                                one mesh while its corners (joined where identical: model_mesh) and the charts'
                                lightmap fit, else as many as the real limits need (MAX_VERTICES corners, MAX_TEXELS
                                texels a side, F-437), cut between triangles, each mesh's charts its own share:
                                dict(cuts [(first, end)], boxes [(lo, hi)] in the mesh's frame, box (the whole's),
                                rects [(w, h)], counts (triangles, vertices (joined), corners (three a triangle),
                                charts, meshes), charts (model_charts.make's method, split, tried, notes))
    solids(geo, scale, mode)    the collision by the asset's mode (model_collision.py: the file's helpers, filled boxes,
                                a true convex hull round each drawing node, the user's own boxes, or none), made once in
                                the asset's frame and kept with its geometry (asset_model), baked under the placement's
                                scale as the mesh is.
                                Each solid is given to the one mesh its middle is in.
    build(geo, scale, density, mode, template, cut, key, cell, charts)
                                one mesh (gen_mesh's form, a plain static mesh, a section a material slot, each corner
                                kept once: model_mesh.assemble) on the donor's decoded mesh `template`
                                (default_template() for none), with its solids, lightmap rectangle and counts, as
                                made_shell.build gives a made shape's; its packed lightmap coordinates read again
                                after their rounding (model_charts.check); every solid in exactly one cut, the one
                                whose box holds its middle, and each mesh's bounds holding its own solids (`holding`,
                                F-694)
    variant_key(...)           what makes one mesh variant: the asset's content digest, the signed scale, the collision
                                mode, the light density and this module's version (the chart method and cell are in
                                the content digest). Equal keys share their meshes and
                                textures; each placement and cut still gets its own component, light and actor.
    mesh_name(asset, key, cut)  the mesh's name in the made pieces' package (frac_walls.PACKAGE, XComMapEdGeo): bounded,
                                of letters, digits and _, with the key's digest, so two assets of one name never share
                                one, and the same asset at two sizes is two meshes
    cut_light(lay, k, density)  the k-th mesh's lightmap coordinates as build writes them (stage L3a: the page's light
                                layout, tools/viewer/model_light.py, is made with it)
    light_key(key, charts), light_digest(tris, lm)
                                the identity a mesh's baked light is bound by on the page: the variant's light key and
                                one mesh's layout digest (build's `light`)

The lightmap: the charts of model_charts.make (the file's second texture coordinates where they serve, else the first
set's islands joined through shared edges, overlapping or empty ones split by direction and down to single faces), each
at its own size in the world, packed by made_mesh.pack_rect with the made shapes' margins. A chart one triangle's share
of which can't fit MAX_TEXELS is refused with the triangle and the remedy (a lower light density, or the face cut in the
file); the density is never lowered for it.
"""
import collections
import hashlib
import json
import threading

import numpy as np

import frac_slab
import made_mesh
import made_shell
import model_charts
import model_mesh

MODEL_VERSION = 1           # the Build's request of kind model (frac_walls.MODEL_VERSIONS); raised when what it makes changes
MESH_VERSION = 3            # what a variant's mesh is made as (2: joined corners, smooth tangents, checked light charts;
                            # 3: its bounds hold its collision solids, F-694)
MAX_VERTICES = 65535        # a mesh's most corners (every index buffer in the game is 16-bit: F-388)
MAX_TEXELS = 1022           # a mesh's lightmap rectangle's longest side, inside its own texture of 1,024 with its texel ring
HULL_POINTS = 32            # a part's hull's most corners (model_collision.HULL_POINTS)
COLLISION_MODES = ('hulls', 'boxes', 'given', 'own', 'none')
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
    return json.dumps([MODEL_VERSION, MESH_VERSION, digest, [round(float(v), 6) for v in scale], mode,
                       round(float(density), 6)], separators=(',', ':'))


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
    uvs, uv2 = geo['uvs'], geo.get('uv2')
    tangents = geo.get('tangents')
    if tangents is not None:
        # (a tangent is a direction: times the factors; the bitangent's side turns with a mirror)
        direction = tangents[:, :, :3] * s
        length = np.linalg.norm(direction, axis=2, keepdims=True)
        direction = np.where(length > 1e-12, direction / np.where(length > 1e-12, length, 1.0), 0.0)
        tangents = np.concatenate([direction, tangents[:, :, 3:] * (-1.0 if mirrors(scale) else 1.0)], 2)
    if mirrors(scale):
        order = [0, 2, 1]
        positions, normals, uvs = positions[:, order], normals[:, order], uvs[:, order]
        uv2 = None if uv2 is None else uv2[:, order]
        tangents = None if tangents is None else tangents[:, order]
    slots = list(geo['slots'])
    slot = np.array([slots.index(int(m)) for m in geo['material']], np.int64) if len(geo['material']) else np.zeros(0, np.int64)
    return dict(positions=positions, normals=normals, uvs=uvs, uv2=uv2, tangents=tangents, given=dict(geo.get('given') or {}),
                part=np.asarray(geo['part']), slot=slot, parts=list(geo['parts']), slots=slots)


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
    return made_mesh.pack_rect(charts, density, MARGIN, BLOCK, MAX_TEXELS)[1]


def layout(geo, scale, density, key=None, charts='auto'):
    """The meshes the model is made as (the module's notes), kept by `key` (variant_key) for the build that asks for
    them again; `charts` the asset's light chart method (model_charts.METHODS). ModelBuildError where one triangle's
    chart alone can't fit."""
    held_as = None if key is None else (key, charts or 'auto')
    if held_as is not None:
        with _LOCK:
            held = _KEPT.get(held_as)
            if held is not None:
                _KEPT.move_to_end(held_as)
                return held
    p = placed(geo, scale)
    frames = model_mesh.frames(p)
    made = model_charts.make(p, charts or 'auto', density)
    island, cuv = made['island'], made['cuv']
    keys = model_mesh.pre_keys(p, frames, island, cuv)
    keep = frames['keep']
    n = len(p['positions'])

    def fits(first, end):
        if 3 * int(keep[first:end].sum()) > MAX_VERTICES and model_mesh.corners(keys, first, end, keep) > MAX_VERTICES:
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
                                      'side at the light density %g: lower the asset\'s light density, or cut that face '
                                      'into smaller ones in the file' % (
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
               counts=dict(triangles=n, vertices=sum(model_mesh.corners(keys, a, b, keep) for a, b in cuts),
                           corners=3 * int(keep.sum()), charts=int(made['count']), meshes=len(cuts)),
               charts=dict(method=made['method'], split=made['split'], tried=made['tried'], notes=made['notes'],
                           count=made['count']),
               placed=p, island=island, cuv=cuv, frames=frames, keys=keys)
    if held_as is not None:
        with _LOCK:
            _KEPT[held_as] = out
            while len(_KEPT) > KEPT:
                _KEPT.popitem(last=False)
    return out


def local_box(geo, scale, density, cut=None, key=None, charts='auto'):
    """[x0, x1, y0, y1, z0, z1] the model (with `cut` (k, n), its k-th mesh) stands in, in its mesh's frame."""
    lay = layout(geo, scale, density, key, charts)
    lo, hi = lay['boxes'][cut[0]] if cut else lay['box']
    return [v for k in range(3) for v in (lo[k], hi[k])]


def made_collision(geo, mode, cell=None):
    """The asset's collision in its own frame (model_collision.make's) for `mode`: the one its geometry was made with
    (asset_model.geometry, kept in the cache) where the mode and cell are those, else made now."""
    import model_collision
    have = geo.get('collision')
    if have and have['mode'] == mode and (cell is None or float(cell) == float(have.get('cell', 0))):
        return have
    try:
        return model_collision.make(geo, dict(mode=mode, cell=cell or model_collision.CELL))
    except model_collision.CollisionError as error:
        return dict(mode=mode, pieces=[], notes=[], error=dict(code=error.code, message=str(error), **error.numbers))


def solids(geo, scale, mode, cell=None):
    """(elements, notes): the collision as frac_walls.body_setup_boxes takes it (a box (lo, hi), or hulls.hull_element's
    fields) by the asset's collision mode (model_collision.py: given, boxes, hulls, own or none) under the placement's signed
    scale, and the collision's notes. ModelBuildError where it can't be made (a limit), with its reason."""
    import model_collision
    if mode == 'none':
        return [], []
    made = made_collision(geo, mode, cell)
    if made.get('error'):
        raise ModelBuildError(made['error']['code'], made['error']['message'])
    return model_collision.placed(made, scale), [dict(code=n['code'], words=n['words']) for n in made.get('notes') or []]


def default_template():
    return made_shell.default_template()


# ---------------------------------------------------------------- a mesh's light layout (the asset library plan, 9.3)
# What binds a Build's baked light to the page's mesh of a placement (stage L3a; research/editor-contracts.md 26.6):
# the light key, the digest of what decides a variant's layout (the variant key, its charts' method), and each mesh's
# layout digest, over the triangles it holds and their corners' lightmap coordinates as the mesh stores them (half
# floats). The Build records both for each mesh it writes (build's `light`); the page's layout is made with cut_light
# from the same layout and judged by the same digests, so a light is only ever drawn on the layout it was baked for.
LIGHT_LAYOUT = 1            # raised when what light_digest reads changes


def light_key(key, charts='auto'):
    """The light key of a variant (variant_key's text) laid out by the chart method `charts`: 64 hex."""
    return key_digest('%s|%s' % (key, charts or 'auto'))


def light_digest(tris, lm):
    """The layout digest of one mesh: its triangles (their indices among the placed triangles) and their corners'
    lightmap coordinates ((n, 3, 2)) as the mesh stores them, half floats: 64 hex."""
    h = hashlib.sha256(b'model light %d\0' % LIGHT_LAYOUT)
    h.update(np.ascontiguousarray(tris, '<i4').tobytes())
    h.update(np.ascontiguousarray(lm, '<f2').tobytes())
    return h.hexdigest()


def cut_light(lay, k, density):
    """The k-th mesh's lightmap as `build` writes it, from a layout (layout's): dict(tris (the placed triangles it holds
    with area, in order), lows and origins (its charts' low corners and places), rect (its rectangle in texels), lm
    ((n, 3, 2) its corners' lightmap coordinates, model_mesh.lightmap_coords))."""
    first, end = lay['cuts'][k]
    share, lows = _share(lay['island'], lay['cuv'], first, end)
    origins, rect = made_mesh.pack_rect(share, float(density), MARGIN, BLOCK, MAX_TEXELS)
    tris = np.arange(first, end)[lay['frames']['keep'][first:end]]
    lm = model_mesh.lightmap_coords(tris, lay['island'], lows, origins, rect, float(density), lay['cuv'])
    return dict(tris=tris, lows=lows, origins=origins, rect=rect, lm=lm)


def solid_points(solids):
    """Every corner of a mesh's collision solids (a box's two corners, a hull's points)."""
    pts = []
    for e in solids or []:
        if isinstance(e, dict):
            pts += [tuple(float(v) for v in c) for c in e['VertexData']]
        else:
            lo, hi = e
            pts += [tuple(float(v) for v in lo), tuple(float(v) for v in hi)]
    return pts


def holding(out):
    """The mesh's bounds grown to hold its collision solids (F-694): the game finds a piece's collision by its mesh's
    bounds (its occupancy step and the traces' octree, as made_shell._covering says of a ground shape), and a solid is
    given to the cut whose box holds its middle (made_shell._shared), so a solid of one cut can reach past that cut's
    triangles (the dense bastion's first mesh by 13 units). A mesh whose solids lie inside its triangles' box keeps its
    bounds as they were."""
    import gen_mesh
    pts = solid_points(out.get('solids'))
    if not pts:
        return out
    centre, half = out['mesh']['bounds'][:3], out['mesh']['bounds'][3:6]
    lo = [c - h for c, h in zip(centre, half)]
    hi = [c + h for c, h in zip(centre, half)]
    if all(lo[k] <= p[k] + 1e-3 and p[k] <= hi[k] + 1e-3 for p in pts for k in range(3)):
        return out
    out['mesh']['bounds'] = gen_mesh.bounds_of([tuple(v) for v in out['mesh']['lods'][0]['positions']] + pts)
    return out


def build(geo, scale, density, mode, template=None, cut=None, key=None, cell=None, charts='auto'):
    """One mesh of the model (the module's notes): dict(mesh, solids, lightmapRect, counts, notes, slots, charts,
    light (its light key, layout digest, rectangle and triangles: the identity its baked light is bound by))."""
    lay = layout(geo, scale, density, key, charts)
    k, n = cut if cut else (0, 1)
    if n != len(lay['cuts']):
        raise ModelBuildError('model-cut', 'the model is made as %d meshes, not the %d its cut says: compile it again'
                              % (len(lay['cuts']), n))
    first, end = lay['cuts'][k]
    template = frac_slab.two_channels(template or default_template())
    light = cut_light(lay, k, density)
    lows, origins, rect = light['lows'], light['origins'], light['rect']
    guid = hashlib.md5(('model|%s|%d/%d' % (key or variant_key('', scale, mode, density), k, n)).encode()).digest()
    colour = bytes.fromhex(made_shell.RECIPE['colours']['outside'])
    try:
        out = model_mesh.assemble(lay['placed'], lay['frames'], first, end, lay['island'], lows, origins, rect,
                                  float(density), template, len(lay['placed']['slots']), guid, colour, lay['cuv'])
    except ValueError as error:
        raise ModelBuildError('model-vertices', str(error))
    lm = out.pop('lm')
    out['light'] = dict(key=light_key(key or variant_key('', scale, mode, density), charts),
                        layout=light_digest(out['triangles'], lm), rect=[int(v) for v in rect],
                        triangles=int(len(out['triangles'])))
    problems, collapsed = model_charts.check(lm, rect)
    out.pop('triangles', None)
    out['counts']['collapsed'] = collapsed
    if problems:
        raise ModelBuildError('model-lightmap-check', 'its lightmap, read again as the mesh keeps it, has %s: build it '
                              'again at another light density, and report it if it stays' % '; '.join(
                                  '%d triangle(s) %s' % (q['count'], dict(outside='outside the rectangle',
                                                                          overlap='overlapping another',
                                                                          lost='with no place in it')[q['code']])
                                  for q in problems))
    if lay.get('solids', (None,))[0] != (mode, cell):
        lay['solids'] = ((mode, cell),) + solids(geo, scale, mode, cell)     # (once a variant: every cut shares them out)
    _, elements, notes = lay['solids']
    out['solids'] = made_shell._shared(elements, lay['boxes'])[k] if n > 1 else elements
    holding(out)
    out['notes'] = notes + list(lay['charts']['notes'])
    out['slots'] = len(lay['placed']['slots'])
    out['charts'] = dict(method=lay['charts']['method'], split=lay['charts']['split'])
    return out


__all__ = ['LIGHT_LAYOUT', 'MODEL_VERSION', 'MAX_VERTICES', 'MAX_TEXELS', 'HULL_POINTS', 'ModelBuildError', 'build',
           'cut_light', 'key_digest', 'layout', 'light_digest', 'light_key', 'local_box', 'mesh_name', 'mirrors', 'placed',
           'solids', 'variant_key']
