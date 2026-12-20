"""Resolve editable tiled or baked layers. Never silently replace a material revision."""
import copy

import paint_ops
import surface_paint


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
    from change_ops import stepped
    import baked_paint
    if (not isinstance(spec, dict) or spec.keys() - {'mode', 'layers', 'material', 'recipe'}
            or spec.get('mode') not in ('tiled', 'baked')):
        raise ValueError('Choose a tiled or baked palette and supply its layers.')
    if generated.get('kind') != 'ground':
        raise ValueError('A custom palette needs an added ground piece.')
    steps = paint_ops.snap_steps(snap)
    if spec['mode'] == 'tiled':
        result = _tiled(spec.get('layers'))
    else:
        result = baked_paint.palette(spec.get('layers'))
    for key in ('recipe', 'material'):
        if key in spec and spec[key] != result[key]:
            raise ValueError('The palette %s does not match the selected mode.' % key)
    if result['material']['game'] != generated['ground']['look']['material']:
        raise ValueError('The %s palette needs %s.' % (result['mode'], result['material']['game']))
    changed = 0
    for layer in result['layers']:
        mapping = layer.get('mapping', {})
        for key in mapping.keys() & {'u', 'v', 'turn'}:
            value = stepped(mapping[key], steps['turn' if key == 'turn' else 'across'])
            changed += value != mapping[key]
            mapping[key] = value
    return result, changed


def sources(palette):
    """The material revision each substituted picture names. The Build checks the captured files."""
    return [dict(layer=l['id'], **l['source']) for l in palette['layers'] if 'source' in l]


def dependencies(palette, assets, require=False):
    refs = sources(palette)
    if refs:
        from projects import ProjectError
        for row in refs:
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
