"""The editable surface of a flat New map. Verify the source and match blocks by their full footprint.

World XY stays fixed across changes in playable dimensions. The exported actors cover the
original layout. Only the Build's verified shell can supply the additional planes represented
by the preview when a grid grows. Each actor and its lighting stay independent.
"""
import math

import surface_paint

HOLDER = 'CLrgScout_Stonewall'
PLANE = 'Level_Design_Construction_Kit.Meshes.CFloor_864'
ORIGIN = (-2112, -1344)
TILE, SIDE, EDGE, STEP = 96, 9, 864, 24
VERTICES, TRIANGLES = 1389, 2602


def dimensions(doc):
    import new_map
    recipe = doc.get('blankBase')
    source = doc.get('source')
    if not isinstance(recipe, dict) or not isinstance(source, dict):
        raise ValueError('Starter ground needs a New map with its original source.')
    problem = new_map.problem(recipe, source)
    if problem:
        raise ValueError(problem)
    if recipe['game'] != 'lwr':
        raise ValueError('This starter material has only been verified for LWR.')
    own = recipe['grid']
    stage = doc.get('stage')
    if stage is None:
        return own
    from mission_edits import STAGE_GRID_MAX, STAGE_LEVELS_MAX
    grid = stage.get('grid') if isinstance(stage, dict) else None
    if (not isinstance(grid, list) or len(grid) not in (2, 3)
            or any(type(n) is not int or not 1 <= n <= limit
                   for n, limit in zip(grid, (STAGE_GRID_MAX, STAGE_GRID_MAX, STAGE_LEVELS_MAX)))
            or any(k in stage and type(stage[k]) is not bool for k in ('ground', 'lines', 'hideGround'))):
        raise ValueError('The map grid is not a supported size for starter ground.')
    return grid[:2] + [grid[2] if len(grid) == 3 else own[2]]


def bounds(doc):
    nx, ny, _ = dimensions(doc)
    return [*ORIGIN, ORIGIN[0] + nx * TILE, ORIGIN[1] + ny * TILE]


def record(doc):
    """Assignment alone shows grass. Reset paint keeps the assignment and its mapping."""
    dimensions(doc)
    top = dict(material=dict(game=surface_paint.MATERIAL), mapping=dict(mode='size', u=192, v=192, world=True))
    return dict(sourceSha256=doc['source']['sha256'], materials=dict(top=top))


def generated(doc):
    """The stroke reader's target in absolute game coordinates. This is never an added actor."""
    x0, y0, x1, y1 = bounds(doc)
    look = dict(mesh=surface_paint.MESH, material=surface_paint.MATERIAL, measure=1)
    return dict(kind='ground', version=5, ground=dict(free=1, shape='patch', seed=1, look=look,
                x0=x0, y0=y0, x1=x1, y1=y1, z0=-1, z1=2))


def validate(doc):
    """Check this project, including shared paint limits. Old unpainted projects remain readable."""
    target = None
    if 'starterSurface' in doc:
        if type(doc.get('schemaVersion')) is not int or doc['schemaVersion'] < 26:
            raise ValueError('Starter ground paint needs project schema 26 or later.')
        data = doc['starterSurface']
        if not isinstance(data, dict) or {k: v for k, v in data.items() if k != 'surfacePaint'} != record(doc):
            raise ValueError('Starter ground needs the original layout fingerprint and tested GroundForest mapping.')
        if data['materials']['top']['mapping']['world'] is not True:
            raise ValueError('Starter ground needs world-aligned texture mapping.')
        if 'surfacePaint' in data:
            target = generated(doc)
    surface_paint.validate_document(doc, target)
    if target and data['surfacePaint']['surfaces'][0]['palette'] != surface_paint.PALETTE:
        raise ValueError('Only grass and earth are verified on starter planes.')


def _sizes(count):
    return dict(blocks=count, vertices=count * VERTICES, triangles=count * TRIANGLES,
                overrideBytes=count * (4 * VERTICES + 17))


def _blocks(nx, ny, *_):
    return ((x, y) for y in range((ny + SIDE - 1) // SIDE) for x in range((nx + SIDE - 1) // SIDE))


def forecast(doc):
    """Upper bound including blocks with inactive edits until the layout is resolved."""
    return _sizes(sum(1 for _ in _blocks(*dimensions(doc))))


def centre(key):
    return [*(o + k * EDGE + EDGE // 2 for o, k in zip(ORIGIN, key)), 0]


def block_at(location):
    if not (isinstance(location, (list, tuple)) and len(location) == 3
            and all(type(v) in (float, int) and -1e6 < v < 1e6 for v in location)):
        raise ValueError('A starter plane has no usable position.')
    key = tuple(math.floor((location[k] - ORIGIN[k]) / EDGE) for k in range(2))
    if any(abs(v - expected) > 0.01 for v, expected in zip(location, centre(key))):
        raise ValueError('A starter plane moved away from its original tile block.')
    return key


def _originals(scene, own):
    grid = scene.get('tileGrid') or {}
    if (grid.get('dimensions') != own or grid.get('size') != [96, 96, 64]
            or len(grid.get('origin') or []) != 3
            or any(not math.isclose(a, b, abs_tol=0.01) for a, b in zip(grid['origin'], (*ORIGIN, 0)))):
        raise ValueError('The export no longer matches the starter grid.')
    result, names = {}, set()
    for o in scene.get('objects') or []:
        if o.get('layer') != 'base':
            continue
        mesh = scene.get('meshes', {}).get(o.get('mesh')) or {}
        if mesh.get('name') != PLANE:
            continue
        key = block_at(o.get('location'))
        if (key in result or not o.get('actor') or o['actor'] in names or not o.get('component')
                or o.get('actorClass') != 'XComLevelActor' or o.get('hidden')
                or o.get('rotation') != [0, 0, 0] or o.get('scale') != [1, 1, 1]
                or (mesh.get('vertices'), mesh.get('triangles')) != (24, 12)
                or len(o.get('materials') or []) != 1):
            raise ValueError('A starter block has duplicate owners or a changed ground mesh.')
        result[key] = o
        names.add(o['actor'])
    if set(result) != set(_blocks(*own)):
        raise ValueError('The export does not cover the complete original starter ground.')
    return result


def _reason(doc, item, edits, block):
    cleared = doc.get('cleared')
    if cleared is True or isinstance(cleared, dict) and 'pieces' in cleared:
        return 'The project cleared its original pieces.'
    stage = doc.get('stage') or {}
    if stage.get('hideGround') or stage.get('lines'):
        return 'The map grid hides the starter planes.'
    if not item:
        if stage.get('ground') is False:
            return 'Ground was disabled on the extended grid.'
        return None
    edit = edits.get(item['actor']) or {}
    if edit.get('deleted'):
        return 'The original ground was deleted.'
    if isinstance(edit.get('flags'), dict) and edit['flags'].get('floor') is False:
        return 'Floor is off on the original ground.'
    if ('sizeBy' in edit and edit['sizeBy'] != [1, 1, 1]) or ('rotation' in edit and edit['rotation'] != [0, 0, 0]):
        return 'The original ground was resized or rotated.'
    if 'location' in edit and edit['location'] != item['location'] and edit['location'] != centre(block):
        return 'The original ground was moved.'
    return None


def layout(doc, scene):
    """Original owners, future blocks and the exact visible part of each. No mesh indices are persisted."""
    validate(doc)
    extent = bounds(doc)
    name = doc['source']['map']
    if scene.get('name') != name or (scene.get('source') or {}).get('sha256') != doc['source']['sha256']:
        raise ValueError('The New map export does not match the project source.')
    own = doc['blankBase']['grid']
    originals = _originals(scene, own)
    edits = {}
    for r in doc.get('overrides') or []:
        t = r.get('target') if isinstance(r, dict) else None
        if isinstance(t, dict) and t.get('package') == name and t.get('level') == 'base':
            edits[t.get('actor')] = r
    blocks, skipped = [], []
    for key in _blocks(*dimensions(doc)):
        o = originals.get(key)
        template = o or originals[0, 0]
        x, y, _ = centre(key)
        box = [x - EDGE // 2, y - EDGE // 2, x + EDGE // 2, y + EDGE // 2]
        clip = box[:2] + [min(v, hi) for v, hi in zip(box[2:], extent[2:])]
        block = dict(block=list(key), bounds=box, clip=clip, location=centre(key),
                     actor=o['actor'] if o else None, component=o['component'] if o else None,
                     mesh=template['mesh'], materials=template['materials'])
        why = _reason(doc, o, edits, key)
        if why:
            skipped.append(dict(block, reason=why))
        else:
            blocks.append(block)
    return dict(bounds=extent, blocks=blocks, skipped=skipped, assigned='starterSurface' in doc,
                forecast=_sizes(len(blocks)))
