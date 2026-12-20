"""Editor pictures of the opaque pages, sampled through the Build's linear-light compositor."""
import base64
from collections import OrderedDict
from functools import lru_cache
import hashlib
import io
import json
import threading

import numpy as np
from PIL import Image

import asset_page
import asset_store
import settings
import paths

paths.use('bake', 'upk')
import baked_pages  # noqa: E402
import baked_paint  # noqa: E402
import material_pictures  # noqa: E402
import model_slots  # noqa: E402
import surface_paint  # noqa: E402
from package import Package  # noqa: E402


_turn = threading.Lock()
_cache = OrderedDict()
_pictures = OrderedDict()
_LIMIT = 64 * 1024 * 1024


@lru_cache(maxsize=3)
def _original(package, stamp, layer):
    return baked_pages.game_layer(Package(package), layer)


def _source(game, store, layer):
    src = layer.get('source')
    if src:
        if not store:
            raise ValueError('Open the asset library before painting its pictures.')
        record, files, digest = store.capture('material', src['asset'])
        return digest, lambda: baked_pages.asset_layer(dict(record=record, files=files))
    if not game or settings.game_kind(game) != 'lwr':
        raise ValueError('The original ground layers need their verified LWR holder.')
    path = settings.game_cooked(game) / 'CLrgScout_Stonewall.upk'
    try:
        info = path.stat()
        stamp = (info.st_size, info.st_mtime_ns)
        return (str(path), stamp), lambda: _original(path, stamp, layer['id'])
    except OSError as error:
        raise ValueError('Unable to read a ground layer from the game.') from error


def _png(image, linear=False):
    pixels = image if linear else model_slots.to_srgb(image)
    out = io.BytesIO()
    Image.fromarray(np.rint(np.clip(pixels, 0, 1)*255).astype(np.uint8)).save(out, 'PNG', compress_level=1)
    return 'data:image/png;base64,' + base64.b64encode(out.getvalue()).decode('ascii')


def _fold(shape, game, store):
    s = shape['surfacePaint']['surfaces'][0]
    sources = {l['id']: _source(game, store, l) for l in s['palette']['layers']}
    signature = [s['palette'], {k: value[0] for k, value in sources.items()},
                 [shape[k] for k in ('x0', 'y0', 'x1', 'y1')]]

    def prepare(layer, dx, dy):
        stamp, read = sources[layer['id']]
        key = (stamp, json.dumps(layer, sort_keys=True), dx, dy)
        if key not in _pictures:
            _pictures[key] = baked_pages._source(read(), layer, dx, dy)
            while len(_pictures) > 1 and sum(arr.nbytes for _, rasters in _pictures.values()
                                              for arr in rasters.values()) > _LIMIT:
                _pictures.popitem(last=False)
        _pictures.move_to_end(key)
        return _pictures[key]

    def output(page, strokes, make):
        key = hashlib.sha256(json.dumps([signature, page, strokes], sort_keys=True).encode()).digest()
        if key not in _cache:
            maps = make()
            _cache[key] = dict(page, diffuse=_png(maps['Diffuse']), normal=_png(maps['Normal'], True),
                               packed=_png(maps['Spc_Ems_Mpc_Opc']))
            while len(_cache) > 1 and sum(len(v[k]) for v in _cache.values()
                                          for k in ('diffuse', 'normal', 'packed')) > _LIMIT:
                _cache.popitem(last=False)
        _cache.move_to_end(key)
        return _cache[key]

    return baked_pages.render(shape, None, output, prepare)


def pages(body, game, assets, library=None):
    if (not isinstance(body, dict) or body.keys() != {'ground'} or not isinstance(body['ground'], dict)
            or not baked_paint.is_baked(body['ground'].get('surfacePaint'))):
        raise ValueError('Give one GroundForest patch with baked surface paint.')
    shape = body['ground']
    surface_paint.validate(shape['surfacePaint'], dict(kind='ground', version=5, ground=shape))
    store = asset_store.AssetStore(assets) if assets else None
    base, why = asset_page.control_material(library)
    if why and library is not None:
        raise ValueError(why)
    with _turn:
        result = _fold(shape, game, store)
    return dict(base=base, values=material_pictures.values({}), pages=result)
