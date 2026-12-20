"""Native ground strokes for generators, change lists and saved prefab edits.

Only new input is snapped. Stored paths are already in their patch's local frame and
the same bake module validates and evaluates them during inspection and Build.
"""
import copy
import json

import paths
paths.use('bake')
import surface_paint  # noqa: E402


def support(material, mesh=None):
    """What to look for in a catalogue. A placed receiver is checked separately."""
    if material == surface_paint.MATERIAL and mesh in (None, surface_paint.MESH):
        return dict(supported=True, target='patch', zone='top', mesh=surface_paint.MESH, layers=['earth', 'grass'],
                    evidence='EXP-215, LWR. Requires the original patch look, with no material override.')
    return dict(supported=False, reason='No tested paint recipe for this binding.')


def resolve(pieces, actor):
    found = [piece for piece in pieces if piece.get('actor') == actor]
    if len(found) != 1:
        raise ValueError('Paint needs one ground actor. Found %d for %r.' % (len(found), actor))
    return found[0]


def storage(paint):
    """The editable part of a patch or a whole starter surface, counted once per record."""
    if not paint:
        return dict(paintBytes=0, strokes=0, points=0)
    strokes = paint['surfaces'][0]['strokes']
    points = sum(len(path) for s in strokes for path in s.get('paths', []))
    size = len(json.dumps(paint, separators=(',', ':'), ensure_ascii=False).encode('utf-8'))
    return dict(paintBytes=size, strokes=len(strokes), points=points)


def _cost(paint, generated):
    import paint_mesh
    counts = paint_mesh.forecast(paint, generated) if paint else dict(vertices=20, triangles=10)
    return dict(storage(paint), **counts)


def _editable(g):
    """Resolve a tile-drawn donor patch as made_free.freeRequest does. Keep the saved look unresolved."""
    if not (isinstance(g, dict) and g.get('kind') == 'ground' and type(g.get('version')) is int and g['version'] == 2):
        return g
    import ground
    import looks
    from change_things import made_problem
    n = g.get('ground')
    if (not isinstance(n, dict) or n.get('shape') != 'patch' or {'free', 'z0', 'z1', 'surfacePaint'} & n.keys()
            or n.get('look') != dict(mesh=surface_paint.MESH, material=surface_paint.MATERIAL, measure=1)):
        raise ValueError('Tile-drawn ground paint needs the original %s patch.' % surface_paint.MATERIAL)
    # Match the editor's toolGround check before converting rather than rounding authored extents.
    for axis in ('x', 'y'):
        end = n.get(axis + '1')
        if (n.get(axis + '0') != 0 or type(end) not in (int, float) or not 0 < end <= surface_paint.MAX_UNIT
                or abs(end / ground.TILE - round(end / ground.TILE)) >= 1e-6):
            raise ValueError('Tile-drawn patches must start at local [0,0] and cover whole tiles.')
    resolved = looks.resolve('ground', n['look'])
    z0, z1 = ground.local_box(dict(n, look=resolved))[4:]
    numbers = {k: v for k, v in n.items() if k not in ('height', 'storeys')}
    result = dict(g, version=5, ground=dict(numbers, free=1, z0=z0, z1=z1))
    surface_paint.check_target(dict(result, ground=dict(result['ground'], look=resolved)))
    problem = made_problem(result)
    if problem:
        raise ValueError(problem)
    return result


def _target(piece):
    g = _editable(piece.get('generated'))
    bounds = surface_paint.check_target(g)
    if g['version'] != 5 or 'kind' in piece:
        raise ValueError('Paint needs an added or prefab version 5 free ground patch.')
    if 'surfacePaint' in piece:
        surface_paint.validate_document(dict(added=[piece]))
    return g, piece.get('surfacePaint'), bounds


def inspect(piece, point=None):
    """Read the saved controls at an optional local point. A final shader colour depends on the sampled textures."""
    g, paint, bounds = _target(piece)
    top = (paint or surface_paint.record([]))['surfaces'][0]
    row = dict(actor=piece['actor'], zone=top['zone'], detail=top['detail'], palette=top['palette'],
               bounds=bounds, frame='patch-local XY in game units', origin=top['origin'], protected=['green', 'blue', 'alpha'],
               generatedVersion=piece['generated']['version'], editVersion=g['version'], topZ=g['ground']['z1'],
               look=g['ground']['look'], cost=_cost(paint, g), support=support(surface_paint.MATERIAL))
    if point is not None:
        row['sample'] = sample(paint, bounds, point)
    return row


def sample(paint, bounds, point):
    x, y = point
    if not (bounds[0] <= x <= bounds[2] and bounds[1] <= y <= bounds[3]):
        raise ValueError('The sample must lie on the selected surface, bounds %s.' % bounds)
    return dict(at=point, red=surface_paint.red(paint, x, y) if paint else 255,
                weights=surface_paint.weights(paint, x, y) if paint else dict(original=1, earth=0, grass=0),
                shaderContributions=None)


def snap_steps(snap):
    import change_lists
    if not isinstance(snap, str) or snap not in change_lists.SNAP_STEPS:
        raise ValueError('Paint Snap must be off, fine or tile.')
    return change_lists.SNAP_STEPS[snap]


def _stroke(request, bounds, generated, snap):
    from change_ops import stepped
    steps = snap_steps(snap)
    if not isinstance(request, dict):
        raise ValueError('Supply a paint, erase, fill or reset record.')
    if request == {'op': 'reset'}:
        return None, 0
    s = dict(request)
    s.setdefault('clip', dict(bounds=bounds))
    if s.get('op') in ('paint', 'erase'):
        for key, default in dict(shape='ellipse', size=[192, 192], strength=1, hardness=0.5, turn=0, seed=0).items():
            s.setdefault(key, default)
    # Validate before copying potentially large or malformed paths.
    one = surface_paint.record([])
    one['surfaces'][0]['strokes'].append(s)
    surface_paint.validate(one, generated)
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
    if min(s['size']) <= 0:
        raise ValueError('The selected Snap step reduces a brush diameter to zero. Use a larger size or turn Snap off.')
    return copy.deepcopy(s), changed


def candidate_for(g, bounds, old, request, snap):
    """A proposed stroke in the surface frame. The caller checks the full document and output limits."""
    stroke, snapped = _stroke(request, bounds, g, snap)
    area = surface_paint.affected(stroke, bounds) if stroke else bounds
    prior = old['surfaces'][0]['strokes'] if old else []
    if stroke is None:
        candidate = None
    elif area is None or stroke.get('strength') == 0 or (not old and stroke['op'] == 'erase'):
        candidate = old
    elif stroke['op'] == 'fill' and prior and prior[-1] == stroke:
        candidate = old
    else:
        candidate = surface_paint.record([])
        candidate['surfaces'][0]['strokes'] = [*prior, stroke]
    return candidate, area, stroke, snapped


def apply(piece, request, snap, dry_run=False):
    """Change one actor only after all checks pass. Return the affected extent and estimated output cost."""
    g, old, bounds = _target(piece)
    candidate, area, stroke, snapped = candidate_for(g, bounds, old, request, snap)
    if candidate is not None:
        surface_paint.validate_document(dict(added=[dict(piece, generated=g, surfacePaint=candidate)]))
    cost = _cost(candidate, g)
    changed = candidate != old
    upgrade = changed and g is not piece['generated']
    if changed and not dry_run:
        if candidate is None:
            piece.pop('surfacePaint')
        else:
            piece.update(generated=g, surfacePaint=candidate)
    return dict(actor=piece['actor'], op=request['op'], changed=changed, dryRun=dry_run, snapped=snapped,
                bounds=area if changed else None, cost=cost, stroke=copy.deepcopy(stroke), upgrade=upgrade)
