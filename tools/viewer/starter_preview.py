"""Read the verified New map once, then draw a starter block in the same mesh as Build.

A request carries its project source binding, never a file path. Repeated blocks share one of
four phases. An unchanged paint field on the same phase needs no new GLB encoding.
"""
from functools import lru_cache
import hashlib
import json

import generated
import mesh
import new_map
import paths

paths.use('bake', 'upk')
import gen_mesh  # noqa: E402
import starter_draw  # noqa: E402
import starter_surface  # noqa: E402
from package import Package  # noqa: E402


def _stamp(path):
    s = path.stat()
    return (s.st_size, s.st_mtime_ns, s.st_ino)


class _Template:
    """Identity key belonging to one verified source, shared while that source is cached."""
    def __init__(self, mesh):
        self.mesh = mesh


@lru_cache(maxsize=3)
def _source(game, imported, cache, key):
    recipe, source = json.loads(key)
    entry = new_map.ensure(game, imported, cache, recipe, source)
    package = entry['package']
    scene_path = entry['exportPath'] / 'scene.json'
    scene = json.loads(scene_path.read_bytes())
    doc = dict(source=source, blankBase=recipe)
    checked = starter_surface.layout(doc, scene)
    p = Package(package)
    starter_draw.owners(p, checked, recipe['grid'])
    stock = gen_mesh.read(p, p.by_name[starter_surface.PLANE])
    return scene, _Template(stock), [(path, _stamp(path)) for path in (scene_path, package)]


@lru_cache(maxsize=4)
def _read(game, imported, cache, key):
    doc = json.loads(key)
    starter_surface.dimensions(doc)
    binding = json.dumps((doc['blankBase'], doc['source']), sort_keys=True)
    scene, stock, files = _source(game, imported, cache, binding)
    result = starter_surface.layout(doc, scene)
    areas = starter_draw.regions(doc.get('starterSurface', {}), result['bounds'])
    # Hash a long stroke just once, even if it crosses the whole map. Unpainted blocks
    # share one of four base meshes, including the partial blocks on an outside edge.
    strokes = {id(s): _digest(s) for s, _ in areas}
    for block in result['blocks']:
        local = [strokes[id(s)] for s in starter_draw.local_strokes(block, areas)]
        block['preview'] = _digest([starter_draw.phase(block), block['clip'] if local else None, local])
    return result, stock, files, areas


def _digest(value):
    return hashlib.sha256(json.dumps(value, separators=(',', ':'), sort_keys=True).encode()).hexdigest()


def _request(request, game, imported, cache):
    if not isinstance(request, dict) or not isinstance(request.get('document'), dict):
        raise ValueError('Give the New map document for starter ground.')
    if not game or not imported or not cache:
        raise ValueError('Starter ground needs a game, a local source folder and an export cache.')
    key = json.dumps(request['document'], separators=(',', ':'), sort_keys=True, allow_nan=False)
    result, stock, files, areas = _read(game, imported, cache, key)
    if any(_stamp(path) != saved for path, saved in files):
        _source.cache_clear()
        _read.cache_clear()
        _encoded.cache_clear()
        raise ValueError('The starter source changed. Reopen the map before painting.')
    return result, stock, areas


def layout(request, game, imported, cache):
    """POST body {document}. Actors are null on new blocks supplied by a future shell resize."""
    return _request(request, game, imported, cache)[0]


@lru_cache(maxsize=96)
def _encoded(stock, offset, colours):
    drawn = starter_draw.geometry(stock.mesh, 1, offset)
    drawn['lods'][0]['colours'] = [colours[i:i+4] for i in range(0, len(colours), 4)]
    return mesh.glb_bytes(generated.viewer_mesh(dict(mesh=drawn)))


def glb(request, game, imported, cache):
    """POST body {document, block:[column,row]}. Slots 0 and 1 are the stock sides and native top."""
    result, stock, areas = _request(request, game, imported, cache)
    key = request.get('block')
    if not result['assigned'] or not isinstance(key, list) or len(key) != 2 or not all(type(k) is int for k in key):
        raise ValueError('Assign a starter material and give the block column and row.')
    block = next((b for b in result['blocks'] if b['block'] == key), None)
    if not block:
        raise ValueError('This block has no active starter plane.')
    strokes = starter_draw.local_strokes(block, areas)
    data = starter_draw.colours(block, strokes)
    return _encoded(stock, starter_draw.phase(block), data)
