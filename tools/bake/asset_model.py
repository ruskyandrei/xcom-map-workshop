"""What one of the user's models comes to, worked out from its kept files and kept in the cache (the asset library
plan, 6.2, 6.7 and 4.2's last paragraph). A model's files are its asset's (tools/viewer/asset_store.py); everything
here is derived from them, so deleting it costs only the time to make it again.

  geometry(record, data)          the model's triangles in its own frame in the game, from the .glb's bytes `data`
                                  (model_file.read, the one checked reader) and the asset's record: the file's metres
                                  (x, y, z) are (x, z, y) * 64 game units, times the asset's `size`, less its `pivot`
                                  (a point of the model in game units at size 1, so a change of size keeps it at the
                                  same point of the model). Gives dict(positions, normals, uvs (each (n, 3, k)), uv2,
                                  tangents, colors (each (n, 3, k) or None where the file has none), given (which
                                  triangles had them), part, material, parts, slots, box, triangles, notes, dropped,
                                  helpers, collision, materials (a row a slot of the record: its name, source, binding
                                  and what its conversion changes or leaves out, model_slots.notes), back (which
                                  triangles are a slot's backs: with_backs))
  with_backs(geo, sections)       the geometry with each triangle of the sections `sections` (indices into its slots)
                                  drawn again from behind: its corners turned round, its normals reversed, its
                                  tangents' sign turned (the same direction across its picture), in a part of its own
                                  ('<part> (back)'), so its light charts are its own (model_charts groups by part) and
                                  a second unwrap's coordinates, which the front's backs share, overlap no front's.
                                  The collision is the front's alone (made before). geometry gives every slot whose
                                  plan builds backs (material_bases.plan) its backs this way.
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
import model_collision
import model_detail
import model_file
import model_slots

ASSET_MODEL_VERSION = 5     # what an entry's payload holds; raised when it changes (2: helpers and collision; 3: the
                            # second texture coordinates, tangents, vertex colours and the slots' notes; 4: the detail
                            # level built; 5: the slots' bases and their backs, L1d)
FOLDER = 'assets'           # under the cache folder: <cache>/assets/<digest>/
ENTRY = 'geometry'          # (made_store's kind: at most eight letters)
CAP = 2 << 30               # the folder's most bytes (2 GiB): past it the entries read longest ago go, to CAP * 3/4
STALE_TEMP = 3600.0
SOURCES = ('asset_model.py', 'hulls.py', 'made_store.py', 'material_bases.py', 'model_collision.py', 'model_detail.py',
           'model_file.py', 'model_slots.py')
TILE, LEVEL, STOREY = 96.0, 64.0, 192.0     # a tile across, a level and a storey of three levels up, in game units
DIGEST = re.compile(r'[0-9a-f]{64}')
HERE = Path(__file__).resolve().parent
ARRAYS = (('positions', np.float64, 3), ('normals', np.float64, 3), ('uvs', np.float64, 2))
OPTIONAL = (('uv2', np.float64, 2), ('tangents', np.float64, 4), ('colors', np.float64, 4))


def geometry(record, data, limits=None):
    """The model of the asset `record` (its `size` and `pivot`) from its .glb's bytes, in the game's frame (the
    module's notes), with its collision in that frame (model_collision.make by the record's `collision`; one that
    can't be made is dict(error=...), which the Build refuses with its reason). A model_file.ModelError where the file
    is not one the reader takes."""
    model = detail_of(model_file.read(data, limits), record.get('detail'))
    size = float(record.get('size', 1.0))
    game = model_file.to_game(model, size)
    pivot = np.array(record.get('pivot', [0, 0, 0]), np.float64) * size
    positions = game['positions'] - pivot
    flat = positions.reshape(-1, 3)
    box = [float(v) for v in flat.min(0)] + [float(v) for v in flat.max(0)]
    helpers = [dict({k: v for k, v in h.items() if k != 'points'},
                    points=(np.asarray(h['points'])[:, [0, 2, 1]] * (model_file.UNITS_A_METRE * size) - pivot).tolist())
               for h in model.get('helpers') or []]
    geo = dict(positions=positions, normals=game['normals'], uvs=game['uvs'], uv2=game['uv2'], tangents=game['tangents'],
               colors=game['colors'], given={k: np.asarray(v, bool) for k, v in model['given'].items()},
               part=model['part'], material=model['material'], parts=list(model['parts']), slots=list(model['slots']),
               box=box, triangles=len(positions), notes=list(model['notes']), dropped=int(model['dropped']),
               helpers=helpers, drawn=list(model['drawn']), detail=model['detail'])
    geo['collision'] = collision(geo, record, limits)
    geo['materials'] = model_slots.rows(model, record.get('slots'))
    geo['back'] = np.zeros(len(positions), bool)
    return with_backs(geo, [k for k, row in enumerate(geo['materials']) if row.get('backs')])


def with_backs(geo, sections):
    """The geometry with the sections' backs (the module's notes); `geo` itself where there are none."""
    mats = [geo['slots'][k] for k in sections if 0 <= k < len(geo['slots'])]
    sel = np.isin(np.asarray(geo['material']), mats) if mats else np.zeros(len(geo['material']), bool)
    if not sel.any():
        return geo
    order = [0, 2, 1]
    out = dict(geo)
    for key in ('positions', 'normals', 'uvs', 'uv2', 'tangents', 'colors'):
        v = geo.get(key)
        if v is None:
            continue
        b = np.asarray(v)[sel][:, order].copy()
        if key == 'normals':
            b = -b
        elif key == 'tangents':
            b[..., 3] = -b[..., 3]
        out[key] = np.concatenate([v, b])
    parts = list(geo['parts'])
    backed = sorted({int(k) for k in np.asarray(geo['part'])[sel]})
    moved = {k: len(parts) + j for j, k in enumerate(backed)}
    out['parts'] = parts + ['%s (back)' % (parts[k] if k < len(parts) else k) for k in backed]
    out['part'] = np.concatenate([geo['part'], [moved[int(k)] for k in np.asarray(geo['part'])[sel]]]).astype(np.int64)
    out['material'] = np.concatenate([geo['material'], np.asarray(geo['material'])[sel]]).astype(np.int64)
    out['given'] = {k: np.concatenate([v, np.asarray(v)[sel]]) for k, v in (geo.get('given') or {}).items()}
    out['back'] = np.concatenate([np.asarray(geo.get('back', np.zeros(len(geo['material']), bool)), bool),
                                  np.ones(int(sel.sum()), bool)])
    out['triangles'] = len(out['positions'])
    if geo.get('drawn') is not None:
        out['drawn'] = list(geo['drawn']) + [out['parts'][moved[k]] for k in backed
                                             if k < len(parts) and parts[k] in geo['drawn']]
    return out


PER_TRIANGLE = ('positions', 'normals', 'uvs', 'uv2', 'tangents', 'colors', 'part', 'material')


def detail_of(model, detail):
    """The model with only the triangles of its record's detail level (model_detail.chosen), its levels and what is
    said of them in `detail` (dict(levels: model_detail.groups, level, notes)) and the names of the parts it draws in
    `drawn`. A level its file doesn't name is a ModelError (detail-level)."""
    try:
        keep, drawn, notes = model_detail.chosen(model, detail)
    except ValueError as error:
        raise model_file.ModelError('detail-level', str(error), remedy='Set a level its file names, or none.') from None
    out = dict(model, drawn=drawn, detail=dict(levels=model_detail.groups(model), level=(detail or {}).get('level'),
                                               notes=notes))
    if not keep.all():
        if not keep.any():
            raise model_file.ModelError('detail-level', 'its detail level %s draws no triangle' % (detail or {}).get('level'))
        for key in PER_TRIANGLE:
            if out.get(key) is not None:
                out[key] = out[key][keep]
        out['given'] = {k: v[keep] for k, v in model['given'].items()}
        for key in ('uv2', 'tangents', 'colors'):
            if out[key] is not None and not out['given'][key].any():
                out[key] = None
    out['notes'] = list(model['notes']) + [dict(code=n['code'], message=n['words'], where='the file') for n in notes]
    return out


def collision(geo, record, limits=None):
    """The asset's collision in its own frame (model_collision.make by its record's `collision`), or dict(mode, cell,
    error={code, message, limit, found}) where it can't be made."""
    asked = dict(record.get('collision') or {})
    asked.setdefault('mode', 'hulls')
    asked.setdefault('cell', model_collision.CELL)
    if asked['mode'] == 'own':
        # (the user's boxes are kept in the model's own frame, so they stay on it when its size or pivot changes)
        asked['boxes'] = model_collision.own_boxes(asked.get('boxes') or [], record.get('size', 1.0),
                                                   record.get('pivot', [0, 0, 0]))
    try:
        return model_collision.make(geo, asked, limits and {k: v for k, v in limits.items() if k in model_collision.LIMITS})
    except model_collision.CollisionError as error:
        return dict(mode=asked['mode'], cell=float(asked['cell']), pieces=[], notes=[], leaks=[], closed=[], counts={},
                    error=dict(code=error.code, message=str(error), **error.numbers))


def facts(geo):
    """Its box (x0, y0, z0, x1, y1, z1, game units), its size in units, tiles (96 across), levels (64 up) and storeys
    (three levels), its triangles, parts and slots."""
    box = geo['box']
    size = [box[3] - box[0], box[4] - box[1], box[5] - box[2]]
    return dict(box=[round(v, 3) for v in box], size=[round(v, 3) for v in size],
                tiles=[round(size[0] / TILE, 2), round(size[1] / TILE, 2)], levels=round(size[2] / LEVEL, 2),
                storeys=round(size[2] / STOREY, 2), triangles=geo['triangles'], parts=len(geo['parts']),
                slots=len(geo['slots']), dropped=geo['dropped'], collision=collision_facts(geo.get('collision')),
                detail=geo.get('detail'))


def collision_facts(made):
    """What a report says of a model's collision (make's): its mode and cell, its pieces by kind, its leaks and closed
    spaces with their boxes, its notes, and why it has none where it can't be made."""
    if not made:
        return None
    out = dict(mode=made['mode'], pieces=len(made['pieces']),
               boxes=sum(1 for p in made['pieces'] if p['kind'] == 'box'),
               hulls=sum(1 for p in made['pieces'] if p['kind'] == 'hull'),
               leaks=[dict(r) for r in made.get('leaks') or []], closed=[dict(r) for r in made.get('closed') or []],
               notes=[dict(n) for n in made.get('notes') or []])
    if made['mode'] == 'boxes':
        out['cell'] = made['cell']
    if made['mode'] == 'own':
        out['given'] = len(made.get('boxes') or [])
    if made.get('error'):
        out['error'] = dict(made['error'])
    return out


def limit_table(record, model, file_bytes):
    """{limit: dict(found, limit, within)} for each of the import's limits (model_file.LIMITS): the model's triangles
    and slots, its pictures' longest side, its file's bytes, its collision helpers."""
    side = max([max(i['width'], i['height']) for i in model['images']] or [0])
    found = dict(triangles=len(model['positions']) + int(model['dropped']), slots=len(model['slots']), picture=side,
                 bytes=file_bytes, helpers=len(model.get('helpers') or []))
    return {k: dict(found=found[k], limit=model_file.LIMITS[k], within=found[k] <= model_file.LIMITS[k])
            for k in ('triangles', 'slots', 'picture', 'bytes', 'helpers')}


# ---------------------------------------------------------------- the derived cache

def entry_name(digest):
    # (the bases' table as it stands: a slot's base and backs follow what is offered, material_bases.state)
    import material_bases
    return hashlib.sha256(made_store.code_digest(HERE, SOURCES) + b'\0asset geometry %d\0' % ASSET_MODEL_VERSION
                          + digest.encode('ascii') + b'\0' + material_bases.state().encode('ascii')).digest()


def encode(digest, geo):
    value = dict(version=ASSET_MODEL_VERSION, triangles=int(geo['triangles']), parts=list(geo['parts']),
                 slots=[int(s) for s in geo['slots']], box=[float(v) for v in geo['box']],
                 notes=[dict(n) for n in geo['notes']], dropped=int(geo['dropped']),
                 part=np.ascontiguousarray(geo['part'], np.int64).tobytes(),
                 material=np.ascontiguousarray(geo['material'], np.int64).tobytes(),
                 helpers=_plain(geo.get('helpers') or []), collision=_plain(geo.get('collision')),
                 materials=_plain(geo.get('materials') or []), drawn=list(geo.get('drawn') or geo['parts']),
                 detail=_plain(geo.get('detail')),
                 given={k: np.ascontiguousarray(v, np.bool_).tobytes() for k, v in (geo.get('given') or {}).items()},
                 back=np.ascontiguousarray(geo.get('back', np.zeros(int(geo['triangles']), bool)), np.bool_).tobytes())
    for key, kind, width in ARRAYS:
        value[key] = np.ascontiguousarray(geo[key], kind).tobytes()
    for key, kind, width in OPTIONAL:
        value[key] = None if geo.get(key) is None else np.ascontiguousarray(geo[key], kind).tobytes()
    return made_store.encode(ENTRY, entry_name(digest), value)


def _plain(value):
    """A value as marshal keeps it: numpy's numbers and arrays as Python's."""
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    if isinstance(value, np.ndarray):
        return _plain(value.tolist())
    if isinstance(value, np.generic):
        return value.item()
    return value


def decode(digest, data):
    """The geometry an entry's bytes hold, or None where they are not a whole entry of this digest and code."""
    value = made_store.decode(ENTRY, entry_name(digest), data)
    if not isinstance(value, dict) or value.get('version') != ASSET_MODEL_VERSION:
        return None
    try:
        n = value['triangles']
        out = {key: np.frombuffer(value[key], kind).reshape(n, 3, width).copy() for key, kind, width in ARRAYS}
        for key, kind, width in OPTIONAL:
            out[key] = None if value[key] is None else np.frombuffer(value[key], kind).reshape(n, 3, width).copy()
        out.update(part=np.frombuffer(value['part'], np.int64).copy(), material=np.frombuffer(value['material'], np.int64).copy(),
                   parts=value['parts'], slots=value['slots'], box=value['box'], triangles=n, notes=value['notes'],
                   dropped=value['dropped'], helpers=value['helpers'], collision=value['collision'],
                   materials=value['materials'], drawn=value['drawn'], detail=value['detail'],
                   given={k: np.frombuffer(v, np.bool_).copy() for k, v in value['given'].items()},
                   back=np.frombuffer(value['back'], np.bool_).copy())
    except (KeyError, ValueError, TypeError):
        return None
    if len(out['part']) != n or len(out['material']) != n or len(out['back']) != n:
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
