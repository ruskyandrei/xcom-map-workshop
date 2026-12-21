"""Reuse one complete baked ground layout, retaining clean slots and all linked DXT1 mip chains.

The Build resolves the active sources first, just as a fresh render would. Hash their pixels before
filtering and render from those same inputs on a miss. Only the fixed grid mask and DXT bytes cross
builds. The current writer still assigns slots, selects mips, derives texture keys and binds materials.
"""
import hashlib
import json
import os
from pathlib import Path

import numpy as np

import baked_mips
import baked_pages
import baked_paint
import build_timing as bt
import made_store
import paint_reuse

FOLDER = ('materials', 'baked-layouts')
CAP = 512 << 20
MAX_ENTRY = 64 << 20
MAGIC = b'XMWPAINT1'
SOURCES = ('paint_layout.py', 'paint_reuse.py', 'baked_paint.py', 'baked_pages.py', 'baked_mips.py',
           'paint_brush.py', 'paint_field.py', 'paint_smooth.py', 'paint_strokes.py', 'surface_paint.py',
           'dxt1.py', 'dxt5.py', 'material_make.py', 'model_slots.py', 'ground.py', 'uv_mapping.py')


def _json(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def shape_key(shape):
    """Within one Build the captured sources and quality are fixed. Keep the full resolved shape identity."""
    return hashlib.sha256(_json(shape)).digest()


def _key(shape, source, sparse, paint256):
    nx, ny, bounds, dx, dy, layers, top, pages = baked_pages.inputs(shape)
    h = hashlib.sha256(made_store.code_digest(sources=SOURCES))
    h.update(_json([np.__version__, sparse, paint256, shape, nx, ny, bounds, top]))
    active = {k for _, strokes in pages for k in baked_pages.channels_for(layers, strokes, top is not None)}
    prepared = {}
    for name, layer in layers.items():
        if name not in active:
            continue
        fields = source(layer)
        h.update(_json(name))
        for role in baked_pages.ROLES:
            pixels = np.ascontiguousarray(fields[role], dtype=np.float32)
            h.update(_json(pixels.shape))
            h.update(pixels)
        sample = dict(layer, _uv=top) if name == 'base' else layer
        prepared[name] = baked_pages._source(fields, sample, dx, dy)
    return h.digest(), prepared


def _sizes(count):
    # The encoder pads even the final 2x2 and 1x1 levels to whole DXT blocks.
    n = baked_paint.SIDE // count
    while n:
        yield max(4, n)
        n //= 2


def _encode(key, count, pages):
    # Grid dimensions follow from the validated shape. No offsets, names or object data in the file.
    payload = bytearray([count])
    payload.extend(page is not None for page in pages)
    size = sum(n*n//2 for n in _sizes(count)) * len(baked_pages.ROLES)
    if len(MAGIC) + 32 + len(payload) + sum(payload[1:])*size > MAX_ENTRY:
        return None
    for page in pages:
        if page is not None:
            for role in baked_pages.ROLES:
                for _, _, blob in page[role]:
                    payload.extend(blob)
    digest = hashlib.sha256(key)
    digest.update(payload)
    return MAGIC + digest.digest() + payload


def _decode(data, key, cells, sparse):
    at = len(MAGIC) + 32
    if len(data) <= at or not data.startswith(MAGIC):
        return None
    digest = hashlib.sha256(key)
    digest.update(memoryview(data)[at:])
    if data[len(MAGIC):at] != digest.digest():
        return None
    count = data[at]
    if count != 1 and not (sparse and cells <= 4 and count in (2, 4)):
        return None
    total = count*count*cells
    mask = data[at+1:at+1+total]
    if len(mask) != total or any(v not in (0, 1) for v in mask) or (not sparse and not all(mask)):
        return None
    at += 1 + total
    sizes = list(_sizes(count))
    if len(data) != at + sum(mask) * len(baked_pages.ROLES) * sum(n*n//2 for n in sizes):
        return None
    pages = []
    for painted in mask:
        page = {} if painted else None
        if painted:
            for role in baked_pages.ROLES:
                page[role] = []
                for n in sizes:
                    end = at + n*n//2
                    page[role].append((n, n, data[at:end]))
                    at = end
        pages.append(page)
    return count, pages


def _read(path, key, cells, sparse):
    try:
        with path.open('rb') as file:
            size = os.fstat(file.fileno()).st_size
            if size <= MAX_ENTRY:
                return _decode(file.read(size), key, cells, sparse)
    except OSError:
        pass
    return None


def get(cache, shape, source, pool, *, sparse, paint256):
    """Return the subdivision factor and the whole grid, never a mixture of old and new neighbours."""
    nx, ny = baked_paint._grid(dict(kind='ground', version=3, ground=shape))
    prepare = None
    if cache:
        key, inputs = _key(shape, source, sparse, paint256)
        where = Path(cache).joinpath(*FOLDER)
        path = where / (key.hex() + '.page')
        saved = _read(path, key, nx*ny, sparse)
        if saved is not None:
            try:
                os.utime(path)
            except OSError:
                pass
            bt.count('paintLayoutsReused')
            return saved

        def prepare(layer, dx, dy):
            return inputs[layer['id']]

    bt.count('paintLayoutsMade')
    if sparse:
        count, pages = paint_reuse.grids(shape, source, pool, prepare)
    else:
        fields = baked_pages.iter_render(shape, source, prepare=prepare)
        count, pages = 1, baked_mips.stream(fields, baked_pages.ROLES, nx, ny, pool)
    if cache:
        data = _encode(key, count, pages)
        if data and made_store._write_entry(where, path, data):
            made_store.prune(where, CAP)
    return count, pages
