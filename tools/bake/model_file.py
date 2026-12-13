"""A model made outside the game (a .glb file, as Blender exports one) read as triangles in the game's frame: a proof
of concept (research/experiments/EXP-146-a-blender-model-in-the-game.md).

A .glb is glTF 2.0 in one file: a JSON chunk (scenes, nodes, meshes, accessors, materials, images) and a binary chunk
(the vertex streams, indices and the pictures as PNG or JPEG). read(path) gives

  positions   (n, 3, 3) each triangle's corners, in the file's frame (metres, +y up, right-handed), every node's
              transform applied
  normals     (n, 3, 3) each corner's normal (a mesh that saves none takes its faces')
  uvs         (n, 3, 2) each corner's first texture coordinates (u right, v down, as the game's)
  part        (n,) the node each triangle is of (an index into `parts`: the nodes' names)
  material    (n,) the material of each triangle (an index into `materials`)
  materials   [dict(name, images {role: index into `images`}, factors, alpha)]: role one of 'baseColor', 'normal',
              'metallicRoughness' (glTF packs occlusion in red, roughness in green, metallic in blue), 'emissive'
  images      [dict(name, mime, data)]: the pictures' own bytes

to_game(model, scale) puts the triangles in the game's frame: units (64 a metre: a tile of 96 is 1.5 m), z up,
left-handed. A point (x, y, z) of the file is (x, z, y) * scale there: Blender's own (x, -y, z) is the file's
(x, z, y) by the exporter's rule, and the game's y runs the other way from Blender's. The change mirrors the model, so
a triangle's corners turn the other way round; made_mesh winds each face by its normal, which is carried over the same
way.

islands(model) finds the pieces the model's texture is unwrapped in (triangles joined through a shared texture
coordinate): a baked texture set is unwrapped without overlaps, so each island can be a chart of the lightmap, laid at
its own size in the world.

Only what a static, textured model needs is read: no skins, animations, morph targets, cameras or lights, no sparse
accessors, no Draco or meshopt compression, no texture transforms.
"""
import json
import struct
from pathlib import Path

import numpy as np

UNITS_A_METRE = 64.0        # a tile is 96 units and 1.5 m

_TYPES = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
_SIZES = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
_ROLES = (('baseColor', ('pbrMetallicRoughness', 'baseColorTexture')),
          ('metallicRoughness', ('pbrMetallicRoughness', 'metallicRoughnessTexture')),
          ('normal', ('normalTexture',)), ('emissive', ('emissiveTexture',)))


class ModelError(ValueError):
    """A file that doesn't read as a model this reader takes."""


def _chunks(data):
    if len(data) < 20 or data[:4] != b'glTF':
        raise ModelError('not a .glb file')
    version, length = struct.unpack_from('<II', data, 4)
    if version != 2:
        raise ModelError('glTF version %d: only 2 is read' % version)
    at, doc, binary = 12, None, b''
    while at + 8 <= min(length, len(data)):
        size, kind = struct.unpack_from('<I4s', data, at)
        body = data[at + 8:at + 8 + size]
        if kind == b'JSON':
            doc = json.loads(body)
        elif kind == b'BIN\x00':
            binary = body
        at += 8 + size + (-size) % 4
    if doc is None:
        raise ModelError('a .glb with no JSON chunk')
    return doc, binary


def _accessor(doc, binary, index):
    a = doc['accessors'][index]
    if 'sparse' in a:
        raise ModelError('a sparse accessor')
    kind, width = _TYPES[a['componentType']], _SIZES[a['type']]
    if 'bufferView' not in a:
        return np.zeros((a['count'], width), kind)
    view = doc['bufferViews'][a['bufferView']]
    if view.get('buffer', 0) != 0:
        raise ModelError('a buffer outside the file')
    start = view.get('byteOffset', 0) + a.get('byteOffset', 0)
    item = np.dtype(kind).itemsize * width
    stride = view.get('byteStride') or item
    if stride == item:
        out = np.frombuffer(binary, kind, a['count'] * width, start).reshape(a['count'], width)
    else:
        raw = np.frombuffer(binary, np.uint8, stride * (a['count'] - 1) + item, start)
        rows = np.lib.stride_tricks.as_strided(raw, (a['count'], item), (stride, 1))
        out = np.ascontiguousarray(rows).view(kind).reshape(a['count'], width)
    if a.get('normalized') and kind != np.float32:
        top = float(np.iinfo(kind).max)
        out = np.maximum(out.astype(np.float64) / top, -1.0)
    return out


def _matrix(node):
    if 'matrix' in node:
        return np.array(node['matrix'], np.float64).reshape(4, 4).T
    m = np.eye(4)
    x, y, z, w = node.get('rotation', [0, 0, 0, 1])
    m[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                 [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                 [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    m[:3, :3] *= np.array(node.get('scale', [1, 1, 1]), np.float64)[None, :]
    m[:3, 3] = node.get('translation', [0, 0, 0])
    return m


def read(path):
    """The model of the .glb file `path` (the module's notes)."""
    doc, binary = _chunks(Path(path).read_bytes())
    nodes = doc.get('nodes', [])
    scene = doc.get('scenes', [{}])[doc.get('scene', 0)] if doc.get('scenes') else {'nodes': list(range(len(nodes)))}
    out = dict(positions=[], normals=[], uvs=[], part=[], material=[], parts=[])

    def walk(index, above):
        node = nodes[index]
        world = above @ _matrix(node)
        if 'mesh' in node:
            part = len(out['parts'])
            out['parts'].append(node.get('name') or 'node %d' % index)
            turn = np.linalg.inv(world[:3, :3]).T           # normals: the inverse's transpose
            for prim in doc['meshes'][node['mesh']]['primitives']:
                if prim.get('mode', 4) != 4:
                    continue                                # (points and lines: nothing to draw)
                att = prim['attributes']
                pos = _accessor(doc, binary, att['POSITION']).astype(np.float64)
                pos = pos @ world[:3, :3].T + world[:3, 3]
                idx = (_accessor(doc, binary, prim['indices']).astype(np.int64).reshape(-1)
                       if 'indices' in prim else np.arange(len(pos)))
                tri = idx[:len(idx) // 3 * 3].reshape(-1, 3)
                p = pos[tri]
                if 'NORMAL' in att:
                    nrm = _accessor(doc, binary, att['NORMAL']).astype(np.float64) @ turn.T
                    nrm = nrm[tri]
                else:
                    face = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
                    nrm = np.repeat(face[:, None, :], 3, 1)
                length = np.linalg.norm(nrm, axis=2, keepdims=True)
                nrm = nrm / np.where(length > 1e-12, length, 1.0)
                uv = (_accessor(doc, binary, att['TEXCOORD_0']).astype(np.float64)[tri] if 'TEXCOORD_0' in att
                      else np.zeros((len(tri), 3, 2)))
                out['positions'].append(p)
                out['normals'].append(nrm)
                out['uvs'].append(uv)
                out['part'].append(np.full(len(tri), part, np.int64))
                out['material'].append(np.full(len(tri), prim.get('material', -1), np.int64))
        for child in node.get('children', []):
            walk(child, world)
    for root in scene.get('nodes', []):
        walk(root, np.eye(4))
    if not out['positions']:
        raise ModelError('the file holds no triangles')
    for key in ('positions', 'normals', 'uvs', 'part', 'material'):
        out[key] = np.concatenate(out[key])
    textures = doc.get('textures', [])
    materials = []
    for m in doc.get('materials', []):
        images = {}
        for role, keys in _ROLES:
            at = m
            for key in keys:
                at = at.get(key) if isinstance(at, dict) else None
            if isinstance(at, dict) and 'index' in at and 'source' in textures[at['index']]:
                images[role] = textures[at['index']]['source']
        pbr = m.get('pbrMetallicRoughness', {})
        materials.append(dict(name=m.get('name', ''), images=images, alpha=m.get('alphaMode', 'OPAQUE'),
                              factors=dict(baseColor=pbr.get('baseColorFactor', [1, 1, 1, 1]),
                                           metallic=pbr.get('metallicFactor', 1.0),
                                           roughness=pbr.get('roughnessFactor', 1.0),
                                           emissive=m.get('emissiveFactor', [0, 0, 0]))))
    out['materials'] = materials
    images = []
    for i in doc.get('images', []):
        if 'bufferView' not in i:
            raise ModelError('a picture outside the file (%s)' % i.get('uri', '')[:60])
        view = doc['bufferViews'][i['bufferView']]
        start = view.get('byteOffset', 0)
        images.append(dict(name=i.get('name', ''), mime=i.get('mimeType', ''),
                           data=bytes(binary[start:start + view['byteLength']])))
    out['images'] = images
    return out


def to_game(model, scale=1.0):
    """(positions, normals) of the model's triangles in the game's frame: (x, y, z) -> (x, z, y), positions times
    `scale` game sizes (1.0: UNITS_A_METRE units a metre)."""
    order = [0, 2, 1]
    return model['positions'][:, :, order] * (UNITS_A_METRE * scale), model['normals'][:, :, order]


def islands(model, grain=1.0 / 16384):
    """(island of each triangle, count): triangles of one part joined through a corner at the same texture coordinate
    (to `grain`), numbered in the order their first triangles come."""
    uv = np.rint(model['uvs'] / grain).astype(np.int64)
    n = len(uv)
    key = (model['part'][:, None] * (1 << 40) + (uv[:, :, 0] + (1 << 18)) * (1 << 20) + (uv[:, :, 1] + (1 << 18)))
    _, corner = np.unique(key.reshape(-1), return_inverse=True)
    corner = corner.reshape(n, 3)
    parent = np.arange(corner.max() + 1)

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for a, b, c in corner:
        ra, rb, rc = find(a), find(b), find(c)
        parent[rb] = ra
        parent[rc] = ra
    roots = np.array([find(a) for a in corner[:, 0]])
    names, first, inverse = np.unique(roots, return_index=True, return_inverse=True)
    order = np.argsort(first)
    rank = np.empty(len(names), np.int64)
    rank[order] = np.arange(len(names))
    return rank[inverse], len(names)


def facts(model):
    """What the model is, for a report: its triangles, parts, size in metres, islands, pictures."""
    lo, hi = model['positions'].reshape(-1, 3).min(0), model['positions'].reshape(-1, 3).max(0)
    _, count = islands(model)
    return dict(triangles=len(model['positions']), parts=model['parts'], size=[round(float(v), 3) for v in hi - lo],
                low=[round(float(v), 3) for v in lo], islands=count,
                materials=[dict(name=m['name'], images=sorted(m['images']), alpha=m['alpha'], factors=m['factors'])
                           for m in model['materials']],
                images=[dict(name=i['name'], mime=i['mime'], bytes=len(i['data'])) for i in model['images']])


if __name__ == '__main__':
    import sys
    print(json.dumps(facts(read(sys.argv[1])), indent=1))
