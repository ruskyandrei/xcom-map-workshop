"""Editable ground strokes, version 1. The document, preview and Build use the same reader.

Paths and clips use local X,Y, unfolding a ramp uphill from x0. A stroke covers the union of
its swept footprints. Only separate operations build up strength. The native recipes convert
final weights to red and optionally green once. Blue and alpha are always protected.
"""
import copy
import json
import math

import free_form

MESH = 'grassPlanes.grassPlaneFlat'
MATERIAL = 'GroundForest.Materials.GroundForest_Dirt'
ELEVATION = 'EarthElevation.Materials.GroundForest_Dirt'
MATERIALS = (MATERIAL, ELEVATION)
ORIGINAL = {MATERIAL: bytes.fromhex('0000ff00'), ELEVATION: bytes.fromhex('0721ed00')}
# EXP-215 measured these inputs in the actual holder. A different map can carry another
# version of the same material path, so the Build checks its binding again after staging.
ROOT = 'GEN_MaterialParents.Vertex_Paint.VP_Terrain_Sharp'
BASE_ID = '22393f6b4d2c8e2352070cae0fd5f419'
TEXTURES = dict(Botom_Diffuse='GroundForest.Textures.GroundForestDirt_DIFF',
                Botom_Normal='GroundForest.Textures.GroundForestDirt_NORM',
                Mid_Diffuse='GroundCemetery.Textures.Grass_New_DIFF',
                Top_Diffuse='GroundForest.Textures.GroundLeaves_DIFF',
                Top_Normal='GroundForest.Textures.GroundLeaves_NORM')
PALETTE = dict(mode='native', material=dict(game=MATERIAL), recipe=dict(id='vp-terrain-sharp-dirt', version=1),
               layers=[dict(id='earth', slot='Botom_Diffuse'), dict(id='grass', slot='Mid_Diffuse')])
MAX_STROKES = 20_000
MAX_POINTS = 200_000
MAX_BYTES = 8 * 1024 * 1024
MAX_EXCLUDED = 841
MAX_UNIT = 1_000_000
BRUSH_KEYS = {'op', 'shape', 'size', 'turn', 'strength', 'hardness', 'seed', 'paths', 'clip'}


def palette(material=MATERIAL, leaves=False):
    if material not in MATERIALS:
        raise ValueError('This material has no tested native ground paint recipe.')
    out = copy.deepcopy(PALETTE)
    if material == ELEVATION:
        out['material']['game'] = ELEVATION
        out['recipe']['id'] = 'vp-terrain-sharp-earth-elevation'
    if leaves:
        out['layers'].append(dict(id='leaves', slot='Top_Diffuse'))
    return out


def record(strokes, material=MATERIAL, leaves=None):
    """A fresh editable record. A reset removes surfacePaint altogether."""
    if leaves is None:
        leaves = any(isinstance(s, dict) and s.get('layer') == 'leaves' for s in strokes)
    return dict(version=1, surfaces=[dict(zone='top', origin=[0, 0], palette=palette(material, leaves),
                                          detail='standard', strokes=copy.deepcopy(strokes))])


def _number(n):
    # The range test also rejects infinities, NaN and arbitrarily long integers.
    return type(n) in (int, float) and -MAX_UNIT <= n <= MAX_UNIT


def _vector(v, count):
    return isinstance(v, list) and len(v) == count and all(_number(n) for n in v)


def check_target(generated):
    """The paintable rectangle [x0, y0, x1, y1], or the specific reason the target is unsupported."""
    if not (isinstance(generated, dict) and generated.get('kind') == 'ground'
            and type(generated.get('version')) is int and generated['version'] in (5, 3)):
        raise ValueError('Surface paint needs a free-form ground patch.')
    g = generated.get('ground')
    if not (isinstance(g, dict) and g.get('shape') in ('patch', 'block', 'ramp')
            and type(g.get('free')) is int and g['free'] == 1):
        raise ValueError('Surface paint needs a free-form ground patch, block or ramp.')
    if g.get('plain') or g.get('materials', {}) != {} or generated.get('materials', {}) != {}:
        raise ValueError('Surface paint needs the original ground look. Clear the material assignment first.')
    look = g.get('look')
    if not (isinstance(look, dict) and look.get('material') in MATERIALS and look.get('mesh') == MESH
            and type(look.get('measure')) is int and look['measure'] == 1):
        raise ValueError('Surface paint needs %s or %s on %s, measure 1.' % (MATERIAL, ELEVATION, MESH))
    if 'recipe' in look:
        # The preview resolves its own recipe. The native writer accepts a resolved request
        # directly, so a stale embedded recipe must not change e.g. UVs only in that path.
        import looks
        expected = looks.entry('ground', MESH, look['material'])
        recipe = look['recipe']
        if not (expected and recipe == expected['recipe'] and type(recipe['slot']) is int
                and type(recipe['sections']) is int and recipe['slot'] == 0 and recipe['sections'] == 1
                and recipe['colours']['outside'] == ORIGINAL[look['material']].hex()):
            raise ValueError('The resolved surface paint recipe differs from the measured GroundForest look.')
    if not all(_number(g.get(k)) for k in ('x0', 'x1', 'y0', 'y1', 'z0', 'z1')):
        raise ValueError('Surface paint needs finite extents within ±%d units.' % MAX_UNIT)
    x0, x1, y0, y1, z0, z1 = free_form.extents(g, 'a painted ground patch')
    if g['shape'] == 'ramp':
        run = math.hypot(x1 - x0, z1 - z0)
        if (x1 - x0) / run <= 0.5:
            raise ValueError('This steep ramp uses its side mapping on the slope. Use an angle below 60 degrees.')
        x1 = x0 + run
    return [x0, y0, x1, y1]


def _brush_options(stroke, op):
    def size(n):
        return _number(n) and n >= free_form.MIN_SIZE

    def ratio(n):
        return _number(n) and 0 <= n <= 1

    if op == 'smooth' and not size(stroke['spacing']):
        raise ValueError('use positive smoothing spacing from 0.01 to 1000000.')
    if 'frame' in stroke:
        frame = stroke['frame']
        if not _vector(frame, 4) or abs(frame[2]) != 1 or abs(frame[3]) != 1:
            raise ValueError('use frame [x, y, xSign, ySign] with signs 1 or -1.')
    if 'variation' in stroke:
        v = stroke['variation']
        if not (isinstance(v, dict) and v.keys() == {'amount', 'size'} and ratio(v['amount']) and size(v['size'])):
            raise ValueError('variation needs an amount from 0 to 1 and a positive feature size.')
    if 'scatter' in stroke:
        s = stroke['scatter']
        if not (isinstance(s, dict) and s.keys() == {'spacing', 'jitter', 'offset'} and size(s['spacing'])
                and ratio(s['jitter']) and _number(s['offset']) and s['offset'] >= 0):
            raise ValueError('scatter needs positive spacing, jitter from 0 to 1 and a nonnegative offset.')


def _stroke(stroke, remaining, starter, layers):
    """Check the complete resolved operation and count points before any brush expansion."""
    op = stroke.get('op') if isinstance(stroke, dict) else None
    if op not in ('fill', 'paint', 'erase', 'smooth'):
        raise ValueError('use fill, paint, erase or smooth.')
    keys = {'op', 'layer', 'clip'}
    if op != 'fill':
        keys = BRUSH_KEYS | (stroke.keys() & {'frame', 'variation'})
        if op == 'paint':
            keys.add('layer')
        if op == 'smooth':
            keys.add('spacing')
        elif 'scatter' in stroke:
            keys.add('scatter')
    if stroke.keys() != keys:
        raise ValueError('%s takes exactly %s.' % (op, ', '.join(sorted(keys))))
    if op in ('fill', 'paint') and stroke['layer'] not in layers:
        raise ValueError('choose a layer from the saved palette.')
    clip = stroke['clip']
    keys = {'bounds', 'excluded'} if starter and isinstance(clip, dict) and 'excluded' in clip else {'bounds'}
    if not (isinstance(clip, dict) and clip.keys() == keys and _vector(clip['bounds'], 4)):
        raise ValueError('clip needs finite bounds [x0, y0, x1, y1].')
    x0, y0, x1, y1 = clip['bounds']
    if x0 >= x1 or y0 >= y1:
        raise ValueError('the clip bounds must enclose an area.')
    if 'excluded' in clip:
        excluded = clip['excluded']
        if not (isinstance(excluded, list) and 1 <= len(excluded) <= MAX_EXCLUDED
                and all(_vector(r, 4) and r[0] < r[2] and r[1] < r[3] for r in excluded)):
            raise ValueError('use 1 to %d excluded starter block rectangles.' % MAX_EXCLUDED)
    if op == 'fill':
        return 0
    if (stroke['shape'] not in ('ellipse', 'rectangle') or not _vector(stroke['size'], 2)
            or min(stroke['size']) < free_form.MIN_SIZE):
        raise ValueError('use an ellipse or rectangle with sizes from %g through %d.' % (free_form.MIN_SIZE, MAX_UNIT))
    _brush_options(stroke, op)
    if not _number(stroke['turn']) or not all(_number(stroke[k]) and 0 <= stroke[k] <= 1
                                              for k in ('strength', 'hardness')):
        raise ValueError('use a finite turn in degrees and strength and hardness from 0 to 1.')
    if type(stroke['seed']) is not int or not 0 <= stroke['seed'] < 2 ** 32:
        raise ValueError('use an unsigned 32-bit seed.')
    paths = stroke['paths']
    if not isinstance(paths, list) or not paths:
        raise ValueError('give at least one brush path.')
    total = 0
    for path in paths:
        if not isinstance(path, list) or not path:
            raise ValueError('each path needs at least one point.')
        total += len(path)
        if total > remaining:
            raise ValueError('more than %d path points.' % MAX_POINTS)
        if not all(_vector(point, 2) for point in path):
            raise ValueError('use finite [x, y] points within ±%d units.' % MAX_UNIT)
    return total


def _read(paint, generated, totals, starter=False):
    check_target(generated)
    if not (isinstance(paint, dict) and paint.keys() == {'version', 'surfaces'} and type(paint['version']) is int
            and paint['version'] == 1 and isinstance(paint['surfaces'], list) and len(paint['surfaces']) == 1):
        raise ValueError('surfacePaint needs version 1 with one surface.')
    s = paint['surfaces'][0]
    if not (isinstance(s, dict) and s.keys() == {'zone', 'origin', 'palette', 'detail', 'strokes'}
            and s['zone'] == 'top' and _vector(s['origin'], 2) and s['origin'] == [0, 0] and s['detail'] == 'standard'):
        raise ValueError('Use the top surface, origin [0, 0] and standard detail.')
    material = generated['ground']['look']['material']
    leaves = s['palette'] == palette(material, True)
    if (not leaves and s['palette'] != palette(material)) or type(s['palette']['recipe']['version']) is not int:
        raise ValueError('Use the matching version 1 native palette for %s.' % material)
    read_surface(s, totals, starter, leaves)


def read_surface(s, totals, starter=False, leaves=False, layers=None):
    """Check an already identified paint chart, charging its strokes to the shared document budget."""
    if not isinstance(s['strokes'], list) or not s['strokes']:
        raise ValueError('Add a stroke or remove surfacePaint to reset.')
    totals[0] += len(s['strokes'])
    if totals[0] > MAX_STROKES:
        raise ValueError('Surface paint exceeds %d strokes.' % MAX_STROKES)
    if layers is None:
        layers = ('earth', 'grass', 'leaves') if leaves else ('earth', 'grass')
    for i, stroke in enumerate(s['strokes']):
        try:
            totals[1] += _stroke(stroke, MAX_POINTS - totals[1], starter, layers)
            if len(layers) == 1 and stroke['op'] == 'smooth':
                raise ValueError('Smoothing is unavailable on breakable floor sections.')
            if 'scatter' in stroke:
                import paint_brush
                totals[3] += paint_brush.count(stroke)
                if totals[3] > MAX_POINTS:
                    raise ValueError('more than %d scattered dabs.' % MAX_POINTS)
        except ValueError as error:
            raise ValueError('Surface paint stroke %d: %s' % (i + 1, error)) from error
    # Every accepted string is one of the ASCII constants above.
    totals[2] += len(json.dumps(dict(version=1, surfaces=[s]), separators=(',', ':'), ensure_ascii=False).encode())
    if totals[2] > MAX_BYTES:
        raise ValueError('Surface paint exceeds %d bytes.' % MAX_BYTES)


def validate(paint, generated, starter=False):
    """Raise ValueError on malformed, incompatible or over-budget paint."""
    _read(paint, generated, [0, 0, 0, 0], starter)


def validate_document(doc, starter_generated=None):
    """Check a project or prefab, including aggregate limits across all painted pieces."""
    if 'surfacePaint' in doc:
        raise ValueError('surfacePaint belongs on a ground patch beside generated.')
    totals = [0, 0, 0, 0]
    if starter_generated is not None:
        starter = doc.get('starterSurface')
        if not isinstance(starter, dict) or 'surfacePaint' not in starter:
            raise ValueError('Missing starterSurface.surfacePaint.')
        _read(starter['surfacePaint'], starter_generated, totals, starter=True)
    for field in ('added', 'pieces', 'overrides'):
        records = doc.get(field)
        if not isinstance(records, list):
            continue  # Existing document readers check the enclosing arrays.
        for i, piece in enumerate(records):
            if not isinstance(piece, dict):
                continue
            g = piece.get('generated')
            if isinstance(g, dict) and ('surfacePaint' in g or any(isinstance(g.get(k), dict)
                    and 'surfacePaint' in g[k] for k in ('ground', 'slab', 'wall', 'shell', 'model'))):
                raise ValueError('surfacePaint belongs beside generated, outside the generated numbers.')
            if 'surfacePaint' not in piece:
                continue
            other = piece.keys() & {'kind', 'template', 'light', 'effect', 'sound', 'cover', 'ladder'}
            if (field == 'overrides' or other or not isinstance(g, dict)
                    or g.get('version') != 5):
                raise ValueError('surfacePaint needs an added or prefab free-form ground patch.')
            components = piece.get('components')
            if not (isinstance(components, list) and len(components) == 1 and isinstance(components[0], str)
                    and components[0].strip()):
                raise ValueError('surfacePaint needs exactly one named ground component.')
            try:
                _read(piece['surfacePaint'], g, totals)
            except ValueError as error:
                raise ValueError('%s[%d] surfacePaint: %s' % (field, i, error)) from error


def affected(stroke, bounds):
    """Conservative rectangle within the patch and the saved clip. The long radius covers every turn."""
    x0, y0, x1, y1 = stroke['clip']['bounds']
    if 'paths' in stroke:
        import paint_brush
        radius = paint_brush.radius(stroke) + paint_brush.jitter(stroke)
        points = [p for path in stroke['paths'] for p in path]
        x0, x1 = max(x0, min(p[0] for p in points) - radius), min(x1, max(p[0] for p in points) + radius)
        y0, y1 = max(y0, min(p[1] for p in points) - radius), min(y1, max(p[1] for p in points) + radius)
    x0, y0 = max(x0, bounds[0]), max(y0, bounds[1])
    x1, y1 = min(x1, bounds[2]), min(y1, bounds[3])
    return [x0, y0, x1, y1] if x0 < x1 and y0 < y1 else None


def _distance2(paths, x, y, cosine, sine, rx, ry):
    """Minimum squared distance from the origin to any segment in scaled brush space."""
    best = math.inf
    for path in paths:
        for index, (px, py) in enumerate(path):
            dx, dy = px - x, py - y
            u, v = (cosine * dx + sine * dy) / rx, (cosine * dy - sine * dx) / ry
            if index == 0:
                best = min(best, u * u + v * v)
            else:
                du, dv = u - a, v - b
                length2 = du * du + dv * dv
                if length2:
                    t = max(0.0, min(1.0, -(a * du + b * dv) / length2))
                    best = min(best, (a + t * du) ** 2 + (b + t * dv) ** 2)
            a, b = u, v
    return best


def coverage(stroke, x, y):
    """Coverage within this operation's clip, from the swept footprint at a local point."""
    if stroke['op'] == 'fill':
        return 1.0
    if stroke['shape'] == 'rectangle' or 'variation' in stroke or 'scatter' in stroke:
        import paint_field
        return paint_field.coverage(stroke, x, y)
    angle = math.radians(stroke['turn'] % 360)
    width, height = stroke['size']
    d = math.sqrt(_distance2(stroke['paths'], x, y, math.cos(angle), math.sin(angle), width / 2, height / 2))
    if d > 1:
        return 0.0
    h = stroke['hardness']
    if d <= h:
        return stroke['strength']
    t = (d - h) / (1 - h)
    return stroke['strength'] * (1 - t * t * (3 - 2 * t))


def mix(strokes, x, y):
    """Weights for the ordered strokes whose clips contain a given sample."""
    result = dict(original=1.0, earth=0.0, grass=0.0)
    for stroke in strokes:
        a = coverage(stroke, x, y)
        if a:
            for key in result:
                result[key] *= 1 - a
            key = stroke.get('layer', 'original')
            result[key] = result.get(key, 0) + a
    return result


def weights(paint, x, y):
    """Ordered weights at a point of a validated record. These are controls, before the shader's alpha masks."""
    def includes(stroke):
        x0, y0, x1, y1 = stroke['clip']['bounds']
        return x0 <= x <= x1 and y0 <= y <= y1 and not any(
            a < x < c and b < y < d for a, b, c, d in stroke['clip'].get('excluded', ()))
    s = paint['surfaces'][0]
    if any(op['op'] == 'smooth' for op in s['strokes']):
        import paint_field
        point = paint_field.weights(s['strokes'], [(x, y)])[0]
        keys = ('original', 'earth', 'grass', 'leaves')[:1 + len(s['palette']['layers'])]
        return dict(zip(keys, point.tolist()))
    result = mix(filter(includes, s['strokes']), x, y)
    if len(s['palette']['layers']) == 3:
        result.setdefault('leaves', 0.0)
    return result


def channel(values, original=255):
    """Earth is red 0, grass 255. Erase restores the original even through a fill."""
    base = values['original'] + values.get('leaves', 0)
    return min(255, math.floor(values['grass'] * 255 + base * original + 0.5))


def red(paint, x, y, original=None):
    """Final BGRA red byte at a local point of a validated record."""
    if original is None:
        original = ORIGINAL[paint['surfaces'][0]['palette']['material']['game']][2]
    return channel(weights(paint, x, y), original)


def sample(paint, x, y):
    """The stored control weights and native bytes, before the shader samples its texture masks."""
    original = ORIGINAL[paint['surfaces'][0]['palette']['material']['game']]
    w = weights(paint, x, y)
    green = original[1] if 'leaves' not in w else math.floor(w['original'] * original[1] + 255 * w['leaves'] + .5)
    return dict(weights=w, red=channel(w, original[2]), green=green)
