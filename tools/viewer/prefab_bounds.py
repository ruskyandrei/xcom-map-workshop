"""A prefab's dimensions, and what the editor says of one larger than a map can hold.

Geometry comes from the same library GLBs the page draws, including component transforms.
Unavailable sources are reported, never treated as zero-size geometry. The limits warn and refuse nothing (plan
"sturdier prefabs", R7): a prefab over them is saved and placed, with what it means said. Only the prefab test
has a real limit, its stage's (tools/editor/prefab_stage.py).
"""
from functools import lru_cache
import itertools
import json
import math
from pathlib import Path
import struct
import sys

import numpy as np

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))     # tools/paths.py (review finding 54)
import paths  # noqa: E402
paths.use('bake', 'editor')      # (a made piece's own box: tools/bake/made_shell.py, the compiler's for the others)
from export_math import transform, view_matrix  # noqa: E402
from projects import ProjectError  # noqa: E402

# MAX_TILES: the largest map the editor makes (mission_edits.py STAGE_GRID_MAX: 256 tiles a side since 16 November
# 2026, 128 before)
TILE, MAX_TILES, SLACK = 96, 256, 0.5
# Heights (prefab plan 5.6b; 30 levels since 14 November 2026): the grid is 30 levels of 64 from the prefab's ground
# (the game's own maps go to 18, PLAYED_LEVELS: the test stage's least height), and anything may stick out 192 units
# (three levels) under or over it: a hull or a crater, a roof, floor boxes, lights.
LEVEL, GRID_LEVELS, PLAYED_LEVELS, ALLOWANCE = 64, 30, 18, 192
GRID_TOP = LEVEL * GRID_LEVELS
PLAYED_TOP = LEVEL * PLAYED_LEVELS
MIN_Z, MAX_Z = -ALLOWANCE, GRID_TOP + ALLOWANCE


def footprint(bounds):
    low = [math.floor((bounds[k] + SLACK) / TILE) * TILE for k in range(2)]
    tiles = [max(1, math.ceil((bounds[k + 3] - low[k] - SLACK) / TILE)) for k in range(2)]
    return low, tiles


def policy(boxes, unknown=()):
    """The size verdict: dict(bounds, tiles, unknown, warnings, verified, outside: the names of what reaches out of
    the grid's 0 to GRID_TOP into the allowance, where it has no tiles; tall: it reaches over the 18 levels the game's
    own maps have). `warnings` say what is over the limits; nothing is refused, so `errors` is empty and `supported`
    true, kept for the callers that read them."""
    bounds = None
    offenders, outside = [], []
    for name, box in boxes:
        if bounds is None: bounds = list(box)
        else: bounds = [min(bounds[k], box[k]) if k < 3 else max(bounds[k], box[k]) for k in range(6)]
        if box[2] < MIN_Z - SLACK or box[5] > MAX_Z + SLACK: offenders.append(name)
        elif (box[2] < -SLACK or box[5] > GRID_TOP + SLACK) and name not in outside: outside.append(name)
    bounds = bounds or [0, 0, 0, 0, 0, 0]
    _, tiles = footprint(bounds)
    warnings = []
    if max(tiles) > MAX_TILES:
        warnings.append(f'{tiles[0]} by {tiles[1]} tiles is over {MAX_TILES} by {MAX_TILES} tiles, the largest map the editor makes: '
                        'no map holds it whole, and it can\'t be tested on the stage')
    if offenders:
        warnings.append(f'height {bounds[2]:g} to {bounds[5]:g} reaches past {MIN_Z} to {MAX_Z} units, where a map has '
                        'no tiles: ' + ', '.join(offenders[:8]))
    return dict(bounds=bounds, tiles=tiles, unknown=list(unknown), errors=[], warnings=warnings, supported=True,
                verified=not unknown, outside=outside, tall=bounds[5] > PLAYED_TOP + SLACK)


@lru_cache(maxsize=256)
def vertices(path, stamp):
    """Read POSITION from our geometry-only GLB, in the viewer basis, as homogeneous rows."""
    raw = Path(path).read_bytes()
    size = struct.unpack_from('<I', raw, 12)[0]
    doc = json.loads(raw[20:20 + size])
    start = 28 + size
    attributes = {p['attributes']['POSITION'] for m in doc['meshes'] for p in m['primitives']}
    parts = []
    for index in attributes:
        a = doc['accessors'][index]; v = doc['bufferViews'][a['bufferView']]
        if a['componentType'] != 5126 or a['type'] != 'VEC3': raise ValueError('Unsupported POSITION format')
        pts = np.ndarray((a['count'], 3), dtype='<f4', buffer=raw,
                         offset=start + v.get('byteOffset', 0) + a.get('byteOffset', 0),
                         strides=(v.get('byteStride', 12), 4))
        parts.append(np.column_stack((pts, np.ones(len(pts)))))
    return np.concatenate(parts) if parts else np.empty((0, 4))


def matrix(location, rotation):
    return np.array(view_matrix(transform(location, rotation, [1, 1, 1]))).reshape((4, 4), order='F')


def extent(points, placement):
    posed = points @ placement.T
    return [*posed[:, [0, 2, 1]].min(axis=0).tolist(), *posed[:, [0, 2, 1]].max(axis=0).tolist()]


def component_place(o):
    """Where a donor's mesh component stands in its actor, at scale 1 (a library record's object `o`): its place and
    turn (the export's componentTransform; from its drawn matrix and its actor's pose and scale for a record without
    one), its scale left out, as the Build makes a made piece (frac_walls.piece_matrix, unscale). A 4 x 4 game matrix."""
    cm = o.get('componentTransform')
    if cm is None:
        # (export_math.view_matrix undone: the viewer's column-major matrix, its y and z swapped, as game rows)
        order, flat = (0, 2, 1, 3), o['matrix']
        drawn = [[flat[order[c] * 4 + order[r]] for c in range(4)] for r in range(4)]
        cm = (np.linalg.inv(np.array(transform(o['location'], o['rotation'], o.get('scale') or [1, 1, 1]))) @ np.array(drawn)).tolist()
    m = np.array(cm, float)
    for j in range(3):
        length = np.linalg.norm(m[:3, j])
        if length > 1e-12:
            m[:3, j] /= length
    return m


MADE = ('fracWall', 'fracSlab', 'ground', 'shell', 'model')     # the kinds made from numbers (frac_walls.MADE and PLAIN)


def made_box(generated, assets=None):
    """The box a piece made from numbers stands in, in its mesh's frame, [x0, x1, y0, y1, z0, z1], as the compiler
    boxes it (compiler.py's copies: made_wall_along and stacked_heights, slab_heights, ground_box, a shell's
    local_box): its own numbers', never its donor's mesh, which is no part of what it draws. A wall of a look the
    catalogues don't hold takes the heights and half thickness wall_heights gives it."""
    from compiler import ground_box, slab_heights
    from compiler_tables import made_wall_along, stacked_heights, wall_heights
    kind = generated['kind']
    if kind == 'model':
        # (a placed model stands in its asset's geometry at its scale: from a capture of the assets (asset_pins.Pins),
        # as the compiler boxes it; without one it is unknown, as a piece whose donor is unread is)
        if assets is None:
            raise ValueError("a model's box is its asset's")
        import asset_refs
        import made_model
        aid = generated['model']['asset']
        record = assets.model(aid)['record']
        scale, density = asset_refs.scale_of(generated), float(record['light']['density'])
        key = made_model.variant_key(assets.row('model', aid)['digest'], scale, record['collision']['mode'], density)
        return list(made_model.local_box(assets.geometry(aid), scale, density, None, key))
    if kind == 'shell':
        import made_shell
        return list(made_shell.local_box(generated['shell']))
    if kind == 'ground':
        return list(ground_box(generated['ground']))
    if kind == 'fracSlab':
        slab = generated['slab']
        return [float(slab[k]) for k in ('x0', 'x1', 'y0', 'y1')] + list(slab_heights(slab))
    wall = generated['wall']
    along = made_wall_along(wall)
    half = wall_heights(wall)[3]
    across = along[2:4] if len(along) == 6 else (-half, half)
    # (its whole height: a wall taller than its look is its look's pieces stacked)
    return [along[0], along[1], float(across[0]), float(across[1]), *stacked_heights(wall)]


def measure(document, library=None, *, resolved=None, recipes=None, assets=None):
    from compiler import COVER_RECIPES, cover_shape
    from library import pieces_root
    boxes, unknown, records = [], [], {}
    hashes = {d['package'].casefold(): d.get('sha256') for d in document.get('donors', [])} if recipes is not None else {}
    # (a placed model's `from` is a hint only, never read: its box is its asset's, made_box)
    sources = {(p['from']['package'], p['from']['actor']): dict(p['from'], actor=p['from']['actor'].split('.')[-1])
               for p in document['pieces'] if p.get('from') and 'kind' not in p
               and (p.get('generated') or {}).get('kind') != 'model'}
    # Every record read in one batch (the server's library: the install found and its maps listed once, each donor
    # opened once, a piece not exported yet exported then): asked one by one, each piece looked the install up and
    # listed its cooked folder again, about 13 s for an 800-piece selection with every piece already exported. A
    # piece the batch could not give is unknown, as one that fails below is.
    if resolved is None and library is not None and sources and hasattr(library, 'records'):
        keys = list(sources)
        answers = library.records([sources[key] for key in keys])
        resolved = {key: answer['record'] for key, answer in zip(keys, answers) if answer.get('record')}

    def donor(source):
        """(the donor's library record, its objects of the piece's actor by component), or an exception as below."""
        key = (source['package'], source['actor'])
        if library is None: raise ValueError('No source library')
        if resolved is not None:
            record = resolved[key]
        else:
            if key not in records:
                records[key] = library.piece(sources[key])
            record = records[key]
        return record, {o['component']: o for o in record['objects']
                        if o['actor'] == source['actor'] or o['actor'].split('.')[-1] == source['actor']}
    for piece in document['pieces']:
        name = piece['actor']; template = piece.get('template', {})
        if template.get('kind') in ('point', 'spot') or (not template and 'kind' in piece):
            # a light, an effect, a sound or a lens flare is where it stands: a sound's reach is no part of the footprint
            boxes.append((name, piece['location'] * 2))
        elif template.get('kind') == 'ladder':
            # an invisible ladder: the box mesh the Build makes for it (hidden_ladders.mesh_box), where it stands
            import hidden_ladders
            ladder = piece['ladder']
            if not isinstance(ladder, dict) or not isinstance(ladder.get('height'), (int, float)) or isinstance(ladder.get('height'), bool):
                unknown.append(name); continue
            lo, hi = hidden_ladders.mesh_box(ladder['height'])
            pts = np.array([[x, z, y, 1] for x, y, z in itertools.product((lo[0], hi[0]), (lo[1], hi[1]), (lo[2], hi[2]))])
            # (upright, turned by its yaw alone, as the compiler builds it: ladder_edits, ladder-upright)
            boxes.append((name, extent(pts, matrix(piece['location'], [0, piece['rotation'][1], 0]))))
        elif template.get('kind') == 'cover':
            recipe = COVER_RECIPES.get(template['version'])
            c = piece['cover']
            if isinstance(c, dict) and set(c) == {'width', 'length', 'height'} and isinstance(c['height'], str):
                c = dict(width=c['width'], length=c['length'], type=c['height'], height=1)     # a first record
            shape = cover_shape(c, recipe) if recipe is not None else None
            if shape is None:
                unknown.append(name); continue
            _, (sx, sy), (z0, z1) = shape     # whole tiles or units (compiler.cover_shape)
            pts = np.array([[x, z, y, 1] for x, y, z in itertools.product((0, sx), (0, sy), (z0, z1))])
            boxes.append((name, extent(pts, matrix(piece['location'], piece['rotation']))))
        elif (piece.get('generated') or {}).get('kind') in MADE:
            # a piece made from numbers (a wall, a floor, a ground shape, a made shape) stands in its own numbers' box
            # (made_box), its donor's mesh no part of what it draws, where its donor's mesh component stands in the
            # actor at scale 1 (component_place): as the Build places it and the compiler boxes it
            # (compiler_tables.world_box; review finding 13). Boxed by its donor's mesh, a wall 6 tiles long on a
            # donor a tile long, or ground on a donor 12 tiles across, gave the prefab another size than it draws.
            # Its donor's record unread, it is unknown, as a plain piece's is.
            try:
                b = made_box(piece['generated'], assets)
                corners = np.array([[x, y, z, 1] for x, y, z in itertools.product(b[0:2], b[2:4], b[4:6])])
                pose = np.array(transform(piece['location'], piece['rotation'], [1, 1, 1]))
                if piece['generated']['kind'] == 'model':
                    # (a model's donor is chosen where it is built, its mesh where its actor is: model_donor)
                    posed = corners @ pose.T
                else:
                    _, objects = donor(piece['from'])
                    posed = np.concatenate([corners @ (pose @ component_place(objects[c])).T for c in piece['components']])
                box = [*posed[:, :3].min(axis=0).tolist(), *posed[:, :3].max(axis=0).tolist()]
                if not all(math.isfinite(v) for v in box): raise ValueError('Nonfinite geometry')
            except (ProjectError, OSError, ValueError, KeyError, TypeError, IndexError, ImportError, AttributeError,
                    np.linalg.LinAlgError):
                unknown.append(name); continue
            boxes.append((name, box))
        else:
            source = piece['from']
            try:
                record, objects = donor(source)
                base = record['base'].removeprefix('/cache-library/')
                folder = pieces_root(library.cache) / base
                pending = []
                for component in piece['components']:
                    o = objects[component]; mesh = record['meshes'][o['mesh']]
                    path = folder / mesh['url']
                    pts = vertices(str(path), path.stat().st_mtime_ns)
                    if not len(pts): raise ValueError('No geometry')
                    placement = matrix(piece['location'], piece['rotation']) @ np.linalg.inv(matrix(o['location'], o['rotation'])) @ np.array(o['matrix']).reshape((4, 4), order='F')
                    box = extent(pts, placement)
                    if not all(math.isfinite(v) for v in box): raise ValueError('Nonfinite geometry')
                    pending.append((name, box))
                boxes.extend(pending)
                if recipes is not None:
                    actor = next(iter(objects.values()))['actor']
                    recipe = (record.get('recipes') or {}).get(actor)
                    expected = hashes.get(source['package'].casefold())
                    if recipe and (expected is None or expected == record['source']['sha256']):
                        old = piece.get('recipe')
                        if not old or (old['key'] == recipe['key'] and not old.get('member') and recipe.get('member')):
                            recipes[name] = recipe
            except (ProjectError, OSError, ValueError, KeyError, struct.error, np.linalg.LinAlgError):
                unknown.append(name)
    for b in document.get('buildings', []):
        for f in b['floors']:
            boxes.extend((b.get('name') or b['id'], box) for box in f['boxes'])
    # An unknown mesh's actor pivot is not its physical bound (it may be far outside
    # the geometry). Preserve its prior envelope; do not invent a height from its pivot.
    if unknown:
        nx, ny = document['floor']['tiles']
        boxes.append(('Unresolved footprint', [0, 0, 0, nx * TILE, ny * TILE, 0]))
    return policy(boxes, unknown)


def require_supported(document, library=None, *, recipes=None):
    """The prefab measured for a save. It refused a prefab over the limits once; they warn now (R7), so this is
    measure() under the name its callers know."""
    return measure(document, library, recipes=recipes)
