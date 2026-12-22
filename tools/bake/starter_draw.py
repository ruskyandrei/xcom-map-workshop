"""Private drawing meshes for a New map's original planes (EXP-216).

Reuse the authored component, body, stock triangle collision and non-top slot. There are
four texture phases and a complete colour override per placement. Top coordinates are exact
eighths of a repeat. Only whole repeat offsets differ from the global field, so half-float
conversion cannot introduce a jump, even on the largest supported grid.
"""
from functools import lru_cache
import hashlib
import math
import struct

import numpy as np

import gen_mesh
import paint_field
import starter_surface as surface
import surface_paint

N = surface.EDGE // surface.STEP
HALF = surface.EDGE // 2
PACKAGE = 'XComStarterGeo'
GRASS = b'\x00\x00\xff\x00'
WHITE = b'\xff' * 4


@lru_cache(maxsize=1)
def _top():
    # Retain the original four top corners. New vertices follow the 24 stock ones.
    lookup = {(0, 0): 4, (0, N): 5, (N, N): 6, (N, 0): 7}
    for j in range(N + 1):
        for i in range(N + 1):
            lookup.setdefault((i, j), 20 + len(lookup))
    indices = []
    for j in range(N):
        for i in range(N):
            a, b, c, d = lookup[i, j], lookup[i, j + 1], lookup[i + 1, j + 1], lookup[i + 1, j]
            indices.extend((a, b, c, c, d, a))
    return tuple(lookup.items()), indices, np.array(list(lookup), dtype=np.int32) * surface.STEP


def phase(block):
    x, y = block['bounds'][:2]
    return ((y + 480) / 192) % 1, ((480 - x) / 192) % 1


def _stock_lod(original):
    lod, = original['lods']
    if (lod['vertexCount'] != 24 or len(lod['sections']) != 1 or len(lod['indices'][1]) != 36
            or lod['indices'][1][6:12] != [4, 5, 6, 6, 7, 4]
            or lod['positions'][4:8] != [(-432, -432, 2), (-432, 432, 2), (432, 432, 2), (432, -432, 2)]):
        raise ValueError('The starter mesh has an unexpected top or side section.')
    return lod


def _chart(lo, hi, i, j):
    """Pad each edge of the stock top by two texels in its signed UV1 direction (EXP-216)."""
    def axis(k, t):
        margin = math.copysign(2 / 62, hi[k] - lo[k])
        return lo[k] + margin + (hi[k] - lo[k] - 2 * margin) * (t / N)
    return axis(0, j), axis(1, i)


def stock_geometry(original):
    """A private copy with only the four top UV1s changed. Keep stock colours, UV0 and body."""
    lod = _stock_lod(original)
    verts = lod['vertices'][:]
    lo, hi = verts[4][2][1], verts[6][2][1]
    expected = ((.010, .990), (.497, .990), (.497, .503), (.010, .503))
    for k, (i, j) in enumerate(((0, 0), (0, N), (N, N), (N, 0)), 4):
        tangent, normal, (texture, uv) = verts[k]
        if any(abs(v - ref) > .001 for v, ref in zip(uv, expected[k-4])):
            raise ValueError('The original starter lightmap chart has changed.')
        verts[k] = (tangent, normal, [texture, _chart(lo, hi, i, j)])
    return dict(original, lods=[dict(lod, vertices=verts)])


def geometry(original, material, offset):
    """The two-section mesh written by Build and drawn by the editor."""
    lod = _stock_lod(original)
    count = surface.VERTICES
    positions = lod['positions'][:] + [None] * (count - 24)
    verts = lod['vertices'][:] + [None] * (count - 24)
    tangent, normal, (_, lo) = verts[4]
    hi = verts[6][2][1]
    points, indices, _ = _top()
    for (i, j), idx in points:
        positions[idx] = (i * surface.STEP - HALF, j * surface.STEP - HALF, 2)
        verts[idx] = (tangent, normal, [(offset[0] + j / 8, offset[1] - i / 8), _chart(lo, hi, i, j)])
    side = lod['indices'][1][:6] + lod['indices'][1][12:]
    sec = lod['sections'][0]
    sections = [dict(sec, triangles=10, fragments=[(0, 10)]),
                dict(sec, material=material, slot=1, first=30, triangles=2*N*N, minVertex=4,
                     maxVertex=count-1, fragments=[(30, 2*N*N)])]
    colours = [WHITE]*4 + [GRASS]*4 + [WHITE]*16 + [GRASS]*(count - 24)
    drawn = dict(lod, sections=sections, positionHead=[12, count], positions=positions,
                 vertexHead=count, vertices=verts, colourHead=[4, count], colourArray=(4, count),
                 colours=colours, vertexCount=count, indices=(2, side + indices))
    guid = hashlib.md5(b'starter-1' + original['tail']['guid'] + struct.pack('<ff', *offset)).digest()
    return dict(original, lods=[drawn], tail=dict(original['tail'], guid=guid))


def regions(starter, extent):
    """Conservative stroke bounds, shared for the whole layout."""
    operations = starter.get('surfacePaint', {}).get('surfaces') or []
    if not operations:
        return []
    return [(stroke, bound) for stroke in operations[0]['strokes']
            if (bound := surface_paint.affected(stroke, extent))]


def local_strokes(block, areas):
    a, b, c, d = block['clip']
    x, y, _ = block['location']
    return [s for s, (x0, y0, x1, y1) in areas if x0 <= c and y0 <= d and x1 >= a and y1 >= b
            and not any(l <= x < r and t <= y < bottom for l, t, r, bottom in s['clip'].get('excluded', []))]


def colours(block, strokes):
    """BGRA per vertex, including the original component's unpainted sides and underside."""
    _, _, pos = _top()
    xy = pos + block['bounds'][:2]
    x0, y0, x1, y1 = block['clip']
    used = (xy[:, 0] >= x0) & (xy[:, 1] >= y0) & (xy[:, 0] <= x1) & (xy[:, 1] <= y1)
    result = np.zeros((len(xy), 4), dtype=np.uint8)
    result[:, 2] = 255
    if strokes:
        # The verified holder reads red as grass over dirt and green as leaves.
        result[used, 1:3] = paint_field.channels(strokes, xy[used])[:, ::-1]
    return WHITE*4 + result[:4].tobytes() + WHITE*16 + result[4:].tobytes()


def owners(p, layout, dimensions, records=None):
    """Check actual ownership after shell.resize, before any placement redirects."""
    import native_copy
    import starter_lighting
    import world_grid
    grid = world_grid.decode(world_grid.container_of(p)[1])
    if tuple(dimensions) != tuple(grid['dims']):
        raise ValueError('The built grid differs from the starter surface layout.')
    floors = grid['stores'][world_grid.FLOOR_STORE]
    active = {tuple(b['block']): b for b in layout['blocks']}
    found = {}
    for ci, lm in starter_lighting.planes(p):
        ai = p.exports[ci-1]['outer']
        key = surface.block_at(p.effective(ai, 'Location'))
        block = active.get(key)
        if not block:
            continue  # retained outside a smaller grid, or detached by an authored edit
        if (key in found or p.effective(ai, 'StaticMeshComponent') != ci
                or block['actor'] and (block['actor'] != p.name(ai) or block['component'] != p.name(ci))
                or p.effective(ai, 'Rotation') not in (None, [0, 0, 0])
                or p.effective(ai, 'DrawScale') not in (None, 1)
                or p.effective(ai, 'DrawScale3D') not in (None, [1, 1, 1])
                or p.effective(ci, 'Translation') not in (None, [0, 0, 0])
                or p.effective(ci, 'Rotation') not in (None, [0, 0, 0])
                or p.effective(ci, 'Scale3D') not in (None, [1, 1, 1])
                or native_copy.static_mesh(p, ci) != p.by_name[surface.PLANE]):
            raise ValueError('A starter block has a different actor, component, mesh or transform.')
        found[key] = (ai, ci)
        if records is not None:
            records[ci] = lm
    for key in active:
        if key not in found:
            raise ValueError('Starter block %s has no live ground component.' % (key,))
        x0, y0 = (k * surface.SIDE for k in key)
        for y in range(y0, min(y0 + surface.SIDE, dimensions[1])):
            for x in range(x0, min(x0 + surface.SIDE, dimensions[0])):
                data, present = floors.get((x, y, 0), (None, False))
                if not present or world_grid.floor_actor(data) != found[key][0]:
                    raise ValueError(f'Starter ground has a missing or different floor at tile {x}, {y}.')
    return found


def _redirect(grow, p, walker, ci, idx, mat, data, bias=None):
    import lighting_records
    import native_lights
    import props
    e = p.exports[ci-1]
    off = e['off']
    start = props.props_start(p.data, e, p.names) - off
    raw = bytearray(grow.export_data(ci))
    if mat is None:
        if bias:
            at, pair = bias
            struct.pack_into('<2f', raw, at - off, *pair)
        raw = native_lights.set_property(walker, grow, raw, start, 'StaticMesh', 'ObjectProperty', None, struct.pack('<i', idx))
        grow.relocate(ci, bytes(raw))
        return
    lod, = lighting_records.component_lods(p, ci)[0]['lods']
    if lod['overrideVertexColors'] or len(data) != surface.VERTICES * 4:
        raise ValueError('Unexpected starter ground colour array.')
    n = surface.VERTICES
    raw[lod['overrideVertexColorsOffset']-off:lod['overrideVertexColorsEnd']-off] = b'\x01' + struct.pack('<4I', 4, n, 4, n) + data
    original, = p.refs(p.effective(ci, 'Materials'))
    if p.name(original) != 'GroundCemetery.Materials.Grass_GreenYellow':
        raise ValueError('The starter ground material override has changed.')
    raw = native_lights.set_property(walker, grow, raw, start, 'Materials', 'ArrayProperty', None,
                                     struct.pack('<3i', 2, original, mat))
    raw = native_lights.set_property(walker, grow, raw, start, 'StaticMesh', 'ObjectProperty', None, struct.pack('<i', idx))
    grow.relocate(ci, bytes(raw))


def write(src, dest, doc, layout, *, quick=False):
    """Redirect only the checked components in a scratch copy before the native edit and lighting."""
    import frac_walls
    import material_source
    import native_copy
    import package_grow
    from package import Package, link_caches
    p = Package(src)
    assigned = 'starterSurface' in doc
    records = {} if quick and not assigned else None
    actual = owners(p, layout, surface.dimensions(doc), records)
    mat = None
    if assigned:
        mat = material_source.find(p, surface_paint.MATERIAL)
        frac_walls.check_ground_material(p, mat)
    stock = p.by_name[surface.PLANE]
    original = gen_mesh.read(p, stock)
    grass = None if assigned else stock_geometry(original)
    skipped = list(layout['skipped'])
    if records is not None:
        import starter_lighting
        uv = [v[2][1] for v in grass['lods'][0]['vertices'][4:8]]
        targets = starter_lighting.quick_biases(p, records, uv)
        if not targets:
            return None
    grow = package_grow.Grower(str(src))
    walker = native_copy.Walker(p, grow)
    phases = sorted({phase(b) for b in layout['blocks']}) if assigned else [None]
    names = ['Starter_%d_%d' % (2*u, 2*v) for u, v in phases] if assigned else ['Starter_Grass']
    parent = frac_walls._package(grow, p, names, package=PACKAGE, bodies=False)
    meshes = {}
    for n, (offset, name) in enumerate(zip(phases, names), 1):
        m = geometry(original, mat, offset) if assigned else grass
        head = struct.pack('<i', n) + grow.export_data(stock)[4:original['start']]
        data = head + gen_mesh.write(m, grow.next_offset()+len(head), licensee=grow.h['lic'])
        idx = grow.add_export(stock, data, number=0, name_index=grow.name(name))
        grow.entries[idx-1].put('<i', 8, parent)
        meshes[offset] = idx
    areas = regions(doc['starterSurface'], layout['bounds']) if assigned else []
    bindings = []
    for b in layout['blocks']:
        ai, ci = actual[tuple(b['block'])]
        data = colours(b, local_strokes(b, areas)) if assigned else None
        binding = dict(actor=p.name(ai), component=p.name(ci), block=b['block'])
        bias = None
        if records is not None:
            if ci not in targets:
                skipped.append(dict(b, reason='No matching clear Quick lightmap rectangle.'))
                continue
            if targets[ci] != tuple(records[ci]['coordinateBias']):
                bias = records[ci]['coordinateBiasOffset'], targets[ci]
                binding['quickBias'] = list(targets[ci])
        _redirect(grow, p, walker, ci, meshes[phase(b) if assigned else None], mat, data, bias)
        if assigned:
            binding['colours'] = hashlib.sha256(data).hexdigest()
        bindings.append(binding)
    dest.parent.mkdir(parents=True, exist_ok=True)
    grow.write(str(dest))
    link_caches(dest.parent, src.parent)
    if not assigned:
        return dict(stock=True, meshes=1, placements=bindings, blocks=len(bindings), skipped=skipped)
    return dict(meshes=len(meshes), placements=bindings, skipped=layout['skipped'], **layout['forecast'])
