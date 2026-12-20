"""Made floor preview from the same intact material and component colours as Build."""
from functools import lru_cache
import json

import generated
import settings
import frac_slab
import frac_walls
import gen_mesh
import made_blasts
import made_split
import mesh
import slab_cells
import slab_paint
import slab_wear
import surface_paint
from package import Package


@lru_cache(maxsize=2)
def _read(path, stamp, name):
    d = slab_paint.FLOORS[name]
    p = Package(path)
    actor = 'TheWorld.PersistentLevel.' + d['actor']
    comp = p.by_name.get(actor + '.' + d['component'])
    if not comp or p.name(p.effective(comp, 'StaticMesh')) != name:
        raise ValueError('The selected game has a different floor donor.')
    template = gen_mesh.read(p, p.by_name[name])
    placement = slab_wear.donor(p, comp, template, dict(look=dict(mesh=name)))
    return template, placement


def _donor(game, slab):
    if not game or settings.game_kind(game) != 'lwr':
        raise ValueError('Floor wear needs the verified LWR game materials.')
    name = slab['look']['mesh']
    path = settings.game_cooked(game) / (slab_paint.FLOORS[name]['package'] + '.upk')
    try:
        info = path.stat()
        return _read(path, (info.st_mtime_ns, info.st_size), name)
    except OSError as error:
        raise ValueError('The selected game has no readable floor donor.') from error


def glb(body, game):
    if (not isinstance(body, dict) or body.keys() - {'slab', 'blasts'} or not isinstance(body.get('slab'), dict)
            or 'surfacePaint' not in body['slab'] or 'whole' in body['slab']):
        raise generated.GeneratedError('Give one free floor with its wear and optional blasts.')
    numbers = body['slab']
    target = dict(kind='fracSlab', version=4, slab=numbers)
    surface_paint.validate(numbers['surfacePaint'], target)
    slab = generated.free_numbers('slab', json.dumps(numbers, allow_nan=False))
    slab = generated.with_recipe('slab', slab)[0]
    blasts = generated.blasts_of(json.dumps(body['blasts'])) if body.get('blasts') else []
    template, placement = _donor(game, slab)
    parts = []
    for _, _, piece in made_split.slab_pieces(slab):
        built = frac_slab.build(piece, template)
        lod = built['mesh']['lods'][0]
        if piece['look']['mesh'] == slab_paint.WOOD:
            built['cleanWood'] = set(range(lod['vertexCount']))
            frac_walls.clean_wood(lod['colours'], built['cleanWood'])
        slab_wear.apply(built, piece, placement)
        lod['colours'] = built['wearColours']
        origin = (*slab_cells.origin(piece), 0)
        span = [(0.0, piece[a+'1'] - piece[a+'0']) for a in 'xy']
        gone = made_blasts.hidden(built, made_blasts.for_piece(blasts, origin, span)) if blasts else []
        parts.append((generated.viewer_mesh(built, gone), origin))
    if not parts:
        raise generated.GeneratedError('No floor remains outside these holes.')
    return mesh.glb_bytes(generated.joined(parts))
