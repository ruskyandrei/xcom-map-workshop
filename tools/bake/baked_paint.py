"""Bounded opaque image pages for a flat GroundForest top. One receiving actor keeps its collision."""
import copy
import math

import surface_paint

SIDE, BORDER = 512, 8
TILES = 8
MAX_PAGES = 16
SLOTS = {'grass': 'Grass', 'earth': 'Dirt', 'leaves': 'Leaves'}
PHYS = 'PhysicalMaterials.PM_Grass'
BYTES = sum(max(4, SIDE >> level)**2 // 2 for level in range(10))


def is_baked(paint):
    zones = paint.get('surfaces') if isinstance(paint, dict) else None
    spec = zones[0].get('palette') if isinstance(zones, list) and zones and isinstance(zones[0], dict) else None
    return isinstance(spec, dict) and spec.get('mode') == 'baked'


def shape_of(item):
    g = item.get('generated') or {}
    shape = g.get('ground') if g.get('kind') == 'ground' else None
    return shape if shape and is_baked(shape.get('surfacePaint')) else None


def palette(layers):
    """Add the fixed recipe and named slots. An omitted source uses the holder's own picture."""
    if not isinstance(layers, list) or len(layers) not in (2, 3):
        raise ValueError('A baked palette needs grass, earth and optionally leaves.')
    rows = []
    for layer, (name, slot) in zip(layers, SLOTS.items()):
        if (not isinstance(layer, dict) or layer.keys() - {'id', 'slot', 'source', 'mapping'}
                or layer.get('id') != name or layer.get('slot', slot) != slot):
            raise ValueError('Baked layers use grass, earth and optionally leaves in that order.')
        if 'source' in layer:
            import asset_refs
            ref = layer['source']
            if asset_refs.reference_problem(ref) or 'asset' not in ref:
                raise ValueError('A baked picture needs a material asset and revision.')
        if 'mapping' in layer:
            m = layer['mapping']
            if (not isinstance(m, dict) or m.keys() - {'mode', 'u', 'v', 'turn'} or m.get('mode') != 'size'
                    or not all(surface_paint._number(m.get(k)) and abs(m[k]) >= .01 for k in ('u', 'v'))
                    or not surface_paint._number(m.get('turn', 0))):
                raise ValueError('Use size with nonzero u and v repeats and optional turn in degrees.')
        rows.append(dict(copy.deepcopy(layer), slot=slot))
    return dict(mode='baked', material=dict(game=surface_paint.MATERIAL),
                recipe=dict(id='baked-ground', version=1), layers=rows)


def _grid(generated):
    x0, y0, x1, y1 = surface_paint.check_target(generated)
    g = generated.get('ground') or {}
    if g.get('shape') != 'patch' or (g.get('look') or {}).get('material') != surface_paint.MATERIAL:
        raise ValueError('Baked painting needs a flat GroundForest patch.')
    nx, ny = (max(1, math.ceil(w/(TILES*96))) for w in (x1-x0, y1-y0))
    if nx*ny > MAX_PAGES:
        raise ValueError('This baked surface needs %d pages. Use at most %d per patch.' % (nx*ny, MAX_PAGES))
    return nx, ny


def validate(paint, generated, totals):
    _grid(generated)
    if (paint.keys() != {'version', 'surfaces'} or type(paint.get('version')) is not int or paint['version'] != 1
            or len(paint['surfaces']) != 1):
        raise ValueError('Baked ground needs one version 1 paint surface.')
    s = paint['surfaces'][0]
    if (s.keys() != {'zone', 'origin', 'palette', 'detail', 'strokes'} or s['zone'] != 'top'
            or not surface_paint._vector(s['origin'], 2) or s['origin'] != [0, 0] or s['detail'] != 'standard'):
        raise ValueError('Baked ground needs the top surface, origin [0, 0] and standard detail.')
    spec = s['palette']
    if spec != palette(spec.get('layers')) or type(spec['recipe']['version']) is not int:
        raise ValueError('Use the matching baked ground palette.')
    surface_paint.read_surface(s, totals, leaves=len(spec['layers']) == 3)


def forecast(paint, generated):
    surface_paint.validate(paint, generated)
    nx, ny = _grid(generated)
    active_pages(generated['ground'], paint)
    n = nx * ny
    return dict(vertices=16 + 4*n, triangles=8 + 2*n, pages=n, bytes=3*n*BYTES)


def pages(shape):
    """Equal footprints keep the grid and gutters continuous, even on noninteger extents."""
    g = dict(kind='ground', ground=shape, version=3)
    nx, ny = _grid(g)
    x0, y0, x1, y1 = surface_paint.check_target(g)
    xs = [x0 + (x1-x0)*k/nx for k in range(nx)] + [x1]
    ys = [y0 + (y1-y0)*k/ny for k in range(ny)] + [y1]
    return [dict(slot=j*nx+i+1, column=i, row=j, bounds=[xs[i], ys[j], xs[i+1], ys[j+1]])
            for j in range(ny) for i in range(nx)]


def active_pages(shape, paint):
    """Bound the combined sampling work before rendering. Account for gutters and smooth kernels."""
    import paint_field
    strokes = paint['surfaces'][0]['strokes']
    smoothing = any(s['op'] == 'smooth' for s in strokes)
    out, work = [], 0
    for page in pages(shape):
        x0, y0, x1, y1 = page['bounds']
        pad = BORDER / (SIDE - 2*BORDER)
        u, v = (x1-x0)*pad, (y1-y0)*pad
        rect = (x0-u, y0-v, x1+u, y1+v)
        local = strokes if smoothing else [s for s in strokes if surface_paint.affected(s, rect)]
        work += SIDE * SIDE * len(local)
        if work > 2 * paint_field.MAX_VISITS:
            raise ValueError('Too many brush operations overlap these baked pages. Use fewer strokes or a smaller patch.')
        out.append((page, local))
    return out


def refine(out, shape):
    """Draw each page once. Keep the four original corner indices, UV1, sides and collision tree."""
    import made_mesh
    lod = out['mesh']['lods'][0]
    if (lod['vertexCount'] != 20 or len(lod['sections']) != 1 or lod['indices'][1][:6] != [0, 2, 1, 0, 3, 2]):
        raise ValueError('The ground no longer matches the baked page template.')
    indices = lod['indices'][1][6:]
    section = lod['sections'][0]
    sections = [dict(section, triangles=8, minVertex=4, maxVertex=19, fragments=[(0, 8)])]
    positions, vertices, colours = lod['positions'], lod['vertices'], lod['colours']
    a, b, _, d = (v[2][1] for v in vertices[:4])
    x0, y0, x1, y1 = (shape[k] for k in ['x0', 'y0', 'x1', 'y1'])
    z = positions[0][2]
    corners = {(x0, y0): 0, (x1, y0): 1, (x1, y1): 2, (x0, y1): 3}
    tangent, normal = made_mesh._packed([1., 0., 0.], 128), made_mesh._packed([0., 0., 1.], 255)
    low, high = BORDER / SIDE, 1 - BORDER / SIDE
    for page in pages(shape):
        left, bottom, right, top = page['bounds']
        ids = []
        for x, y, u, v in [(left, bottom, low, low), (right, bottom, high, low),
                            (right, top, high, high), (left, top, low, high)]:
            ix = corners.get((x, y), len(vertices))
            if ix == len(vertices):
                positions.append((x, y, z))
                vertices.append(None)
                colours.append(colours[0])
            s, t = (x-x0)/(x1-x0), (y-y0)/(y1-y0)
            uv1 = tuple(p + s*(q-p) + t*(r-p) for p, q, r in zip(a, b, d))
            vertices[ix] = (tangent, normal, [(u, v), uv1])
            ids.append(ix)
        sections.append(dict(section, slot=page['slot'], first=len(indices), triangles=2,
                             minVertex=min(ids), maxVertex=max(ids), fragments=[(len(indices), 2)]))
        indices.extend(ids[k] for k in (0, 2, 1, 0, 3, 2))
    n = len(vertices)
    lod.update(positionHead=[12, n], vertexHead=n, vertexCount=n, colourHead=[4, n], colourArray=(4, n),
               sections=sections, indices=(2, indices))
    out['counts'].update(vertices=n, triangles=len(indices)//3)
