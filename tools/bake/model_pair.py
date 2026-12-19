"""A wreck in the same file (the asset library plan, 32.5's decision D26; stage B3): a .glb whose top-level objects
include some named as a wreck (`<name>_wreck` or `<name>_destroyed`, any case, Blender's `.001` on a copied name passed
over) beside others is a whole model and its wreck in one file. The rule is here alone, on the one checked reader's
scene (model_file.scene_roots): the import (tools/viewer/asset_pairs.py, which the page's import window and `mapmaker
asset import --pair` call) offers the file as a pair or as one model.

    WRECK                           the name's end that makes a top-level object part of the wreck
    is_wreck_name(name)             whether a top-level object's name names it so
    halves(data)                    None (no pair: no object of the wreck, or nothing beside them), or dict(whole,
                                    wreck): each [dict(node, name)] of the scene's top-level objects in that half, in the
                                    file's order. A collision helper (UCX_ or UBX_, model_file.helper_of) goes with the
                                    half that draws the object it names; one naming none goes with the whole.
    split(data)                     None, or dict(whole=bytes, wreck=bytes, objects=dict(whole=[names], wreck=[names])):
                                    each half a self-contained .glb holding only its own top-level objects and what they
                                    draw with (subset), each read whole by model_file.read before it is given
    subset(data, roots)             the .glb of `data` with only the top-level nodes `roots` (their indices): the scene
                                    lists them alone; the nodes, meshes, accessors, buffer views, materials, textures,
                                    samplers and pictures they use are kept, renumbered in their order, and the binary
                                    chunk holds only the views kept; animations, cameras and skins go (the reader takes
                                    no skin and plays no animation)

Both halves keep the file's origin, as one model does: the import gives both the pivot [0, 0, 0] and size 1, so the
wreck stands where the file puts it against the whole with no offset (asset_pairs.offset_between says the offset for
pivots and sizes that differ).
"""
import json
import re
import struct

import model_file

WRECK = ('_wreck', '_destroyed')
_COPY = re.compile(r'\.\d{3}$')


def is_wreck_name(name):
    """Whether a top-level object named `name` is part of the wreck (the module's notes)."""
    if not isinstance(name, str):
        return False
    base = _COPY.sub('', name.strip()).lower()
    return base.endswith(WRECK) and len(base) > min(len(w) for w in WRECK) and model_file.helper_of(name) is None


def _below(doc, root):
    """The nodes under `root` (itself first), each once."""
    nodes = doc.get('nodes') or []
    out, stack = [], [root]
    while stack:
        k = stack.pop()
        if k in out:
            continue
        out.append(k)
        stack.extend(reversed(nodes[k].get('children') or []))
    return out


def halves(data):
    """The file's two halves by the rule (the module's notes), or None."""
    roots, doc = model_file.scene_roots(data)
    nodes = doc.get('nodes') or []
    wreck, whole, helpers = [], [], []
    for k in roots:
        name = nodes[k].get('name')
        row = dict(node=k, name=name if isinstance(name, str) else 'node %d' % k)
        if isinstance(name, str) and model_file.helper_of(name):
            helpers.append(row)
        elif is_wreck_name(name):
            wreck.append(row)
        else:
            whole.append(row)
    if not wreck or not whole:
        return None
    # (a helper goes with the half that draws what it names: a node of that half's, any case, .001 passed over)
    def names_of(rows):
        out = set()
        for r in rows:
            for n in _below(doc, r['node']):
                name = nodes[n].get('name')
                if isinstance(name, str):
                    out |= {name, _COPY.sub('', name)}
        return out
    wreck_names = names_of(wreck)
    for h in helpers:
        _, target = model_file.helper_of(h['name'])
        (wreck if target in wreck_names or _COPY.sub('', target) in wreck_names else whole).append(h)
    order = {k: i for i, k in enumerate(roots)}
    return dict(whole=sorted(whole, key=lambda r: order[r['node']]), wreck=sorted(wreck, key=lambda r: order[r['node']]))


def split(data):
    """The file split into its whole model and its wreck (the module's notes), or None; a half the reader refuses
    raises its ModelError, saying which half."""
    data = model_file.file_bytes(data)
    found = halves(data)
    if found is None:
        return None
    out = dict(objects={side: [r['name'] for r in rows] for side, rows in found.items()})
    for side, rows in found.items():
        part = subset(data, [r['node'] for r in rows])
        try:
            model_file.read(part)
        except model_file.ModelError as error:
            said = model_file.ModelError(error.code, 'its %s (%s), %s' % (
                'wreck' if side == 'wreck' else 'whole model', ', '.join(out['objects'][side][:4]), error.message),
                where=None, remedy=error.remedy, **error.numbers)
            said.where = error.where
            raise said from None
        out[side] = part
    return out


# ---------------------------------------------------------------- the subset of a file
_TEXTURE_KEYS = re.compile(r'Texture$')


def _textures_in(value, out):
    """Every texture index a material's JSON names (each `...Texture` record's `index`, extensions' too)."""
    if isinstance(value, dict):
        for key, v in value.items():
            if _TEXTURE_KEYS.search(key) and isinstance(v, dict) and isinstance(v.get('index'), int):
                out.append(v['index'])
            _textures_in(v, out)
    elif isinstance(value, list):
        for v in value:
            _textures_in(v, out)
    return out


def _renumber(value, field, table):
    """`value` with each `...Texture` record's `index` put through `table` (a material's JSON)."""
    if isinstance(value, dict):
        out = {}
        for key, v in value.items():
            if _TEXTURE_KEYS.search(key) and isinstance(v, dict) and isinstance(v.get(field), int):
                v = dict(v, **{field: table[v[field]]})
            out[key] = _renumber(v, field, table)
        return out
    if isinstance(value, list):
        return [_renumber(v, field, table) for v in value]
    return value


def _pad(data, fill=b'\0', to=4):
    return data + fill * (-len(data) % to)


def subset(data, roots):
    """The .glb of `data` (a whole .glb the reader takes) with only the top-level nodes `roots` (the module's notes)."""
    doc, binary = model_file._container(model_file.file_bytes(data))
    binary = bytes(binary)
    nodes = doc.get('nodes') or []
    kept_nodes = []
    for r in roots:
        for k in _below(doc, r):
            if k not in kept_nodes:
                kept_nodes.append(k)
    node_of = {k: i for i, k in enumerate(kept_nodes)}
    meshes, accessors, materials, textures, images, samplers, views = [], [], [], [], [], [], []

    def keep(table, k):
        if k not in table:
            table.append(k)
        return table.index(k)
    out_nodes = []
    for k in kept_nodes:
        n = {key: v for key, v in nodes[k].items() if key not in ('camera', 'skin', 'weights')}
        if 'children' in n:
            n['children'] = [node_of[c] for c in n['children']]
        if 'mesh' in n:
            n['mesh'] = keep(meshes, n['mesh'])
        out_nodes.append(n)
    out_meshes = []
    for m in meshes:
        mesh = dict(doc['meshes'][m])
        prims = []
        for p in mesh.get('primitives') or []:
            p = dict(p)
            p['attributes'] = {name: keep(accessors, a) for name, a in p['attributes'].items()}
            if 'indices' in p:
                p['indices'] = keep(accessors, p['indices'])
            if 'material' in p:
                p['material'] = keep(materials, p['material'])
            p.pop('targets', None)
            prims.append(p)
        mesh['primitives'] = prims
        mesh.pop('weights', None)
        out_meshes.append(mesh)
    for m in materials:
        for t in _textures_in(doc['materials'][m], []):
            keep(textures, t)
    out_textures = []
    for t in textures:
        tex = dict(doc['textures'][t])
        if 'source' in tex:
            tex['source'] = keep(images, tex['source'])
        if 'sampler' in tex:
            tex['sampler'] = keep(samplers, tex['sampler'])
        out_textures.append(tex)
    texture_of = {t: i for i, t in enumerate(textures)}
    out_materials = [_renumber(doc['materials'][m], 'index', texture_of) for m in materials]
    out_accessors = []
    for a in accessors:
        acc = dict(doc['accessors'][a])
        if 'bufferView' in acc:
            acc['bufferView'] = keep(views, acc['bufferView'])
        acc.pop('sparse', None)      # (the reader refuses one: none is read in a file it took)
        out_accessors.append(acc)
    out_images = []
    for i in images:
        im = dict(doc['images'][i])
        if 'bufferView' in im:
            im['bufferView'] = keep(views, im['bufferView'])
        out_images.append(im)
    # the binary chunk: the views kept, in their order, each from a 16-byte boundary (every accessor's alignment kept)
    chunk, out_views = bytearray(), []
    for v in views:
        view = dict(doc['bufferViews'][v])
        start, length = view.get('byteOffset', 0), view['byteLength']
        chunk = bytearray(_pad(bytes(chunk), to=16))
        view.update(buffer=0, byteOffset=len(chunk))
        chunk += binary[start:start + length]
        out_views.append(view)
    out = {key: v for key, v in doc.items() if key not in (
        'scene', 'scenes', 'nodes', 'meshes', 'accessors', 'bufferViews', 'buffers', 'materials', 'textures', 'images',
        'samplers', 'animations', 'skins', 'cameras')}
    out['scene'] = 0
    out['scenes'] = [dict(nodes=[node_of[r] for r in roots])]
    for key, value in (('nodes', out_nodes), ('meshes', out_meshes), ('accessors', out_accessors),
                       ('bufferViews', out_views), ('materials', out_materials), ('textures', out_textures),
                       ('images', out_images), ('samplers', [doc['samplers'][s] for s in samplers])):
        if value:
            out[key] = value
    if chunk:
        out['buffers'] = [dict(byteLength=len(chunk))]
    body = _pad(json.dumps(out, separators=(',', ':')).encode('utf-8'), b' ')
    chunks = struct.pack('<I4s', len(body), b'JSON') + body
    if chunk:
        padded = _pad(bytes(chunk))
        chunks += struct.pack('<I4s', len(padded), b'BIN\x00') + padded
    return b'glTF' + struct.pack('<II', 2, 12 + len(chunks)) + chunks


__all__ = ['WRECK', 'halves', 'is_wreck_name', 'split', 'subset']
