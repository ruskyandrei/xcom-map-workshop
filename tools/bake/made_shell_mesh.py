"""A made shape's part of kind 'mesh': a model made outside the game (model_file.py: a .glb, as Blender exports one),
drawn as it is. A proof of concept (research/experiments/EXP-146-a-blender-model-in-the-game.md).

  model     the model's id: its file is <models>/<id>/model.glb (folder())
  hash      the first 16 hex digits of the file's SHA-256: the shape's numbers then change with the file, so nothing
            kept of an older file (made_shell's and made_store's keys are the numbers) is given for a new one
  scale     its size (left out, 1: 64 units a metre, a tile 1.5 m)
  skin      the skin its triangles take (left out, 0)

The part's frame is the model's own in the game's (model_file.to_game), its `at` and `turn` the part's as any
other's. The texture coordinates are the model's own. Its lightmap has a chart for each island of the model's
unwrap (model_file.islands), laid at its own size in the world: a baked texture set is unwrapped without overlaps,
and an island's size in the texture says nothing of its size on the model.

Its collision, where the record gives none of its own (mode 'given'), is a convex hull round each of the model's
parts (its nodes), of at most HULL_POINTS corners.

The models' folder is the environment's ENV (a server's Builds take it from the server's own environment); with none,
no model is found and the part is refused. A setting for it belongs to the feature, not to this proof.
"""
import hashlib
import math
import os
import threading
from pathlib import Path

import numpy as np

import made_shell_profile as prof
import model_file

ENV = 'XCOM_MODELS'
FIELDS = {'model', 'hash', 'scale', 'skin'}
CUT_TRIANGLES = 2500        # a cut's triangles: made_shell shares a model too large for one mesh out by whole cuts
HULL_POINTS = 32            # a collision hull's most corners
_KEPT = {}
_LOCK = threading.Lock()


def folder():
    """The folder the models are in (the environment's ENV), or None."""
    named = os.environ.get(ENV)
    return Path(named) if named else None


def path_of(model):
    root = folder()
    return root / model / 'model.glb' if root is not None else None


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def _valid_id(model):
    return isinstance(model, str) and 0 < len(model) <= 64 and all(c.isalnum() or c in '-_' for c in model)


def check(part, skins, what):
    """A mesh part's numbers checked (made_shell_profile.ProfileError)."""
    if not _valid_id(part.get('model')):
        raise prof.ProfileError('model', "%s: its model is an id (letters, digits, - and _)" % what)
    scale = part.get('scale', 1.0)
    if not (prof._num(scale) and 0.01 <= scale <= 100):
        raise prof.ProfileError('scale', "%s: its scale is 0.01 to 100" % what)
    if 'skin' in part and not (isinstance(part['skin'], int) and not isinstance(part['skin'], bool)
                               and 0 <= part['skin'] < skins):
        raise prof.ProfileError('skin', "%s: its skin is one of the record's skins" % what)
    path = path_of(part['model'])
    if path is None or not path.is_file():
        raise prof.ProfileError('model', "%s: the model %s is not in the models' folder" % (what, part['model']))
    if not isinstance(part.get('hash'), str) or part['hash'] != _loaded(part)['hash']:
        raise prof.ProfileError('model', "%s: the model %s's file is not the one the shape was made with" % (
            what, part['model']))


def _loaded(part):
    """The part's model as it is drawn, kept by its file: dict(hash, points, normals, uvs (each (n, 3, k), in the
    part's frame at scale 1), island (n,), charts [(u0, v0, world units a texture unit, width, height)], part (n,),
    parts, area)."""
    path = path_of(part['model'])
    stat = path.stat()
    key = (str(path), stat.st_mtime_ns, stat.st_size)
    with _LOCK:
        held = _KEPT.get(key)
    if held is not None:
        return held
    try:
        model = model_file.read(path)
    except (model_file.ModelError, KeyError, IndexError, ValueError) as error:
        raise prof.ProfileError('model', 'the model %s does not read: %s' % (part['model'], error))
    game = model_file.to_game(model)
    points, normals, uvs = game['positions'], game['normals'], game['uvs']
    island, count = model_file.islands(model)
    # each island's size in the world: its triangles' area on the model over their area in the texture
    a3 = np.linalg.norm(np.cross(points[:, 1] - points[:, 0], points[:, 2] - points[:, 0]), axis=1) / 2
    e1, e2 = uvs[:, 1] - uvs[:, 0], uvs[:, 2] - uvs[:, 0]
    a2 = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / 2
    whole = math.sqrt(float(a3.sum()) / max(float(a2.sum()), 1e-12))
    s3, s2 = np.bincount(island, a3, count), np.bincount(island, a2, count)
    size = np.where(s2 > 1e-10, np.sqrt(s3 / np.maximum(s2, 1e-10)), whole)
    lo = np.full((count, 2), np.inf)
    hi = np.full((count, 2), -np.inf)
    for k in range(3):
        np.minimum.at(lo, island, uvs[:, k])
        np.maximum.at(hi, island, uvs[:, k])
    charts = [(float(lo[i, 0]), float(lo[i, 1]), float(size[i]), float((hi[i, 0] - lo[i, 0]) * size[i]),
               float((hi[i, 1] - lo[i, 1]) * size[i])) for i in range(count)]
    held = dict(hash=file_hash(path), points=points, normals=normals, uvs=uvs, island=island, charts=charts,
                part=model['part'], parts=model['parts'], area=float(a3.sum()))
    with _LOCK:
        _KEPT.clear()           # (one model kept: a build's shapes of one model come one after another)
        _KEPT[key] = held
    return held


def size(part, at):
    """What the part comes to (made_shell.limits_problem): dict(triangles, pieces, points, area)."""
    m = _loaded(part)
    scale = float(part.get('scale', 1.0))
    return dict(triangles=len(m['points']), pieces=len(m['parts']) if at['mode'] not in ('none', 'given') else 0,
                points=0, area=m['area'] * scale * scale)


def build(part, out, skins, tolerance, index):
    """The model's triangles added to `out` (made_shell.Surface) in the part's frame: a normal a corner, the model's
    own texture coordinates, a lightmap chart an island; a cut every CUT_TRIANGLES triangles, in the model's order
    (its parts one after another, as its file has them)."""
    m = _loaded(part)
    scale = float(part.get('scale', 1.0))
    slot = int(part.get('skin', 0))
    points, normals, uvs, island = m['points'] * scale, m['normals'], m['uvs'], m['island']
    made = set()
    for t in range(len(points)):
        out.cut = (index, t // CUT_TRIANGLES)
        i = int(island[t])
        u0, v0, unit, width, height = m['charts'][i]
        chart = ('mesh', index, i)
        if i not in made:
            made.add(i)
            out.chart(chart, width * scale, height * scale)
        uv = [(float(u), float(v)) for u, v in uvs[t]]
        cuv = [((u - u0) * unit * scale, (v - v0) * unit * scale) for u, v in uv]
        out._add([tuple(map(float, p)) for p in points[t]], [tuple(map(float, n)) for n in normals[t]], slot, uv,
                 chart, cuv)


def _directions(n):
    """About n directions spread evenly over the sphere (a spiral), the six axes first."""
    out = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    golden = math.pi * (3 - math.sqrt(5))
    for k in range(n - 6):
        z = 1 - 2 * (k + 0.5) / (n - 6)
        r = math.sqrt(max(0.0, 1 - z * z))
        out.append((r * math.cos(golden * k), r * math.sin(golden * k), z))
    return np.array(out, np.float64)


def collision(part):
    """The part's collision as convex pieces' corners [[(x, y, z)]], in the part's frame: for each of the model's
    parts, the corners farthest out in HULL_POINTS directions (a hull inside the part's own, touching it there)."""
    m = _loaded(part)
    scale = float(part.get('scale', 1.0))
    directions = _directions(HULL_POINTS)
    out = []
    for k in range(len(m['parts'])):
        pts = (m['points'][m['part'] == k] * scale).reshape(-1, 3)
        if len(pts) < 4:
            continue
        picked = np.unique(np.argmax(pts @ directions.T, axis=0))
        corners = np.unique(np.round(pts[picked], 2), axis=0)
        if len(corners) >= 4:
            out.append([tuple(map(float, p)) for p in corners])
    return out
