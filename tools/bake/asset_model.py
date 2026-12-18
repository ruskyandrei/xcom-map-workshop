"""What one of the user's models comes to, worked out from its kept files and kept in the cache (the asset library
plan, 6.2, 6.7 and 4.2's last paragraph). A model's files are its asset's (tools/viewer/asset_store.py); everything
here is derived from them, so deleting it costs only the time to make it again.

  geometry(record, data)          the model's triangles in its own frame in the game, from the .glb's bytes `data`
                                  (model_file.read, the one checked reader) and the asset's record: the file's metres
                                  (x, y, z) are (x, z, y) * 64 game units, times the asset's `size`, less its `pivot`
                                  (a point of the model in game units at size 1, so a change of size keeps it at the
                                  same point of the model). Gives dict(positions, normals, uvs (each (n, 3, k)), part,
                                  material, parts, slots, box, triangles, notes, dropped)
  facts(geometry)                 what a report says of it: its box and its size in tiles, levels and storeys
  limit_table(record, model)      each import limit (model_file.LIMITS) with what the model comes to
  cached(cache, digest, record, data)
                                  (geometry, made): geometry from <cache>/assets/<digest>/geometry, or made and kept
                                  there when it is missing, damaged or of other code. `digest` is the asset's content
                                  digest (asset_store.content_digest: its canonical record and its files' bytes), so
                                  the folder names exactly what it was made from. `cache` None: made, kept nowhere.

An entry is made_store's format (a header with its kind, its name and its payload's length and CRC, then the payload
in marshal's form, compressed): its name is the SHA-256 of the code that makes it (made_store.code_digest over
SOURCES) and the digest, so a changed reader is never served an old entry. It is written to a temporary file and moved
into place, so a reader never sees half of one, and the folder is held to CAP, the entries read longest ago going
first. The page's mesh, the collision and the thumbnails join it in later stages.
"""
import hashlib
import os
import re
import shutil
import threading
import time
from pathlib import Path

import numpy as np

import made_store
import model_file

ASSET_MODEL_VERSION = 1     # what an entry's payload holds; raised when it changes
FOLDER = 'assets'           # under the cache folder: <cache>/assets/<digest>/
ENTRY = 'geometry'          # (made_store's kind: at most eight letters)
CAP = 2 << 30               # the folder's most bytes (2 GiB): past it the entries read longest ago go, to CAP * 3/4
STALE_TEMP = 3600.0
SOURCES = ('asset_model.py', 'made_store.py', 'model_file.py')
TILE, LEVEL, STOREY = 96.0, 64.0, 192.0     # a tile across, a level and a storey of three levels up, in game units
DIGEST = re.compile(r'[0-9a-f]{64}')
HERE = Path(__file__).resolve().parent
ARRAYS = (('positions', np.float64, 3), ('normals', np.float64, 3), ('uvs', np.float64, 2))


def geometry(record, data, limits=None):
    """The model of the asset `record` (its `size` and `pivot`) from its .glb's bytes, in the game's frame (the
    module's notes). A model_file.ModelError where the file is not one the reader takes."""
    model = model_file.read(data, limits)
    size = float(record.get('size', 1.0))
    game = model_file.to_game(model, size)
    pivot = np.array(record.get('pivot', [0, 0, 0]), np.float64) * size
    positions = game['positions'] - pivot
    flat = positions.reshape(-1, 3)
    box = [float(v) for v in flat.min(0)] + [float(v) for v in flat.max(0)]
    return dict(positions=positions, normals=game['normals'], uvs=game['uvs'], part=model['part'],
                material=model['material'], parts=list(model['parts']), slots=list(model['slots']), box=box,
                triangles=len(positions), notes=list(model['notes']), dropped=int(model['dropped']))


def facts(geo):
    """Its box (x0, y0, z0, x1, y1, z1, game units), its size in units, tiles (96 across), levels (64 up) and storeys
    (three levels), its triangles, parts and slots."""
    box = geo['box']
    size = [box[3] - box[0], box[4] - box[1], box[5] - box[2]]
    return dict(box=[round(v, 3) for v in box], size=[round(v, 3) for v in size],
                tiles=[round(size[0] / TILE, 2), round(size[1] / TILE, 2)], levels=round(size[2] / LEVEL, 2),
                storeys=round(size[2] / STOREY, 2), triangles=geo['triangles'], parts=len(geo['parts']),
                slots=len(geo['slots']), dropped=geo['dropped'])


def limit_table(record, model, file_bytes):
    """{limit: dict(found, limit, within)} for each of the import's limits (model_file.LIMITS): the model's triangles
    and slots, its pictures' longest side, its file's bytes."""
    side = max([max(i['width'], i['height']) for i in model['images']] or [0])
    found = dict(triangles=len(model['positions']) + int(model['dropped']), slots=len(model['slots']), picture=side,
                 bytes=file_bytes)
    return {k: dict(found=found[k], limit=model_file.LIMITS[k], within=found[k] <= model_file.LIMITS[k])
            for k in ('triangles', 'slots', 'picture', 'bytes')}


# ---------------------------------------------------------------- the derived cache

def entry_name(digest):
    return hashlib.sha256(made_store.code_digest(HERE, SOURCES) + b'\0asset geometry %d\0' % ASSET_MODEL_VERSION
                          + digest.encode('ascii')).digest()


def encode(digest, geo):
    value = dict(version=ASSET_MODEL_VERSION, triangles=int(geo['triangles']), parts=list(geo['parts']),
                 slots=[int(s) for s in geo['slots']], box=[float(v) for v in geo['box']],
                 notes=[dict(n) for n in geo['notes']], dropped=int(geo['dropped']),
                 part=np.ascontiguousarray(geo['part'], np.int64).tobytes(),
                 material=np.ascontiguousarray(geo['material'], np.int64).tobytes())
    for key, kind, width in ARRAYS:
        value[key] = np.ascontiguousarray(geo[key], kind).tobytes()
    return made_store.encode(ENTRY, entry_name(digest), value)


def decode(digest, data):
    """The geometry an entry's bytes hold, or None where they are not a whole entry of this digest and code."""
    value = made_store.decode(ENTRY, entry_name(digest), data)
    if not isinstance(value, dict) or value.get('version') != ASSET_MODEL_VERSION:
        return None
    try:
        n = value['triangles']
        out = {key: np.frombuffer(value[key], kind).reshape(n, 3, width).copy() for key, kind, width in ARRAYS}
        out.update(part=np.frombuffer(value['part'], np.int64).copy(), material=np.frombuffer(value['material'], np.int64).copy(),
                   parts=value['parts'], slots=value['slots'], box=value['box'], triangles=n, notes=value['notes'],
                   dropped=value['dropped'])
    except (KeyError, ValueError, TypeError):
        return None
    if len(out['part']) != n or len(out['material']) != n:
        return None
    return out


def folder_of(cache, digest):
    if not isinstance(digest, str) or not DIGEST.fullmatch(digest):
        raise ValueError('%r is not an asset\'s content digest' % (digest,))
    return Path(cache) / FOLDER / digest


def cached(cache, digest, record, data, limits=None):
    """(geometry, made): the model's geometry kept under the cache for `digest`, or made from `data` and kept (the
    module's notes). `cache` None keeps nothing. A kept entry that is missing, cut off, damaged or of other code is made
    again and written over."""
    if cache is None:
        return geometry(record, data, limits), True
    where = folder_of(cache, digest)
    path = where / ENTRY
    try:
        got = decode(digest, path.read_bytes())
    except OSError:
        got = None
    if got is not None:
        try:
            os.utime(path)          # read now: prune lets go the entries read longest ago
        except OSError:
            pass
        return got, False
    geo = geometry(record, data, limits)
    _put(where, path, encode(digest, geo))
    prune(Path(cache) / FOLDER)
    return geo, True


def _put(where, path, data):
    """Written to a temporary file beside it and moved into place; a folder that can't be written costs only the next
    reader the making."""
    temp = '%s.%d.%d.tmp' % (path, os.getpid(), threading.get_ident())
    try:
        os.makedirs(where, exist_ok=True)
        with open(temp, 'wb') as f:
            f.write(data)
        os.replace(temp, path)
        return True
    except OSError:
        try:
            os.remove(temp)
        except OSError:
            pass
        return False


def prune(where, cap=CAP):
    """The digests' folders read longest ago removed while the cache's assets come to more than `cap` bytes, down to
    cap * 3/4; a temporary file older than STALE_TEMP removed. Returns the bytes removed. A folder another process
    holds is left."""
    now, folders, total, removed = time.time(), [], 0, 0
    try:
        listing = [p for p in Path(where).iterdir() if p.is_dir() and DIGEST.fullmatch(p.name)]
    except OSError:
        return 0
    for folder in listing:
        size, stamp = 0, 0.0
        try:
            for f in folder.iterdir():
                st = f.stat()
                if f.name.endswith('.tmp'):
                    if now - st.st_mtime > STALE_TEMP:
                        try:
                            f.unlink()
                        except OSError:
                            pass
                    continue
                size += st.st_size
                stamp = max(stamp, st.st_mtime)
        except OSError:
            continue
        folders.append((stamp, folder, size))
        total += size
    if total <= cap:
        return 0
    for _, folder, size in sorted(folders):
        if total <= cap * 3 // 4:
            break
        try:
            shutil.rmtree(folder)
        except OSError:
            continue
        total -= size
        removed += size
    return removed
