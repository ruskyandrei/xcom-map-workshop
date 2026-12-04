"""The game's kit pieces read as shapes, for an agent that makes shells: the first part of the kit tools (the made
shells plan, section 7.2: `section` and `outline`; the rest of that section is later work).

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

prints the result as JSON (--out <file> writes it there) and, with --shots, draws it into that folder as
<map>-<actor>-<what>-<plane>.png: the chains on the plane's flat axes, a stretch in its slot's colour, a grid of tiles
(96; storeys of 64 up an upright plane), each chain's start marked with its direction. The map is the install's (the settings' game
folder) unless --cache reads the cache's newest export of it. `<actor>` is an actor's short name in the persistent
level (XComDestructibleActor_16) or an export's full name.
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
    4 x 4 local-to-world matrix (game axes); name, mesh and source say what it is."""

    def __init__(self, positions, triangles, slots=None, materials=None, uv0=None, matrix=None, name=None, mesh=None,
                 source=None):
        self.positions = np.asarray(positions, float).reshape(-1, 3)
        self.triangles = np.asarray(triangles, np.int64).reshape(-1, 3)
        self.slots = np.zeros(len(self.triangles), np.int64) if slots is None else np.asarray(slots, np.int64)
        self.materials = dict(materials or {})
        self.uv0 = np.zeros((len(self.positions), 2)) if uv0 is None else np.asarray(uv0, float).reshape(-1, 2)
        self.matrix = np.eye(4) if matrix is None else np.asarray(matrix, float).reshape(4, 4)
        self.name, self.mesh, self.source = name, mesh, source
        if len(self.slots) != len(self.triangles) or len(self.uv0) != len(self.positions):
            raise ValueError('a piece whose slots or UVs do not match its triangles or vertices')

    def material(self, slot):
        return self.materials.get(int(slot))


def piece_from_decoded(m, materials=None, matrix=None, name=None):
    """A Piece of gen_mesh.read's decoded mesh `m` (LOD 0): its slots from its sections, `materials` {slot: name}
    where given (else none)."""
    lod = m['lods'][0]
    pos = np.array(lod['positions'], float).reshape(-1, 3)
    uv0 = np.array([v[2][0] for v in lod['vertices']], float) if lod['texcoords'] else np.zeros((len(pos), 2))
    tris = np.array(lod['indices'][1], np.int64).reshape(-1, 3)
    slots = np.zeros(len(tris), np.int64)
    for s in lod['sections']:
        slots[s['first'] // 3:s['first'] // 3 + s['triangles']] = s['slot']
    return Piece(pos, tris, slots, materials, uv0, matrix, name=name)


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
        out.append(dict(a=p, b=q, uva=pu, uvb=qu, slot=int(slots[t]), face=face))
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
                       length=round(lengths[k], 3), face=_r(s['face'], 3)) for k, s in enumerate(segs)],
        stretches=stretches)


def section(piece, plane, frame='piece', weld=WELD):
    """The piece cut by `plane` (parse_plane's text, or (point, normal[, flat axes])) given in `frame` ('piece': the
    mesh's own frame; 'world': placed by its matrix). Returns dict(plane (point, normal, axes, frame, label),
    chains, counts). Each chain: closed, consistent (its segments all wound alike), length, points (in `frame`),
    other (the same points in the other frame), flat (on the plane's flat axes), segments (slot, material, uv: UV0 at
    both ends, length, face: the unit normal of the face it crosses, in `frame`) and stretches (slot, material,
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
    materials = {}
    for s in m['lods'][0]['sections']:
        ref = overrides[s['slot']] if s['slot'] < len(overrides) and overrides[s['slot']] else s['material']
        materials[s['slot']] = p.name(ref) if ref else None
    piece = piece_from_decoded(m, materials, lightmap_texels.world_matrix(p, comp), name=p.name(a).split('.')[-1])
    piece.mesh, piece.source = p.name(mi), dict(map=Path(path).stem, read='install')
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


# ---------------------------------------------------------------------------------------------------- the command
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('what', choices=('section', 'outline'))
    ap.add_argument('map')
    ap.add_argument('actor')
    ap.add_argument('plane', help='section: x=<v>, y=<v>, z=<v> (mid: the box\'s middle) or px,py,pz:nx,ny,nz; '
                                  'outline: a height')
    ap.add_argument('--frame', choices=('piece', 'world'), help='the frame the plane is given in (section: piece; '
                                                                 'outline: world)')
    ap.add_argument('--cache', action='store_true', help='read the cache\'s newest export, not the install\'s map')
    ap.add_argument('--shots', type=Path, help='draw the result into this folder')
    ap.add_argument('--weld', type=float, default=WELD)
    ap.add_argument('--out', type=Path, help='write the JSON here, not to the screen')
    args = ap.parse_args(argv)
    if args.cache:
        import settings
        piece = read_cache(cache_generation(settings.load_settings()['cache'], args.map), args.actor)
    else:
        piece = read_install(install_map(args.map), args.actor)
    if args.what == 'section':
        result = section(piece, args.plane, args.frame or 'piece', args.weld)
    else:
        result = outline(piece, float(args.plane), args.frame or 'world', args.weld)
    result = dict(piece=dict(map=piece.source['map'], actor=piece.name, mesh=piece.mesh, read=piece.source['read'],
                             matrix=[_r(row, 4) for row in piece.matrix]), **result)
    text = json.dumps(result, indent=1)
    if args.out:
        args.out.write_text(text + '\n', encoding='utf-8', newline='\n')
    else:
        print(text)
    if args.shots:
        name = '%s-%s-%s-%s.png' % (piece.source['map'], piece.name, args.what, result['plane']['label'])
        print(draw(result, args.shots / name.replace(':', '_').replace('=', '').replace(',', '_'),
                   '%s %s %s (%s) %s' % (piece.source['map'], piece.name, piece.mesh, result['plane']['frame'],
                                         result['plane']['label'])), file=sys.stderr)


if __name__ == '__main__':
    main()
