"""Where a breaking model's wreck stands against it (the asset library plan, 32.3 and section 40's answer 5; stage B1):
the model's own offset to its wreck (`breaks.wreckOffset` of its asset's record: a move, a turn about the up axis and
a size factor, applied to the wreck pivot on pivot, before the placement's signed scale), so lining a wreck up for one
model moves it for no other. The Build (model_breaks.wreck_mesh), the tile forecast (model_tiles.wreck_forecast), the
weight and the page take the wreck's geometry from here, one rule for all.

    offset_of(record_breaks)        the offset as the Build takes it: {move: [x, y, z], turn: degrees, size: factor},
                                    or None for none (pivot on pivot, unturned, its own size)
    offset_digest(digest, offset)   the wreck's content digest with its offset: `digest` itself where there is none (a
                                    wreck of no offset is the variant it was), else a SHA-256 of both, what its mesh's
                                    variant key and name are made from
    placed(geo, offset, record)     the wreck's geometry (asset_model.geometry's) moved, turned and sized by `offset`,
                                    its box anew and its collision made anew in that frame by its record's mode
                                    (model_collision.make; its own boxes, mode own, taken along by the offset:
                                    model_collision.moved_boxes), or `geo` itself for none
"""
import copy
import hashlib
import json
import math

import numpy as np

KEYS = ('move', 'turn', 'size')


def offset_of(breaks):
    """The offset of a record's `breaks` (the module's notes), or None."""
    given = (breaks or {}).get('wreckOffset') if isinstance(breaks, dict) else None
    if not isinstance(given, dict):
        return None
    move = [float(v) for v in given.get('move') or (0.0, 0.0, 0.0)]
    turn = float(given.get('turn', 0.0))
    size = float(given.get('size', 1.0))
    if not any(abs(v) > 1e-9 for v in move) and abs(turn) < 1e-9 and abs(size - 1.0) < 1e-9:
        return None
    return dict(move=move, turn=turn, size=size)


def canonical(offset):
    return json.dumps([[round(v, 4) for v in offset['move']], round(offset['turn'], 4), round(offset['size'], 6)],
                      separators=(',', ':'))


def offset_digest(digest, offset):
    if not offset:
        return digest
    return hashlib.sha256(('xcom-map-workshop wreck offset 1\0%s\0%s' % (digest, canonical(offset))).encode()).hexdigest()


def _turn(offset):
    a = math.radians(offset['turn'])
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def placed(geo, offset, record):
    """The wreck's geometry under its offset (the module's notes)."""
    if not offset:
        return geo
    import made_model
    r = _turn(offset)
    size = float(offset['size'])
    move = np.asarray(offset['move'], np.float64)
    out = dict(geo)
    out['positions'] = np.asarray(geo['positions'], np.float64) * size @ r.T + move
    out['normals'] = np.asarray(geo['normals'], np.float64) @ r.T
    if geo.get('tangents') is not None:
        t = np.asarray(geo['tangents'], np.float64)
        out['tangents'] = np.concatenate([t[..., :3] @ r.T, t[..., 3:]], axis=-1)
    flat = out['positions'].reshape(-1, 3)
    out['box'] = [float(v) for v in flat.min(0)] + [float(v) for v in flat.max(0)] if len(flat) else list(geo['box'])
    helpers = []
    for h in geo.get('helpers') or []:
        h = copy.deepcopy(h)
        if h.get('points') is not None:
            h['points'] = (np.asarray(h['points'], np.float64) * size @ r.T + move).tolist()
        helpers.append(h)
    out['helpers'] = helpers
    had = out.pop('collision', None) or {}
    coll = record.get('collision') or {}
    if coll.get('mode') == 'own':
        # (the wreck's own boxes, in its asset's frame as its geometry made them, taken along by the offset)
        import model_collision
        out['collision'] = model_collision.make(out, dict(mode='own', cell=coll.get('cell', model_collision.CELL),
                                                          boxes=model_collision.moved_boxes(had.get('boxes') or [], offset)))
        return out
    out['collision'] = made_model.made_collision(out, coll.get('mode', 'hulls'), coll.get('cell'))
    return out


__all__ = ['KEYS', 'canonical', 'offset_digest', 'offset_of', 'placed']
