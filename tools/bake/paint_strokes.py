"""Shared stroke validation and native terrain recipes, independent of mesh and holder resolution."""
import copy
import json

import free_form

MESH = 'grassPlanes.grassPlaneFlat'
MATERIAL = 'GroundForest.Materials.GroundForest_Dirt'
ELEVATION = 'EarthElevation.Materials.GroundForest_Dirt'
MATERIALS = (MATERIAL, ELEVATION)
ROCK_MESH = 'RockPlateaus.Meshes.RockPlateau_Piece01'
ROCK = 'RockPlateaus.Materials.RockPlateaus_Ground'
ORIGINAL = {MATERIAL: bytes.fromhex('0000ff00'), ELEVATION: bytes.fromhex('0721ed00'),
            ROCK: bytes.fromhex('fe2be6ff')}
PALETTE = dict(mode='native', material=dict(game=MATERIAL), recipe=dict(id='vp-terrain-sharp-dirt', version=1),
               layers=[dict(id='earth', slot='Botom_Diffuse'), dict(id='grass', slot='Mid_Diffuse')])
MAX_STROKES = 20_000
MAX_POINTS = 200_000
MAX_BYTES = 8 * 1024 * 1024
MAX_EXCLUDED = 841
MAX_UNIT = 1_000_000
BRUSH_KEYS = {'op', 'shape', 'size', 'turn', 'strength', 'hardness', 'seed', 'paths', 'clip'}


def palette(material=MATERIAL, leaves=False, sources=None):
    if material == ROCK:
        layers = [dict(id='earth', slot='Dirt'), dict(id='grass', slot='Grass'), dict(id='leaves', slot='Leaves')]
        if sources:
            import asset_refs
            if not isinstance(sources, dict) or sources.keys() - {r['id'] for r in layers}:
                raise ValueError('Use earth, grass or leaves for the tiled sources.')
            for layer in layers:
                if layer['id'] in sources:
                    ref = sources[layer['id']]
                    if asset_refs.reference_problem(ref) or 'asset' not in ref:
                        raise ValueError('A tiled layer takes a material from pictures with its id and revision.')
                    layer['source'] = ref.copy()
        return dict(mode='tiled', material=dict(game=ROCK), recipe=dict(id='env-forest-ground', version=1),
                    layers=layers)
    if sources:
        raise ValueError('Changing layer textures needs the Rock Plateaus ground look.')
    if material not in MATERIALS:
        raise ValueError('This material has no tested native ground paint recipe.')
    out = copy.deepcopy(PALETTE)
    if material == ELEVATION:
        out['material']['game'] = ELEVATION
        out['recipe']['id'] = 'vp-terrain-sharp-earth-elevation'
    if leaves:
        out['layers'].append(dict(id='leaves', slot='Top_Diffuse'))
    return out


def _number(n):
    # The range test also rejects infinities, NaN and arbitrarily long integers.
    return type(n) in (int, float) and -MAX_UNIT <= n <= MAX_UNIT


def _vector(v, count):
    return isinstance(v, list) and len(v) == count and all(_number(n) for n in v)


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
    if op in ('fill', 'paint') and (not isinstance(stroke['layer'], str) or stroke['layer'] == 'base'
                                   or stroke['layer'] not in layers):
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


def read_surface(s, totals, starter=False, leaves=False, layers=None):
    """Check an already identified paint chart, charging its strokes to the shared document budget."""
    if not isinstance(s['strokes'], list) or not s['strokes']:
        raise ValueError('Add a stroke or remove surfacePaint to reset.')
    totals[0] += len(s['strokes'])
    if totals[0] > MAX_STROKES:
        raise ValueError('Surface paint exceeds %d strokes.' % MAX_STROKES)
    if layers is None:
        layers = ('earth', 'grass', 'leaves') if leaves else ('earth', 'grass')
    # Count each checked stroke separately. A large list of excluded starter rectangles
    # must hit the limit without serializing the entire document into a second large string.
    def encoded(record):
        return len(json.dumps(record, separators=(',', ':'), ensure_ascii=False).encode())
    totals[2] += encoded(dict(version=1, surfaces=[dict(s, strokes=[])])) + len(s['strokes']) - 1
    for i, stroke in enumerate(s['strokes']):
        try:
            totals[1] += _stroke(stroke, MAX_POINTS - totals[1], starter, layers)
            totals[2] += encoded(stroke)
            if totals[2] > MAX_BYTES:
                raise ValueError('Surface paint exceeds %d bytes.' % MAX_BYTES)
            if len(layers) == 1 and stroke['op'] == 'smooth':
                raise ValueError('Smoothing is unavailable on breakable floor sections.')
            if 'scatter' in stroke:
                import paint_brush
                totals[3] += paint_brush.count(stroke)
                if totals[3] > MAX_POINTS:
                    raise ValueError('more than %d scattered dabs.' % MAX_POINTS)
        except ValueError as error:
            raise ValueError('Surface paint stroke %d: %s' % (i + 1, error)) from error
