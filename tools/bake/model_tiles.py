"""What a placed model's collision does to the tiles round it, worked out before any build (the asset library plan, 6.5
and 9.4: a forecast): the Build's own tile emulation (tile_build's two passes, tile_rule's cover step, over tile_world's
traces: research/native/cover-build.md) run on the model's solids at its place and turn, over flat ground.

    forecast(solids, location, rotation, origin, floor, roles, margin)
        dict(corner, dims, tiles, filled, partly, floors, covered, gaps, counts): `solids` the placed collision
        (made_model.solids' elements, the mesh's frame, the placement's scale baked in), turned by the actor's
        `rotation` (a rotator: pitch, yaw and roll in the game's units, 65,536 a turn; a fraction of a unit is kept)
        and moved to `location`; the tile grid's lines through `origin` (x, y: a tile corner of the map, in a map
        the one the game counts its tiles from, its `tileGrid.tiles`: KB-135)
        and its ground's top at `floor`; `roles` the model's flags as the Build writes them (piece_flags.model_roles:
        walking, cover, sight, floor); `margin` tiles round its footprint looked at.
    of_asset(record, geo, mode=None, cell=None)
        forecast of one placement of an asset (its record and asset_model's geometry) at its pivot on a tile corner,
        unturned, at its own size, on flat ground at its foot, its collision made in `mode` with `cell` (None: the
        record's): what `mapmaker asset show` and the asset view's Collision section say, or None where it has no
        collision
    of_wreck(record, geo, wreck_record, wreck_geo, turn=0)
        the same placement's wreck after it breaks (the asset library plan, 32.4; stage B1): the breaking model's wreck
        moved by its offset (model_wrecks.placed), its collision by the wreck's own record, on the flat ground at the
        whole model's foot, at `turn` quarter turns; its roles the breaking model's (the actor keeps its flags when its
        mesh is swapped), its Floor on by default (piece_flags.MODEL_WRECK, F-776): a unit stands on a low wreck, with
        the cover its edges give the tiles beside it. None where the wreck has no solid
    wreck_solids(record, wreck_record, wreck_geo, scale)
        the wreck's placed collision (made_model.solids' elements) at a placement's signed scale
    region(solids, location, rotation, origin, floor, margin)
        (the solids' corners placed, the region's corner, its dims): the tiles a forecast looks at, worked out from
        the solids' corners alone
    tops(solids, location, rotation, origin, roles)
        the tops of a placed model that is a deck (its Floor on: made_cursors.is_deck), each a tile the forecast makes
        a floor on the model, with the underside of the solid under that top along the tile's middle line: what the
        cursor's floors over a deck break under (made_cursors.deck_slabs; F-980)

A forecast is bounded before it makes a tile (KB-163): its region, the solids' box with `margin` tiles round it and
every level from the ground to two over its top, holds at most TILES tiles (about a second and a half of work and a
hundred MiB at the most; a map holds at most 256 by 256 tiles and 36 levels, a model's own box far fewer), else
ForecastLimit (a made_model.ModelBuildError, which every caller that makes the solids already takes) says both numbers
and what to do. A box of the user's own is held to it as any collision is: the bound is on what is placed, whatever
made it.

Each tile of the answer: dict(tile [i, j, level] of the region, at (its middle's x, y and its floor's z, world units),
filled (fully occupied: nobody stands there), partly, floor (somewhere to stand), cover {way: 'low' | 'high'}, gaps
[ways]) for every tile the model fills, gives cover to or leaves a gap beside, and every floor it makes. A way is the
world axis the cover faces toward: '-X', '+X', '-Y' or '+Y' (cover-build.md's E is -X). A gap is a tile beside one the
model fills whose cover sweep toward it meets the model's side too far into that tile (step 5 of cover-build.md's
section 4: farther than 88 units from the tile's middle): the side fills its tile and gives the next none (F-318), what
the compiler's `cover-gap` warns of for a sized copy.

The ground is one flat slab of the grid's size (an XComLevelActor, a valid destination); nothing else of a map is in it,
so a forecast is the model alone: a map's own pieces, slopes and floors decide the rest, which a build reads.
"""
import math

import numpy as np

import made_model
import model_collision
import tile_batch
import tile_build
import tile_rule
import tile_world
import export_math  # noqa: E402  (tools/viewer, which tile_world puts on the path)

TILE, LEVEL = 96.0, 64.0
WAYS = {'N': '+Y', 'S': '-Y', 'E': '-X', 'W': '+X'}       # cover-build.md section 4's directions as world axes
GAP_STEP = 'location outside the tile'
MARGIN = 2
TILES = 1 << 17             # the most tiles one forecast looks at (the module's notes: 131,072, 1.3 s for 114,075)
# a gap in a model's solid under one of its tops narrower than this holds nobody standing (F-71's standing room, the
# compiler's HEADROOM): the top's underside is then the bottom of the solid under the gap too
ROOM = 150.0
NEAR = 1.0                  # a top's height this near a solid's top along the tile's middle line is on that solid


class ForecastLimit(made_model.ModelBuildError):
    """A forecast whose region holds more than TILES tiles, refused before any tile is made: `numbers` its limit,
    what it found and the region's dims (tiles across x, across y and levels up)."""

    def __init__(self, dims, limit):
        dims = [int(d) for d in dims]
        found = dims[0] * dims[1] * dims[2]
        super().__init__('limit-forecast-tiles', 'its tiles are not forecast: the tiles round its collision as placed '
                         'come to %s by %s tiles and %s levels (%s tiles), more than the %s one forecast looks at. Its '
                         'solids are in game units (96 a tile, 64 a level): check its boxes\' sizes and the model\'s '
                         'size, or set another collision mode' % tuple(format(v, ',') for v in dims + [found, int(limit)]))
        self.numbers = dict(limit=int(limit), found=found, dims=dims)


def _turned(points, location, rotation):
    m = np.array(export_math.transform(location, rotation, [1.0, 1.0, 1.0]), np.float64)
    return np.asarray(points, np.float64) @ m[:3, :3].T + m[:3, 3]


def model_flags(roles):
    """The model's piece's flags in the traces (piece_flags.primary_writes for each role)."""
    roles = dict(dict(walking=True, cover=True, sight=True, floor=False), **(roles or {}))
    return dict(bAlwaysConsiderForCover=bool(roles['walking']), bIgnoreForCover=not roles['cover'],
                bBlockUnitVisibility=bool(roles['sight']), bPathColliding=bool(roles['floor']), bCanStepUpOn=True)


def region(solids, location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0), origin=(0.0, 0.0), floor=0.0, margin=MARGIN):
    """(each solid's corners placed, the region's corner, its dims) of the tiles a forecast looks at (the module's
    notes), from the solids' corners alone: nothing the size of the region is made."""
    world_solids = [_turned(model_collision.corners_of(e), location, rotation) for e in solids]
    if world_solids:
        allpts = np.concatenate(world_solids)
        lo, hi = allpts.min(0), allpts.max(0)
    else:
        lo = hi = np.asarray(location, np.float64)
    i0 = int(math.floor((lo[0] - origin[0]) / TILE)) - margin
    j0 = int(math.floor((lo[1] - origin[1]) / TILE)) - margin
    i1 = int(math.floor((hi[0] - origin[0]) / TILE)) + margin + 1
    j1 = int(math.floor((hi[1] - origin[1]) / TILE)) + margin + 1
    levels = max(1, int(math.ceil((max(hi[2], floor) - floor) / LEVEL)) + 2)
    # (a map's grid corner, WorldBounds.Min, lies one unit under its level volume: cover-build.md section 0)
    corner = (origin[0] + i0 * TILE, origin[1] + j0 * TILE, floor - 1.0)
    return world_solids, corner, (i1 - i0, j1 - j0, levels)


def forecast(solids, location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0), origin=(0.0, 0.0), floor=0.0, roles=None,
             margin=MARGIN):
    """The tiles round a placed model (the module's notes); ForecastLimit past TILES, before any tile is made."""
    world_solids, corner, dims = region(solids, location, rotation, origin, floor, margin)
    if dims[0] * dims[1] * dims[2] > TILES:
        raise ForecastLimit(dims, TILES)
    scene = tile_world.World.empty()
    g0, g1 = np.array([corner[0] - TILE, corner[1] - TILE, floor - 16.0]), \
        np.array([corner[0] + (dims[0] + 1) * TILE, corner[1] + (dims[1] + 1) * TILE, floor])
    ground = scene.add(tile_world.solid_piece('ground', 'XComLevelActor', [(
        model_collision.corners_of(([float(v) for v in g0], [float(v) for v in g1])), None, None)]))
    piece = None
    if world_solids:
        piece = scene.add(tile_world.solid_piece('model', 'XComLevelActor', [(p, None, None) for p in world_solids],
                                                 flags=model_flags(roles)))
    view = tile_rule.Tiles(corner, dims, {}, {})
    order = [(x, y, z) for z in range(dims[2]) for y in range(dims[1]) for x in range(dims[0])]
    occupied = tile_batch.occupancy(scene, view, order)
    floors = tile_batch.floors(scene, view, order)
    for k, tile in enumerate(order):
        tile_build.first_pass(scene, view, tile, occupied[k], floors[k])
    near = {t: bool(view.flag(t) & tile_build.NEAR) for t in order}
    swept = tile_batch.blocking(scene, view, order)
    covers, stops = {}, {}
    for k, tile in enumerate(order):
        tile_build.standing_room(view, tile)
        if tile_rule.candidate(view, tile):
            notes = {}
            result = tile_rule.cover(scene, view, tile, False, notes=notes)
            view.flags[tile] = view.flag(tile) | result['static']
            covers[tile], stops[tile] = result, notes
        if near[tile]:
            view.flags[tile] = view.flag(tile) | tile_build.blocking(scene, view, tile, swept[k])
    return _answer(view, order, covers, stops, piece, ground, corner, dims)


def _answer(view, order, covers, stops, piece, ground, corner, dims):
    """The forecast's tiles and counts from the passes' results (the module's notes)."""
    occ, partly = tile_rule.OCCUPIED, tile_rule.PARTLY
    filled = {t for t in order if view.flag(t) & occ and not view.flag(t) & partly}
    out, gaps, covered = [], [], 0
    for t in order:
        f = view.flag(t)
        row = dict(tile=list(t), filled=t in filled, partly=bool(f & occ and f & partly), floor=bool(f & tile_rule.FLOOR))
        fl = view.floor.get(t)
        on_model = row['floor'] and fl is not None and fl.get('actor') is piece and piece is not None
        p = view.position(t)
        row['at'] = [round(float(p[0]), 2), round(float(p[1]), 2), round(float(fl['loc'][2]) if fl else float(p[2]), 2)]
        result = covers.get(t)
        if result:
            row['cover'] = {WAYS[name]: ('low' if r['low'] else 'high') for name, r in result['parts'].items()
                            if piece is not None and r['hit'] == piece.name}
        way_gaps = []
        for name, step in (stops.get(t) or {}).items():
            e = next(e for e in tile_rule.TABLE if e['name'] == name)
            n = (t[0] + e['d'][0], t[1] + e['d'][1], t[2])
            if step == GAP_STEP and n in filled:
                way_gaps.append(WAYS[name])
        if way_gaps:
            row['gaps'] = sorted(way_gaps)
            gaps.append(dict(tile=list(t), at=row['at'], ways=row['gaps']))
        if row.get('cover'):
            covered += 1
        if row['filled'] or row['partly'] or row.get('cover') or way_gaps or (row['floor'] and on_model):
            row['onModel'] = bool(on_model)
            out.append(row)
    floors = [r for r in out if r['floor'] and r.get('onModel')]
    return dict(corner=[float(v) for v in corner], dims=list(dims), tiles=out,
                filled=[r['tile'] for r in out if r['filled']], partly=[r['tile'] for r in out if r['partly']],
                floors=[r['tile'] for r in floors], gaps=gaps,
                counts=dict(filled=len(filled), partly=sum(1 for r in out if r['partly']), covered=covered,
                            low=sum(1 for r in out for v in (r.get('cover') or {}).values() if v == 'low'),
                            high=sum(1 for r in out for v in (r.get('cover') or {}).values() if v == 'high'),
                            floors=len(floors), gaps=len(gaps)))


def tops(solids, location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0), origin=(0.0, 0.0), roles=None):
    """The tops a soldier stands on of a placed model that is a deck (the module's notes; F-980): [dict(tile [i, j] on
    the grid through `origin`, at [x, y, z] (the tile's middle and the top's height there), under (the underside of
    the model's solid under that top along the tile's middle line, a gap in it narrower than ROOM taken as solid),
    foot [x0, y0, x1, y1] (the tile's square cut to the box round the collision))], by tile, the lowest top of a tile
    first. The tops are the forecast's floors on the model (over flat ground at its foot, its Floor on whatever
    `roles` say), so a top with no standing room, or too steep, is none: a solid block's top, and each step of a
    stepped one, is its own; a deck on legs drawn in the same model has its plate's top, its underside the plate's.
    ForecastLimit past TILES, as forecast."""
    world, _, _ = region(solids, location, rotation, origin, 0.0, 0)
    if not world:
        return []
    corners = np.concatenate(world)
    lo, hi = corners.min(0), corners.max(0)
    f = forecast(solids, location, rotation, origin, float(lo[2]), dict(roles or {}, floor=True), margin=0)
    planes = {}
    out = []
    for row in f['tiles']:
        if not (row['floor'] and row.get('onModel')):
            continue
        x, y, z = row['at']
        i, j = int(math.floor((x - origin[0]) / TILE)), int(math.floor((y - origin[1]) / TILE))
        spans = []
        for k, c in enumerate(world):
            if c[:, 0].min() <= x <= c[:, 0].max() and c[:, 1].min() <= y <= c[:, 1].max():
                if k not in planes:
                    planes[k] = _planes(c)
                span = _vertical(planes[k], x, y)
                if span is not None:
                    spans.append(span)
        x0, y0 = origin[0] + TILE * i, origin[1] + TILE * j
        out.append(dict(tile=[i, j], at=[x, y, z], under=round(_underside(spans, z), 3),
                        foot=[round(float(v), 3) for v in (max(x0, lo[0]), max(y0, lo[1]), min(x0 + TILE, hi[0]),
                                                           min(y0 + TILE, hi[1]))]))
    return sorted(out, key=lambda t: (t['tile'], t['at'][2]))


def _planes(corners):
    """The faces of the convex solid round `corners` (k, 3): (normals pointing out, offsets), n . p + d <= 0 inside;
    None for corners that make no solid (a flat one stands nobody up)."""
    from scipy.spatial import ConvexHull, QhullError
    try:
        eq = ConvexHull(np.asarray(corners, np.float64)).equations
    except (QhullError, ValueError):
        return None
    return eq[:, :3], eq[:, 3]


def _vertical(planes, x, y):
    """(z0, z1) of the vertical line through (x, y) inside the solid of `planes` (_planes'), or None."""
    if planes is None:
        return None
    normals, offsets = planes
    z0, z1 = -math.inf, math.inf
    for n, d in zip(normals, offsets):
        c = -(n[0] * x + n[1] * y + d)
        if abs(n[2]) < 1e-9:
            if c < -1e-6:
                return None
        elif n[2] > 0:
            z1 = min(z1, c / n[2])
        else:
            z0 = max(z0, c / n[2])
    return (float(z0), float(z1)) if z0 <= z1 + 1e-6 else None


def _underside(spans, z):
    """The underside of the solid a top at height `z` stands on, along one line: the bottom of the spans that hold
    the top, joined down across gaps narrower than ROOM; `z` where no span reaches the top (a face met at its edge)."""
    under = min((a for a, b in spans if a <= z + NEAR and b >= z - NEAR), default=None)
    if under is None:
        return float(z)
    grown = True
    while grown:
        grown = False
        for a, b in spans:
            if a < under and b >= under - ROOM:
                under, grown = a, True
    return float(under)


def of_asset(record, geo, mode=None, cell=None):
    """The forecast of one placement of the asset (the module's notes), or None where its collision has no solid."""
    import piece_flags
    mode = mode or record['collision']['mode']
    cell = cell if cell is not None else (record['collision'].get('cell') if mode == record['collision']['mode'] else None)
    elements, _ = made_model.solids(geo, [1.0, 1.0, 1.0], mode, cell)
    if not elements:
        return None
    roles = piece_flags.model_roles(dict(record, collision=dict(mode=mode, **({'cell': cell} if cell else {}))))
    return forecast(elements, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, 0.0), float(geo['box'][2]), roles)


def wreck_roles(record, own=None):
    """The roles a wreck stands with after the break: the breaking model's (piece_flags.model_roles of its record, the
    placement's `own` flags over them: the actor keeps them when its mesh is swapped). Its top is a floor where the
    model's Floor is on, as it is by default for one that breaks into a wreck (piece_flags.MODEL_WRECK, F-776)."""
    import piece_flags
    roles = piece_flags.model_roles(record)
    roles.update({k: v for k, v in (own or {}).items() if k in roles and isinstance(v, bool)})
    return roles


def wreck_solids(record, wreck_record, wreck_geo, scale=(1.0, 1.0, 1.0)):
    """The wreck's placed collision (the module's notes)."""
    import model_wrecks
    geo = model_wrecks.placed(wreck_geo, model_wrecks.offset_of(record.get('breaks')), wreck_record)
    coll = wreck_record['collision']
    return made_model.solids(geo, list(scale), coll['mode'], coll.get('cell'))[0]


def of_wreck(record, geo, wreck_record, wreck_geo, turn=0):
    """The forecast of a placement's wreck after it breaks (the module's notes), or None where it has no solid."""
    elements = wreck_solids(record, wreck_record, wreck_geo)
    if not elements:
        return None
    return forecast(elements, (0.0, 0.0, 0.0), (0.0, float(turn * 16384), 0.0), (0.0, 0.0), float(geo['box'][2]),
                    wreck_roles(record))


def words(f):
    """One sentence of a forecast's counts."""
    c = f['counts']
    return ('it fills %d tile%s%s, gives %d tile%s cover (%d side%s low, %d high)%s%s' % (
        c['filled'], '' if c['filled'] == 1 else 's', ' (and %d in part)' % c['partly'] if c['partly'] else '',
        c['covered'], '' if c['covered'] == 1 else 's', c['low'], '' if c['low'] == 1 else 's', c['high'],
        ', makes %d floor tile%s on it' % (c['floors'], '' if c['floors'] == 1 else 's') if c['floors'] else '',
        ', and leaves %d tile%s beside a filled one with no cover from it (a side too far into its tile: F-318)'
        % (c['gaps'], '' if c['gaps'] == 1 else 's') if c['gaps'] else ''))


__all__ = ['ForecastLimit', 'GAP_STEP', 'ROOM', 'TILES', 'WAYS', 'forecast', 'model_flags', 'of_asset', 'of_wreck',
           'region', 'tops', 'words', 'wreck_roles', 'wreck_solids']
