"""Editor pictures of the opaque pages, sampled through the Build's linear-light compositor."""
import base64
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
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


def _source(game, store, layer, library=None, flatten=False):
    src = layer.get('source')
    if src and 'game' in src:
        import paint_pictures
        options = dict(cache=getattr(library, 'cache', None), imported=getattr(library, 'imported', None))
        stamp = paint_pictures.stamp(game, src['game'], **options)
        return stamp, lambda: paint_pictures.load(game, src['game'], **options)
    if src:
        if not store:
            raise ValueError('Open the asset library before painting its pictures.')
        record, files, digest = store.capture('material', src['asset'])
        return digest, lambda: baked_pages.asset_layer(dict(record=record, files=files), flatten=flatten)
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


def _fold(shape, game, store, library, known):
    s = shape['surfacePaint']['surfaces'][0]
    texture = baked_paint.is_texture(shape['surfacePaint'])
    layers = s['palette']['layers']
    sources = {l['id']: (_source(game, store, l, library, True) if texture else _source(game, store, l))
               for l in layers}
    signature = [s['palette']['recipe'], {k: v for k, v in shape.items() if k != 'surfacePaint'}]

    def prepare(layer, dx, dy):
        stamp, read = sources[layer['id']]
        key = (texture, stamp, json.dumps(layer, sort_keys=True), dx, dy)
        if key not in _pictures:
            _pictures[key] = baked_pages._source(read(), layer, dx, dy)
            while len(_pictures) > 1 and sum(arr.nbytes for _, rasters in _pictures.values()
                                              for arr in rasters.values()) > _LIMIT:
                _pictures.popitem(last=False)
        _pictures.move_to_end(key)
        return _pictures[key]

    def output(page, strokes, make):
        used = {'base', *(r.get('layer') for r in strokes)}
        local = [(l, sources[l['id']][0]) for l in layers if not texture or l['id'] in used]
        key = hashlib.sha256(json.dumps([signature, page, strokes, local], sort_keys=True).encode()).hexdigest()
        if key in known:
            return dict(page, key=key)
        if key in _cache:
            _cache.move_to_end(key)
            return _cache[key]

        def draw():
            maps = make()
            return dict(page, key=key, diffuse=_png(maps['Diffuse']), normal=_png(maps['Normal'], True),
                        packed=_png(maps['Spc_Ems_Mpc_Opc']))
        return draw

    # Keep cache mutations on the request thread and draw only missing pages.
    result = baked_pages.render(shape, None, output, prepare)
    missing = [i for i, value in enumerate(result) if callable(value)]
    if missing:
        with ThreadPoolExecutor(max_workers=min(len(missing), 4)) as pool:
            for i, row in zip(missing, pool.map(lambda f: f(), [result[i] for i in missing])):
                result[i] = _cache[row['key']] = row
        size = lambda r: sum(len(r[k]) for k in ('diffuse', 'normal', 'packed'))
        total = sum(map(size, _cache.values()))
        while len(_cache) > 1 and total > _LIMIT:
            total -= size(_cache.popitem(last=False)[1])
    return result


def pages(body, game, assets, library=None):
    if (not isinstance(body, dict) or body.keys() - {'ground', 'known'} or not isinstance(body.get('ground'), dict)
            or not baked_paint.is_baked(body['ground'].get('surfacePaint'))):
        raise ValueError('Give one ground piece with baked surface paint.')
    shape = body['ground']
    known = body.get('known', [])
    if (not isinstance(known, list) or len(known) > baked_paint.TEXTURE_PAGES
            or any(not isinstance(k, str) or len(k) != 64 for k in known)):
        raise ValueError('Invalid list of cached ground pictures.')
    # The editor lowers explicit assignments to slots and resolves their mapping before this request.
    surface_paint.validate(shape['surfacePaint'], dict(kind='ground', version=3, ground=shape))
    store = asset_store.AssetStore(assets) if assets else None
    base, why = asset_page.control_material(library)
    if why and library is not None:
        raise ValueError(why)
    with _turn:
        result = _fold(shape, game, store, library, set(known))
    return dict(base=base, values=material_pictures.values({}), pages=result)
