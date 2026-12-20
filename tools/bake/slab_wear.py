"""Sample wear on intact, cleaned slab meshes before visibility or prior blast cuts.

Match the shared top edge to the whole slab's lattice on both pieces (EXP-219).
Split long top triangles for smaller brushes. Never split a side, underside or fragment.
"""
import copy
import math

import numpy as np

import paint_field
import slab_cells
import slab_paint
import surface_paint


def donor(p, comp, template, slab):
    """Identify the actual component and material in the staged destination."""
    import frac_walls
    import material_facts
    import material_programs
    import shader_cache

    mesh = slab['look']['mesh']
    floor = slab_paint.FLOORS[mesh]
    materials = p.effective(comp, 'Materials')
    slots = p.refs(materials) if materials else []
    if (not slots or slots[0] <= 0 or p.name(slots[0]) != floor['material']
            or p.name(p.effective(comp, 'StaticMesh')) != mesh):
        raise ValueError('The original floor component and its intact material are required for wear.')
    m = slots[0]
    how, base, switches, owner = material_programs.shader_key(p, m)
    wood = mesh == slab_paint.WOOD
    physical = p.own(m, 'PhysMaterial')
    parent = p.own(m, 'Parent')
    if (how != 'instance' or owner != m or shader_cache.guid_text(base) != '10885411451e464d15d118af9a575e99'
            or switches != [('Damaged', False, False), ('DualDiffuse', True, True),
                            ('UseDestructionAlpha', True, False), ('Refelction', False, False)]
            or not parent or p.name(parent) != 'GEN_MaterialParents.Master_Materials.BLDG_Floors'
            or not physical or p.name(physical) != 'PhysicalMaterials.PM_' + ('Wood' if wood else 'Masonry')):
        raise ValueError('Floor wear needs the verified intact material, damage mask and physical surface.')
    normal = 'WoodFloorC_NORM' if wood else 'FloorTileB_White_NRM'
    textures = dict(Diffuse_Base='WoodFloorDComRest_DIFF' if wood else 'FloorTileB_White_DIF',
                    Diffuse_Mod='WoodFloorA_Charred_DIF' if wood else 'FloorTileB_WhiteDirty_DIF',
                    Normal_Base=normal, Normal_Mod=normal)
    if material_facts.parameters(p, m)['textures'] != {k: 'TexLibrary_Floor.Textures.' + v for k, v in textures.items()}:
        raise ValueError('The intact and worn floor textures have changed.')
    placement = frac_walls.donor_paint(p, comp, template)
    if not placement:
        raise ValueError('The verified floor component has no vertex colour override.')
    return placement


def _between(a, b, t):
    return tuple(x + t * (y-x) for x, y in zip(a, b))


def _vertex(lod, colours, a, b, t):
    positions, vertices = lod['positions'], lod['vertices']
    n = len(positions)
    if vertices[a][:2] != vertices[b][:2]:
        raise ValueError('Unexpected floor tangent change at a split edge.')
    positions.append(_between(positions[a], positions[b], t))
    vertices.append((*vertices[a][:2], [_between(u, v, t) for u, v in zip(vertices[a][2], vertices[b][2])]))
    for array in colours:
        array.append(bytes(round(v) for v in _between(array[a], array[b], t)))
    lod.update(positionHead=[12, n+1], vertexHead=n+1, vertexCount=n+1, colourHead=[4, n+1], colourArray=(4, n+1))
    return n


def _insert(lod, colours, tri, edge, t):
    """Split one edge in its original fragment. Carry the split through both colour arrays."""
    indices = lod['indices'][1]
    abc = indices[tri:tri+3]
    a, b, c = abc[edge:] + abc[:edge]
    n = _vertex(lod, colours, a, b, t)
    indices[tri:tri+3] = [a, n, c, n, b, c]
    for section in lod['sections']:
        if section['first'] <= tri < section['first'] + 3 * section['triangles']:
            section['maxVertex'] = n
            section['triangles'] += 1
        if section['first'] > tri:
            section['first'] += 3
        section['fragments'] = [(start + 3 * (start > tri), length + (start <= tri < start + 3 * length))
                                for start, length in section['fragments']]


def _refine(lod, colours, diameter):
    """Subdivide long top triangles in place within each fragment for smaller brushes.

    A fragment covering two tiles can otherwise miss a path down its centre. Longest-edge
    bisection introduces the same midpoints on either side of every shared edge. A repeated
    corner in two fragments stays separate, with each fragment's own damage bytes and UVs.
    """
    if diameter >= 288:
        return
    step = max(24., diameter / 2)
    pos, vertices = lod['positions'], lod['vertices']
    before, after = lod['indices'][1], []
    midpoints = {}

    def emit(a, b, c):
        edges = ((a, b, c), (b, c, a), (c, a, b))
        length, p, q, r = max((math.dist(pos[i], pos[j]), i, j, k) for i, j, k in edges)
        if length <= step + 1.e-6:
            after.extend((a, b, c))
            return
        key = min(p, q), max(p, q)
        if key not in midpoints:
            if len(pos) >= 60_000:
                raise ValueError('This detail needs too many floor vertices. Use a larger brush or a smaller slab.')
            midpoints[key] = _vertex(lod, colours, p, q, .5)
        n = midpoints[key]
        emit(p, n, r)
        emit(n, q, r)

    for section in lod['sections']:
        first = len(after)
        fragments = []
        for start, count in section['fragments']:
            at = len(after)
            for i in range(start, start + count*3, 3):
                abc = before[i:i+3]
                if all(vertices[v][1][2] == 255 for v in abc):
                    emit(*abc)
                else:
                    after.extend(abc)
            fragments.append((at, (len(after)-at)//3))
        section.update(first=first, triangles=(len(after)-first)//3, fragments=fragments)
        if len(after) != first:
            section.update(minVertex=min(after[first:]), maxVertex=max(after[first:]))
    lod['indices'] = (2, after)


def conform(lod, slab, colours, paint):
    _match(lod, slab, colours)
    strokes = paint['surfaces'][0]['strokes']
    _refine(lod, colours, min((min(s['size']) for s in strokes if 'size' in s), default=288))


def _match(lod, slab, colours):
    """A missing knot on a long tile across a cut otherwise yields two different brush samples."""
    if 'whole' not in slab:
        return
    import frac_slab
    layout = frac_slab.free_layout(slab)
    tile = layout.t
    eps = 1.e-5
    positions, vertices = lod['positions'], lod['vertices']
    indices = lod['indices'][1]
    limits = slab_cells.extent(slab)

    def split(tri):
        abc = indices[tri:tri+3]
        if not all(vertices[i][1][2] == 255 for i in abc):
            return False
        for edge in range(3):
            a, b = (positions[abc[k % 3]] for k in (edge, edge + 1))
            for fixed in (0, 1):
                val = a[fixed]
                if abs(val-b[fixed]) > eps or val not in layout.box[fixed*2:fixed*2+2]:
                    continue
                lo, hi = limits[fixed*2:fixed*2+2]
                if not lo + eps < val + layout.origin[fixed] < hi - eps:
                    continue
                axis = 1-fixed
                offset = layout.origin[axis]
                left, right = sorted((a[axis], b[axis]))
                snap = (layout.sx, layout.sy)[axis]
                for i in range(math.floor((left + offset)/tile), math.ceil((right + offset)/tile) + 1):
                    at = i*tile - offset
                    if left + eps < at < right - eps and left + eps < (at := snap(at)) < right - eps:
                        _insert(lod, colours, tri, edge, (at - a[axis]) / (b[axis] - a[axis]))
                        return True
        return False

    k = 0
    while k < len(indices):
        if not split(k):
            k += 3


def apply(built, slab, placement):
    """Update native mesh colours and the effective component override, each from its own baseline."""
    import frac_walls
    target = dict(kind='fracSlab', version=3, slab=slab)
    paint = slab['surfacePaint']
    surface_paint.validate(paint, target)
    lod = built['mesh']['lods'][0]
    override = frac_walls.painted(placement, built)
    baseline = copy.deepcopy(lod) if any(s['op'] == 'erase' for s in paint['surfaces'][0]['strokes']) else None
    arrays = [lod['colours'], override]
    conform(lod, slab, arrays, paint)
    ix = [i for i, v in enumerate(lod['vertices']) if v[1][2] == 255]
    if not ix or any(abs(lod['positions'][i][2] - slab['z1']) > 1.e-4 for i in ix):
        raise ValueError('The top of this floor differs from the verified wear surface.')
    xy = np.array([lod['positions'][i][:2] for i in ix]) + slab_cells.origin(slab)
    layer = slab_paint.FLOORS[slab['look']['mesh']]
    changed = False
    for colours in arrays:
        original = np.asarray([colours[i][2] for i in ix], dtype=float)
        red = paint_field.wear(paint['surfaces'][0]['strokes'], xy, original, layer['target'])
        changed = changed or np.any(red != original)
        for index, value in zip(ix, red):
            c = colours[index]
            colours[index] = c[:2] + bytes([value]) + c[3:]
    if baseline and not changed:
        lod.update(baseline)
        override = override[:lod['vertexCount']]
    built['counts'].update(vertices=lod['vertexCount'], triangles=len(lod['indices'][1]) // 3)
    built['wearColours'] = override
