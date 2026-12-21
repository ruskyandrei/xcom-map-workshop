"""Editor pictures of the opaque pages, sampled through the Build's linear-light compositor."""
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import hashlib
import io
import json
import secrets
import tempfile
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
_pictures = OrderedDict()
_LIMIT = 64 * 1024 * 1024
_SESSION = secrets.token_hex(16)


class _PageCache:
    """Small manifests in memory, one private temporary file per batch of newly drawn PNGs.

    Hold at most 64 batches and 640 MiB on disk. A single ground can need 256 sets
    of three 512-square RGB images (600 MiB before compression). A GET never waits
    on the compositor or looks up a supplied filesystem path.
    """
    def __init__(self, count=64, limit=640 << 20):
        self.batches = OrderedDict()
        self.count, self.limit = count, limit
        self.lock = threading.Lock()

    def clear(self):
        with self.lock:
            while self.batches:
                self.batches.popitem()[0].close()

    def row(self, key):
        with self.lock:
            for stream, (_, rows, _) in reversed(self.batches.items()):
                if key in rows:
                    self.batches.move_to_end(stream)
                    return rows[key]

    def image(self, path):
        with self.lock:
            for stream, (_, _, images) in reversed(self.batches.items()):
                if path in images:
                    offset, size = images[path]
                    stream.seek(offset)
                    return stream.read(size)

    def keep(self, drawn):
        rows, images = {}, {}
        stream = tempfile.TemporaryFile()
        try:
            for row in drawn:
                for role in ('diffuse', 'normal', 'packed'):
                    png = row[role]
                    url = '/generated/baked-pages/' + hashlib.sha256(png).hexdigest() + '.png'
                    if url not in images:
                        images[url] = stream.tell(), len(png)
                        stream.write(png)
                    row[role] = url
                rows[row['key']] = row
            stream.flush()
            with self.lock:
                self.batches[stream] = stream.tell(), rows, images
                total = sum(batch[0] for batch in self.batches.values())
                while len(self.batches) > 1 and (total > self.limit or len(self.batches) > self.count):
                    old, (size, _, _) = self.batches.popitem(last=False)
                    old.close()
                    total -= size
            return rows.values()
        except BaseException:
            stream.close()
            raise


_cache = _PageCache()
image = _cache.image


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
    return out.getvalue()


def _fold(shape, game, store, library, known):
    s = shape['surfacePaint']['surfaces'][0]
    texture = baked_paint.is_texture(shape['surfacePaint'])
    layers = s['palette']['layers']
    sources = {l['id']: (_source(game, store, l, library, True) if texture else _source(game, store, l))
               for l in layers}
    # The live scene may survive a server restart with different rendering rules.
    # Only the URL of an actual PNG is stable across processes.
    signature = [_SESSION, s['palette']['recipe'], {k: v for k, v in shape.items() if k != 'surfacePaint'}]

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
        cached = _cache.row(key)
        if cached is not None:
            return cached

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
            drawn = pool.map(lambda f: f(), [result[i] for i in missing])
            for i, row in zip(missing, _cache.keep(drawn), strict=True):
                result[i] = row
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
