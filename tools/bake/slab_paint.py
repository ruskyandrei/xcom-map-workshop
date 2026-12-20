"""Red-only wear on the two tested LWR floors (EXP-219).

A slab's XY stays in the frame of the unsplit numbers. Its measured look already supplies
its material. No material is replaced. Erase exposes the cleaned baseline of each array.
"""
import copy

import free_form
import looks
import surface_paint


WOOD = 'URB_CommercialRestaurant_FRAC.Meshes.URBComRestBalconyLow_FRACTURED'
TILE = 'URB_Pier_A_Building.Meshes.URBPierAWH_FloorSub_FRACTURED'
FLOORS = {
    WOOD: dict(package='URB_CommercialRestaurant', actor='XComFracLevelActor_12',
               component='FracturedStaticMeshComponent_7', material='TexLibrary_Floor.Materials.FloorWoodDComRest',
               recipe='floor-wood-char', layer='char', target=0),
    TILE: dict(package='URB_PierA', actor='XComFracLevelActor_180', component='FracturedStaticMeshComponent_191',
               material='TexLibrary_Floor.Materials.FloorTileB_WhiteClean-Dirty_BLEND',
               recipe='floor-tile-clean', layer='clean', target=255),
}


def check_target(generated):
    if not (isinstance(generated, dict) and generated.get('kind') == 'fracSlab'
            and type(generated.get('version')) is int and generated['version'] in (3, 4)):
        raise ValueError('Floor wear needs a free-form floor.')
    slab = generated.get('slab')
    if not (isinstance(slab, dict) and type(slab.get('free')) is int and slab['free'] == 1):
        raise ValueError('Floor wear needs a free-form floor.')
    look = slab.get('look')
    if (slab.get('plain') or slab.get('materials', {}) != {} or generated.get('materials', {}) != {}
            or not isinstance(look, dict) or not isinstance(look.get('mesh'), str) or look['mesh'] not in FLOORS
            or type(look.get('measure')) is not int or look['measure'] != 1):
        raise ValueError('Floor wear needs the original Balcony Low or Pier AWH Floor Sub look.')
    if 'recipe' in look and look['recipe'] != looks.entry('slab', look['mesh'])['recipe']:
        raise ValueError('The measured floor differs from the verified wear recipe.')
    x0, x1, y0, y1, _, _ = free_form.extents(slab, 'a painted floor')
    if max(abs(v) for v in [x0, x1, y0, y1]) > surface_paint.MAX_UNIT:
        raise ValueError('This floor exceeds the paint coordinate limit.')
    if look['mesh'] == TILE and ('whole' in slab or max(x1-x0, y1-y0) > 1536 + 1e-9):
        raise ValueError('Pier tile wear needs a single slab at most 1536 units on each side. '
                         'Split pieces inherit different clean and dirty colours at their join.')
    if max(x1-x0, y1-y0) > 128 * 96:
        raise ValueError('Floor wear needs a slab at most 128 tiles on each side.')
    if generated['version'] == 4 and 'whole' in slab:
        raise ValueError('Store wear on the original floor before splitting it.')
    return [x0, y0, x1, y1]


def _floor(generated):
    check_target(generated)
    return FLOORS[generated['slab']['look']['mesh']]


def check_owner(piece):
    g = piece.get('generated')
    floor = _floor(g)
    if g['version'] != 4:
        raise ValueError('Saved floor wear needs free slab version 4.')
    origin = piece.get('from')
    actor = 'TheWorld.PersistentLevel.' + floor['actor']
    if (not isinstance(origin, dict) or origin.get('package') != floor['package']
            or origin.get('level') != 'base' or origin.get('actor') != actor
            or piece.get('components') != [actor + '.' + floor['component']]):
        raise ValueError('This floor has a different owner from the verified wear recipe.')


def palette(generated):
    floor = _floor(generated)
    return dict(mode='native', material=dict(game=floor['material']), recipe=dict(id=floor['recipe'], version=1),
                layers=[dict(id=floor['layer'], slot='red')])


def record(strokes, generated):
    return dict(version=1, surfaces=[dict(zone='top', origin=[0, 0], palette=palette(generated),
                                          detail='standard', strokes=copy.deepcopy(strokes))])


def sample(paint, generated, x, y):
    """A weight at a position. The tile's exposed starting red depends on its donor vertices."""
    import numpy as np
    import paint_field
    floor = _floor(generated)
    strokes = []
    if paint is not None:
        surface_paint.validate(paint, generated)
        strokes = paint['surfaces'][0]['strokes']
    mapped = [dict(s, layer='earth') if 'layer' in s else s for s in strokes]
    w = float(paint_field.weights(mapped, np.array([[x, y]], dtype=float))[0, 1])
    red = int(255 * (1 - w) + .5) if floor['target'] == 0 else (255 if w == 1 else None)
    return dict(red=red, weights={floor['layer']: w, 'original': 1 - w})


def forecast(paint, generated):
    import frac_slab
    import made_split
    import slab_wear
    check_target(generated)
    if paint is not None:
        surface_paint.validate(paint, generated)
    slab = generated['slab']
    look = slab['look']
    numbers = dict(slab, look=dict(look, recipe=looks.entry('slab', look['mesh'])['recipe']))
    holes = slab.get('holes', [])
    if not isinstance(holes, list) or len(holes) > 256 or not all(isinstance(h, dict) for h in holes):
        raise ValueError('A painted floor needs a list of at most 256 rectangular holes.')
    for hole in holes:
        free_form.extents(hole, 'a painted floor hole', 'xy')
    pieces = made_split.slab_pieces(numbers)
    if not pieces:
        raise ValueError('The floor holes cover the entire surface.')
    vertices = triangles = 0
    for _, _, piece in pieces:
        lod = frac_slab.build(piece)['mesh']['lods'][0]
        if paint:
            slab_wear.conform(lod, piece, [lod['colours']], paint)
        vertices += lod['vertexCount']
        triangles += len(lod['indices'][1]) // 3
    return dict(vertices=vertices, triangles=triangles, pieces=len(pieces))
