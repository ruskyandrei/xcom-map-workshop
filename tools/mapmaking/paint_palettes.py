"""Resolve editable tiled or baked layers. Never silently replace a material revision."""
import copy

import paint_ops
import surface_paint


def empty(generated):
    """An unpainted ground can expose its original material before it has any strokes."""
    import baked_paint
    base = baked_paint.base_source(generated)
    spec = baked_paint.texture_palette(base, [dict(id='base', source=base)])
    return dict(version=1, surfaces=[dict(zone='top', origin=[0, 0], detail='standard', palette=spec, strokes=[])])


def _picture(material, layer):
    if 'source' in layer:
        return layer['source']
    key = layer['id']
    if key == 'earth' and material == surface_paint.ROCK:
        import paint_tiles
        return dict(game=paint_tiles.TEXTURES['Dirt'])
    if key == 'earth' and material == surface_paint.ELEVATION:
        return dict(game='EarthElevation.Textures.EarthElevation_DIF')
    slot = dict(earth='Botom_Diffuse', grass='Mid_Diffuse', leaves='Top_Diffuse')[key]
    return dict(game=surface_paint.TEXTURES[slot])


def _convert(generated, old, clip):
    """Mirror texture_paint.js. Preserve the old grass background and erase strokes on baked pieces."""
    import baked_paint
    if baked_paint.is_texture(old):
        top = old['surfaces'][0]
        return dict(top, palette=dict(top['palette'], layers=list(top['palette']['layers'])),
                    strokes=list(top['strokes']))
    top = empty(generated)['surfaces'][0]
    if not old:
        return top
    original = old['surfaces'][0]
    spec = original['palette']
    ids = {}
    for i, layer in enumerate(spec['layers'], 1):
        key = ids[layer['id']] = 'paint%d' % i
        row = dict(id=key, source=_picture(spec['material']['game'], layer))
        if 'mapping' in layer:
            row['mapping'] = layer['mapping']
        top['palette']['layers'].append(row)
    grass = spec['mode'] == 'baked'
    if grass:
        top['strokes'].append(dict(op='fill', layer=ids['grass'], clip=clip))
    for s in original['strokes']:
        if 'layer' in s:
            s = dict(s, layer=ids[s['layer']])
        elif grass and s['op'] == 'erase':
            s = dict(s, op='paint', layer=ids['grass'])
        top['strokes'].append(s)
    return top


def _snap_mapping(mapping, steps):
    from change_ops import stepped
    changed = 0
    for key in mapping.keys() & {'u', 'v', 'turn'}:
        value = stepped(mapping[key], steps['turn' if key == 'turn' else 'across'])
        changed += value != mapping[key]
        if key != 'turn' and not value:
            raise ValueError('Snap would reduce a brush repeat to zero. Increase it or turn Snap off.')
        mapping[key] = value
    return changed


def _brush(request, layers, snap):
    import asset_refs
    import baked_paint
    if request.get('op') not in ('paint', 'fill') or 'layer' in request:
        raise ValueError('Choose a source or an existing layer for paint and fill.')
    ref = request.pop('source')
    if asset_refs.reference_problem(ref):
        raise ValueError('The brush source needs a game path or a material asset and revision.')
    default = dict(mode='size', u=192, v=192, turn=0)
    mapping = request.pop('mapping', default)
    baked_paint.check_mapping(mapping)
    mapping = dict(default, **mapping)
    moved = _snap_mapping(mapping, paint_ops.snap_steps(snap))
    layer = next((l for l in layers[1:] if l['source'] == ref and dict(default, **l.get('mapping', {})) == mapping), None)
    if layer is None:
        layer = dict(id='paint%d' % len(layers), source=ref.copy(), mapping=mapping)
        layers.append(layer)
    request['layer'] = layer['id']
    return moved


def texture_stroke(generated, bounds, old, request, snap):
    """Append one new material and brush atomically. A miss keeps the previous palette intact."""
    import baked_paint
    if not isinstance(request, dict):
        raise ValueError('Supply a paint, erase, smooth, fill or reset record.')
    request = dict(request)
    top = _convert(generated, old, dict(bounds=bounds))
    layers = top['palette']['layers']
    moved = _brush(request, layers, snap) if 'source' in request else 0
    stroke, count = paint_ops._stroke(request, bounds, generated, snap, layers={l['id'] for l in layers})
    if stroke is None:
        return None, bounds, None, 0
    area = surface_paint.affected(stroke, bounds)
    if (not area or stroke.get('strength') == 0
            or stroke['op'] == 'fill' and baked_paint.is_texture(old) and top['strokes'][-1] == stroke):
        return old, area, stroke, count + moved
    top['strokes'].append(stroke)
    return dict(version=1, surfaces=[top]), area, stroke, count + moved


def _tiled(layers):
    if not isinstance(layers, list) or len(layers) > 3:
        raise ValueError('Tiled palettes take up to three layers.')
    seen, sources = set(), {}
    slots = {r['id']: r['slot'] for r in surface_paint.palette(surface_paint.ROCK)['layers']}
    for layer in layers:
        if (not isinstance(layer, dict) or layer.keys() - {'id', 'source', 'slot'}
                or not isinstance(layer.get('id'), str) or layer['id'] not in slots or layer['id'] in seen):
            raise ValueError('Name earth, grass or leaves once each in the tiled palette.')
        key = layer['id']
        if layer.get('slot', slots[key]) != slots[key]:
            raise ValueError('The tiled %s layer uses slot %s.' % (key, slots[key]))
        if 'source' in layer:
            sources[key] = layer['source']
        seen.add(key)
    return surface_paint.palette(surface_paint.ROCK, sources=sources)


def resolve(spec, generated, snap):
    """Accept compact layer records or the complete palette reported by inspect."""
    import baked_paint
    if (not isinstance(spec, dict) or spec.keys() - {'mode', 'layers', 'material', 'recipe'}
            or spec.get('mode') not in ('tiled', 'baked')):
        raise ValueError('Choose a tiled or baked palette and supply its layers.')
    if generated.get('kind') != 'ground':
        raise ValueError('A custom palette needs an added ground piece.')
    steps = paint_ops.snap_steps(snap)
    if spec['mode'] == 'tiled':
        result = _tiled(spec.get('layers'))
    elif isinstance(spec.get('recipe'), dict) and spec['recipe'].get('id') == 'texture-ground':
        result = baked_paint.texture_palette(baked_paint.base_source(generated), spec.get('layers'))
    else:
        result = baked_paint.palette(spec.get('layers'))
    for key in ('recipe', 'material'):
        if key in spec and spec[key] != result[key]:
            raise ValueError('The palette %s does not match the selected mode.' % key)
    if result['material'] != baked_paint.base_source(generated):
        raise ValueError('The %s palette needs %s.' % (result['mode'], result['material']))
    changed = sum(_snap_mapping(layer.get('mapping', {}), steps) for layer in result['layers'])
    return result, changed


def sources(palette):
    """The material revision each substituted picture names. The Build checks the captured files."""
    return [dict(layer=l['id'], **l['source']) for l in palette['layers'] if 'source' in l]


def dependencies(palette, assets, require=False):
    refs = sources(palette)
    if refs:
        from projects import ProjectError
        for row in refs:
            if 'game' in row:
                continue
            try:
                if assets is None:
                    raise ValueError('No workspace assets folder is available.')
                record, _, digest = assets.store.capture('material', row['asset'])
                row.update(current=record['revision'], digest=digest)
                if row['revision'] != record['revision']:
                    raise ValueError('Named revision %s, workspace revision %s.' % (row['revision'], record['revision']))
            except (ProjectError, OSError, ValueError) as error:
                row['problem'] = getattr(error, 'message', str(error))
                if require:
                    raise ValueError('Check material %s with mapmaker looks material --mine. %s'
                                     % (row['asset'], row['problem'])) from error
    return refs


def bind(paint, palette):
    """Every layer is bound together. The original record survives a failed dry run."""
    if not paint:
        raise ValueError('Assign a palette with the first effective stroke or on an already painted surface.')
    return dict(paint, surfaces=[dict(paint['surfaces'][0], palette=copy.deepcopy(palette))])
