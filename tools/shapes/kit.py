"""The game's kit pieces read as shapes, for an agent that makes shells: the kit tools of the made shells plan,
section 7.2 (its `heights` and `land` are kit_land.py's; a family's numbers are kit_family.py's, the band catalogue
bands.py's).

A piece is a mesh placed by its actor's frame (Piece): its vertices in the mesh's own frame (game axes: x, y, z up),
each triangle's slot and the material that slot draws (the component's Materials, else the section's own), the
texture channel 0 at each vertex, and the actor's local-to-world matrix. It is read from the install's map
(read_install: gen_mesh.read, byte-exact) or from the viewer cache's export (read_cache: scene.json and the mesh's
glb), or made from numbers (Piece, piece_from_decoded, piece_from_glb), which is what the tests do.

  section(piece, plane, frame)   the piece cut by a plane: the cut's polylines ordered into chains, each segment with
                                 the slot and material of the triangle it crosses and the texture coordinates (UV0)
                                 at both its ends, its points in the frame the plane was given in and in the other
                                 frame, and each chain cut into stretches (a run of one slot with no jump in its UVs)
  outline(piece, height, frame)  the same for the level plane at that height: the piece's plan there
  edges(piece, frame, neighbours)  its open edges as loops: each one's plane, size, the way the surface goes on past
                                 it, its section (an end's profile), its runs between corners, the piece cut square
                                 to it (the profile a part carried on along it takes), and which neighbour, or which
                                 of the piece's own other faces, closes it
  sockets(pieces)                which open edges of these pieces fit which (the same shape and length, laid on each
                                 other rigidly), and whether they are joined as they stand
  density(piece)                 texels a unit of each slot's surfaces (its texture's size from material_info), the
                                 world units a repeat spans, and its lightmap's texels a unit

A segment is oriented so that the face it crosses looks to its right, seen from the plane normal's side: a solid's
cut is a loop running counter-clockwise about the normal, its inside on the left (UE3's front faces: cross(c - a,
b - a) points out). A mirrored piece (a negative scale) keeps this in the world frame, its triangles turned over
there as the game draws them. Where a piece's faces are not wound alike, the chains are joined end to end anyway and
the chain says it is not consistent. Points closer than `weld` are one point (a speck of a segment within it, where
a corner barely crosses the plane, is dropped); consecutive segments of one stretch
that lie on one line with their UVs on one line are one segment. Triangles lying in the plane cut nothing and are
counted (`inPlane`): cut a little off a flat top to see its edge.

A plane is written `x=<value>`, `y=<value>` or `z=<value>` (`mid` for the middle of the piece's box in that frame),
or `<px>,<py>,<pz>:<nx>,<ny>,<nz>` (a point on it and its normal). Its flat axes (each point's `flat` pair) are
(y, z) for x=, (x, z) for y=, (x, y) for z=, and for a free plane two axes square to the normal (the first level).

  python -B tools/shapes/kit.py section <map> <actor> <plane> [--frame piece|world] [--cache] [--shots <folder>]
  python -B tools/shapes/kit.py outline <map> <actor> <height> [--frame world|piece] [--cache] [--shots <folder>]
  python -B tools/shapes/kit.py edges <map> <actor> [--frame world|piece] [--reach 600] [--near 6] [--least 0]
  python -B tools/shapes/kit.py sockets <map> <actor> <actor> ... [--tolerance 2] [--least 24]
  python -B tools/shapes/kit.py density <map> <actor>
  python -B tools/shapes/kit.py kit <map> <building or x0,y0,z0,x1,y1,z1> [--detail 128]     (kit_family.py)
  python -B tools/shapes/kit.py bands <material> [--texture] [--shots <folder>]             (bands.py's catalogue)

prints the result as JSON (--out <file> writes it there) and, with --shots, draws it into that folder. Section and
outline draw <map>-<actor>-<what>-<plane>.png: the chains on the plane's flat axes, a stretch in its slot's colour, a
grid of tiles (96; storeys of 64 up an upright plane), each chain's start marked with its direction. Edges draw the
piece from above and from its side with each loop's runs numbered (draw_edges), kit the family's plan, bands the
bands on the material's texture (--texture) or on a plain square. The map is the install's (the settings' game
folder) unless --cache reads the cache's newest export of it (edges then have no neighbours read; kit reads the
install only). `<actor>` is an actor's short name in the persistent level (XComDestructibleActor_16) or an export's
full name.
"""
import argparse
import json
import math
from pathlib import Path
import struct
import sys

import numpy as np

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))       # tools/paths.py
import paths  # noqa: E402

paths.use('bake', 'viewer', 'upk')

WELD = 0.01         # points closer than this (game units) are one point
EPS = 1e-9
UV_JUMP = 1e-3      # a jump in UV0 larger than this between two segments starts a new stretch
LINE = 1e-3         # a middle point within this of the line through its neighbours lies on it
AXES = {'x': (0, (1, 2)), 'y': (1, (0, 2)), 'z': (2, (0, 1))}
NAMES = 'xyz'


class Piece:
    """A mesh placed by its actor's frame. positions (n, 3) in the mesh's frame; triangles (m, 3) vertex indices,
    wound as UE3 winds front faces; slots (m,) each triangle's slot; materials {slot: name}; uv0 (n, 2); matrix the
    4 x 4 local-to-world matrix (game axes); name, mesh and source say what it is.

    What density and kit read, where known (None or empty otherwise): uv1 (n, 2) the lightmap's coordinates;
    lightmap (width, height) the texels its component's lightmap rectangle holds; textures {slot: dict(name, width,
    height)} each slot's diffuse texture; colours {slot: [r, g, b]} its mean colour (0 to 255, as stored);
    exports {slot: the material's export index in its map}."""

    def __init__(self, positions, triangles, slots=None, materials=None, uv0=None, matrix=None, name=None, mesh=None,
                 source=None, uv1=None, lightmap=None, textures=None, colours=None):
        self.positions = np.asarray(positions, float).reshape(-1, 3)
        self.triangles = np.asarray(triangles, np.int64).reshape(-1, 3)
        self.slots = np.zeros(len(self.triangles), np.int64) if slots is None else np.asarray(slots, np.int64)
        self.materials = dict(materials or {})
        self.uv0 = np.zeros((len(self.positions), 2)) if uv0 is None else np.asarray(uv0, float).reshape(-1, 2)
        self.matrix = np.eye(4) if matrix is None else np.asarray(matrix, float).reshape(4, 4)
        self.name, self.mesh, self.source = name, mesh, source
        self.uv1 = None if uv1 is None else np.asarray(uv1, float).reshape(-1, 2)
        self.lightmap = None if lightmap is None else tuple(float(v) for v in lightmap)
        self.textures = dict(textures or {})
        self.colours = dict(colours or {})
        self.exports = {}
        self.component = None
        if len(self.slots) != len(self.triangles) or len(self.uv0) != len(self.positions) or \
                (self.uv1 is not None and len(self.uv1) != len(self.positions)):
            raise ValueError('a piece whose slots or UVs do not match its triangles or vertices')

    def material(self, slot):
        return self.materials.get(int(slot))


def piece_from_decoded(m, materials=None, matrix=None, name=None):
    """A Piece of gen_mesh.read's decoded mesh `m` (LOD 0): its slots from its sections, `materials` {slot: name}
    where given (else none)."""
    lod = m['lods'][0]
    pos = np.array(lod['positions'], float).reshape(-1, 3)
    uv0 = np.array([v[2][0] for v in lod['vertices']], float) if lod['texcoords'] else np.zeros((len(pos), 2))
    uv1 = np.array([v[2][1] for v in lod['vertices']], float) if lod['texcoords'] and lod['texcoords'] > 1 else None
    tris = np.array(lod['indices'][1], np.int64).reshape(-1, 3)
    slots = np.zeros(len(tris), np.int64)
    for s in lod['sections']:
        slots[s['first'] // 3:s['first'] // 3 + s['triangles']] = s['slot']
    return Piece(pos, tris, slots, materials, uv0, matrix, name=name, uv1=uv1)


def _accessor(doc, blob, index):
    a = doc['accessors'][index]
    view = doc['bufferViews'][a['bufferView']]
    width = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]
    fmt = {5126: 'f', 5125: 'I', 5123: 'H', 5121: 'B'}[a['componentType']]
    start = view.get('byteOffset', 0) + a.get('byteOffset', 0)
    values = struct.unpack_from('<%d%s' % (a['count'] * width, fmt), blob, start)
    return np.array(values).reshape(-1, width) if width > 1 else np.array(values)


def piece_from_glb(data, materials=None, matrix=None, name=None):
    """A Piece of a viewer cache mesh file's bytes (tools/viewer/mesh.py write_glb: glTF axes x, z, y, the triangles'
    indices as UE3 saved them, each primitive one section with its materialSlot)."""
    magic, _, _ = struct.unpack_from('<III', data, 0)
    if magic != 0x46546C67:
        raise ValueError('not a glb file')
    jlen, _ = struct.unpack_from('<I4s', data, 12)
    doc = json.loads(bytes(data[20:20 + jlen]))
    blen, _ = struct.unpack_from('<I4s', data, 20 + jlen)
    blob = bytes(data[28 + jlen:28 + jlen + blen])
    prims = doc['meshes'][0]['primitives']
    attrs = prims[0]['attributes']
    pos = _accessor(doc, blob, attrs['POSITION'])[:, [0, 2, 1]]
    uv0 = _accessor(doc, blob, attrs['TEXCOORD_0']) if 'TEXCOORD_0' in attrs else np.zeros((len(pos), 2))
    tris, slots = [], []
    for prim in prims:
        t = _accessor(doc, blob, prim['indices']).reshape(-1, 3)
        tris.append(t)
        slots.append(np.full(len(t), prim.get('extras', {}).get('materialSlot', 0)))
    return Piece(pos, np.concatenate(tris) if tris else np.zeros((0, 3)), np.concatenate(slots) if slots else None,
                 materials, uv0, matrix, name=name)


# ---------------------------------------------------------------------------------------------------- planes
def parse_plane(text, bounds=None):
    """(point, normal, flat axes (2, 3), label) of a plane written as the module's notes say. `bounds` (lo, hi) is
    the box `mid` is the middle of."""
    text = text.strip()
    if '=' in text:
        axis, value = (s.strip().lower() for s in text.split('=', 1))
        if axis not in AXES:
            raise ValueError('a plane is x=, y= or z=, or a point and a normal: %r' % text)
        k, flat = AXES[axis]
        if value == 'mid':
            if bounds is None:
                raise ValueError('mid needs the piece')
            at = (float(bounds[0][k]) + float(bounds[1][k])) / 2
        else:
            at = float(value)
        point, normal = np.zeros(3), np.zeros(3)
        point[k], normal[k] = at, 1.0
        return point, normal, np.eye(3)[list(flat)], '%s=%g' % (axis, at)
    try:
        a, b = text.split(':')
        point = np.array([float(v) for v in a.split(',')])
        normal = np.array([float(v) for v in b.split(',')])
    except ValueError:
        raise ValueError('a plane is x=, y= or z=, or <px>,<py>,<pz>:<nx>,<ny>,<nz>: %r' % text) from None
    if point.shape != (3,) or normal.shape != (3,) or np.linalg.norm(normal) < EPS:
        raise ValueError('a plane needs a point of three numbers and a normal that is not zero: %r' % text)
    normal = normal / np.linalg.norm(normal)
    return point, normal, flat_axes(normal), 'p%s-n%s' % ('_'.join('%g' % v for v in point),
                                                         '_'.join('%g' % round(v, 4) for v in normal))


def flat_axes(normal):
    """Two axes square to `normal`, the first level (the up axis crossed with it) where it is not vertical, and the
    pair right-handed with it (first x second = normal)."""
    n = np.asarray(normal, float)
    first = np.cross([0.0, 0.0, 1.0], n)
    if np.linalg.norm(first) < 1e-6:
        first = np.array([1.0, 0.0, 0.0]) if n[2] > 0 else np.array([-1.0, 0.0, 0.0])
    first = first / np.linalg.norm(first)
    return np.array([first, np.cross(n, first)])


# ---------------------------------------------------------------------------------------------------- cutting
def framed(piece, frame):
    """(positions, triangles, matrix to the other frame) of the piece in `frame` ('piece' or 'world'): in the world
    the mesh is moved by its matrix, its triangles turned over where the matrix mirrors (as the game draws them)."""
    m = piece.matrix
    if frame == 'piece':
        return piece.positions, piece.triangles, m
    if frame != 'world':
        raise ValueError('a frame is piece or world, not %r' % frame)
    pos = piece.positions @ m[:3, :3].T + m[:3, 3]
    tris = piece.triangles[:, [0, 2, 1]] if np.linalg.det(m[:3, :3]) < 0 else piece.triangles
    return pos, tris, np.linalg.inv(m)


def _cut_points(pos, uv, d, i, j):
    """Where edge (i, j) crosses the plane and its UV there: worked out from the edge's ends in one order (by
    position), so that the two triangles sharing an edge give the very same point."""
    ka, kb = tuple(pos[i]) + tuple(uv[i]), tuple(pos[j]) + tuple(uv[j])
    if kb < ka:
        i, j = j, i
    t = d[i] / (d[i] - d[j])
    return pos[i] + t * (pos[j] - pos[i]), uv[i] + t * (uv[j] - uv[i])


def raw_segments(pos, tris, uv, slots, point, normal):
    """The cut's segments: [dict(a, b, uva, uvb, slot, face (its unit normal))], each oriented so that its face looks
    to its right seen from the normal's side, and the count of triangles lying in the plane."""
    d = (pos - point) @ normal
    above = d > 0
    on = np.abs(d) <= 1e-7
    in_plane = int(on[tris].all(axis=1).sum())
    n_above = above[tris].sum(axis=1)
    out = []
    for t in np.flatnonzero((n_above == 1) | (n_above == 2)):
        a, b, c = tris[t]
        found = []
        for i, j in ((a, b), (b, c), (c, a)):
            if above[i] != above[j]:
                found.append(_cut_points(pos, uv, d, i, j))
        if len(found) != 2:
            continue
        (p, pu), (q, qu) = found
        if np.linalg.norm(q - p) < EPS:
            continue
        face = np.cross(pos[c] - pos[a], pos[b] - pos[a])
        length = np.linalg.norm(face)
        if length < EPS:
            continue
        face = face / length
        if np.dot(np.cross(q - p, normal), face) < 0:
            p, q, pu, qu = q, p, qu, pu
        out.append(dict(a=p, b=q, uva=pu, uvb=qu, slot=int(slots[t]), face=face, tri=int(t)))
    return out, in_plane


def _key(p, weld):
    return tuple(int(round(v / weld)) for v in p)


def _reverse(chain):
    return [dict(s, a=s['b'], b=s['a'], uva=s['uvb'], uvb=s['uva'], ka=s['kb'], kb=s['ka']) for s in reversed(chain)]


def chains_of(segments, weld=WELD):
    """The segments ordered into chains: [dict(segments, closed, consistent)]. Each chain follows the segments'
    directions; open chains whose ends meet where no third end does are then joined, one turned round where they
    disagree (consistent False)."""
    for s in segments:
        s['ka'], s['kb'] = _key(s['a'], weld), _key(s['b'], weld)
    segments = [s for s in segments if s['ka'] != s['kb']]     # (a speck where a corner barely crosses the plane)
    tails = {}
    heads = {}
    for k, s in enumerate(segments):
        tails.setdefault(s['ka'], []).append(k)
        heads.setdefault(s['kb'], []).append(k)
    used = [False] * len(segments)

    def walk(k):
        chain = [k]
        used[k] = True
        start = segments[k]['ka']
        key = segments[k]['kb']
        while key != start:
            nxt = [m for m in tails.get(key, ()) if not used[m]]
            if not nxt:
                break
            used[nxt[0]] = True
            chain.append(nxt[0])
            key = segments[nxt[0]]['kb']
        return chain

    found = []
    for k, s in enumerate(segments):            # open chains first: a tail no segment ends at
        if not used[k] and not heads.get(s['ka']):
            found.append(walk(k))
    for k in range(len(segments)):
        if not used[k]:
            found.append(walk(k))
    chains = [dict(segments=[segments[k] for k in c], consistent=True) for c in found]
    for c in chains:
        c['closed'] = c['segments'][-1]['kb'] == c['segments'][0]['ka']
    _join(chains)
    return chains


def _join(chains):
    """Join open chains whose ends meet where exactly two chain ends do (in place)."""
    while True:
        ends = {}
        for n, c in enumerate(chains):
            if not c['closed']:
                ends.setdefault(c['segments'][0]['ka'], []).append((n, 'start'))
                ends.setdefault(c['segments'][-1]['kb'], []).append((n, 'end'))
        pair = next((v for v in ends.values() if len(v) == 2 and v[0][0] != v[1][0]), None)
        if pair is None:
            return
        (n1, e1), (n2, e2) = pair
        c1, c2 = chains[n1], chains[n2]
        s1, s2 = c1['segments'], c2['segments']
        if e1 == 'end' and e2 == 'start':
            joined, same = s1 + s2, True
        elif e1 == 'start' and e2 == 'end':
            joined, same = s2 + s1, True
        elif e1 == 'end':
            joined, same = s1 + _reverse(s2), False
        else:
            joined, same = _reverse(s1) + s2, False
        merged = dict(segments=joined, consistent=c1['consistent'] and c2['consistent'] and same,
                      closed=joined[-1]['kb'] == joined[0]['ka'])
        chains[:] = [c for n, c in enumerate(chains) if n not in (n1, n2)] + [merged]


def _breaks(segs, closed):
    """Indices k where segment k starts a new stretch: its slot differs from the one before, or its UV0 jumps."""
    out = []
    for k in range(len(segs)):
        if k == 0 and not closed:
            out.append(0)
            continue
        prev = segs[k - 1]
        if prev['slot'] != segs[k]['slot'] or np.abs(prev['uvb'] - segs[k]['uva']).max() > UV_JUMP:
            out.append(k)
    return out


def _straight(s, t):
    """Whether segments s then t of one stretch lie on one line with their UVs on one line (one segment)."""
    a, m, b = s['a'], s['b'], t['b']
    ab = b - a
    length = np.linalg.norm(ab)
    if length < EPS or np.dot(m - a, ab) <= 0 or np.dot(b - m, ab) <= 0:
        return False
    off = np.linalg.norm(np.cross(m - a, ab)) / length
    if off > LINE:
        return False
    f = np.dot(m - a, ab) / length ** 2
    return np.abs(s['uva'] + f * (t['uvb'] - s['uva']) - s['uvb']).max() <= UV_JUMP / 10


def tidy(chain):
    """A chain rotated to start where a stretch does (a closed one) and its straight runs made one segment."""
    segs = list(chain['segments'])
    closed = chain['closed']
    if closed:
        b = _breaks(segs, True)
        if b:
            segs = segs[b[0]:] + segs[:b[0]]
    def one(s, t):
        return s['slot'] == t['slot'] and np.abs(s['uvb'] - t['uva']).max() <= UV_JUMP and _straight(s, t)
    merged = [segs[0]] if segs else []
    for s in segs[1:]:
        if one(merged[-1], s):
            merged[-1] = dict(merged[-1], b=s['b'], uvb=s['uvb'], kb=s.get('kb'))
        else:
            merged.append(s)
    if closed and len(merged) > 2 and one(merged[-1], merged[0]):      # (a straight run across the loop's start)
        merged[0] = dict(merged[-1], b=merged[0]['b'], uvb=merged[0]['uvb'], kb=merged[0].get('kb'))
        merged.pop()
    return dict(chain, segments=merged)


def _r(v, n=3):
    return [round(float(x), n) for x in v]


def describe(chain, axes, other, materials):
    """A chain as the result gives it (see section)."""
    segs = chain['segments']
    closed = chain['closed']
    pts = [s['a'] for s in segs] + ([] if closed else [segs[-1]['b']])
    pts = np.array(pts)
    o = pts @ other[:3, :3].T + other[:3, 3]
    lengths = [float(np.linalg.norm(s['b'] - s['a'])) for s in segs]
    stretches = []
    b = _breaks(segs, closed) or [0]
    for n, k0 in enumerate(b):
        k1 = b[n + 1] if n + 1 < len(b) else len(segs)
        run = segs[k0:k1]
        uvs = np.array([s['uva'] for s in run] + [run[-1]['uvb']])
        length = sum(lengths[k0:k1])
        slot = run[0]['slot']
        stretches.append(dict(
            slot=slot, material=materials.get(slot), segments=[k0, k1],
            points=[k0, k1 if not closed or k1 < len(segs) else 0], length=round(length, 3), uvStart=_r(uvs[0], 4), uvEnd=_r(uvs[-1], 4),
            u=[round(float(uvs[:, 0].min()), 4), round(float(uvs[:, 0].max()), 4)],
            v=[round(float(uvs[:, 1].min()), 4), round(float(uvs[:, 1].max()), 4)],
            vPerUnit=round(float((uvs[-1][1] - uvs[0][1]) / length), 6) if length > EPS else None,
            uPerUnit=round(float((uvs[-1][0] - uvs[0][0]) / length), 6) if length > EPS else None))
    return dict(
        closed=bool(closed), consistent=bool(chain['consistent']), length=round(sum(lengths), 3),
        points=[_r(p) for p in pts], other=[_r(p) for p in o], flat=[_r(axes @ p) for p in pts],
        segments=[dict(slot=s['slot'], material=materials.get(s['slot']), uv=[_r(s['uva'], 4), _r(s['uvb'], 4)],
                       length=round(lengths[k], 3), face=_r(s['face'], 3), triangle=s.get('tri'))
                  for k, s in enumerate(segs)],
        stretches=stretches)


def section(piece, plane, frame='piece', weld=WELD):
    """The piece cut by `plane` (parse_plane's text, or (point, normal[, flat axes])) given in `frame` ('piece': the
    mesh's own frame; 'world': placed by its matrix). Returns dict(plane (point, normal, axes, frame, label),
    chains, counts). Each chain: closed, consistent (its segments all wound alike), length, points (in `frame`),
    other (the same points in the other frame), flat (on the plane's flat axes), segments (slot, material, uv: UV0 at
    both ends, length, face: the unit normal of the face it crosses, in `frame`, triangle: the triangle it crosses)
    and stretches (slot, material,
    segments [first, past last], points [first, last] (for a closed chain the last may be 0, its start), length,
    uvStart, uvEnd, u and v ranges, uPerUnit and vPerUnit: the UV's change along the stretch over its length)."""
    pos, tris, other = framed(piece, frame)
    if isinstance(plane, str):
        point, normal, axes, label = parse_plane(plane, (pos.min(axis=0), pos.max(axis=0)) if len(pos) else None)
    else:
        point, normal = np.asarray(plane[0], float), np.asarray(plane[1], float)
        normal = normal / np.linalg.norm(normal)
        axes = np.asarray(plane[2], float) if len(plane) > 2 else flat_axes(normal)
        label = 'p%s-n%s' % ('_'.join('%g' % v for v in point), '_'.join('%g' % round(v, 4) for v in normal))
    segs, in_plane = raw_segments(pos, tris, piece.uv0, piece.slots, point, normal)
    chains = [tidy(c) for c in chains_of(segs, weld)] if segs else []
    chains.sort(key=lambda c: -sum(np.linalg.norm(s['b'] - s['a']) for s in c['segments']))
    out = [describe(c, axes, other, piece.materials) for c in chains]
    return dict(plane=dict(point=_r(point), normal=_r(normal, 6), axes=[_r(a, 6) for a in axes], frame=frame,
                           label=label),
                chains=out,
                counts=dict(segments=len(segs), chains=len(out), closed=sum(c['closed'] for c in out),
                            open=sum(not c['closed'] for c in out), inPlane=in_plane,
                            inconsistent=sum(not c['consistent'] for c in out)))


def outline(piece, height, frame='world', weld=WELD):
    """The piece's plan at `height` in `frame` (default the world's): its section by the level plane there, its
    flat axes x and y."""
    return section(piece, 'z=%r' % float(height), frame, weld)


# ---------------------------------------------------------------------------------------------------- open edges
EDGE_WELD = 0.05    # corners nearer than this are one when finding open edges (the audits' weld)
NEAR = 6.0          # a neighbour closes an open edge where its faces lie this near most of the edge's points
CLOSE_SHARE = 0.2   # ... at this share of its points or more
PLANAR = 0.5        # a loop is planar where no point strays further than this from its plane (or 1% of its size)
CORNER = 45.0       # a loop turning by more than this (degrees) at a point is cut into runs there
CORNER_REACH = 2.0  # ... the turn measured between points at least this far before and after it


def gradients(pos, uv, tris):
    """Each triangle's gradients of the two texture coordinates in space (the change of each a unit along the face,
    3-vectors) and its area: (gu (m, 3), gv (m, 3), area (m,)). A triangle of no area has gradients 0."""
    A, B, C = pos[tris[:, 0]], pos[tris[:, 1]], pos[tris[:, 2]]
    e1, e2 = B - A, C - A
    d1, d2 = uv[tris[:, 1]] - uv[tris[:, 0]], uv[tris[:, 2]] - uv[tris[:, 0]]
    g11, g12, g22 = (e1 * e1).sum(1), (e1 * e2).sum(1), (e2 * e2).sum(1)
    det = g11 * g22 - g12 ** 2
    ok = det > 1e-9
    det = np.where(ok, det, 1.0)
    out = []
    for k in range(2):
        al = (g22 * d1[:, k] - g12 * d2[:, k]) / det
        be = (g11 * d2[:, k] - g12 * d1[:, k]) / det
        out.append(np.where(ok[:, None], al[:, None] * e1 + be[:, None] * e2, 0.0))
    return out[0], out[1], np.where(ok, 0.5 * np.sqrt(np.maximum(det, 0)), 0.0)


def plane_fit(points):
    """The plane nearest `points` (least squares): (centre, unit normal, how far the furthest point strays)."""
    pts = np.asarray(points, float).reshape(-1, 3)
    centre = pts.mean(axis=0)
    if len(pts) < 3:
        return centre, np.array([0.0, 0.0, 1.0]), 0.0
    _, _, vt = np.linalg.svd(pts - centre)
    normal = vt[2] / np.linalg.norm(vt[2])
    return centre, normal, float(np.abs((pts - centre) @ normal).max())


def _boundary(piece, frame, weld):
    """The mesh's open edges, directed as their one triangle winds them: (positions in `frame`, the other frame's
    matrix, the triangles, [(id a, id b, vertex a, vertex b, triangle, third vertex)])."""
    pos, tris, other = framed(piece, frame)
    if not len(tris):
        return pos, other, tris, []
    ids = np.unique(np.round(pos / weld).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1)
    count = {}
    directed = []
    for t, (a, b, c) in enumerate(tris):
        for i, j, k in ((a, b, c), (b, c, a), (c, a, b)):
            ia, ib = int(ids[i]), int(ids[j])
            if ia == ib:
                continue
            key = (min(ia, ib), max(ia, ib))
            count[key] = count.get(key, 0) + 1
            directed.append((ia, ib, int(i), int(j), t, int(k)))
    return pos, other, tris, [d for d in directed if count[(min(d[0], d[1]), max(d[0], d[1]))] == 1]


def open_loops(piece, frame='piece', weld=EDGE_WELD):
    """The piece's open edges (an edge one triangle alone uses, its corners welded within `weld`) joined end to end
    into loops: [dict(closed, points (n, 3) in `frame`, segments [dict(a, b, uva, uvb, slot, face, tri, out)])], each
    segment as its triangle winds it, `out` the way the surface would go on past it (in the triangle's plane, square
    to the edge, away from the triangle)."""
    pos, _, tris, edges = _boundary(piece, frame, weld)
    starts, finishes = {}, {}
    for n, e in enumerate(edges):
        starts.setdefault(e[0], []).append(n)
        finishes.setdefault(e[1], []).append(n)
    used = [False] * len(edges)
    loops = []
    for first in range(len(edges)):
        if used[first]:
            continue
        chain, used[first] = [first], True
        while edges[chain[-1]][1] != edges[first][0]:
            nxt = [n for n in starts.get(edges[chain[-1]][1], ()) if not used[n]]
            if not nxt:
                break
            used[nxt[0]] = True
            chain.append(nxt[0])
        # an open run found from its middle: walk back from its start too
        while not edges[chain[-1]][1] == edges[chain[0]][0]:
            prev = [n for n in finishes.get(edges[chain[0]][0], ()) if not used[n]]
            if not prev:
                break
            used[prev[0]] = True
            chain.insert(0, prev[0])
        segs = []
        for n in chain:
            ia, ib, i, j, t, k = edges[n]
            a, b = pos[i], pos[j]
            ab = b - a
            w = pos[k] - a
            out = -(w - ab * (w @ ab) / max(ab @ ab, EPS))
            face = np.cross(pos[tris[t][2]] - pos[tris[t][0]], pos[tris[t][1]] - pos[tris[t][0]])
            segs.append(dict(a=a, b=b, uva=piece.uv0[i], uvb=piece.uv0[j], slot=int(piece.slots[t]), tri=t, ia=i, ib=j,
                             face=face / max(np.linalg.norm(face), EPS), out=out / max(np.linalg.norm(out), EPS)))
        closed = edges[chain[-1]][1] == edges[chain[0]][0]
        pts = np.array([s['a'] for s in segs] + ([] if closed else [segs[-1]['b']]))
        loops.append(dict(closed=bool(closed), points=pts, segments=segs))
    loops.sort(key=lambda L: -sum(np.linalg.norm(s['b'] - s['a']) for s in L['segments']))
    return loops


def _along(points, closed):
    """The distance along a line at each of its points, and its length."""
    pts = np.asarray(points, float)
    seq = np.vstack([pts, pts[:1]]) if closed else pts
    d = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(seq, axis=0), axis=1))])
    return d, float(d[-1])


def station(points, closed, at=0.5):
    """The point `at` of the way along a line (0 its start, 1 its end) and the line's direction there."""
    pts = np.asarray(points, float)
    seq = np.vstack([pts, pts[:1]]) if closed else pts
    d, total = _along(pts, closed)
    s = min(max(at, 0.0), 1.0) * total
    k = int(min(np.searchsorted(d, s, side='right') - 1, len(seq) - 2))
    k = max(k, 0)
    seg = seq[k + 1] - seq[k]
    ll = np.linalg.norm(seg)
    f = (s - d[k]) / ll if ll > EPS else 0.0
    return seq[k] + f * seg, seg / max(ll, EPS)


def _near_share(points, tris, near):
    """(share of `points` within `near` of `tris`, the middle distance)."""
    pts = np.asarray(points, float).reshape(-1, 3)
    if not len(pts) or not len(tris):
        return 0.0, None
    import geometry
    lo, hi = pts.min(axis=0) - near, pts.max(axis=0) + near
    keep = ((tris.max(axis=1) >= lo) & (tris.min(axis=1) <= hi)).all(axis=1)
    T = tris[keep]
    if not len(T):
        return 0.0, None
    d = geometry.nearest_on_triangles(pts, T)[0]
    return float((d <= near).mean()), float(np.median(d))


def own_others(piece, vertices, reach, weld=EDGE_WELD):
    """The piece's world triangles that lie further than `reach` along its surface from the vertices `vertices` (an
    open edge's): the faces that could close it though they are no part of the surface it ends (a flap tucked under,
    a fold), measured by the shortest way along its edges (Dijkstra over its corners welded within `weld`)."""
    import heapq
    pos, tris, _ = framed(piece, 'world')
    ids = np.unique(np.round(pos / weld).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1)
    where = np.zeros((ids.max() + 1, 3)) if len(ids) else np.zeros((0, 3))
    where[ids] = pos
    graph = {}
    for a, b, c in ids[tris]:
        for i, j in ((a, b), (b, c), (c, a)):
            if i != j:
                w = float(np.linalg.norm(where[i] - where[j]))
                graph.setdefault(int(i), []).append((int(j), w))
                graph.setdefault(int(j), []).append((int(i), w))
    dist = {}
    heap = [(0.0, int(ids[v])) for v in set(vertices)]
    while heap:
        d, v = heapq.heappop(heap)
        if v in dist or d > reach:
            continue
        dist[v] = d
        for u, w in graph.get(v, ()):
            if u not in dist and d + w <= reach:
                heapq.heappush(heap, (d + w, u))
    near = np.array([any(int(v) in dist for v in t) for t in ids[tris]], bool) if len(tris) else np.zeros(0, bool)
    return pos[tris][~near]


def closed_by(points, closed, piece, own, neighbours, near=NEAR, spacing=4.0):
    """Which pieces close a line of world points (an open edge): its own other faces (`own`: own_others' world
    triangles) and each of `neighbours` ([(Piece, world triangles)]) whose faces lie within `near` of a share of its
    length (CLOSE_SHARE or more, measured at points `spacing` apart): [dict(piece, mesh, own, share, middle)]."""
    pts = np.asarray(points, float)
    _, length = _along(pts, closed)
    samples = resample(pts, closed, int(min(400, max(8, math.ceil(length / spacing))))) if len(pts) > 1 else pts
    out = []
    share, middle = _near_share(samples, own, near)
    if share >= CLOSE_SHARE:
        out.append(dict(piece=piece.name, mesh=piece.mesh, own=True, share=round(share, 3), middle=round(middle, 2)))
    for n, T in neighbours:
        share, middle = _near_share(samples, T, near)
        if share >= CLOSE_SHARE:
            out.append(dict(piece=n.name, mesh=n.mesh, own=False, share=round(share, 3), middle=round(middle, 2)))
    return sorted(out, key=lambda c: -c['share'])


def edges(piece, frame='world', weld=EDGE_WELD, neighbours=(), near=NEAR, least=0.0, across=True):
    """The piece's open edges as loops (the made shells plan, 7.2): where the piece expects another. Each:
      closed, points (in `frame`), other (the same in the other frame), length, box [lo, hi];
      plane: the plane nearest it (point, normal, flat: how far its furthest point strays, planar), its normal
        turned the way the surface goes on past the edge (an end's: away from the piece);
      out: the way the surface would go on past each point (unit, in `frame`); outward: their mean;
      runs: the loop cut at its corners (runs_of: an end, a foot), each with its points, plane and way on;
      uv: UV0 at each point (the segment leaving it); segmentSlots: each segment's slot;
      size: length, width and height on the plane's flat axes;
      section: the loop itself on its plane's flat axes, as section's chains are (segments with slot, material and
        UV0, stretches): the profile of an end;
      across (with `across`, for an open run or a loop that is not planar): the piece cut square to the edge at its
        middle (the plane, and the chain that ends nearest the edge there): the profile a part carried on along the
        edge takes;
      closedBy: the pieces among `neighbours` (Pieces) whose faces lie within `near` of a share of its length
        (CLOSE_SHARE or more), and the piece's own other faces (those further than twice `near` from the edge along
        its surface: own_others): dict(piece, mesh, own, share, middle); each run its own closedBy too.
    Loops shorter than `least` are left out."""
    loops = open_loops(piece, frame, weld)
    pos, tris, other = framed(piece, frame)
    worlds = [(n, framed(n, 'world')) for n in neighbours]
    worlds = [(n, wp[wt]) for n, (wp, wt, _) in worlds]
    out = []
    for k, L in enumerate(loops):
        pts, segs = L['points'], L['segments']
        _, length = _along(pts, L['closed'])
        if length < least:
            continue
        centre, normal, flat = plane_fit(pts)
        size = float(np.linalg.norm(pts.max(axis=0) - pts.min(axis=0)))
        outs = np.array([s['out'] for s in segs])
        outward = outs.mean(axis=0)
        if np.linalg.norm(outward) > EPS:
            outward = outward / np.linalg.norm(outward)
        if normal @ outward < 0:
            normal = -normal
        planar = flat <= max(PLANAR, 0.01 * size)
        axes = flat_axes(normal)
        on = (pts - centre) @ axes.T
        chain = dict(segments=[dict(s) for s in segs], closed=L['closed'], consistent=True)
        sec = describe(tidy(chain), axes, other, piece.materials)
        # each point's way on: the mean of its segments' (an open run's ends their one segment's)
        point_out = []
        for n in range(len(pts)):
            near_segs = [segs[n]['out']] if n < len(segs) else []
            if n > 0 or L['closed']:
                near_segs.append(segs[n - 1]['out'])
            v = np.mean(near_segs, axis=0)
            point_out.append(_r(v / max(np.linalg.norm(v), EPS), 4))
        rec = dict(index=len(out), closed=L['closed'], points=[_r(p) for p in pts],
                   other=[_r(p) for p in pts @ other[:3, :3].T + other[:3, 3]], length=round(length, 3),
                   box=[_r(pts.min(axis=0)), _r(pts.max(axis=0))],
                   plane=dict(point=_r(centre), normal=_r(normal, 5), flat=round(flat, 3), planar=bool(planar),
                              axes=[_r(a, 5) for a in axes]),
                   out=point_out, outward=_r(outward, 4),
                   size=dict(length=round(length, 3), width=round(float(np.ptp(on[:, 0])), 3),
                             height=round(float(np.ptp(on[:, 1])), 3)),
                   section=sec, slots=sorted({s['slot'] for s in segs}),
                   uv=[_r(s['uva'], 5) for s in segs] + ([] if L['closed'] else [_r(segs[-1]['uvb'], 5)]),
                   segmentSlots=[s['slot'] for s in segs])
        rec['runs'] = runs_of(rec)
        if across and (not L['closed'] or not planar):
            point, direction = station(pts, L['closed'])
            cut = section(piece, (point, direction), frame, WELD)
            best = None
            for c in cut['chains']:
                ends = [np.array(c['points'][0]), np.array(c['points'][-1])]
                d = [float(np.linalg.norm(e - point)) for e in ends]
                gap = min(d) if not c['closed'] else min(float(np.linalg.norm(np.array(p) - point)) for p in c['points'])
                if best is None or gap < best[0]:
                    best = (gap, c, None if c['closed'] else ('start' if d[0] <= d[1] else 'end'))
            rec['across'] = dict(plane=cut['plane'], station=_r(point), direction=_r(direction, 5),
                                 chain=best[1] if best else None, edgeEnd=best[2] if best else None,
                                 gap=round(best[0], 3) if best else None)
        to_world = (lambda q: q) if frame == 'world' else (lambda q: q @ other[:3, :3].T + other[:3, 3])
        own_world = own_others(piece, [v for sg in segs for v in (sg['ia'], sg['ib'])], 2 * near, weld)
        rec['closedBy'] = closed_by(to_world(pts), L['closed'], piece, own_world, worlds, near)
        for run in rec['runs']:
            run['closedBy'] = closed_by(to_world(np.array(run['points'])), run['closed'], piece, own_world, worlds,
                                        near)
        out.append(rec)
    return out


def corners(points, closed, angle=CORNER, reach=CORNER_REACH):
    """The points where a line turns by more than `angle` degrees, measured between the points `reach` or more
    before and after each (so a chamfer of short segments is one corner): their indices, the sharpest of any within
    `reach` of each other kept."""
    pts = np.asarray(points, float)
    n = len(pts)
    d, total = _along(pts, closed)
    turn = np.zeros(n)
    for k in range(n):
        if not closed and (k == 0 or k == n - 1):
            continue
        j = k
        while True:
            j = j - 1
            if j < 0:
                if not closed:
                    j = 0
                    break
                j += n
            gap = (d[k] - d[j]) % total if closed else d[k] - d[j]
            if gap >= reach or j == (k + 1) % n:
                break
        i = k
        while True:
            i = i + 1
            if i >= n:
                if not closed:
                    i = n - 1
                    break
                i -= n
            gap = (d[i] - d[k]) % total if closed else d[i] - d[k]
            if gap >= reach or i == (k - 1) % n:
                break
        a, b = pts[k] - pts[j], pts[i] - pts[k]
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        if la > EPS and lb > EPS:
            turn[k] = math.degrees(math.acos(max(-1.0, min(1.0, float(a @ b) / (la * lb)))))
    found = [k for k in np.argsort(-turn) if turn[k] > angle]
    keep = []
    for k in found:
        if all(min(abs(d[k] - d[m]), total - abs(d[k] - d[m]) if closed else np.inf) >= reach for m in keep):
            keep.append(int(k))
    return sorted(keep)


def runs_of(loop, angle=CORNER):
    """An open edge's loop (edges') cut into runs at its corners: [dict(index, first, last (point numbers; a closed
    loop's last run may wrap round), closed (a loop with no corner: itself), points, out, uv (UV0 at each point),
    slots (each segment's), length, plane (point, normal turned the way the surface goes on, flat, planar),
    outward)]: an end of a vault, its foot, each a run."""
    pts = np.array(loop['points'], float)
    outs = np.array(loop['out'], float)
    uvs = loop.get('uv')
    seg_slots = loop.get('segmentSlots')
    n = len(pts)
    cuts = corners(pts, loop['closed'], angle)
    if loop['closed'] and not cuts:
        spans = [(0, n - 1, True)]
    elif loop['closed']:
        spans = [(cuts[k], cuts[(k + 1) % len(cuts)], False) for k in range(len(cuts))]
    else:
        marks = [0] + [c for c in cuts if 0 < c < n - 1] + [n - 1]
        spans = [(a, b, False) for a, b in zip(marks, marks[1:])]
    out = []
    for first, last, whole in spans:
        idx = list(range(n)) if whole else (list(range(first, last + 1)) if last > first else
                                           list(range(first, n)) + list(range(0, last + 1)))
        p = pts[idx]
        o = outs[idx]
        centre, normal, flat = plane_fit(p)
        outward = o.mean(axis=0)
        outward = outward / max(np.linalg.norm(outward), EPS)
        if normal @ outward < 0:
            normal = -normal
        size = float(np.linalg.norm(p.max(axis=0) - p.min(axis=0)))
        extra = {}
        if uvs is not None:
            extra['uv'] = [uvs[i] for i in idx]
        if seg_slots is not None:
            extra['slots'] = [seg_slots[i] for i in (idx if whole else idx[:-1])]
        out.append(dict(index=len(out), first=int(first), last=int(last), closed=bool(whole), **extra,
                        points=[_r(q) for q in p], out=[_r(q, 4) for q in o],
                        length=round(_along(p, whole)[1], 3),
                        plane=dict(point=_r(centre), normal=_r(normal, 5), flat=round(flat, 3),
                                   planar=bool(flat <= max(PLANAR, 0.01 * size))),
                        outward=_r(outward, 4), box=[_r(p.min(axis=0)), _r(p.max(axis=0))]))
    return out


def resample(points, closed, n):
    """A line's points spaced evenly along it, `n` of them (a closed line's last before its start)."""
    pts = np.asarray(points, float)
    seq = np.vstack([pts, pts[:1]]) if closed else pts
    d, total = _along(pts, closed)
    targets = np.linspace(0.0, total, n, endpoint=not closed)
    out = np.empty((n, pts.shape[1]))
    for k in range(pts.shape[1]):
        out[:, k] = np.interp(targets, d, seq[:, k])
    return out


def rigid(a, b):
    """The turn and shift that lay points `a` on points `b` best (Kabsch, no mirror): (rotation (3, 3), shift, root
    mean square distance after)."""
    ca, cb = a.mean(axis=0), b.mean(axis=0)
    h = (a - ca).T @ (b - cb)
    u, _, vt = np.linalg.svd(h)
    d = np.sign(np.linalg.det(vt.T @ u.T)) or 1.0
    r = vt.T @ np.diag([1.0, 1.0, d]) @ u.T
    moved = (a - ca) @ r.T + cb
    return r, cb - ca @ r.T, float(np.sqrt(((moved - b) ** 2).sum(axis=1).mean()))


def edge_match(a, b, samples=32):
    """How well open edge `a` (points, closed) fits edge `b`: (root mean square distance once laid on it by a turn and
    a shift, how far apart they are as they stand (the mean distance from one's points to the other's nearest, the
    larger way), which way round). Closed loops are tried from every start, both ways."""
    pa, ca = a
    pb, cb = b
    if ca != cb:
        return np.inf, np.inf, None
    A = resample(pa, ca, samples)
    B = resample(pb, cb, samples)
    best = (np.inf, None)
    for flip in (False, True):
        seq = B[::-1] if flip else B
        shifts = range(samples) if cb else (0,)
        for s in shifts:
            rms = rigid(A, np.roll(seq, -s, axis=0))[2]
            if rms < best[0] - 1e-9:
                best = (rms, 'reversed' if flip else 'same')
    # as they stand: the mean distance from each one's points to the other's nearest, the larger way
    fine_a, fine_b = resample(pa, ca, 4 * samples), resample(pb, cb, 4 * samples)
    d = np.linalg.norm(fine_a[:, None, :] - fine_b[None, :, :], axis=2)
    here = max(float(d.min(axis=1).mean()), float(d.min(axis=0).mean()))
    return best[0], here, best[1]


def sockets(pieces, tolerance=2.0, least=24.0, samples=32):
    """Which open edges of each piece fit which of another's (the made shells plan, 7.2): edges of the same shape and
    length within `tolerance` (root mean square, once laid on each other), what was made to join what. `pieces`:
    Pieces in one frame (their world). Returns dict(edges: {piece: [dict(index, closed, length, planar)]}, fits:
    [dict(a, edgeA, b, edgeB, length, rms, apart (as they stand), joined (apart within the tolerance), way)])."""
    found = {}
    for pc in pieces:
        loops = edges(pc, 'world', neighbours=(), least=least, across=False)
        found[pc.name] = [(L, np.array(L['points'])) for L in loops]
    fits = []
    names = [pc.name for pc in pieces]
    for i, na in enumerate(names):
        for nb in names[i + 1:]:
            for La, pa in found[na]:
                for Lb, pb in found[nb]:
                    if La['closed'] != Lb['closed'] or abs(La['length'] - Lb['length']) > max(4 * tolerance,
                                                                                            0.02 * La['length']):
                        continue
                    rms, here, way = edge_match((pa, La['closed']), (pb, Lb['closed']), samples)
                    if rms <= tolerance:
                        fits.append(dict(a=na, edgeA=La['index'], b=nb, edgeB=Lb['index'],
                                         length=round((La['length'] + Lb['length']) / 2, 2), rms=round(rms, 3),
                                         apart=round(here, 2), joined=bool(here <= tolerance), way=way))
    fits.sort(key=lambda f: (not f['joined'], f['rms']))
    return dict(edges={n: [dict(index=L['index'], closed=L['closed'], length=L['length'],
                                planar=L['plane']['planar']) for L, _ in v] for n, v in found.items()},
                fits=fits)


# ---------------------------------------------------------------------------------------------------- density
def _weighted(values, weights, qs=(0.1, 0.5, 0.9)):
    v = np.asarray(values, float)
    w = np.asarray(weights, float)
    ok = np.isfinite(v) & (w > 0)
    if not ok.any():
        return [None] * len(qs)
    v, w = v[ok], w[ok]
    order = np.argsort(v)
    cum = np.cumsum(w[order]) / w.sum()
    return [round(float(v[order][min(np.searchsorted(cum, q), len(v) - 1)]), 7) for q in qs]


def density(piece):
    """How many texels a unit each of the piece's surfaces has (the made shells plan, 7.2), from its triangles in the
    world: by slot, its area, its texture's size (piece.textures) and texels a unit along u and v (the tenth, middle
    and ninetieth by area; where its size is not known, repeats a unit), the world units a repeat spans; and its
    lightmap's texels a unit (piece.uv1 over piece.lightmap's rectangle), or None where it has no lightmap texture."""
    pos, tris, _ = framed(piece, 'world')
    gu, gv, area = gradients(pos, piece.uv0, tris)
    nu, nv = np.linalg.norm(gu, axis=1), np.linalg.norm(gv, axis=1)
    slots = []
    for slot in sorted(set(piece.slots.tolist())):
        sel = (piece.slots == slot) & (area > 1e-6)
        if not sel.any():
            continue
        tex = piece.textures.get(slot)
        w, h = (tex['width'], tex['height']) if tex and tex.get('width') else (None, None)
        rec = dict(slot=slot, material=piece.material(slot), area=round(float(area[sel].sum()), 1), texture=tex,
                   repeatsPerUnit=dict(u=_weighted(nu[sel], area[sel]), v=_weighted(nv[sel], area[sel])))
        mid_u, mid_v = rec['repeatsPerUnit']['u'][1], rec['repeatsPerUnit']['v'][1]
        rec['worldPerRepeat'] = dict(u=round(1 / mid_u, 2) if mid_u else None, v=round(1 / mid_v, 2) if mid_v else None)
        if w:
            rec['texelsPerUnit'] = dict(u=_weighted(nu[sel] * w, area[sel]), v=_weighted(nv[sel] * h, area[sel]))
        slots.append(rec)
    light = None
    if piece.uv1 is not None and piece.lightmap:
        gs, gt, _ = gradients(pos, piece.uv1, tris)
        ok = area > 1e-6
        per = np.sqrt(np.linalg.norm(gs, axis=1) * piece.lightmap[0] * np.linalg.norm(gt, axis=1) * piece.lightmap[1])
        light = dict(texels=[round(v, 1) for v in piece.lightmap], texelsPerUnit=_weighted(per[ok], area[ok]))
    return dict(piece=piece.name, mesh=piece.mesh, area=round(float(area.sum()), 1), slots=slots, lightmap=light)


# ---------------------------------------------------------------------------------------------------- reading
def install_map(name, folder=None):
    """The install's package of map `name` (its CookedPCConsole, from the settings, or `folder`), matched without
    regard to case."""
    if folder is None:
        import settings
        game, why = settings.game_install(settings.load_settings())
        if game is None:
            raise SystemExit(why)
        folder = settings.game_cooked(game)
    want = name.casefold() + '.upk'
    for f in Path(folder).iterdir():
        if f.name.casefold() == want:
            return f
    raise SystemExit('no map %s in the install' % name)


def _actor_index(p, actor):
    for key in (actor, 'TheWorld.PersistentLevel.' + actor):
        if key in p.by_name:
            return p.by_name[key]
    raise SystemExit('no actor %s in %s' % (actor, p.path.name))


def read_install(path, actor):
    """The Piece of `actor` in the install's package at `path` (or in a package already open, a viewer Package): its
    mesh component's mesh (gen_mesh.read), the materials its slots draw, its world matrix."""
    import gen_mesh
    import lightmap_texels
    from package import Package
    p = path if isinstance(path, Package) else Package(path)
    path = p.path
    a = _actor_index(p, actor)
    comp = p.own(a, 'StaticMeshComponent') or p.own(a, 'FracturedStaticMeshComponent') or next(
        (c for c in p.children.get(a, []) if p.cls(c) in ('StaticMeshComponent', 'FracturedStaticMeshComponent')
         and (p.effective(c, 'StaticMesh', 0) or 0) > 0), 0)
    mi = p.effective(comp, 'StaticMesh', 0) if comp else 0
    if not mi or mi < 0:
        raise SystemExit('%s draws no mesh of its map' % actor)
    m = gen_mesh.read(p, mi)
    overrides = p.refs(p.effective(comp, 'Materials')) if p.effective(comp, 'Materials') else []
    materials, exports = {}, {}
    for s in m['lods'][0]['sections']:
        ref = overrides[s['slot']] if s['slot'] < len(overrides) and overrides[s['slot']] else s['material']
        materials[s['slot']] = p.name(ref) if ref else None
        exports[s['slot']] = ref or 0
    piece = piece_from_decoded(m, materials, lightmap_texels.world_matrix(p, comp), name=p.name(a).split('.')[-1])
    piece.mesh, piece.source = p.name(mi), dict(map=Path(path).stem, read='install')
    piece.exports = exports
    piece.component = comp
    try:
        import geometry
        piece.lightmap = geometry.lightmap_size(p, comp)
    except Exception:  # noqa: BLE001  (no lighting record to read: no lightmap to measure)
        piece.lightmap = None
    return piece


_RESOLVERS = {}


def material_info(p, piece):
    """The piece's slots' diffuse textures (name, width, height) and mean colours (0 to 255, as stored), read from its
    map `p` as the viewer's exporter resolves a material (bake/albedo.py's resolver), into piece.textures and
    piece.colours; a slot it can't resolve is left out. Returns the piece."""
    import albedo
    key = id(p)
    if key not in _RESOLVERS:
        _RESOLVERS[key] = (p, albedo._Resolver(p))
    resolver = _RESOLVERS[key][1]
    for slot, index in piece.exports.items():
        if not index:
            continue
        try:
            info = resolver.materials[resolver.material(index)]
        except Exception:  # noqa: BLE001  (a material the exporter can't resolve)
            continue
        tex = info.get('diffuse')
        if tex and tex > 0:
            piece.textures[slot] = dict(name=p.name(tex), width=int(p.own(tex, 'SizeX', 0) or 0),
                                        height=int(p.own(tex, 'SizeY', 0) or 0))
            try:
                linear = albedo.texture_mean(p, tex)
                piece.colours[slot] = [int(round(255 * float(c) ** (1 / 2.2 if p.effective(tex, 'SRGB', True) else 1)))
                                       for c in linear]
            except Exception:  # noqa: BLE001  (no mip that decodes)
                pass
        elif info.get('render', {}).get('constantColor'):
            piece.colours[slot] = [int(round(255 * float(c))) for c in info['render']['constantColor'][:3]]
    return piece


def cache_generation(cache, name):
    """The newest export of map `name` in the cache folder (the generation whose scene.json is newest)."""
    folder = next((f for f in Path(cache).iterdir() if f.is_dir() and f.name.casefold() == name.casefold()), None)
    scenes = sorted(folder.glob('*/scene.json'), key=lambda f: f.stat().st_mtime) if folder else []
    if not scenes:
        raise SystemExit('no export of %s in the cache' % name)
    return scenes[-1].parent


def read_cache(folder, actor):
    """The Piece of `actor` in a cache generation folder: its object's mesh file, materials and matrix."""
    scene = json.loads((Path(folder) / 'scene.json').read_text(encoding='utf-8'))
    short = actor.split('.')[-1]
    ob = next((o for o in scene['objects'] if o.get('actor', '').split('.')[-1] == short), None)
    if ob is None or not ob.get('mesh'):
        raise SystemExit('no piece %s with a mesh in the export' % actor)
    mesh = scene['meshes'][ob['mesh']]
    names = [scene['materials'].get(str(m), {}).get('name') if m is not None else None
             for m in ob.get('materials') or []]
    gl = np.array(ob['matrix'], float).reshape(4, 4).T          # glTF: column-major, axes x, z, y
    swap = np.eye(4)[[0, 2, 1, 3]]
    piece = piece_from_glb((Path(folder) / mesh['url']).read_bytes(), dict(enumerate(names)), swap @ gl @ swap,
                           name=short)
    piece.mesh, piece.source = mesh['name'], dict(map=scene.get('name'), read='cache')
    return piece


# ---------------------------------------------------------------------------------------------------- drawing
PALETTE = [(31, 119, 180), (214, 39, 40), (44, 160, 44), (148, 103, 189), (255, 127, 14), (23, 190, 207),
           (140, 86, 75), (227, 119, 194), (127, 127, 127), (188, 189, 34)]


def draw(result, path, title='', size=900):
    """The result's chains drawn on the plane's flat axes into the PNG `path`: a stretch in its slot's colour, each
    chain's first point ringed with a stroke along its first segment, a grid in grey (tiles of 96 across; storeys of
    64 up where the second flat axis is the up axis), the slots' materials listed."""
    from PIL import Image, ImageDraw
    pts = [p for c in result['chains'] for p in c['flat']]
    img = Image.new('RGB', (size, size + 120), 'white')
    g = ImageDraw.Draw(img)
    g.text((10, 8), title or result['plane']['label'], fill='black')
    if not pts:
        g.text((10, 40), 'nothing cut', fill='black')
        img.save(path)
        return path
    arr = np.array(pts)
    lo, hi = arr.min(axis=0), arr.max(axis=0)
    span = max(float((hi - lo).max()), 1.0)
    scale = (size - 80) / span
    mid = (lo + hi) / 2

    def at(p):
        return (size / 2 + (p[0] - mid[0]) * scale, 30 + (size - 40) / 2 - (p[1] - mid[1]) * scale)
    step = 96 if span < 4000 else 960
    for k in range(int(math.floor(lo[0] / step)), int(math.ceil(hi[0] / step)) + 1):
        x = at((k * step, 0))[0]
        g.line([(x, 30), (x, size - 10)], fill=(225, 225, 225))
    upright = abs(result['plane']['axes'][1][2]) > 0.99     # the second flat axis is the up axis: storeys, not tiles
    vstep = (64 if upright else 96) * (1 if span < 4000 else 10)
    for k in range(int(math.floor(lo[1] / vstep)), int(math.ceil(hi[1] / vstep)) + 1):
        y = at((0, k * vstep))[1]
        g.line([(10, y), (size - 10, y)], fill=(235, 235, 235))
    slots = {}
    for c in result['chains']:
        flat = c['flat']
        n = len(c['segments'])
        for st in c['stretches']:
            colour = PALETTE[st['slot'] % len(PALETTE)]
            slots[st['slot']] = st['material']
            k0, k1 = st['segments']
            line = [at(flat[k % len(flat)]) for k in range(k0, k1 + 1)]
            g.line(line, fill=colour, width=3)
        for p in flat:
            x, y = at(p)
            g.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(60, 60, 60))
        if n:
            x0, y0 = at(flat[0])
            x1, y1 = at(flat[1 % len(flat)])
            g.ellipse([x0 - 6, y0 - 6, x0 + 6, y0 + 6], outline='black', width=2)
            g.line([(x0, y0), (x0 + (x1 - x0) * 0.5, y0 + (y1 - y0) * 0.5)], fill='black', width=2)
    a = result['plane']['axes']
    g.text((10, size + 5), 'flat axes: across %s, up %s; grid %g by %g; box %s to %s' % (
        _r(a[0], 3), _r(a[1], 3), step, vstep, _r(lo, 1), _r(hi, 1)), fill='black')
    for n, (slot, mat) in enumerate(sorted(slots.items())):
        g.rectangle([10, size + 25 + 18 * n, 26, size + 37 + 18 * n], fill=PALETTE[slot % len(PALETTE)])
        g.text((34, size + 25 + 18 * n), 'slot %d: %s' % (slot, mat), fill='black')
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return path


def draw_edges(piece, loops, path, title='', size=640):
    """A piece's open edges drawn into the PNG `path`: the piece's triangles in grey from above and from its side
    (along its world box's shorter level side), each loop's runs in a colour of their own, each run numbered
    loop.run, the pieces that close each loop listed."""
    from PIL import Image, ImageDraw
    pos, tris, _ = framed(piece, 'world')
    lo, hi = pos.min(axis=0), pos.max(axis=0)
    across = 0 if hi[0] - lo[0] < hi[1] - lo[1] else 1          # the side view looks along the shorter level side
    views = [((0, 1), 'from above'), ((1 - across, 2), 'from the side')]
    img = Image.new('RGB', (2 * size + 30, size + 40 + 16 * max(1, len(loops))), 'white')
    g = ImageDraw.Draw(img)
    g.text((10, 6), title or '%s %s' % (piece.name, piece.mesh), fill='black')
    for v, ((a, b), label) in enumerate(views):
        ox = 10 + v * (size + 10)
        span = max(float(hi[a] - lo[a]), float(hi[b] - lo[b]), 1.0)
        scale = (size - 20) / span

        def at(p, a=a, b=b, ox=ox, scale=scale):
            return (ox + 10 + (p[a] - lo[a]) * scale, 30 + size - 10 - (p[b] - lo[b]) * scale)
        g.text((ox, 20), label, fill='black')
        for t in tris[::max(1, len(tris) // 6000)]:
            g.polygon([at(pos[i]) for i in t], outline=(215, 215, 215))
        for n, L in enumerate(loops):
            for r in L.get('runs') or [dict(points=L['points'], closed=L['closed'], index=0)]:
                colour = PALETTE[(n * 3 + r['index']) % len(PALETTE)]
                pts = [at(p) for p in r['points']] + ([at(r['points'][0])] if r['closed'] else [])
                if len(pts) > 1:
                    g.line(pts, fill=colour, width=3)
                mid = pts[len(pts) // 2]
                g.text((mid[0] + 3, mid[1] + 3), '%d.%d' % (n, r['index']), fill=colour)
    for n, L in enumerate(loops):
        closers = ', '.join('%s %.0f%%' % (c['piece'] + (' (own)' if c['own'] else ''), 100 * c['share'])
                            for c in L.get('closedBy', [])) or 'nothing'
        g.text((10, size + 36 + 16 * n), '%d: %s, %.0f long, %d runs; closed by %s' % (
            n, 'loop' if L['closed'] else 'open run', L['length'], len(L.get('runs', [])), closers),
            fill=PALETTE[(n * 3) % len(PALETTE)])
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return path


def neighbours_in_map(p, piece, reach=600.0):
    """The pieces of map `p` (an open Package) whose mesh's bounds come within `reach` of `piece`'s world box, each
    read by read_install (one that does not read is left out)."""
    import lightmap_texels
    pos, _, _ = framed(piece, 'world')
    lo, hi = pos.min(axis=0) - reach, pos.max(axis=0) + reach
    level = p.by_name.get('TheWorld.PersistentLevel')
    out = []
    for a in range(1, len(p.exports) + 1):
        if p.exports[a - 1]['outer'] != level:
            continue
        name = p.name(a).split('.')[-1]
        if name == piece.name:
            continue
        comp = p.own(a, 'StaticMeshComponent') or p.own(a, 'FracturedStaticMeshComponent')
        mi = p.effective(comp, 'StaticMesh', 0) if comp else 0
        if not mi or mi < 0:
            continue
        try:
            m = lightmap_texels.world_matrix(p, comp)
        except ValueError:
            continue
        if np.any(m[:3, 3] < lo - 4000) or np.any(m[:3, 3] > hi + 4000):
            continue                                                # (far away: not read at all)
        try:
            other = read_install(p, name)
        except (SystemExit, Exception):  # noqa: BLE001  (a piece that does not read)
            continue
        opos, _, _ = framed(other, 'world')
        if len(opos) and np.all(opos.max(axis=0) >= lo) and np.all(opos.min(axis=0) <= hi):
            out.append(other)
    return out


# ---------------------------------------------------------------------------------------------------- the command
def _read(args, actor, p=None):
    if args.cache:
        import settings
        return read_cache(cache_generation(settings.load_settings()['cache'], args.map), actor)
    return read_install(p if p is not None else install_map(args.map), actor)


def _emit(args, result):
    text = json.dumps(result, indent=1, default=lambda v: v.tolist() if hasattr(v, 'tolist') else str(v))
    if args.out:
        args.out.write_text(text + '\n', encoding='utf-8', newline='\n')
    else:
        print(text)


def _shot_name(*parts):
    return '-'.join(str(x) for x in parts).replace(':', '_').replace('=', '').replace(',', '_').replace(' ', '_') + '.png'


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='what', required=True)

    def common(sp, with_map=True):
        if with_map:
            sp.add_argument('map')
        sp.add_argument('--cache', action='store_true', help="read the cache's newest export, not the install's map")
        sp.add_argument('--shots', type=Path, help='draw the result into this folder')
        sp.add_argument('--out', type=Path, help='write the JSON here, not to the screen')
        return sp
    for what in ('section', 'outline'):
        sp = common(sub.add_parser(what, help='the piece cut by a plane' if what == 'section' else 'its plan at a height'))
        sp.add_argument('actor')
        sp.add_argument('plane', help="section: x=<v>, y=<v>, z=<v> (mid: the box's middle) or px,py,pz:nx,ny,nz; "
                                      'outline: a height')
        sp.add_argument('--frame', choices=('piece', 'world'), help='the frame the plane is given in (section: piece; '
                                                                     'outline: world)')
        sp.add_argument('--weld', type=float, default=WELD)
    sp = common(sub.add_parser('edges', help='its open edges, and what closes each'))
    sp.add_argument('actor')
    sp.add_argument('--frame', choices=('world', 'piece'), default='world')
    sp.add_argument('--near', type=float, default=NEAR)
    sp.add_argument('--reach', type=float, default=600.0, help='the neighbours read: within this of the piece')
    sp.add_argument('--least', type=float, default=0.0, help='leave out loops shorter than this')
    sp = sub.add_parser('bands', help="a material's bands from the band catalogue, drawn on its texture")
    sp.add_argument('material')
    sp.add_argument('--shots', type=Path)
    sp.add_argument('--out', type=Path)
    sp.add_argument('--texture', action='store_true', help="draw on the material's texture from the viewer cache")
    sp = common(sub.add_parser('density', help='texels a unit of its surfaces and its lightmap'))
    sp.add_argument('actor')
    sp = common(sub.add_parser('kit', help="a family's numbers: module, heights, radii, materials, details"))
    sp.add_argument('family', help='a building (its name or number) or a box x0,y0,z0,x1,y1,z1')
    sp.add_argument('--detail', type=float, default=128.0)
    sp = common(sub.add_parser('sockets', help='which open edges of these pieces fit which'))
    sp.add_argument('actors', nargs='+')
    sp.add_argument('--tolerance', type=float, default=2.0)
    sp.add_argument('--least', type=float, default=24.0)
    args = ap.parse_args(argv)

    if args.what == 'bands':
        import bands
        rec, picture = bands.show(args.material, shots=args.shots, cache=args.texture)
        _emit(args, rec)
        if picture:
            print(picture, file=sys.stderr)
        return
    if args.what == 'kit':
        if args.cache:
            raise SystemExit('kit reads the install\'s map')
        import kit_family
        from package import Package
        p = Package(install_map(args.map))
        box = [float(v) for v in args.family.split(',')] if args.family.count(',') == 5 else None
        pieces = kit_family.read_family(p, building=None if box else args.family, box=box)
        result = kit_family.family(pieces, args.detail)
        _emit(args, dict(map=args.map, family=args.family, **result))
        if args.shots:
            print(kit_family.draw(result, pieces, args.shots / _shot_name(args.map, 'kit', args.family)), file=sys.stderr)
        return
    if args.what == 'sockets':
        p = None
        if not args.cache:
            from package import Package
            p = Package(install_map(args.map))
        pieces = [_read(args, a, p) for a in args.actors]
        _emit(args, dict(map=args.map, **sockets(pieces, args.tolerance, args.least)))
        return
    p = None
    if not args.cache and args.what in ('edges', 'density'):
        from package import Package
        p = Package(install_map(args.map))
    piece = _read(args, args.actor, p)
    head = dict(map=piece.source['map'], actor=piece.name, mesh=piece.mesh, read=piece.source['read'],
                matrix=[_r(row, 4) for row in piece.matrix])
    if args.what == 'density':
        if p is not None:
            material_info(p, piece)
        _emit(args, dict(density(piece), piece=head))
        return
    if args.what == 'edges':
        near = neighbours_in_map(p, piece, args.reach) if p is not None else []
        loops = edges(piece, args.frame, neighbours=near, near=args.near, least=args.least)
        _emit(args, dict(piece=head, neighbours=[n.name for n in near], edges=loops))
        if args.shots:
            print(draw_edges(piece, loops, args.shots / _shot_name(piece.source['map'], piece.name, 'edges')),
                  file=sys.stderr)
        return
    if args.what == 'section':
        result = section(piece, args.plane, args.frame or 'piece', args.weld)
    else:
        result = outline(piece, float(args.plane), args.frame or 'world', args.weld)
    _emit(args, dict(piece=head, **result))
    if args.shots:
        name = _shot_name(piece.source['map'], piece.name, args.what, result['plane']['label'])
        print(draw(result, args.shots / name, '%s %s %s (%s) %s' % (piece.source['map'], piece.name, piece.mesh,
                                                                    result['plane']['frame'], result['plane']['label'])),
              file=sys.stderr)


if __name__ == '__main__':
    main()
