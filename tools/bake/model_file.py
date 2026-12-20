"""The one reader of a model made outside the game: a self-contained glTF 2.0 binary file (.glb, as Blender exports
one), checked whole before anything is made of it (the asset library plan, 6.1 to 6.3 and 6.7). The import, the
Build, the page's mesh and the map maker all read a model through `read`; nothing else parses the format.

A .glb is a header, a JSON chunk (scenes, nodes, meshes, accessors, materials, images) and a binary chunk (the vertex
streams, indices and the pictures as PNG or JPEG). `read(path or bytes)` gives

  positions   (n, 3, 3) each triangle's corners in the file's frame (metres, +y up, right-handed), the transforms of
              every node above it composed (empty parents too), once for each node that draws its mesh
  normals     (n, 3, 3) each corner's normal, turned by the inverse transpose of the node's transform; a mesh that saves
              none takes its faces'
  uvs         (n, 3, 2) each corner's first texture coordinates (u right, v down, as the game's)
  uv2         (n, 3, 2) each corner's second texture coordinates (TEXCOORD_1, a lightmap's unwrap), or None when no
              primitive has them; `given['uv2']` (n,) which triangles' primitives had them (zeros for the others)
  tangents    (n, 3, 4) each corner's tangent (TANGENT: xyz turned by the node's transform as a direction, w its
              bitangent's sign, times -1 under a node that mirrors), or None when no primitive has them;
              `given['tangents']` (n,) which triangles' had them
  colors      (n, 3, 4) each corner's vertex colour (COLOR_0, linear, alpha 1 where it gives three), or None when no
              primitive has them (white for a primitive without)
  part        (n,) the instance each triangle is of (an index into `parts`, the drawing nodes' names)
  material    (n,) the file's material of each triangle, or -1 for none (the neutral slot)
  parts       the drawing nodes' names, one an instance
  slots       the materials the triangles take, in the order they first come (-1: none)
  materials   [dict(name, images {role: index into `images`}, factors, alpha, cutoff, doubleSided, normalScale?)]: role
              one of 'baseColor', 'normal', 'metallicRoughness' (glTF packs occlusion in red, roughness in green,
              metallic in blue), 'emissive', 'occlusion'; `normalScale` the normal picture's scale where the file gives
              one
  images      [dict(name, mime, data, width, height)]: the pictures' own bytes, their sides read from their headers
  notes       [dict(code, message, where)]: what was read otherwise than drawn (zero-area triangles dropped, points
              and lines, data kept in the file and not read yet, animations, a file naming no scene)

Each triangle's corners turn as its front face does: under a node that mirrors (a transform of negative determinant)
two corners swap, so cross(b - a, c - a) points to the side its normal is on, wherever it came from.

What is refused, each with what it met, where (the node, the primitive, the material or picture, or the file) and
what to do (ModelError: its `code`, `where`, `remedy` and, for a limit, the `limit` and what was `found`):
  - anything but a whole .glb: its lengths, chunks, JSON (its depth, finite numbers), version, references in range;
  - anything outside the file: a buffer or a picture named by an address (a file beside it, a data address), more
    buffers than the file's own; nothing is fetched and no path is followed;
  - what this reader can't draw as it is meant: an extension the file requires and this reader lacks (by name), a
    compressed (Draco, meshopt) or sparse stream, triangle strips and fans, a skin (a rigged mesh read in its bind
    pose would be wrong), morph targets, a texture transform, a picture bound to a second texture coordinate set, a
    textured slot with no texture coordinates;
  - a file that breaks its own structure: a node with two parents or that is its own ancestor, a scene root that is a
    child, a transform that is not finite or flattens what it draws, an accessor of the wrong type for its attribute,
    a stride or range outside its buffer view, attributes of unequal counts, indices out of range, a triangle list
    that is not whole triangles, numbers that are not finite;
  - more than the limits (LIMITS: triangles after every instance is expanded, material slots, a picture's side, the
    file's bytes) and more than the reader's working memory (WORK_BYTES), all worked out from the counts before any
    array is made; a file with several scenes and no default; a model with no triangle left.

to_game(model, size) puts the triangles in the game's frame: units (64 a metre: a tile of 96 is 1.5 m), z up,
left-handed. A point (x, y, z) of the file is (x, z, y) * 64 * size there: Blender's own (x, -y, z) is the file's
(x, z, y) by the exporter's rule, and the game's y runs the other way from Blender's. That change mirrors the model,
so two corners of each triangle swap again.

islands(model) finds the pieces the model's texture is unwrapped in (triangles of one part joined through a shared
texture coordinate): a baked texture set is unwrapped without overlaps, so each island can be a chart of the lightmap,
laid at its own size in the world.
"""
import io
import json
import math
import os
import re
import struct
from pathlib import Path

import numpy as np

UNITS_A_METRE = 64.0        # a tile is 96 units and 1.5 m
# The import's limits (the asset library plan, 6.7): each refuses with both numbers and a remedy.
TRIANGLES = 250_000         # a model's triangles, every instance of a reused mesh counted
SLOTS = 16                  # the material slots its triangles take (none is one: the neutral slot)
PICTURE_SIDE = 4096         # pixels on a picture's longer side
FILE_BYTES = 256 << 20      # the file's bytes (256 MiB)
HELPERS = 64                # the collision helpers (UCX_, UBX_ nodes) a file may give: 6.7's supplied pieces
LIMITS = dict(triangles=TRIANGLES, slots=SLOTS, picture=PICTURE_SIDE, bytes=FILE_BYTES, helpers=HELPERS)
# What bounds the reading itself, so a hostile file can't make the reader allocate more than this: the JSON's depth,
# the counts of the lists it holds, the drawing nodes after expansion, one accessor's elements, and the decoded vertex
# data in all (WORK_BYTES, worked out from the accessors' counts before any array is made).
JSON_DEPTH = 64
MAX_ITEMS = 65_536          # entries of any of the file's lists (nodes, accessors, meshes, materials...)
MAX_INSTANCES = 65_536
MAX_ACCESSOR = 4_000_000
WORK_BYTES = 768 << 20
GLB_HEADER = struct.Struct('<4sII')
CHUNK = struct.Struct('<I4s')
# extensions a file may require that this reader reads in full (KHR_texture_transform: only where it changes
# nothing, which each texture is checked for)
READS = ('KHR_materials_emissive_strength', 'KHR_texture_transform')
COMPRESSION = ('KHR_draco_mesh_compression', 'EXT_meshopt_compression', 'KHR_meshopt_compression')

_TYPES = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
_SIZES = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT2': 4, 'MAT3': 9, 'MAT4': 16}
FLOAT, UBYTE, USHORT, UINT = 5126, 5121, 5123, 5125
# what each attribute this reader reads may be: (types, component types, normalized integers allowed)
_ATTRIBUTES = {'POSITION': (('VEC3',), (FLOAT,), False), 'NORMAL': (('VEC3',), (FLOAT,), False),
               'TEXCOORD_0': (('VEC2',), (FLOAT, UBYTE, USHORT), True),
               'TEXCOORD_1': (('VEC2',), (FLOAT, UBYTE, USHORT), True),
               'TANGENT': (('VEC4',), (FLOAT,), False),
               'COLOR_0': (('VEC3', 'VEC4'), (FLOAT, UBYTE, USHORT), True)}
# the attributes read beside the positions, each a value a corner (held to the positions' count)
_CORNER_ATTRIBUTES = ('NORMAL', 'TEXCOORD_0', 'TEXCOORD_1', 'TANGENT', 'COLOR_0')
# what a file may carry that is read later or not at all, said in a note rather than passed over in silence
_LATER = {}
_ROLES = (('baseColor', ('pbrMetallicRoughness', 'baseColorTexture')),
          ('metallicRoughness', ('pbrMetallicRoughness', 'metallicRoughnessTexture')),
          ('normal', ('normalTexture',)), ('emissive', ('emissiveTexture',)), ('occlusion', ('occlusionTexture',)))
PICTURES = {'image/png': b'\x89PNG\r\n\x1a\n', 'image/jpeg': b'\xff\xd8\xff'}
EXPORT = ('In Blender: File > Export > glTF 2.0, format glTF Binary (.glb), with Apply Modifiers on and no '
          'compression.')
# Collision helpers (the asset library plan, 6.5): a node named UCX_<part>_<n> is a convex hull and UBX_<part>_<n> a box
# for the drawing node named <part> (Unreal's convention, which Blender's and other exporters keep); Blender's .001 on
# a copied name is passed over. A helper is never drawn and never counted as the model's triangles.
HELPER = re.compile(r'^(UCX|UBX)_(.+?)(?:_(\d+))?(?:\.\d{3})?$', re.IGNORECASE)
HELPER_POINTS = 4096        # the most corners one helper may have


class ModelError(ValueError):
    """A file that doesn't read as a model this reader takes: `code` (what kind of refusal), `where` (the node,
    primitive, material, picture or the file), `remedy` (what to do), and for a limit `limit` and `found`."""

    def __init__(self, code, message, where='the file', remedy=None, **numbers):
        self.code, self.where, self.remedy, self.numbers = code, where, remedy, numbers
        self.message = '%s: %s' % (where, message) if where else message
        stop = '' if self.message.endswith(('.', '!', '?')) else '.'
        super().__init__(self.message + stop + (' %s' % remedy if remedy else ''))

    def as_dict(self):
        return dict(code=self.code, message=self.message, where=self.where, remedy=self.remedy, **self.numbers)


# ---------------------------------------------------------------- the container

def file_bytes(source, limit=FILE_BYTES):
    """The file's bytes (a path, or bytes given), refused past `limit` before anything is read."""
    given = isinstance(source, (bytes, bytearray, memoryview))
    size = len(source) if given else os.stat(source).st_size
    if size > limit:
        raise ModelError('limit-bytes', 'the file is %d bytes, more than the %d (%d MiB) one model may have'
                         % (size, limit, limit >> 20), remedy='Make the pictures smaller (1024 a side is the most the '
                         'game draws) or the model lighter, and export it again.', limit=limit, found=size)
    if given:
        return bytes(source)
    data = Path(source).read_bytes()
    if len(data) > limit:               # (it grew while it was read)
        raise ModelError('limit-bytes', 'the file is more than %d bytes' % limit, limit=limit, found=len(data))
    return data


def _container(data):
    """(the JSON document, the binary chunk's bytes) of a whole .glb: its header, its length and its chunks checked."""
    if len(data) < GLB_HEADER.size:
        raise ModelError('container', 'it is %d bytes, too short to be a .glb file' % len(data), remedy=EXPORT)
    magic, version, length = GLB_HEADER.unpack_from(data)
    if magic != b'glTF':
        if data.lstrip()[:1] == b'{':
            raise ModelError('container', 'it is a .gltf file, whose buffers and pictures are files beside it: import it '
                             'with them (its folder, or the files it names), or export a self-contained .glb',
                             remedy=EXPORT)
        raise ModelError('container', 'it is not a .glb file (it does not start with glTF)', remedy=EXPORT)
    if version != 2:
        raise ModelError('version', 'it is glTF version %d: only version 2 is read' % version, remedy=EXPORT)
    if length != len(data):
        raise ModelError('container', 'its header says %d bytes and the file has %d (cut short, or with more after '
                         'its end)' % (length, len(data)), remedy='Export it again, or copy the whole file.')
    at, chunks = GLB_HEADER.size, []
    while at < length:
        if at + CHUNK.size > length:
            raise ModelError('container', 'a chunk at byte %d is cut short' % at)
        size, kind = CHUNK.unpack_from(data, at)
        if size % 4 or at + CHUNK.size + size > length:
            raise ModelError('container', 'a chunk at byte %d says %d bytes, which %s' % (
                at, size, 'are not a whole number of 4-byte words' if size % 4 else 'run past the end of the file'))
        chunks.append((kind, at + CHUNK.size, size))
        at += CHUNK.size + size
    if not chunks or chunks[0][0] != b'JSON':
        raise ModelError('container', 'its first chunk is not the JSON chunk')
    if [k for k, _, _ in chunks].count(b'JSON') > 1 or [k for k, _, _ in chunks].count(b'BIN\x00') > 1:
        raise ModelError('container', 'it has more than one JSON or binary chunk')
    if b'BIN\x00' in [k for k, _, _ in chunks[2:]]:
        raise ModelError('container', 'its binary chunk is not the second')
    _, start, size = chunks[0]
    binary = next((memoryview(data)[s:s + n] for k, s, n in chunks if k == b'BIN\x00'), memoryview(b''))

    def finite_only(name):
        raise ModelError('json', 'its JSON holds %s, which is not a number' % name)
    try:
        text = bytes(data[start:start + size]).decode('utf-8-sig').rstrip(' \x00')
        doc = json.loads(text, parse_constant=finite_only)
    except RecursionError:
        raise ModelError('json-depth', 'its JSON is nested more deeply than this reader follows') from None
    except (UnicodeDecodeError, ValueError) as error:
        if isinstance(error, ModelError):
            raise
        raise ModelError('json', 'its JSON chunk does not read (%s)' % error) from None
    _depth(doc)
    if not isinstance(doc, dict):
        raise ModelError('json', 'its JSON is not an object')
    asset = doc.get('asset')
    if not isinstance(asset, dict) or not str(asset.get('version', '')).startswith('2.'):
        raise ModelError('version', 'its asset record does not say glTF version 2', remedy=EXPORT)
    if 'minVersion' in asset and str(asset['minVersion']) not in ('2.0',):
        raise ModelError('version', 'it needs a reader of glTF %s or later' % str(asset['minVersion'])[:16], remedy=EXPORT)
    return doc, binary


def _depth(doc, most=JSON_DEPTH):
    """Refuse a JSON value nested more than `most` deep (walked without recursion)."""
    stack = [(doc, 1)]
    while stack:
        value, depth = stack.pop()
        if depth > most:
            raise ModelError('json-depth', 'its JSON is nested %d deep, more than the %d this reader follows'
                             % (depth, most), limit=most, found=depth)
        if isinstance(value, dict):
            stack.extend((v, depth + 1) for v in value.values())
        elif isinstance(value, list):
            stack.extend((v, depth + 1) for v in value)


# ---------------------------------------------------------------- small checks

def _whole(value, low=0, high=None):
    return isinstance(value, int) and not isinstance(value, bool) and value >= low and (high is None or value <= high)


def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _numbers(value, n):
    return isinstance(value, list) and len(value) == n and all(_number(v) for v in value)


def _named(kind, index, record):
    name = record.get('name') if isinstance(record, dict) else None
    return '%s %d%s' % (kind, index, ' "%s"' % str(name)[:60] if isinstance(name, str) and name else '')


class _File:
    """One file's JSON and binary chunk, read with every reference and range checked as it is used."""

    def __init__(self, doc, binary, limits):
        self.doc, self.bin, self.limits = doc, binary, limits
        self.notes = []
        self.arrays = {}            # accessor index -> its array as the file has it, read once
        for name in ('nodes', 'meshes', 'accessors', 'bufferViews', 'buffers', 'materials', 'textures', 'images',
                     'scenes', 'samplers', 'skins', 'animations', 'cameras'):
            items = doc.get(name, [])
            if not isinstance(items, list) or not all(isinstance(i, dict) for i in items):
                raise ModelError('json', 'its %s is not a list of records' % name)
            if len(items) > MAX_ITEMS:
                raise ModelError('json', 'it has %d %s, more than the %d this reader reads' % (len(items), name, MAX_ITEMS))
            setattr(self, name.lower(), items)
        self.extensions()
        self.buffer_size = self.buffer()

    def note(self, code, message, where='the file'):
        if not any(n['code'] == code and n['where'] == where for n in self.notes):
            self.notes.append(dict(code=code, message=message, where=where))

    def item(self, kind, items, index, what):
        if not _whole(index, 0, len(items) - 1):
            raise ModelError('reference', '%s names %s %r, which the file does not have' % (what, kind, index), where=what)
        return items[index]

    # ---- the file's own parts

    def extensions(self):
        for key in ('extensionsUsed', 'extensionsRequired'):
            value = self.doc.get(key, [])
            if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
                raise ModelError('json', 'its %s is not a list of names' % key)
        required = self.doc.get('extensionsRequired', [])
        packed = [e for e in required if e in COMPRESSION]
        if packed:
            raise ModelError('compressed', 'its geometry is compressed (%s), which this reader does not unpack'
                             % ', '.join(packed), remedy='Export it again with compression off.')
        missing = [e for e in required if e not in READS]
        if missing:
            raise ModelError('extension', 'it requires %s, which this reader does not read' % ', '.join(missing),
                             remedy='Export it again without %s (or with the feature it is for left out).' % (
                                 'them' if len(missing) > 1 else 'it'))

    def buffer(self):
        """The size of the file's one buffer, its binary chunk (0 with none). A buffer named by an address is
        another file (or a data address): never read."""
        for k, b in enumerate(self.buffers):
            if 'uri' in b:
                uri = str(b.get('uri'))
                raise ModelError('external', 'buffer %d is %s, which this reader does not open' % (
                    k, 'written into a data address' if uri.startswith('data:') else 'a file outside it (%s)' % uri[:60]),
                    where='buffer %d' % k, remedy=EXPORT)
        if len(self.buffers) > 1:
            raise ModelError('external', 'it has %d buffers: a .glb holds one' % len(self.buffers), remedy=EXPORT)
        if not self.buffers:
            return 0
        size = self.buffers[0].get('byteLength')
        if not _whole(size) or size > len(self.bin):
            raise ModelError('buffer', 'its buffer says %r bytes and its binary chunk has %d' % (size, len(self.bin)),
                             where='buffer 0')
        return size

    def view(self, index, what):
        view = self.item('buffer view', self.bufferviews, index, what)
        where = 'buffer view %d' % index
        if view.get('buffer') != 0 or not self.buffers:
            raise ModelError('buffer', '%s is not in the file\'s buffer' % where, where=what)
        if any(e in (view.get('extensions') or {}) for e in COMPRESSION):
            raise ModelError('compressed', '%s is compressed (meshopt), which this reader does not unpack' % where,
                             where=what, remedy='Export it again with compression off.')
        offset, length = view.get('byteOffset', 0), view.get('byteLength')
        if not _whole(offset) or not _whole(length, 1) or offset + length > self.buffer_size:
            raise ModelError('buffer', '%s (bytes %r to %r) is not inside the buffer of %d bytes'
                             % (where, offset, length, self.buffer_size), where=what)
        stride = view.get('byteStride')
        if stride is not None and not (_whole(stride, 4, 252) and stride % 4 == 0):
            raise ModelError('buffer', '%s\'s stride %r is not 4 to 252 in steps of 4' % (where, stride), where=what)
        return view

    def accessor_shape(self, index, what):
        """(count, width, numpy type, the accessor) of an accessor, every number and range checked, nothing read."""
        a = self.item('accessor', self.accessors, index, what)
        if 'sparse' in a:
            raise ModelError('sparse', 'its accessor %d is sparse, which this reader does not read' % index, where=what,
                             remedy='Export it again without sparse accessors (they come with shape keys: apply them).')
        kind, width = _TYPES.get(a.get('componentType')), _SIZES.get(a.get('type'))
        count = a.get('count')
        if kind is None or width is None or not _whole(count, 1):
            raise ModelError('accessor', 'accessor %d is not a type, component type and count glTF has' % index, where=what)
        if count > MAX_ACCESSOR:
            raise ModelError('accessor', 'accessor %d holds %d elements, more than the %d this reader reads'
                             % (index, count, MAX_ACCESSOR), where=what, limit=MAX_ACCESSOR, found=count,
                             remedy='Make the model lighter (Decimate in Blender) or split it.')
        if 'bufferView' in a:
            view = self.view(a['bufferView'], what)
            item = np.dtype(kind).itemsize
            offset = a.get('byteOffset', 0)
            element = item * width
            stride = view.get('byteStride') or element
            if not _whole(offset) or (view.get('byteOffset', 0) + offset) % item:
                raise ModelError('accessor', 'accessor %d does not start on a whole %d-byte value' % (index, item), where=what)
            if stride < element:
                raise ModelError('accessor', 'accessor %d\'s elements (%d bytes) are wider than their stride (%d)'
                                 % (index, element, stride), where=what)
            if offset + stride * (count - 1) + element > view['byteLength']:
                raise ModelError('accessor', 'accessor %d runs past the end of its buffer view' % index, where=what)
        elif 'byteOffset' in a:
            raise ModelError('accessor', 'accessor %d has an offset and no buffer view' % index, where=what)
        return count, width, kind, a

    def accessor(self, index, what):
        """The accessor's elements as the file has them (count, width), floats for a normalized integer, its numbers
        checked finite; read once and kept."""
        if index in self.arrays:
            return self.arrays[index]
        count, width, kind, a = self.accessor_shape(index, what)
        if 'bufferView' not in a:
            out = np.zeros((count, width), kind)
        else:
            view = self.bufferviews[a['bufferView']]
            start = view.get('byteOffset', 0) + a.get('byteOffset', 0)
            item = np.dtype(kind).itemsize * width
            stride = view.get('byteStride') or item
            dtype = np.dtype(kind).newbyteorder('<')
            if stride == item:
                out = np.frombuffer(self.bin, dtype, count * width, start).reshape(count, width)
            else:
                raw = np.frombuffer(self.bin, np.uint8, stride * (count - 1) + item, start)
                rows = np.lib.stride_tricks.as_strided(raw, (count, item), (stride, 1))
                out = np.ascontiguousarray(rows).view(dtype).reshape(count, width)
        if a.get('normalized'):
            if kind == np.float32:
                raise ModelError('accessor', 'accessor %d is floats said to be normalized' % index, where=what)
            out = np.maximum(out.astype(np.float64) / float(np.iinfo(kind).max), -1.0)
        if out.dtype.kind == 'f' and not np.isfinite(out).all():
            raise ModelError('finite', 'accessor %d holds numbers that are not finite' % index, where=what,
                             remedy='Clean the mesh up in Blender (Mesh > Clean Up) and export it again.')
        self.arrays[index] = out
        return out

    # ---- the scene

    def roots(self):
        """The nodes the scene draws from: the default scene's, the sole scene's, or (a file naming no scene) every
        node that is no node's child. Each node's children checked: in range, one parent each, no node its own
        ancestor."""
        parent = {}
        for k, node in enumerate(self.nodes):
            children = node.get('children', [])
            if not isinstance(children, list):
                raise ModelError('node', 'its children are not a list', where=_named('node', k, node))
            for child in children:
                self.item('node', self.nodes, child, _named('node', k, node))
                if child in parent or child == k:
                    raise ModelError('node', 'node %d has %s' % (child, 'two parents' if child in parent else 'itself as a child'),
                                     where=_named('node', k, node), remedy='Export it again: a node of a glTF file has one parent.')
                parent[child] = k
        for start in parent:
            seen, at = set(), start
            while at in parent:
                if at in seen:
                    raise ModelError('cycle', 'its nodes hold each other in a loop', where=_named('node', start, self.nodes[start]))
                seen.add(at)
                at = parent[at]
        if not self.scenes:
            if self.nodes:
                self.note('no-scene', 'the file names no scene: every node that is no node\'s child is drawn')
            return [k for k in range(len(self.nodes)) if k not in parent]
        if 'scene' in self.doc:
            scene = self.item('scene', self.scenes, self.doc['scene'], 'the file\'s default scene')
            where = _named('scene', self.doc['scene'], scene)
        elif len(self.scenes) == 1:
            scene, where = self.scenes[0], _named('scene', 0, self.scenes[0])
        else:
            raise ModelError('scene', 'it has %d scenes and says none is the one to show' % len(self.scenes),
                             remedy='Export the one scene (Blender: Include > Limit to the active scene) or the objects '
                             'selected, so the file holds one.')
        roots = scene.get('nodes', [])
        if not isinstance(roots, list):
            raise ModelError('scene', 'its nodes are not a list', where=where)
        for r in roots:
            self.item('node', self.nodes, r, where)
            if r in parent:
                raise ModelError('scene', 'node %d is listed as a root and is a child of node %d' % (r, parent[r]), where=where)
        if len(set(roots)) != len(roots):
            raise ModelError('scene', 'it lists a node twice', where=where)
        return list(roots)

    def matrix(self, k):
        node = self.nodes[k]
        where = _named('node', k, node)
        if 'matrix' in node:
            if any(key in node for key in ('translation', 'rotation', 'scale')):
                raise ModelError('transform', 'it has a matrix and a translation, rotation or scale', where=where)
            if not _numbers(node['matrix'], 16):
                raise ModelError('transform', 'its matrix is not sixteen finite numbers', where=where)
            return np.array(node['matrix'], np.float64).reshape(4, 4).T
        t, r, s = node.get('translation', [0, 0, 0]), node.get('rotation', [0, 0, 0, 1]), node.get('scale', [1, 1, 1])
        if not (_numbers(t, 3) and _numbers(r, 4) and _numbers(s, 3)):
            raise ModelError('transform', 'its translation, rotation or scale is not finite numbers', where=where)
        length = math.sqrt(sum(v * v for v in r))
        if length < 1e-6:
            raise ModelError('transform', 'its rotation is not a rotation (a quaternion of length 0)', where=where)
        x, y, z, w = (v / length for v in r)
        m = np.eye(4)
        m[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
        m[:3, :3] *= np.array(s, np.float64)[None, :]
        m[:3, 3] = t
        return m

    def instances(self, roots):
        """[(node index, its world matrix)] of every node that draws a mesh, reached from the roots (walked without
        recursion, children in their order), each transform checked."""
        out, stack = [], [(r, np.eye(4)) for r in reversed(roots)]
        while stack:
            k, above = stack.pop()
            node = self.nodes[k]
            world = above @ self.matrix(k)
            if not np.isfinite(world).all():
                raise ModelError('transform', 'its transform comes to numbers that are not finite', where=_named('node', k, node))
            if 'skin' in node:
                raise ModelError('skin', 'its mesh is skinned (rigged to an armature): read in its bind pose it would '
                                 'not be the model you see', where=_named('node', k, node),
                                 remedy='Export the evaluated mesh in the pose you want: apply the Armature modifier '
                                 '(or export with Skinning off and Apply Modifiers on).')
            if 'mesh' in node:
                self.item('mesh', self.meshes, node['mesh'], _named('node', k, node))
                out.append((k, world))
                if len(out) > MAX_INSTANCES:
                    raise ModelError('limit-instances', 'it draws more than %d meshes' % MAX_INSTANCES,
                                     limit=MAX_INSTANCES, found=len(out), remedy='Join the objects in Blender.')
            stack.extend((c, world) for c in reversed(node.get('children', [])))
        if self.animations:
            self.note('animated', 'the file\'s animations are not played: each node is read at the transforms the file '
                      'saves')
        return out

    # ---- a mesh's primitives

    def primitives(self, k):
        """[(index, primitive, what)] of node k's mesh that draw triangles; the others named in a note or refused."""
        node = self.nodes[k]
        mesh = self.meshes[node['mesh']]
        prims = mesh.get('primitives')
        if not isinstance(prims, list) or not prims or not all(isinstance(p, dict) for p in prims):
            raise ModelError('mesh', 'its mesh has no list of primitives', where=_named('node', k, node))
        out = []
        for j, p in enumerate(prims):
            what = '%s primitive %d' % (_named('node', k, node), j)
            if any(e in (p.get('extensions') or {}) for e in COMPRESSION):
                raise ModelError('compressed', 'it is compressed (Draco), which this reader does not unpack', where=what,
                                 remedy='Export it again with compression off.')
            if p.get('targets'):
                raise ModelError('morph', 'it has morph targets (shape keys), which this reader does not play', where=what,
                                 remedy='Apply the shape keys you want (Shape Keys > Apply All, or a new shape from the '
                                 'mix) and export it again.')
            att = p.get('attributes')
            if not isinstance(att, dict) or not all(isinstance(v, int) and not isinstance(v, bool) for v in att.values()):
                raise ModelError('mesh', 'its attributes are not a record of accessors', where=what)
            if any(name.startswith(('JOINTS_', 'WEIGHTS_')) for name in att):
                raise ModelError('skin', 'it is weighted to bones (skinned)', where=what,
                                 remedy='Export the evaluated mesh in the pose you want: apply the Armature modifier.')
            mode = p.get('mode', 4)
            if mode in (0, 1, 2, 3):
                self.note('not-triangles', 'its %s are not drawn in the game: left out' % (
                    'points' if mode == 0 else 'lines'), where=what)
                continue
            if mode in (5, 6):
                raise ModelError('mode', 'it is a triangle %s, which this reader does not read' % ('strip' if mode == 5 else 'fan'),
                                 where=what, remedy='Export it again with plain triangles (Blender writes them).')
            if mode != 4:
                raise ModelError('mode', 'its mode %r is none of glTF\'s' % (mode,), where=what)
            if 'POSITION' not in att:
                raise ModelError('mesh', 'it has no positions', where=what)
            if 'material' in p:
                self.item('material', self.materials, p['material'], what)
            for name in att:
                if name in _LATER:
                    self.note(name.lower(), _LATER[name], where=_named('node', k, node))
                elif name not in _ATTRIBUTES and not name.startswith('_') and not name.startswith('TEXCOORD_'):
                    self.note('attribute', 'its attribute %s is not read' % name[:40], where=what)
                elif name.startswith('TEXCOORD_') and name not in _ATTRIBUTES and name not in _LATER:
                    self.note('attribute', 'its texture coordinates %s are not read' % name[:40], where=what)
            out.append((j, p, what))
        return out

    def triangle_count(self, p, what):
        """The triangles a primitive draws, from its counts alone (nothing read)."""
        if 'indices' in p:
            count, width, kind, a = self.accessor_shape(p['indices'], what)
            if width != 1 or a.get('componentType') not in (UBYTE, USHORT, UINT) or a.get('normalized'):
                raise ModelError('indices', 'its indices are not whole numbers of one value each', where=what)
            if 'bufferView' in a and self.bufferviews[a['bufferView']].get('byteStride') not in (None, np.dtype(kind).itemsize):
                raise ModelError('indices', 'its indices have a stride', where=what)
        else:
            count = self.accessor_shape(p['attributes']['POSITION'], what)[0]
        if count % 3:
            raise ModelError('triangles', 'it lists %d corners, which are not whole triangles' % count, where=what,
                             remedy='Triangulate it (Blender writes triangles) and export it again.')
        return count // 3


# ---------------------------------------------------------------- reading a model

def read(source, limits=None):
    """The model of the .glb `source` (a path, or the file's bytes), checked whole (the module's notes). `limits`
    changes LIMITS' values (the tests')."""
    limits = dict(LIMITS, **(limits or {}))
    doc, binary = _container(file_bytes(source, limits['bytes']))
    f = _File(doc, binary, limits)
    instances, helpers = _split_helpers(f, f.instances(f.roots()), limits)
    # every primitive's triangles and slot, and every accessor it reads, worked out before any array is made
    plan, triangles, slots, used = [], 0, [], {}
    for k, world in instances:
        for j, p, what in f.primitives(k):
            for name, index in p['attributes'].items():
                if name in _ATTRIBUTES:
                    _attribute_type(f, name, index, what)
                    used[index] = f.accessor_shape(index, what)
            count = f.triangle_count(p, what)
            vertices = f.accessor_shape(p['attributes']['POSITION'], what)[0]
            for name in _CORNER_ATTRIBUTES:
                if name in p['attributes']:
                    if f.accessor_shape(p['attributes'][name], what)[0] != vertices:
                        raise ModelError('count', 'its %s has %d values and its positions %d' % (
                            name, f.accessor_shape(p['attributes'][name], what)[0], vertices), where=what)
            if 'indices' in p:
                used[p['indices']] = f.accessor_shape(p['indices'], what)
            triangles += count
            slot = p.get('material', -1)
            if slot not in slots:
                slots.append(slot)
            plan.append((k, world, p, what, count))
    if triangles > limits['triangles']:
        raise ModelError('limit-triangles', 'it draws %d triangles (every instance of a reused mesh counted), more than '
                         'the %d one model may have' % (triangles, limits['triangles']), limit=limits['triangles'],
                         found=triangles, remedy='Make it lighter (Decimate in Blender, or fewer copies of a mesh) or '
                         'split it into several models.')
    if len(slots) > limits['slots']:
        raise ModelError('limit-slots', 'its triangles take %d materials, more than the %d slots one model may have'
                         % (len(slots), limits['slots']), limit=limits['slots'], found=len(slots),
                         remedy='Join materials, or bake them into one texture set, and export it again.')
    work = sum(count * width * 8 for count, width, _, _ in used.values()) + triangles * 3 * 8 * 8 * 2
    if work > WORK_BYTES:
        raise ModelError('work', 'reading it would take %d MiB of memory, more than the %d MiB this reader allows'
                         % (work >> 20, WORK_BYTES >> 20), limit=WORK_BYTES, found=work,
                         remedy='Make it lighter (Decimate in Blender) or split it into several models.')
    materials = _materials(f)
    images = _images(f, limits)
    keys = ('positions', 'normals', 'uvs', 'part', 'material', 'uv2', 'tangents', 'colors', 'has_uv2', 'has_tangents',
            'has_colors')
    out = dict({k: [] for k in keys}, parts=[], instances=[])
    dropped = 0
    # (one part an instance, whatever materials its mesh's primitives draw in: a part's hull, light charts and detail
    # level are the node's, KB-169)
    part_of = {}
    for k, world, p, what, count in plan:
        if k not in part_of:
            part_of[k] = _part(f, k, world, out)
        made, gone = _primitive(f, world, p, what, materials, part_of[k])
        dropped += gone
        if made is not None:
            for key in keys:
                out[key].append(made[key])
    if dropped:
        f.note('zero-area', '%d triangle%s of no area left out' % (dropped, '' if dropped == 1 else 's'))
    if not out['positions']:
        raise ModelError('no-triangles', 'it draws no triangle%s' % (' with any area' if dropped else ''),
                         remedy='Export the objects that make the model (Blender: Limit to Selected, with the meshes '
                         'selected).')
    for key in keys:
        out[key] = np.concatenate(out[key])
    given = dict(uv2=out.pop('has_uv2'), tangents=out.pop('has_tangents'), colors=out.pop('has_colors'))
    for key in ('uv2', 'tangents', 'colors'):
        if not given[key].any():
            out[key] = None
    out['given'] = given
    _attribute_notes(f, given, len(out['positions']))
    out.update(slots=[s for s in slots if (out['material'] == s).any()], materials=materials, images=images,
               notes=f.notes, dropped=dropped, helpers=_helper_solids(f, helpers, out['parts']))
    return out


def scene_roots(source):
    """(the top-level nodes the file's scene draws from, its JSON document) of the .glb `source` (a path or its bytes),
    its container and node tree checked as read checks them (_File.roots: the default scene's, the sole scene's, or
    every node that is no node's child): model_pair.py's rule of a wreck in the same file reads the file's objects here."""
    doc, binary = _container(file_bytes(source))
    return _File(doc, binary, LIMITS).roots(), doc


def helper_of(name):
    """(kind 'hull' or 'box', the drawing node's name it is for) of a collision helper's node name (HELPER), or None."""
    m = HELPER.match(name or '')
    if not m or not m.group(2):
        return None
    return ('hull' if m.group(1).upper() == 'UCX' else 'box'), m.group(2)


def _split_helpers(f, instances, limits):
    """(the drawing instances, the helpers' [(node, world)]): a node named as a helper (HELPER) is collision, never
    drawn or counted as a triangle of the model; more than limits['helpers'] refused."""
    drawn, helpers = [], []
    for k, world in instances:
        name = f.nodes[k].get('name')
        (helpers if isinstance(name, str) and helper_of(name) else drawn).append((k, world))
    if len(helpers) > limits['helpers']:
        raise ModelError('limit-helpers', 'it gives %d collision helpers (UCX_ and UBX_ nodes), more than the %d one model '
                         'may have' % (len(helpers), limits['helpers']), limit=limits['helpers'], found=len(helpers),
                         remedy='Join small helpers into fewer convex pieces, or leave them out and let the editor fill '
                         'the model with boxes.')
    if not drawn and helpers:
        raise ModelError('no-triangles', 'it holds only collision helpers (UCX_ and UBX_ nodes) and nothing to draw',
                         remedy='Export the model\'s meshes with its helpers.')
    return drawn, helpers


def _helper_solids(f, helpers, parts):
    """Each helper's corners in the file's frame (its node's transforms composed), with its kind, the drawing node it
    is for, and whether that node is in the file: [dict(name, kind, target, matched, points (k, 3), mirrored)].
    Every corner of every primitive of its mesh counts; triangles and normals are not read. A helper of fewer than four
    distinct corners, or none off one plane, is kept with `degenerate` saying why: it gives no solid."""
    out = []
    names = set(parts)
    loose = {re.sub(r'\.\d{3}$', '', p) for p in parts}
    for k, world in helpers:
        node = f.nodes[k]
        where = _named('node', k, node)
        kind, target = helper_of(node['name'])
        mesh = f.meshes[node['mesh']]
        prims = mesh.get('primitives')
        if not isinstance(prims, list) or not prims or not all(isinstance(p, dict) for p in prims):
            raise ModelError('mesh', 'its mesh has no list of primitives', where=where)
        points = []
        for j, p in enumerate(prims):
            att = p.get('attributes')
            if not isinstance(att, dict) or 'POSITION' not in att:
                raise ModelError('mesh', 'it has no positions', where='%s primitive %d' % (where, j))
            count, width, _, a = f.accessor_shape(att['POSITION'], where)
            if a.get('type') != 'VEC3' or a.get('componentType') != FLOAT:
                raise ModelError('accessor', 'its positions are not three floats a corner', where=where)
            if sum(len(q) for q in points) + count > HELPER_POINTS:
                raise ModelError('helper', 'it has more than %d corners: a collision helper is a simple solid'
                                 % HELPER_POINTS, where=where, remedy='Simplify the helper (Decimate, or a Convex Hull of '
                                 'it) and export again.')
            points.append(f.accessor(att['POSITION'], where).astype(np.float64))
        pts = np.concatenate(points) @ world[:3, :3].T + world[:3, 3]
        if not np.isfinite(pts).all():
            raise ModelError('transform', 'its transform comes to numbers that are not finite', where=where)
        row = dict(name=node['name'][:120], kind=kind, target=target[:120], node=k,
                   matched=target in names or target in loose, points=pts,
                   mirrored=bool(np.linalg.det(world[:3, :3]) < 0))
        unique = np.unique(np.round(pts, 6), axis=0)
        span = float(np.ptp(unique, axis=0).max()) if len(unique) else 0.0
        if len(unique) < 4:
            row['degenerate'] = 'it has %d distinct corner%s, and a solid needs four' % (len(unique), '' if len(unique) == 1 else 's')
        else:
            centred = unique - unique.mean(0)
            s = np.linalg.svd(centred, compute_uv=False)
            if s[-1] <= max(span, 1e-9) * 1e-6 * math.sqrt(len(unique)):
                row['degenerate'] = 'its corners lie in one plane (or on one line), so it holds no space'
        out.append(row)
        if 'degenerate' in row:
            f.note('helper-degenerate', 'its collision helper gives no solid: %s; it is left out' % row['degenerate'], where=where)
        elif not row['matched']:
            f.note('helper-unmatched', 'its collision helper names %s, which is no drawing node of the file; it is left '
                   'out (name it UCX_ or UBX_ and a drawing node\'s name)' % target[:60], where=where)
    return out


def _attribute_notes(f, given, n):
    """What the file's second texture coordinates, tangents and vertex colours come to, said once for the file."""
    for key, words in (('uv2', 'a second set of texture coordinates (a lightmap unwrap)'), ('tangents', 'tangents'),
                       ('colors', 'vertex colours')):
        k = int(given[key].sum())
        if 0 < k < n:
            f.note('partly-' + key, '%d of its %d triangles have %s and the rest none' % (k, n, words))


def _attribute_type(f, name, index, what):
    types, components, normalized = _ATTRIBUTES[name]
    _, _, _, a = f.accessor_shape(index, what)
    if a.get('type') not in types or a.get('componentType') not in components or (
            a.get('componentType') != FLOAT and not (normalized and a.get('normalized'))):
        raise ModelError('accessor', 'its %s is %s of type %s, which glTF does not allow there' % (
            name, a.get('type'), a.get('componentType')), where=what)


def _part(f, k, world, out):
    node = f.nodes[k]
    name = node.get('name') if isinstance(node.get('name'), str) and node.get('name') else 'node %d' % k
    out['parts'].append(name[:120])
    linear = world[:3, :3]
    s = np.linalg.svd(linear, compute_uv=False)
    if not (s[0] > 0 and s[-1] > s[0] * 1e-9):
        raise ModelError('transform', 'its transform flattens what it draws (a scale of 0 on an axis)', where=_named('node', k, node),
                         remedy='Apply the scale in Blender (Object > Apply > Scale), or give it a size on every axis.')
    det = float(np.linalg.det(linear))
    out['instances'].append(dict(node=k, name=name[:120], mesh=node['mesh'], mirrored=det < 0))
    return len(out['parts']) - 1


def _primitive(f, world, p, what, materials, part):
    """One primitive of one instance: (its arrays, or None when none of its triangles has area; how many it dropped)."""
    att = p['attributes']
    pos = f.accessor(att['POSITION'], what)
    if 'indices' in p:
        idx = f.accessor(p['indices'], what).reshape(-1).astype(np.int64)
        if len(idx) and int(idx.max()) >= len(pos):
            raise ModelError('indices', 'its indices reach corner %d of the %d it has' % (int(idx.max()), len(pos)), where=what)
    else:
        idx = np.arange(len(pos), dtype=np.int64)
    tri = idx.reshape(-1, 3)
    linear, move = world[:3, :3], world[:3, 3]
    mirrored = np.linalg.det(linear) < 0
    # (only the corners the triangles use are taken, then made doubles: a reused mesh's stream is read once)
    corners = pos[tri].astype(np.float64) @ linear.T + move
    uv = f.accessor(att['TEXCOORD_0'], what)[tri].astype(np.float64) if 'TEXCOORD_0' in att else None
    uv2 = f.accessor(att['TEXCOORD_1'], what)[tri].astype(np.float64) if 'TEXCOORD_1' in att else None
    if 'TANGENT' in att:
        # (a tangent is a direction: turned by the transform itself, made unit again; its w, the bitangent's side, turns
        # with the mirror)
        raw = f.accessor(att['TANGENT'], what)[tri].astype(np.float64)
        tan = np.concatenate([raw[:, :, :3] @ linear.T, np.where(raw[:, :, 3:] < 0, -1.0, 1.0)
                              * (-1.0 if np.linalg.det(linear) < 0 else 1.0)], 2)
    else:
        tan = None
    if 'COLOR_0' in att:
        raw = f.accessor(att['COLOR_0'], what)[tri].astype(np.float64)
        col = np.concatenate([raw, np.ones(raw.shape[:2] + (1,))], 2) if raw.shape[2] == 3 else raw
        col = np.clip(col, 0.0, 1.0)
    else:
        col = None
    slot = p.get('material', -1)
    if uv is None:
        if slot >= 0 and materials[slot]['images']:
            raise ModelError('uv', 'its material %s has pictures and it has no texture coordinates' % materials[slot]['name'],
                             where=what, remedy='Unwrap it in Blender (UV > Unwrap or Smart UV Project) and export again.')
        uv = np.zeros((len(tri), 3, 2))
    if 'NORMAL' in att:
        turn = np.linalg.inv(linear).T          # normals: the inverse's transpose
        nrm = f.accessor(att['NORMAL'], what)[tri].astype(np.float64) @ turn.T
    else:
        nrm = None
    if mirrored:                                # (the front face's corners turn the other way round)
        corners, uv = corners[:, [0, 2, 1]], uv[:, [0, 2, 1]]
        nrm, uv2, tan, col = (None if a is None else a[:, [0, 2, 1]] for a in (nrm, uv2, tan, col))
    cross = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    twice = np.linalg.norm(cross, axis=1)
    edges = np.stack([corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 1], corners[:, 0] - corners[:, 2]], 1)
    longest = (edges ** 2).sum(2).max(1)
    keep = twice > 1e-7 * longest
    dropped = int((~keep).sum())
    if not keep.any():
        return None, dropped
    corners, uv, cross, twice = corners[keep], uv[keep], cross[keep], twice[keep]
    uv2, tan, col = (None if a is None else a[keep] for a in (uv2, tan, col))
    face = cross / twice[:, None]
    if nrm is None:
        nrm = np.repeat(face[:, None, :], 3, 1)
    else:
        nrm = nrm[keep]
        length = np.linalg.norm(nrm, axis=2, keepdims=True)
        flat = length[:, :, 0] < 1e-12
        if flat.any():                          # (a corner saved with no normal takes its face's)
            nrm = np.where(flat[:, :, None], face[:, None, :], nrm)
            length = np.where(flat[:, :, None], 1.0, length)
        nrm = nrm / length
    n = len(corners)
    if tan is not None:
        length = np.linalg.norm(tan[:, :, :3], axis=2, keepdims=True)
        tan = np.concatenate([np.where(length > 1e-12, tan[:, :, :3] / np.where(length > 1e-12, length, 1.0), 0.0),
                              tan[:, :, 3:]], 2)
    return dict(positions=corners, normals=nrm, uvs=uv, part=np.full(n, part, np.int64),
                material=np.full(n, slot, np.int64),
                uv2=np.zeros((n, 3, 2)) if uv2 is None else uv2, has_uv2=np.full(n, uv2 is not None),
                tangents=np.zeros((n, 3, 4)) if tan is None else tan, has_tangents=np.full(n, tan is not None),
                colors=np.ones((n, 3, 4)) if col is None else col, has_colors=np.full(n, col is not None)), dropped


def _texture(f, info, role, k, material):
    """The image index a material's texture slot names, its binding checked: the first texture coordinates, no
    transform that changes them."""
    what = '%s\'s %s picture' % (_named('material', k, material), role)
    if not isinstance(info, dict):
        raise ModelError('material', 'it is not a record', where=what)
    texture = f.item('texture', f.textures, info.get('index'), what)
    if info.get('texCoord', 0) != 0:
        raise ModelError('uv-binding', 'it is drawn with texture coordinates %r, and this reader binds pictures to the '
                         'first set only' % (info.get('texCoord'),), where=what,
                         remedy='Bake it onto the first UV map in Blender, or make that map the one it uses.')
    transform = (info.get('extensions') or {}).get('KHR_texture_transform')
    if transform is not None:
        same = (transform.get('offset', [0, 0]) == [0, 0] and transform.get('rotation', 0) == 0
                and transform.get('scale', [1, 1]) == [1, 1] and transform.get('texCoord', 0) == 0)
        if not same:
            raise ModelError('texture-transform', 'it moves, turns or scales its texture coordinates (a texture '
                             'transform), which this reader does not apply', where=what,
                             remedy='Apply the mapping to the UV map in Blender (or bake the texture) and export again.')
    if 'source' not in texture:
        kinds = ', '.join(sorted(texture.get('extensions') or {})) or 'none'
        raise ModelError('image', 'its texture has no PNG or JPEG picture (its extensions: %s)' % kinds, where=what,
                         remedy='Export the pictures as PNG or JPEG (Blender: Images > Automatic).')
    f.item('image', f.images, texture['source'], what)
    return texture['source']


def _materials(f):
    out = []
    for k, m in enumerate(f.materials):
        images = {}
        for role, keys in _ROLES:
            at = m
            for key in keys:
                at = at.get(key) if isinstance(at, dict) else None
            if at is not None:
                images[role] = _texture(f, at, role, k, m)
        pbr = m.get('pbrMetallicRoughness', {})
        if not isinstance(pbr, dict):
            raise ModelError('material', 'its pbrMetallicRoughness is not a record', where=_named('material', k, m))
        base = pbr.get('baseColorFactor', [1, 1, 1, 1])
        emissive = m.get('emissiveFactor', [0, 0, 0])
        metallic, roughness = pbr.get('metallicFactor', 1.0), pbr.get('roughnessFactor', 1.0)
        strength = ((m.get('extensions') or {}).get('KHR_materials_emissive_strength') or {}).get('emissiveStrength', 1.0)
        cutoff = m.get('alphaCutoff', 0.5)
        if not (_numbers(base, 4) and _numbers(emissive, 3) and _number(metallic) and _number(roughness)
                and _number(strength) and strength >= 0 and _number(cutoff)):
            raise ModelError('material', 'its factors are not finite numbers', where=_named('material', k, m))
        if cutoff < 0:
            # (glTF's alphaCutoff is 0 or more: at 0 every texel is kept, past 1 none; KB-174)
            raise ModelError('material', 'its alphaCutoff is %g, and glTF\'s is 0 or more' % cutoff,
                             where=_named('material', k, m), remedy='Set its alpha clip threshold to 0 to 1 (0 keeps '
                             'every texel) and export it again.')
        if m.get('alphaMode', 'OPAQUE') not in ('OPAQUE', 'MASK', 'BLEND'):
            raise ModelError('material', 'its alpha mode is none of glTF\'s', where=_named('material', k, m))
        name = m.get('name') if isinstance(m.get('name'), str) else ''
        out.append(dict(name=name[:120] or 'material %d' % k, images=images, alpha=m.get('alphaMode', 'OPAQUE'),
                        cutoff=cutoff, doubleSided=bool(m.get('doubleSided', False)),
                        factors=dict(baseColor=base, metallic=metallic, roughness=roughness,
                                     emissive=[v * strength for v in emissive])))
        if 'normal' in images and 'scale' in m['normalTexture']:
            # (glTF scales the normal picture's x and y by it before they are made unit again; KB-175)
            scale = m['normalTexture']['scale']
            if not _number(scale):
                raise ModelError('material', 'its normal picture\'s scale is not a finite number',
                                 where=_named('material', k, m))
            out[-1]['normalScale'] = float(scale)
    return out


def _images(f, limits):
    """Each picture's bytes from the file's buffer, its kind told by its first bytes and its sides read from its
    header (nothing decoded), held to the side limit."""
    from PIL import Image
    out = []
    for k, i in enumerate(f.images):
        what = _named('picture', k, i)
        if 'uri' in i:
            uri = str(i.get('uri'))
            raise ModelError('external', 'it is %s, which this reader does not open' % (
                'written into a data address' if uri.startswith('data:') else 'a file outside it (%s)' % uri[:60]),
                where=what, remedy=EXPORT)
        if 'bufferView' not in i:
            raise ModelError('image', 'it has no bytes in the file', where=what)
        view = f.view(i['bufferView'], what)
        start = view.get('byteOffset', 0)
        data = bytes(f.bin[start:start + view['byteLength']])
        mime = next((m for m, magic in PICTURES.items() if data.startswith(magic)), None)
        if mime is None:
            raise ModelError('image', 'it is not a PNG or JPEG picture', where=what,
                             remedy='Export the pictures as PNG or JPEG (Blender: Images > Automatic).')
        try:
            with Image.open(io.BytesIO(data)) as im:
                width, height = im.size
        except (OSError, ValueError, Image.DecompressionBombError) as error:
            raise ModelError('image', 'its header does not read (%s)' % error, where=what) from None
        side = max(width, height)
        if side > limits['picture']:
            raise ModelError('limit-picture', 'it is %d by %d pixels, more than the %d a side a picture may have'
                             % (width, height, limits['picture']), where=what, limit=limits['picture'], found=side,
                             remedy='Make it %d pixels a side or less (1024 is the most the game draws) and export '
                             'again.' % limits['picture'])
        name = i.get('name') if isinstance(i.get('name'), str) else ''
        out.append(dict(name=name[:120] or 'picture %d' % k, mime=mime, data=data, width=width, height=height))
    return out


def verify_pictures(model):
    """Each picture decoded once, one at a time (none larger than the side limit, so the memory one takes is bounded):
    a ModelError naming the one that doesn't decode."""
    from PIL import Image
    for k, image in enumerate(model['images']):
        try:
            with Image.open(io.BytesIO(image['data'])) as im:
                im.load()
        except (OSError, ValueError, Image.DecompressionBombError) as error:
            raise ModelError('image', 'it does not decode (%s)' % error, where='picture %d "%s"' % (k, image['name']),
                             remedy='Save it again as PNG or JPEG and export the model again.') from None


# ---------------------------------------------------------------- in the game's frame

def to_game(model, size=1.0):
    """The model's triangles in the game's frame: dict(positions, normals, uvs, uv2, tangents, colors), each (n, 3, k)
    (the last three None where the model has none): (x, y, z) -> (x, z, y), positions times UNITS_A_METRE * `size`,
    and two corners of each triangle swapped, since the change of frame mirrors (so cross(b - a, c - a) still points to
    the front). A tangent turns as a direction; its sign stays the file's: the frame's mirror turns the bitangent once
    and the game's v, which runs the other way from glTF's bitangent, once more (the asset library plan, 6.3)."""
    order, corners = [0, 2, 1], [0, 2, 1]
    tangents = model.get('tangents')
    if tangents is not None:
        tangents = np.concatenate([tangents[:, corners][:, :, order], tangents[:, corners][:, :, 3:]], 2)
    return dict(positions=model['positions'][:, corners][:, :, order] * (UNITS_A_METRE * size),
                normals=model['normals'][:, corners][:, :, order], uvs=model['uvs'][:, corners],
                uv2=None if model.get('uv2') is None else model['uv2'][:, corners], tangents=tangents,
                colors=None if model.get('colors') is None else model['colors'][:, corners])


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
    """What the model is, for a report: its triangles, parts, size and low corner in metres (the file's frame),
    islands, slots, materials, pictures and notes."""
    lo, hi = model['positions'].reshape(-1, 3).min(0), model['positions'].reshape(-1, 3).max(0)
    _, count = islands(model)
    return dict(triangles=len(model['positions']), parts=model['parts'], size=[round(float(v), 4) for v in hi - lo],
                low=[round(float(v), 4) for v in lo], islands=count, slots=list(model['slots']),
                mirrored=sum(1 for i in model['instances'] if i['mirrored']), dropped=model['dropped'],
                materials=[dict(name=m['name'], images=sorted(m['images']), alpha=m['alpha'], factors=m['factors'])
                           for m in model['materials']],
                images=[dict(name=i['name'], mime=i['mime'], bytes=len(i['data']), width=i['width'], height=i['height'])
                        for i in model['images']], notes=model['notes'])


if __name__ == '__main__':
    import sys
    print(json.dumps(facts(read(sys.argv[1])), indent=1))
