"""The light layout of a placed model's page mesh (the asset library plan, 9.3; stage L3a; research/editor-contracts.md
26.6): for one asset at one signed scale, which of the Build's meshes each triangle of the page's mesh is in and the
lightmap coordinates the Build gave each of its corners, so the page lights each part of a placement by that part's own
lightmap and never draws a light on a layout it was not baked for.

The page draws a model from its mesh at scale one (asset_page.py's page GLB: one corner a triangle corner, the
triangles with area, by slot) and scales it itself (made_models.js scaledArrays). The Build lays the light charts and
cuts the model at the placement's own scale (made_model.layout, cut_light). Both are worked out here, on the server,
by the Build's own functions, never again in the page's code: the layout depends on the charts, the packing, the
half-float rounding and the cuts, and a second implementation would drift from the Build's. What comes out is
judged by the Build's own identity (made_model.light_key and light_digest), which the Build's manifest records for
each mesh it wrote (modelLight), so the page binds a part's light only where its layout is the one that was baked.

    page_order(geo)                     the page mesh's triangles in its order: their indices among the asset's
                                        triangles (asset_page.page_arrays' and glb_of's rule, vectorised)
    layout(store, cache, aid, scale, density=None)
                                        the record below, its file made once a variant and kept in the cache; `density`
                                        another light density than the record's (the asset view's Lightmap view at the
                                        density chosen and not saved yet: ?density=)
    file_path(cache, rel)               the file a /cache-assets/ address names, or None: only a layout's file
    answer(parts, query, store, cache)  (status, body) of GET /assets/models/<id>/light.json?scale=x,y,z[&density=d]

The record (Cache-Control no-store; its file revalidated as the cache's other files are):

    {version, asset, digest, scale, key (the light key), density, charts (the method the layout took), chartsWhy
     ([{method, words}] each method passed over and why, [{code, words}] the layout's notes), triangles (the
     page mesh's), primitives: [{slot, triangles}] (its parts, in order), cuts: [{cut, layout, rect, triangles}],
     url: /cache-assets/<digest>/light-<code>-<key 16 hex>.bin, none: 65535, counts: {triangles, corners, vertices (the
     corners joined where they match), meshes, charts} (what the Build makes of it: the asset view's Notes)}

The file: the page mesh's triangles' cuts (uint16 each, `none` for a triangle the Build left out as having no area at
this scale), then each of its corners' lightmap coordinates in the page's corner order (float32 pairs, the half floats
the mesh stores, in 0..1 of the cut's rectangle), little-endian. Kept as <cache>/assets/<digest>/light-<code>-<key>.json
and .bin, made again by a changed code (`code`), deleted with the asset's other files.
"""
import hashlib
import json
import math
import os
import re
import sys
import threading
from pathlib import Path

import numpy as np

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))     # tools/paths.py
import paths  # noqa: E402
paths.use('bake')
import asset_model  # noqa: E402
import asset_page  # noqa: E402
import atomic_files  # noqa: E402
import asset_refs  # noqa: E402
import made_model  # noqa: E402
import made_store  # noqa: E402
import model_file  # noqa: E402
from projects import ProjectError  # noqa: E402

VERSION = 3                 # 2: the record's counts (the Build's triangles, corners, vertices, meshes, charts); 3: chartsWhy
NONE = 65535                # a triangle in no mesh of the Build's (no area at the placement's scale)
FLAT = 1e-12                # a triangle of no area (asset_page._corner_frames, model_mesh.FLAT)
CORNERS = (0, 2, 1)         # the page's corner k of a triangle is the placed triangle's corner CORNERS[k]
HERE = Path(__file__).resolve().parent
BAKE = HERE.parent / 'bake'
LIGHT_FILE = re.compile(r'light-[0-9a-f]{12}-[0-9a-f]{16}\.bin')
_LOCKS, _LOCK = {}, threading.Lock()


def code():
    """The twelve hex naming this code's files: the page mesh's and the layout's code."""
    h = hashlib.sha256(b'model light %d\0' % VERSION)
    h.update(asset_page.code().encode())
    h.update(made_store.code_digest(HERE, ('model_light.py',)))
    h.update(made_store.code_digest(BAKE, ('model_charts.py', 'model_mesh.py', 'made_shell.py')))
    return h.hexdigest()[:12]


def page_order(geo):
    """The page mesh's triangles in its order (asset_page.page_arrays keeps a triangle with area at scale one, glb_of
    puts them by slot, each slot's in their own order): their indices among the asset's triangles, an int array."""
    p = made_model.placed(geo, [1.0, 1.0, 1.0])
    pos = p['positions']
    area = np.linalg.norm(np.cross(pos[:, 1] - pos[:, 0], pos[:, 2] - pos[:, 0]), axis=1) if len(pos) else np.zeros(0)
    kept = np.nonzero(area >= FLAT)[0]
    return kept[np.argsort(np.asarray(p['slot'])[kept], kind='stable')]


def made(geo, scale, density, mode, charts, digest):
    """(record without its url, file bytes) of the asset's geometry at `scale` (the module's notes)."""
    key = made_model.variant_key(digest, scale, mode, density)
    lay = made_model.layout(geo, scale, density, key, charts)
    order = page_order(geo)
    n = len(geo['positions'])
    cut_of = np.full(n, NONE, np.int64)
    row_of = np.zeros(n, np.int64)
    cuts, lms = [], []
    for k in range(len(lay['cuts'])):
        c = made_model.cut_light(lay, k, density)
        cut_of[c['tris']] = k
        row_of[c['tris']] = np.arange(len(c['tris']))
        lms.append(np.asarray(c['lm'], np.float16).astype(np.float32))
        cuts.append(dict(cut=k, layout=made_model.light_digest(c['tris'], c['lm']), rect=[int(v) for v in c['rect']],
                         triangles=int(len(c['tris']))))
    which = cut_of[order]
    uv = np.zeros((len(order), 3, 2), np.float32)
    for k, lm in enumerate(lms):
        mine = which == k
        uv[mine] = lm[row_of[order[mine]]][:, list(CORNERS)]
    slots = np.asarray(made_model.placed(geo, [1.0, 1.0, 1.0])['slot'])[order]
    primitives = []
    for s in slots.tolist():
        if not primitives or primitives[-1]['slot'] != s:
            primitives.append(dict(slot=int(s), triangles=0))
        primitives[-1]['triangles'] += 1
    # (counts: what the Build makes of it, the asset view's Notes: its triangles, the corners it joins into vertices
    # where they match, its meshes and its light's charts)
    c = lay['counts']
    record = dict(version=VERSION, digest=digest, scale=[float(v) for v in scale], key=made_model.light_key(key, charts),
                  density=float(density), charts=lay['charts']['method'],
                  # (why those charts: each method passed over and why, and the layout's notes: the asset view's
                  # light chip and Light section, stage C1)
                  chartsWhy=[dict(method=m, words=w) for m, w in lay['charts']['tried']]
                  + [dict(code=n['code'], words=n['words']) for n in lay['charts']['notes']],
                  triangles=int(len(order)),
                  primitives=primitives, cuts=cuts, none=NONE,
                  counts=dict(triangles=int(c['triangles']), corners=int(c['corners']), vertices=int(c['vertices']),
                              meshes=int(c['meshes']), charts=int(c['charts'])))
    data = which.astype('<u2').tobytes() + np.ascontiguousarray(uv, '<f4').tobytes()
    return record, data


def _scale(text):
    """The signed scale a query names ('x,y,z'), or ProjectError(400)."""
    try:
        scale = [float(v) for v in str(text).split(',')]
    except ValueError:
        scale = None
    if scale is None or asset_refs.scale_problem(scale):
        raise ProjectError(400, 'A model\'s light layout is asked for at a scale of three numbers, x,y,z, each %g to %g '
                                'in size.' % (asset_refs.SCALE_LOW, asset_refs.SCALE_HIGH), code='scale')
    # (as the page and the Build key a scale: six decimals, made_models.js scaleText and made_model.variant_key)
    return [round(v, 6) + 0.0 for v in scale]


def _lock(key):
    with _LOCK:
        return _LOCKS.setdefault(key, threading.Lock())


def _write(path, data):
    # (a temporary file of this thread's own: two pages' first asks for one layout may write it at once)
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_files.write_bytes(path, data, temp='%s.%d.%d.tmp' % (path, os.getpid(), threading.get_ident()))


def layout(store, cache, aid, scale, density=None):
    """The light layout of the model `aid` as the store holds it now at the signed `scale` (the module's notes), at
    its record's light density or `density`."""
    if store is None or cache is None:
        raise ProjectError(404, 'No assets folder is set.', code='missing', id=aid)
    record = store.load('model', aid)
    digest = asset_page._digest_of(record)
    density = float(record['light']['density'] if density is None else density)
    charts = record['light'].get('charts', 'auto')
    mode = record['collision']['mode']
    key = made_model.light_key(made_model.variant_key(digest, scale, mode, density), charts)
    folder = asset_model.folder_of(cache, digest)
    stem = 'light-%s-%s' % (code(), key[:16])
    url = '%s%s/%s.bin' % (asset_page.URL, digest, stem)
    with _lock((digest, key)):
        try:
            kept = json.loads((folder / (stem + '.json')).read_text(encoding='utf-8'))
            if kept.get('version') == VERSION and kept.get('key') == key and (folder / (stem + '.bin')).is_file():
                return dict(kept, asset=aid, url=url)
        except (OSError, ValueError, AttributeError):
            pass
        data = store.read_file('model', aid, 'model.glb', record)
        try:
            geo, _ = asset_model.cached(cache, digest, record, data)
            out, body = made(geo, scale, density, mode, charts, digest)
        except model_file.ModelError as error:
            raise ProjectError(422, 'The model %s can\'t be read: %s' % (aid, error), code='unreadable')
        except made_model.ModelBuildError as error:
            raise ProjectError(422, 'The model %s has no light layout at this scale: %s' % (aid, error), code=error.code)
        _write(folder / (stem + '.bin'), body)
        _write(folder / (stem + '.json'), (json.dumps(out) + '\n').encode())
        return dict(out, asset=aid, url=url)


def file_path(cache, rel):
    """The cache file a /cache-assets/ address (`rel`, after the prefix) names, or None: a layout's file alone
    (<digest>/light-<code>-<key>.bin)."""
    if cache is None:
        return None
    parts = rel.split('/')
    if len(parts) == 2 and asset_page.DIGEST.fullmatch(parts[0]) and LIGHT_FILE.fullmatch(parts[1]):
        return asset_model.folder_of(cache, parts[0]) / parts[1]
    return None


def _density(text):
    """The light density a query names, or None for none; ProjectError(400) outside the store's bounds."""
    if text is None:
        return None
    import asset_store
    try:
        value = float(text)
    except ValueError:
        value = None
    low, high = asset_store.LIGHT_DENSITY
    if value is None or not math.isfinite(value) or not low <= value <= high:
        raise ProjectError(400, 'A light density is a number from %g to %g.' % (low, high), code='density')
    return round(value, 6) + 0.0


def answer(parts, query, store, cache):
    """(status, body) of GET /assets/models/<id>/light.json?scale=x,y,z[&density=d] (`parts` the path's parts after
    `assets`), or None for another address."""
    if len(parts) != 3 or parts[0] != 'models' or parts[2] != 'light.json':
        return None
    return 200, layout(store, cache, parts[1], _scale(','.join(query.get('scale', ['1,1,1']))),
                       _density((query.get('density') or [None])[0]))


__all__ = ['NONE', 'VERSION', 'answer', 'code', 'file_path', 'layout', 'made', 'page_order']
