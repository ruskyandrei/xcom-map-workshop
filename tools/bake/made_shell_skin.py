"""A made shape's skins once its faces are made (made shells plan, section 5): the box mapping, the paint by slope, and
the paint catalogue read.

- **Box mapping** (a skin's map mode 'box'): each face's texture laid from the direction it faces most, in the
  record's frame: from above (x, y, as a flat map, by the skin's origin, turn and repeat) for a face turned more up or
  down than aside, else from the side it faces (u along the level, v down, unmirrored seen from outside). For a cliff,
  a rock or a rough face, where a mapping from above would smear the texture down every steep face. A rough part's
  triangles are laid by the facing their face had before the rough (`mapNormal`, made_shell_rough.py), so one face
  keeps one side: laid each by its own, a rough steep face read as a checker of square blocks (S8's high ground).
- **Paint by slope** (a skin's `paint`): the colour a corner takes, between the skin's level colour and its steep one
  by how steep the shape is at that point (its faces' mean normal there, by area, over every face of that skin, so
  faces that share a point share its colour): level under `from` degrees, steep past `to`, smoothly between; the
  border uneven by a seeded pattern (`wobble` degrees either way at a `grain`, made_shell_rough's value noise); and
  `edge`: the last ring painted to the ground it meets, a corner at or under its `z` (the record's frame) taking its
  `colour`, blended back to the slope's colour over `blend` units up. Painting is the ground role's way to mix a
  ground material's layers (made shells plan, section 5): which colour brings which layer is the material instance's
  matter, read from the paint catalogue (tools/bake/looks/paint.json, audit A8) by layer_colour.

  paint  {level, steep: 8 hex digits each (the mesh's byte order, B G R A, as a skin's `colour`), from (10), to (45),
          seed (0), wobble (8), grain (64), edge?: {colour, z, blend (12)}}

A skin with no paint keeps its one colour (`colour`, else white): the fallback the plan names, said by the making
tools (tools/shapes/land.py paint) each time it is taken."""
import json
from pathlib import Path

import numpy as np

import made_shell_plate
import made_shell_profile as prof
import made_shell_rough

CATALOGUE = Path(__file__).resolve().parent / 'looks' / 'paint.json'
PAINT_FIELDS = {'level', 'steep', 'from', 'to', 'seed', 'wobble', 'grain', 'edge'}
DEFAULTS = {'from': 10.0, 'to': 45.0, 'seed': 0, 'wobble': 8.0, 'grain': 64.0}


def _hex8(v):
    return isinstance(v, str) and len(v) == 8 and all(ch in '0123456789abcdefABCDEF' for ch in v)


def check_paint(paint, k):
    """A skin's paint checked: a reason (words) for numbers it can't take, else None."""
    if not isinstance(paint, dict) or set(paint) - PAINT_FIELDS:
        return "skin %d's paint is {level, steep, from, to, seed, wobble, grain, edge}" % k
    if not (_hex8(paint.get('level')) and _hex8(paint.get('steep'))):
        return "skin %d's paint has a level and a steep colour, 8 hex digits each" % k
    lo, hi = paint.get('from', DEFAULTS['from']), paint.get('to', DEFAULTS['to'])
    if not (prof._num(lo) and prof._num(hi) and 0 <= lo < hi <= 180):
        return "skin %d's paint goes from a slope to a steeper one, 0 to 180 degrees" % k
    seed = paint.get('seed', 0)
    if not (isinstance(seed, int) and not isinstance(seed, bool) and 0 <= seed < made_shell_rough.SEEDS):
        return "skin %d's paint seed is a whole number, 0 to %d" % (k, made_shell_rough.SEEDS - 1)
    if not (prof._num(paint.get('wobble', 0)) and 0 <= paint.get('wobble', 0) <= 90):
        return "skin %d's paint wobble is 0 to 90 degrees" % k
    if not (prof._num(paint.get('grain', 64)) and 4 <= paint.get('grain', 64) <= 4096):
        return "skin %d's paint grain is 4 to 4,096 units" % k
    edge = paint.get('edge')
    if edge is not None:
        if not (isinstance(edge, dict) and not set(edge) - {'colour', 'z', 'blend'} and _hex8(edge.get('colour'))
                and prof._num(edge.get('z')) and prof._num(edge.get('blend', 12)) and 0 <= edge.get('blend', 12) <= 1024):
            return "skin %d's paint edge is {colour (8 hex digits), z, blend (0 to 1,024)}" % k
    return None


# ---------------------------------------------------------------------------------------------------- box mapping
def box_uv(skin, point, normal):
    """A corner's texture coordinates in box mapping: from the direction the face (`normal`) faces most."""
    m = skin.get('map') or {}
    r = m.get('repeat', 256.0)
    ru, rv = (float(r), float(r)) if isinstance(r, (int, float)) else (float(r[0]), float(r[1]))
    off = m.get('offset', [0.0, 0.0])
    x, y, z = point
    nx, ny, nz = normal
    if abs(nz) >= max(abs(nx), abs(ny)):
        return made_shell_plate._flat_uv(skin, x, y, below=nz < 0)
    if abs(nx) >= abs(ny):
        u = y if nx > 0 else -y
    else:
        u = -x if ny > 0 else x
    return (u / ru + float(off[0]), -z / rv + float(off[1]))


def _key(p):
    return (round(p[0], 3), round(p[1], 3), round(p[2], 3))


def apply(faces, shell):
    """The skins' box mapping and paint laid on `faces` (made_mesh.Faces, every part's, in the record's frame)."""
    skins = shell['skins']
    boxed = {k for k, s in enumerate(skins) if (s.get('map') or {}).get('mode') == 'box'}
    painted = {k: s['paint'] for k, s in enumerate(skins) if s.get('paint')}
    if boxed:
        for poly in faces.polys:
            if poly['slot'] in boxed:
                facing = poly.get('mapNormal', poly['normal'])
                poly['uv0'] = [box_uv(skins[poly['slot']], p, facing) for p in poly['points']]
    for slot, paint in painted.items():
        _paint(faces, slot, paint)


def _paint(faces, slot, paint):
    polys = [p for p in faces.polys if p['slot'] == slot]
    if not polys:
        return
    sums = {}
    for poly in polys:
        pts = poly['points']
        a = _area_normal(pts)
        n = poly['normal']
        if not any(a):
            a = (n[0] * 1e-9, n[1] * 1e-9, n[2] * 1e-9)
        elif a[0] * n[0] + a[1] * n[1] + a[2] * n[2] < 0:
            # (a face whose corners go round the other way from the way it faces: made_shell.Surface keeps its facing
            # in its normal, which the mesh is wound by)
            a = (-a[0], -a[1], -a[2])
        for p in pts:
            k = _key(p)
            s = sums.setdefault(k, [0.0, 0.0, 0.0, p])
            s[0] += a[0]
            s[1] += a[1]
            s[2] += a[2]
    keys = list(sums)
    pts = np.array([sums[k][3] for k in keys], np.float64).reshape(-1, 3)
    normal = np.array([sums[k][:3] for k in keys], np.float64).reshape(-1, 3)
    normal /= np.maximum(np.linalg.norm(normal, axis=1), 1e-12)[:, None]
    slope = np.degrees(np.arccos(np.clip(normal[:, 2], -1.0, 1.0)))
    wobble = float(paint.get('wobble', DEFAULTS['wobble']))
    if wobble:
        key = made_shell_rough.layer_key(int(paint.get('seed', DEFAULTS['seed'])), 7)
        slope = slope + wobble * made_shell_rough.noise(pts, float(paint.get('grain', DEFAULTS['grain'])), key)
    lo, hi = float(paint.get('from', DEFAULTS['from'])), float(paint.get('to', DEFAULTS['to']))
    t = np.clip((slope - lo) / (hi - lo), 0.0, 1.0)
    t = t * t * (3.0 - 2.0 * t)
    level = np.frombuffer(bytes.fromhex(paint['level']), np.uint8).astype(np.float64)
    steep = np.frombuffer(bytes.fromhex(paint['steep']), np.uint8).astype(np.float64)
    colour = level[None, :] + (steep - level)[None, :] * t[:, None]
    edge = paint.get('edge')
    if edge:
        ring = np.frombuffer(bytes.fromhex(edge['colour']), np.uint8).astype(np.float64)
        blend = float(edge.get('blend', 12.0))
        above = pts[:, 2] - float(edge['z'])
        w = np.ones(len(pts)) if blend <= 0 else np.clip(above / blend, 0.0, 1.0)
        w = np.where(above <= 0, 0.0, w)
        colour = ring[None, :] + (colour - ring[None, :]) * w[:, None]
    out = {k: bytes(int(round(v)) for v in np.clip(c, 0, 255)) for k, c in zip(keys, colour)}
    for poly in polys:
        poly['colours'] = [out[_key(p)] for p in poly['points']]


def _area_normal(pts):
    n = [0.0, 0.0, 0.0]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        n[0] += (a[1] - b[1]) * (a[2] + b[2])
        n[1] += (a[2] - b[2]) * (a[0] + b[0])
        n[2] += (a[0] - b[0]) * (a[1] + b[1])
    return tuple(v / 2 for v in n)


# ---------------------------------------------------------------------------------------------------- the catalogue
_CATALOGUE = None


def catalogue():
    """The paint catalogue: {material path in lower case: its record} (audit A8's)."""
    global _CATALOGUE
    if _CATALOGUE is None:
        data = json.loads(CATALOGUE.read_text(encoding='utf-8'))
        _CATALOGUE = {r['material'].lower(): r for r in data['instances']}
    return _CATALOGUE


def recipe(material):
    """The catalogue's record of a material instance (its path, any case), or None."""
    return catalogue().get(str(material or '').lower())


def painted(material):
    """Whether the catalogue says this instance mixes its layers by the painted vertex colour."""
    r = recipe(material)
    return bool(r) and r.get('mix') == 'vertex colour'


CHANNELS = dict(B=0, G=1, R=2, A=3)       # a colour's bytes are B G R A


def layer_colour(record, layer):
    """The colour (8 hex digits, B G R A) that brings one layer of an instance that mixes by painted colour: the
    channel that brings it full and the channels of every layer over it empty (the base layer: all of them empty);
    channels no layer reads stay full. ValueError for a layer it does not draw."""
    names = [l['layer'] for l in record['layers']]
    if layer not in names:
        raise ValueError('%s draws no layer %s (it draws %s)' % (record['material'], layer, ', '.join(names)))
    at = names.index(layer)
    c = [255, 255, 255, 255]
    for k, l in enumerate(record['layers']):
        for ch in l.get('channels') or []:
            if k == at:
                c[CHANNELS[ch]] = 255
            elif k > at:
                c[CHANNELS[ch]] = 0         # (a layer over the one wanted: kept out)
    return bytes(c).hex()


def paint_notes(shell):
    """Lines on a shape's paint against the catalogue: a painted skin whose material does not mix by painted colour
    (the paint shows nothing), and a skin of the ground role whose material does but has no paint (drawn in its one
    colour: the fallback). The catalogue is read only for a painted skin or a shape of the ground role: an unpainted
    structure skin has no note either way."""
    out = []
    for k, s in enumerate(shell.get('skins') or []):
        if not s.get('paint') and shell.get('role') != 'ground':
            continue
        material = (s.get('look') or {}).get('material')
        r = recipe(material)
        if s.get('paint') and r is not None and r.get('mix') != 'vertex colour':
            out.append(('shell-paint', "skin %d is painted by slope, but its material %s mixes nothing by painted "
                        'colour (%s): the paint shows nothing' % (k, material, r.get('mix'))))
        elif not s.get('paint') and r is not None and r.get('mix') == 'vertex colour' and shell.get('role') == 'ground':
            out.append(('shell-paint', "skin %d's material %s mixes its layers by painted colour, and the skin has no "
                        'paint: it is drawn in its one colour, the same on what is level and what is steep' % (k, material)))
    return out


def to_colour(hex8):
    """8 hex digits (B G R A) as (r, g, b, a), 0 to 1."""
    b, g, r, a = bytes.fromhex(hex8)
    return (r / 255, g / 255, b / 255, a / 255)


def from_channels(r=1.0, g=1.0, b=1.0, a=1.0):
    """(r, g, b, a), 0 to 1, as 8 hex digits in the mesh's byte order (B G R A)."""
    return bytes(int(round(min(max(v, 0.0), 1.0) * 255)) for v in (b, g, r, a)).hex()

