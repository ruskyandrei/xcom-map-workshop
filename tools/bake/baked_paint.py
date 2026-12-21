"""Opaque image pages on made ground. One receiving actor keeps its sides and collision."""
import copy
import math

import surface_paint

SIDE, BORDER = 512, 8
TILES = 8
MAX_PAGES = 16
TEXTURE_PAGES = 256
SLOTS = {'grass': 'Grass', 'earth': 'Dirt', 'leaves': 'Leaves'}
PHYS = 'PhysicalMaterials.PM_Grass'
BYTES = sum(max(4, SIDE >> level)**2 // 2 for level in range(10))
BYTES_256 = sum(max(4, 256 >> level)**2 // 2 for level in range(9))


def is_baked(paint):
    zones = paint.get('surfaces') if isinstance(paint, dict) else None
    spec = zones[0].get('palette') if isinstance(zones, list) and zones and isinstance(zones[0], dict) else None
    return isinstance(spec, dict) and spec.get('mode') == 'baked'


def is_texture(paint):
    if not is_baked(paint):
        return False
    recipe = paint['surfaces'][0]['palette'].get('recipe')
    return isinstance(recipe, dict) and recipe.get('id') == 'texture-ground'


def texture_bounds(generated):
    """Free ground in its own plane, independent of native vertex-paint support."""
    return surface_paint.check_target(generated, texture=True)


def base_source(generated):
    """Resolve a document assignment before the compiler strips it from the mesh numbers."""
    import asset_refs
    import ground
    texture_bounds(generated)
    shape = generated['ground']
    zones = shape.get('materials', {})
    if not isinstance(zones, dict) or zones.keys() - {'top'} or generated.get('materials', {}) != {}:
        raise ValueError('The ground takes one material on its top and sides.')
    look = ground.DEFAULT_LOOK if shape.get('plain') else shape.get('look', ground.DEFAULT_LOOK)
    if isinstance(look, dict):
        import looks
        looks.check_look('ground', look)
        material = look['material']
    elif isinstance(look, str) and look in ground.LOOKS:
        material = ground.LOOKS[look]['material']
    else:
        raise ValueError('Choose a ground look or Plain before painting.')
    top = zones.get('top', {'material': {'game': material}})
    if not isinstance(top, dict) or asset_refs.reference_problem(top.get('material')):
        raise ValueError('The ground top needs a game material or a material asset and revision.')
    return top['material'].copy()


def check_mapping(m):
    """Validate an independent texture repeat, including optional turns and signed axes."""
    if (not isinstance(m, dict) or m.keys() - {'mode', 'u', 'v', 'turn'} or m.get('mode') != 'size'
            or not all(surface_paint._number(m.get(k)) and abs(m[k]) >= .01 for k in ('u', 'v'))
            or not surface_paint._number(m.get('turn', 0))):
        raise ValueError('Use size with nonzero u and v repeats and optional turn in degrees.')


def texture_palette(material, layers):
    """Keep independent game and Workshop sources. A layer id remains stable across brush changes."""
    import asset_refs
    if (asset_refs.reference_problem(material) or not isinstance(layers, list) or not layers
            or layers[0] != dict(id='base', source=material)):
        raise ValueError('Start the texture palette with the selected ground material as its base.')
    for i, layer in enumerate(layers):
        expected = 'paint%d' % i if i else 'base'
        if (not isinstance(layer, dict) or layer.keys() - {'id', 'source', 'mapping'}
                or layer.get('id') != expected or asset_refs.reference_problem(layer.get('source'))):
            raise ValueError('Layer %s needs a game material or a material asset and revision.' % expected)
        if 'mapping' in layer:
            check_mapping(layer['mapping'])
    return dict(mode='baked', material=material.copy(), recipe=dict(id='texture-ground', version=1),
                layers=copy.deepcopy(layers))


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
            check_mapping(layer['mapping'])
        rows.append(dict(copy.deepcopy(layer), slot=slot))
    return dict(mode='baked', material=dict(game=surface_paint.MATERIAL),
                recipe=dict(id='baked-ground', version=1), layers=rows)


def _grid(generated, paint=None):
    g = (generated.get('ground') if isinstance(generated, dict) else None) or {}
    texture = is_texture(g.get('surfacePaint') if paint is None and isinstance(g, dict) else paint)
    x0, y0, x1, y1 = surface_paint.check_target(generated, texture=texture)
    if not texture and (g.get('shape') != 'patch' or (g.get('look') or {}).get('material') != surface_paint.MATERIAL):
        raise ValueError('Baked painting needs a flat GroundForest patch.')
    nx, ny = (max(1, math.ceil(w/(TILES*96))) for w in (x1-x0, y1-y0))
    if texture:
        # Limit output size by adjusting texel density together on both axes.
        scale = min(1, math.sqrt(TEXTURE_PAGES / (nx*ny)))
        return tuple(max(1, min(TEXTURE_PAGES, math.floor(n*scale))) for n in (nx, ny))
    if nx*ny > MAX_PAGES:
        raise ValueError('This baked surface needs %d pages. Use at most %d per patch.' % (nx*ny, MAX_PAGES))
    return nx, ny


def validate(paint, generated, totals):
    _grid(generated, paint)
    if (paint.keys() != {'version', 'surfaces'} or type(paint.get('version')) is not int or paint['version'] != 1
            or len(paint['surfaces']) != 1):
        raise ValueError('Baked ground needs one version 1 paint surface.')
    s = paint['surfaces'][0]
    if (s.keys() != {'zone', 'origin', 'palette', 'detail', 'strokes'} or s['zone'] != 'top'
            or not surface_paint._vector(s['origin'], 2) or s['origin'] != [0, 0] or s['detail'] != 'standard'):
        raise ValueError('Baked ground needs the top surface, origin [0, 0] and standard detail.')
    spec = s['palette']
    if is_texture(paint):
        if (spec != texture_palette(spec.get('material'), spec.get('layers'))
                or type(spec['recipe']['version']) is not int or len(spec['layers']) < 2):
            raise ValueError('Use the matching version 1 texture palette.')
        # Version 3 is the lowered mesh request. Its assignments have become separate material slots.
        if generated['version'] == 5 and spec['material'] != base_source(generated):
            raise ValueError('The painted base must match the selected top material.')
        look = generated['ground'].get('look')
        if isinstance(look, dict) and 'recipe' in look:
            # Submitted recipes cannot replace the source look's mapping or allocate slots.
            import looks
            same = looks.resolve('ground', look)['recipe']
            if (look['recipe'] != same or type(look['recipe']['sections']) is not int
                    or type(look['recipe']['slot']) is not int):
                raise ValueError('Use the original recipe of the selected ground look for a texture brush.')
        return surface_paint.read_surface(s, totals, layers={layer['id'] for layer in spec['layers']})
    if spec != palette(spec.get('layers')) or type(spec['recipe']['version']) is not int:
        raise ValueError('Use the matching baked ground palette.')
    surface_paint.read_surface(s, totals, leaves=len(spec['layers']) == 3)


def forecast(paint, generated):
    surface_paint.validate(paint, generated)
    shape = generated['ground']
    n = len(active_pages(shape, paint))
    vertices, triangles = (10, 4) if shape['shape'] == 'ramp' else (16, 8)
    return dict(vertices=vertices + 4*n, triangles=triangles + 2*n, pages=n, bytes=3*n*BYTES)


def first_slot(shape):
    """Preserve every donor slot, including empty ones before and after the sides."""
    import ground
    import looks
    look = shape.get('look')
    if isinstance(look, dict) and 'recipe' not in look:
        shape = dict(shape, look=looks.resolve('ground', look))
    return ground.look_of(shape)['sections']


def pages(shape, paint=None):
    """Equal footprints keep the grid and gutters continuous, even on noninteger extents."""
    g = dict(kind='ground', ground=shape, version=3)
    nx, ny = _grid(g, paint)
    x0, y0, x1, y1 = texture_bounds(g)
    start = first_slot(shape)
    xs = [x0 + (x1-x0)*k/nx for k in range(nx)] + [x1]
    ys = [y0 + (y1-y0)*k/ny for k in range(ny)] + [y1]
    return [dict(slot=j*nx+i+start, column=i, row=j, bounds=[xs[i], ys[j], xs[i+1], ys[j+1]])
            for j in range(ny) for i in range(nx)]


def _local_strokes(rect, boxes):
    """Collect only this page's paint, walking back through the support of any smoothing taps."""
    x, y, u, v = rect
    result = []
    for (a, b, c, d), stroke in reversed(boxes):
        if c < x or d < y or a > u or b > v:
            continue
        result.append(stroke)
        if stroke['op'] == 'smooth':
            # Two lattice cells reach from a sample to the outermost bilinear kernel tap.
            margin = stroke['spacing'] * 2
            x, y, u, v = x-margin, y-margin, u+margin, v+margin
        elif stroke['op'] == 'fill' and a <= x and b <= y and c >= u and d >= v:
            break
    return result[::-1]


def active_pages(shape, paint):
    """Bound the sampling work before rendering. Account for gutters and smooth kernels."""
    import paint_field
    strokes = paint['surfaces'][0]['strokes']
    texture = is_texture(paint)
    # Retain original clips. A smooth operation can reach outside a resized patch.
    bounds = [-math.inf, -math.inf, math.inf, math.inf]
    boxes = [(b, s) for s in strokes if (b := surface_paint.affected(s, bounds))]
    out, work = [], 0
    for page in pages(shape, paint):
        x0, y0, x1, y1 = page['bounds']
        pad = BORDER / (SIDE - 2*BORDER)
        u, v = (x1-x0)*pad, (y1-y0)*pad
        local = _local_strokes((x0-u, y0-v, x1+u, y1+v), boxes)
        # Texture pages are independent and streamed. Their per-page replay budget does not
        # shrink when a user extends the unpainted end of a surface.
        work = (0 if texture else work) + SIDE * SIDE * len(local)
        if work > 2 * paint_field.MAX_VISITS:
            raise ValueError('Too many brush operations overlap these baked pages. Use fewer strokes or a smaller patch.')
        out.append((page, local))
    return out


def refine(out, shape, layout=None):
    """Draw each page once. Keep the four original corner indices, UV1, sides and collision tree."""
    import made_mesh
    lod = out['mesh']['lods'][0]
    ramp = shape['shape'] == 'ramp'
    if (lod['vertexCount'] != (14 if ramp else 20) or len(lod['sections']) != first_slot(shape)
            or lod['indices'][1][:6] != [0, 2, 1, 0, 3, 2]):
        raise ValueError('The ground no longer matches the baked page template.')
    indices = lod['indices'][1][6:]
    section = next(s for s in lod['sections'] if s['triangles'])
    sections = [dict(s, first=max(0, s['first']-6)) for s in lod['sections']]
    count = len(indices)//3
    sections[section['slot']].update(triangles=count, minVertex=4, fragments=[(0, count)])
    positions, vertices, colours = lod['positions'], lod['vertices'], lod['colours']
    top_tangent, top_normal = vertices[0][:2]
    a, b, _, d = (v[2][1] for v in vertices[:4])
    uv_a, uv_b, _, uv_d = (v[2][0] for v in vertices[:4])
    x0, y0, x1, y1 = texture_bounds(dict(kind='ground', version=3, ground=shape))
    z = positions[0][2]
    corners = {(x0, y0): 0, (x1, y0): 1, (x1, y1): 2, (x0, y1): 3}
    run, rise = shape['x1']-x0, positions[1][2]-z
    cosine, sine = run/(x1-x0), rise/(x1-x0)
    tangent = made_mesh._packed([cosine, 0., sine], 128)
    normal = made_mesh._packed([-sine, 0., cosine], 255)
    low, high = BORDER / SIDE, 1 - BORDER / SIDE
    def quad(bounds, original):
        left, bottom, right, top = bounds
        ids = []
        for x, y, u, v in [(left, bottom, low, low), (right, bottom, high, low),
                            (right, top, high, high), (left, top, low, high)]:
            ix = corners.get((x, y), len(vertices))
            if ix == len(vertices):
                positions.append((x0 + (x-x0)*cosine, y, z + (x-x0)*sine) if ramp else (x, y, z))
                vertices.append(None)
                colours.append(colours[0])
            s, t = (x-x0)/(x1-x0), (y-y0)/(y1-y0)
            uv1 = tuple(p + s*(q-p) + t*(r-p) for p, q, r in zip(a, b, d))
            if original:
                uv0 = tuple(p + s*(q-p) + t*(r-p) for p, q, r in zip(uv_a, uv_b, uv_d))
                vertices[ix] = (top_tangent, top_normal, [uv0, uv1])
            else:
                vertices[ix] = (tangent, normal, [(u, v), uv1])
            ids.append(ix)
        indices.extend(ids[k] for k in (0, 2, 1, 0, 3, 2))
        return ids

    if layout is None:
        layout = [([page['bounds']], False) for page in pages(shape)]
    for rects, original in layout:
        first = len(indices)
        used = [i for rect in rects for i in quad(rect, original)]
        count = 2*len(rects)
        sections.append(dict(section, slot=len(sections), first=first, triangles=count,
                             minVertex=min(used), maxVertex=max(used), fragments=[(first, count)]))
    n = len(vertices)
    lod.update(positionHead=[12, n], vertexHead=n, vertexCount=n, colourHead=[4, n], colourArray=(4, n),
               sections=sections, indices=(2, indices))
    out['counts'].update(vertices=n, triangles=len(indices)//3)
