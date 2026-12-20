"""Ground strokes for generators, change lists and saved prefab edits.

Only new input is snapped. Stored paths are already in their patch's local frame and
the same bake module validates and evaluates them during inspection and Build.
"""
import copy
import json

import paths
paths.use('bake', 'editor')
import surface_paint  # noqa: E402


def support(material, mesh=None):
    """What to look for in a catalogue. A placed receiver is checked separately."""
    if material == surface_paint.ROCK and mesh in (None, surface_paint.ROCK_MESH):
        return dict(supported=True, target='patch', shapes=['patch', 'block', 'ramp'], zone='top',
                    mesh=surface_paint.ROCK_MESH, layers=['earth', 'grass', 'leaves'], modes=['tiled'],
                    recipe=surface_paint.palette(material)['recipe'],
                    evidence='Rock Plateaus. Earth and leaves accept paired normals. Grass takes colour only.')
    if material in surface_paint.MATERIALS and mesh in (None, surface_paint.MESH):
        return dict(supported=True, target='patch', shapes=['patch', 'block', 'ramp'], zone='top',
                    mesh=surface_paint.MESH, layers=['earth', 'grass', 'leaves'],
                    modes=['native', 'baked'] if material == surface_paint.MATERIAL else ['native'],
                    recipe=surface_paint.palette(material)['recipe'],
                    evidence='Requires the original ground look with no material override and slopes below 60 degrees.')
    if mesh and material:
        return texture_support(mesh)
    return dict(supported=False, reason='No native blend. Use mapmaker looks material --on paint to find brush pictures.')


def texture_support(mesh=None):
    return dict(supported=True, target='patch', shapes=['patch', 'block', 'ramp'], zone='top',
                mesh=mesh, layers=['base'], modes=['baked'], recipe=dict(id='texture-ground', version=1),
                evidence='Paint opaque pictures on one ground top at a time. Choose stroke.source from '
                         'mapmaker looks material --on paint or --mine. Ramps must be below 60 degrees.')


def resolve(pieces, actor):
    found = [piece for piece in pieces if piece.get('actor') == actor]
    if len(found) != 1:
        raise ValueError('Paint needs one ground actor. Found %d for %r.' % (len(found), actor))
    return found[0]


def draw(pieces, actor, stroke, snap, dry_run, chart=None, palette=None, assets=None):
    if not isinstance(actor, (list, tuple)):
        return apply(resolve(pieces, actor), stroke, snap, dry_run, chart, palette, assets)
    if palette is not None:
        raise ValueError('Assign the palette to one piece at a time.')
    if chart is not None:
        raise ValueError('Choose one shell and its chart.')
    updates = apply_group([resolve(pieces, a) for a in actor], stroke, snap, dry_run)
    return dict(op=stroke['op'], changed=any(u['changed'] for u in updates), dryRun=dry_run, targets=updates,
                snapped=updates[0]['snapped'], cost={k: sum(u['cost'][k] for u in updates) for k in updates[0]['cost']})


def storage(paint):
    """The editable part of a patch or a whole starter surface, counted once per record."""
    if not paint:
        return dict(paintBytes=0, strokes=0, points=0)
    strokes = [s for top in paint['surfaces'] for s in top['strokes']]
    points = sum(len(path) for s in strokes for path in s.get('paths', []))
    size = len(json.dumps(paint, separators=(',', ':'), ensure_ascii=False).encode('utf-8'))
    return dict(paintBytes=size, strokes=len(strokes), points=points)


def _cost(paint, generated):
    import baked_paint
    import paint_mesh
    if generated['kind'] == 'fracSlab':
        import slab_paint
        return dict(storage(paint), **slab_paint.forecast(paint, generated))
    if baked_paint.is_baked(paint):
        counts = baked_paint.forecast(paint, generated)
    elif paint:
        counts = paint_mesh.forecast(paint, generated)
    else:
        counts = dict(vertices=14, triangles=6) if generated['ground']['shape'] == 'ramp' else dict(vertices=20, triangles=10)
    return dict(storage(paint), **counts)


def _editable(g):
    """Resolve a tile-drawn donor patch as made_free.freeRequest does. Keep the saved look unresolved."""
    if not (isinstance(g, dict) and g.get('kind') == 'ground' and type(g.get('version')) is int and g['version'] == 2):
        return g
    import ground
    import looks
    from change_things import made_problem
    n = g.get('ground')
    if (not isinstance(n, dict) or n.get('shape') not in ('patch', 'block', 'ramp')
            or {'free', 'z0', 'z1', 'surfacePaint'} & n.keys()
            or not isinstance(n.get('look'), dict) or n['look'].keys() != {'mesh', 'material', 'measure'}):
        raise ValueError('Tile-drawn paint needs a ground look. See mapmaker looks ground paint.')
    # Match the editor's toolGround check before converting rather than rounding authored extents.
    for axis in ('x', 'y'):
        end = n.get(axis + '1')
        if (n.get(axis + '0') != 0 or type(end) not in (int, float) or not 0 < end <= surface_paint.MAX_UNIT
                or abs(end / ground.TILE - round(end / ground.TILE)) >= 1e-6):
            raise ValueError('Tile-drawn patches must start at local [0,0] and cover whole tiles.')
    resolved = looks.resolve('ground', n['look'])
    donor = dict(n, look=resolved)
    ground.check(donor)
    z0, z1 = ground.local_box(donor)[4:]
    numbers = {k: v for k, v in n.items() if k not in ('height', 'storeys')}
    result = dict(g, version=5, ground=dict(numbers, free=1, z0=z0, z1=z1))
    surface_paint.check_target(result, texture=True)
    problem = made_problem(result)
    if problem:
        raise ValueError(problem)
    return result


def _target(piece):
    g = _editable(piece.get('generated'))
    bounds = surface_paint.check_target(g, texture=isinstance(g, dict) and g.get('kind') == 'ground')
    if g['kind'] == 'fracSlab':
        import slab_paint
        slab_paint.check_owner(piece)
    elif g['version'] != 5 or 'kind' in piece:
        raise ValueError('Paint needs an added or prefab version 5 free ground piece.')
    if 'surfacePaint' in piece:
        surface_paint.validate_document(dict(added=[piece]))
    return g, piece.get('surfacePaint'), bounds


def floor_support(mesh):
    import slab_paint
    info = slab_paint.FLOORS.get(mesh)
    if not info:
        return dict(supported=False, reason='No tested floor wear recipe for this mesh.')
    return dict(supported=True, zone='top', target='floor', mesh=mesh, material=info['material'],
                layers=[info['layer']], recipe=dict(id=info['recipe'], version=1),
                package=info['package'], actor=info['actor'], component=info['component'])


def _floor(piece, point, g, paint, bounds):
    import slab_paint
    n = g['slab']
    row = dict(actor=piece['actor'], zone='top', detail='standard', palette=slab_paint.palette(g),
               bounds=bounds, frame='floor-local XY in game units', shape='floor', origin=[0, 0],
               protected=['green', 'blue', 'alpha'], generatedVersion=4, editVersion=4, topZ=n['z1'],
               look=n['look'], cost=_cost(paint, g), support=floor_support(n['look']['mesh']), holes=n.get('holes', []))
    if point is not None:
        x, y = point
        if not (bounds[0] <= x <= bounds[2] and bounds[1] <= y <= bounds[3]) or any(
                h['x0'] < x < h['x1'] and h['y0'] < y < h['y1'] for h in row['holes']):
            raise ValueError('Choose a point inside the floor and outside all openings.')
        row['sample'] = dict(slab_paint.sample(paint, g, x, y), at=point, shaderContributions=None)
    return row


def inspect(piece, point=None, chart=None):
    """Read the saved controls at an optional local point. A final shader colour depends on the sampled textures."""
    if (piece.get('generated') or {}).get('kind') == 'shell':
        import shell_paint_ops
        return shell_paint_ops.inspect(piece, point, chart)
    if chart is not None:
        raise ValueError('Only a shell top takes a chart.')
    g, paint, bounds = _target(piece)
    if g['kind'] == 'fracSlab':
        return _floor(piece, point, g, paint, bounds)
    import baked_paint
    import paint_palettes
    look, shape = g['ground'].get('look'), g['ground']['shape']
    mesh = look.get('mesh') if isinstance(look, dict) else None
    try:
        surface_paint.check_target(g)
        native = not baked_paint.is_texture(paint)
    except ValueError:
        native = False
    if native:
        base = paint or surface_paint.record([], look['material'])
        can = support(look['material'], mesh)
    else:
        base = paint or paint_palettes.empty(g)
        can = texture_support(mesh)
    top = base['surfaces'][0]
    frame = 'local X from x0 by distance uphill, local Y' if shape == 'ramp' else 'patch-local XY in game units'
    row = dict(actor=piece['actor'], zone=top['zone'], detail=top['detail'], palette=top['palette'],
               bounds=bounds, frame=frame, shape=shape, origin=top['origin'], protected=protected(top),
               generatedVersion=piece['generated']['version'], editVersion=g['version'], topZ=g['ground']['z1'],
               look=look, cost=_cost(paint, g), support=can)
    if point is not None:
        row['sample'] = sample(base, bounds, point)
    return row


def protected(top):
    if top['palette']['mode'] == 'baked':
        return ['red', 'green', 'blue', 'alpha']
    return ['blue', 'alpha'] if len(top['palette']['layers']) == 3 else ['green', 'blue', 'alpha']


def sample(paint, bounds, point):
    x, y = point
    if not (bounds[0] <= x <= bounds[2] and bounds[1] <= y <= bounds[3]):
        raise ValueError('The sample must lie on the selected surface, bounds %s.' % bounds)
    if paint and paint['surfaces'][0]['palette']['mode'] == 'baked':
        return dict(weights=surface_paint.weights(paint, x, y), at=point, shaderContributions=None)
    return dict(surface_paint.sample(paint or surface_paint.record([]), x, y), at=point, shaderContributions=None)


def snap_steps(snap):
    import change_lists
    if not isinstance(snap, str) or snap not in change_lists.SNAP_STEPS:
        raise ValueError('Paint Snap must be off, fine or tile.')
    return change_lists.SNAP_STEPS[snap]


def _stroke(request, bounds, generated, snap, layers=None):
    from change_ops import stepped
    steps = snap_steps(snap)
    if not isinstance(request, dict):
        raise ValueError('Supply a paint, erase, smooth, fill or reset record.')
    if request == {'op': 'reset'}:
        return None, 0
    s = dict(request)
    s.setdefault('clip', dict(bounds=bounds))
    if s.get('op') in ('paint', 'erase', 'smooth'):
        for key, default in dict(shape='ellipse', size=[192, 192], strength=1, hardness=0.5, turn=0, seed=0).items():
            s.setdefault(key, default)
        if s['op'] == 'smooth':
            s.setdefault('spacing', 12)
        if isinstance(s.get('scatter'), dict):
            s['scatter'] = {'offset': 0, **s['scatter']}
    # Validate before copying potentially large or malformed paths.
    if generated['kind'] == 'fracSlab':
        import slab_paint
        layers = (slab_paint.palette(generated)['layers'][0]['id'],)

    def checked():
        surface_paint.read_surface(dict(strokes=[s]), [0, 0, 0, 0], leaves=s.get('layer') == 'leaves', layers=layers)
    checked()
    if 'paths' not in s:
        return copy.deepcopy(s), 0
    anchor = s['paths'][0][0]
    changed = 0

    def step(value, axis='across', origin=0):
        nonlocal changed
        if not steps[axis]:
            return value
        result = origin + stepped(value - origin, steps[axis])
        changed += result != value
        return result

    def resolved(path):
        points = []
        for x, y in path:
            point = [step(x, origin=anchor[0]), step(y, origin=anchor[1])]
            if not points or point != points[-1]:
                points.append(point)
        return points

    s['size'] = [step(size) for size in s['size']]
    s['turn'] = step(s['turn'], 'turn')
    s['paths'] = [resolved(path) for path in s['paths']]
    if 'variation' in s:
        s['variation'] = dict(s['variation'], size=step(s['variation']['size']))
    if 'scatter' in s:
        scatter = s['scatter']
        s['scatter'] = dict(scatter, spacing=step(scatter['spacing']), offset=step(scatter['offset']))
    if min(s['size']) <= 0:
        raise ValueError('The selected Snap step reduces a brush diameter to zero. Use a larger size or turn Snap off.')
    if steps['across'] or steps['turn']:
        checked()
    return copy.deepcopy(s), changed


def candidate_for(g, bounds, old, request, snap):
    """A proposed stroke in the surface frame. The caller checks the full document and output limits."""
    import paint_join
    stroke, snapped = _stroke(request, bounds, g, snap)
    candidate, area = paint_join.candidate(g, bounds, old, stroke)
    return candidate, area, stroke, snapped


def apply_group(pieces, request, snap, dry_run=False):
    """Normalize tile-drawn pieces temporarily. Commit upgrades only for changed candidates."""
    import paint_join
    if isinstance(request, dict) and 'source' in request:
        raise ValueError('Choose one patch, block or ramp for a texture brush stroke.')
    tops = paint_join.selection([dict(p, generated=_editable(p.get('generated'))) for p in pieces])
    stroke, snapped = _stroke(request, tops[0].bounds, tops[0].g, snap)
    if stroke and 'clip' not in request:
        stroke.pop('clip')
    edits = paint_join.apply(tops, stroke or request)
    for piece, top, edit in zip(pieces, tops, edits):
        edit.update(dryRun=dry_run, op=request['op'], actor=piece['actor'], snapped=0, stroke=copy.deepcopy(edit['stroke']),
                    upgrade=edit['changed'] and top.g is not piece['generated'],
                    cost=_cost(top.piece.get('surfacePaint'), top.g))
    if not dry_run:
        for piece, top, edit in zip(pieces, tops, edits):
            if not edit['changed']:
                continue
            if 'surfacePaint' in top.piece:
                piece.update(generated=top.g, surfacePaint=top.piece['surfacePaint'])
            else:
                piece.pop('surfacePaint', None)
    edits[0]['snapped'] = snapped
    return edits


def _detail(g, old, request, palette):
    if (g['kind'] != 'ground' or not old
            or old['surfaces'][0]['palette']['mode'] not in ('native', 'tiled')):
        raise ValueError('Change detail on one painted native or tiled patch, block or ramp.')
    if (palette is not None or request.keys() != {'op', 'detail'}
            or request['detail'] not in ('coarse', 'standard', 'fine')):
        raise ValueError('Choose coarse, standard or fine as a separate detail operation.')
    return dict(old, surfaces=[dict(old['surfaces'][0], detail=request['detail'])])


def apply(piece, request, snap, dry_run=False, chart=None, palette=None, assets=None):
    """Change one actor only after all checks pass. Return the affected extent and estimated output cost."""
    import baked_paint
    import paint_palettes
    if palette is not None and (piece.get('generated') or {}).get('kind') != 'ground':
        raise ValueError('A custom palette needs an added ground piece.')
    if (piece.get('generated') or {}).get('kind') == 'shell':
        import shell_paint_ops
        return shell_paint_ops.apply(piece, request, snap, dry_run, chart)
    if chart is not None:
        raise ValueError('Only a shell top takes a chart.')
    g, old, bounds = _target(piece)
    snap_steps(snap)
    source = isinstance(request, dict) and 'source' in request
    if source and (g['kind'] != 'ground' or palette is not None):
        raise ValueError('Choose a brush source on one ground piece without a separate palette.')
    if isinstance(request, dict) and 'mapping' in request and not source:
        raise ValueError('Give a texture mapping with a brush source.')
    if isinstance(request, dict) and request.get('op') == 'detail':
        candidate = _detail(g, old, request, palette)
        area, stroke, snapped = bounds, None, 0
    elif request == {'op': 'palette'}:
        if palette is None or not old:
            raise ValueError('To change just the palette, select a painted piece and supply its replacement palette.')
        candidate, area, stroke, snapped = old, bounds, None, 0
    elif source or baked_paint.is_texture(old):
        candidate, area, stroke, snapped = paint_palettes.texture_stroke(g, bounds, old, request, snap)
    else:
        if (g['kind'] == 'ground' and isinstance(request, dict) and request.get('op') in ('paint', 'fill')):
            try:
                surface_paint.check_target(g)
            except ValueError as error:
                raise ValueError('Give this ground a stroke source from mapmaker looks material --on paint or --mine.') from error
        candidate, area, stroke, snapped = candidate_for(g, bounds, old, request, snap)
    if palette is not None:
        spec, moved = paint_palettes.resolve(palette, g, snap)
        if spec['mode'] == 'baked' and old and old['surfaces'][0]['detail'] != 'standard':
            raise ValueError('Set detail back to standard before switching to baked pages.')
        candidate = paint_palettes.bind(candidate, spec)
        snapped += moved
        area = bounds
    refs = []
    if candidate is not None:
        surface_paint.validate_document(dict(added=[dict(piece, generated=g, surfacePaint=candidate)]))
        refs = paint_palettes.dependencies(candidate['surfaces'][0]['palette'], assets, require=palette is not None or source)
    cost = _cost(candidate, g)
    changed = candidate != old
    upgrade = changed and g is not piece['generated']
    if changed and not dry_run:
        if candidate is None:
            piece.pop('surfacePaint')
        else:
            piece.update(generated=g, surfacePaint=candidate)
    return dict(actor=piece['actor'], op=request['op'], changed=changed, dryRun=dry_run, snapped=snapped,
                detail=candidate['surfaces'][0]['detail'] if candidate else None,
                palette=copy.deepcopy(candidate['surfaces'][0]['palette']) if candidate else None, dependencies=refs,
                bounds=area if changed else None, cost=cost, stroke=copy.deepcopy(stroke), upgrade=upgrade)
