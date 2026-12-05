"""Invisible ladders: a climb between two floors with no ladder to see, made in the variant map by the editor's Build
from a recipe (private/plans/todo/invisible-ladder-plan.md).

A climb is a ladder actor and two floors, nothing else (research/native/ladder-links.md): the tile rebuild walks
every XComLadder of the world and links its foot tile and its top tile when both have floor, whatever its hidden,
collision, tag, type or level. Long War Rebalance's patch maps hold hidden ladders that climb (patch_bar's
XComLadder_11 and _15), and EXP-07 runs 17 and 21 climbed by a hidden one with its collision off. An invisible
ladder is that actor, made the way cover_blocks.py makes a cover block: from construction rules and the destination
package alone, so it builds on any install, plain Enemy Within included. No LWR file is read; LWR's helpers are what
the recipe was checked against (tests/test_hidden_ladders.py).

For each ladder:
- the actor (RECIPES: an XComLadder with its StaticMeshComponent, the properties LWR's hidden helpers save, in their
  order: its LoopAnimations, the mesh component under its own name too, VisibilityBlockingData that lets units see
  past it, bCanClimbOver, ignored for cover, hidden, Tag XComLadder), and three more: its type (`eType`: the climb's
  animation, XGAction_ClimbLadder.ChooseAnims: Ladder, the default, saved by none; Pipe; AirLift), and its collision
  off where the game's own scenery saves it off (bCollideActors on the actor, CollideActors and BlockRigidBody on its
  mesh, as URB_Bar's ground pieces and Act2_Pier's hidden level actors have them, F-100), so no shot, unit or trace
  meets it. Its DrawScale3D and its component's Scale3D are left at 1: Long War's patch scripts set ladders of a map's
  archetypes to (1, 1, 1.001) when the battle loads (F-322), and this one has no archetype of a map's; the height is
  in the mesh;
- a box StaticMesh of our own package (PACKAGE, cover_blocks' box factory with no BodySetup: the tile build's traces
  skip a mesh with none, F-80), standing a little ahead of the actor as a real ladder's mesh does (BOX: x 16 to 48,
  y -16 to 16) from the actor's place up to `height` + MESH_OVER (30). Its bounds grown by 1 each way give GetHeight
  = `height` + HEIGHT_OVER (32; ladders.height), so the climb's top point (Location + 76 along its facing, GetHeight +
  8 up) stands 40 over the top floor, in the top floor's tile or the tile above it, from where the game steps down,
  whatever the floor's height in its tile: the ends the compiler works out (floor_edits.ladder_ends, given
  HEIGHT_OVER more than the path's height) are the ones the game makes. 32 and not less: the climb takes a unit for
  going up when its start (the ladder's place + 40, research/native/ladder-links.md "The climb itself", answer 4)
  is under the ladder's middle, GetHeight / 2, so a GetHeight of 80 for a one-storey path was an exact tie, taken
  as going down. Ladders of one height share their mesh;
- its LoopAnimations from its climb (loops): the climb plays get-on, LoopAnimations half loops of a storey each and
  get-off, then sets the unit at the link's end (F-325). The plain get-off rises a storey and a half; the get-off
  over a parapet (StopB, picked by the game's own lines at the top: over_parapet; counted where either line meets
  one, as the game's own ladders fit best) rises the same and drops a storey
  onto the roof, so a climb of n storeys plays n - 3 half loops, or n - 2 over a parapet (not for the alien lift,
  whose ride has three animations each way of its own and no get-off over a parapet). Its own height doesn't
  count: nothing of it is seen, so its climb is its nominal height, the sized ladders' rule
  (native_copy.loops_by_storeys) given whole storeys. The parapet is looked for in the written map
  (parapet_pass: every piece of it, the project's own among them), and the loops set again where it changes them;
- its tiles as a ladder copy's (native_copy.clone_copies): its foot tile seeded and under a rebuild volume
  (add_tiles_box), its linked top tile under a one-tile volume first in the level's list (tile_volume), and its
  record handed to native_copy.ladder_order, which checks the built map's rebuild order.

A ladder is the compiler's: dict(name, type 'ladder' | 'pipe' | 'lift', version (its recipe's, 1 when absent),
location (the point on its foot floor the climb's ends are counted from), rotation [pitch, yaw, roll], height (units
over its location), climb (its storeys from its foot tile to its top tile, or None where it has no climb), ends ({foot,
top}: the foot tile and the linked top tile, or None)).

The relight leaves the ladders out: a hidden actor casts no baked shadow (shadows.py), and its mesh component has no
lightmap (an empty LODData).
"""
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'upk'))
sys.path.insert(0, str(HERE.parent / 'viewer'))
sys.path.insert(0, str(HERE))
import cover_blocks  # noqa: E402
import light_factory  # noqa: E402

PACKAGE = 'XComMapEdLadder'
LEVEL = cover_blocks.LEVEL
import ladders as _ladders  # noqa: E402
HEIGHT_OVER = _ladders.PATH_OVER    # GetHeight over the path's height: the mesh's 30 over it and the bounds' 1 each way
MESH_OVER = HEIGHT_OVER - 2
BOX = (16.0, 48.0, -16.0, 16.0)     # the mesh's x and y in the actor's frame: ahead of it, as a real ladder's rails
STOREY = 64.0
TYPES = {'ladder': None, 'pipe': 'eLadderType_Pipe', 'lift': 'eLadderType_AirLift'}     # None: the class default

# Version 1, checked on 5 December 2026 against LWR's hidden ladders in patch_bar.upk (XComLadder_11 and _15: the
# same class, export flags, preambles, mesh component archetype and properties in their order,
# tests/test_hidden_ladders.py). The mesh component's native data is the map's own, as the cover blocks' (an empty
# LODData and EW's two mesh-swap LOD records, F-79). Properties as cover_blocks writes them ('enum', 'struct ...').
RECIPES = {
    1: {
        'imports': [
            ['XComGame', 'Core', 'Package'],
            ['Engine', 'Core', 'Package'],
            ['XComGame.XComLadder', 'Core', 'Class'],
            ['Engine.StaticMeshComponent', 'Core', 'Class'],
            ['Engine.StaticMesh', 'Core', 'Class'],
            ['XComGame.Default__XComLadder', 'XComGame', 'XComLadder'],
            ['XComGame.Default__XComLadder.StaticMeshComponent0', 'Engine', 'StaticMeshComponent'],
        ],
        'actor': {
            'class': 'XComGame.XComLadder', 'name': 'XComLadder', 'archetype': None,
            'flags': 0x0207000100000000,        # RF_HasStack, the three load flags, RF_Transactional (LWR's helpers')
            'preamble': {'kind': 'stateFrame', 'probeMask': 0xFFFFFFFF, 'latentAction': 0, 'stateStack': 0,
                         'codeOffset': -1},
            # XComLadder's own, then XComLevelActor's, then Actor's, in the order the classes declare them (LWR's
            # helpers; eType after StaticMesh as XComLadder declares it; bCollideActors between bHidden and Tag, as
            # Act2_Pier's hidden level actors save it)
            'properties': [
                ['LoopAnimations', 'int', '$loops'],                # saved at 0 too: parapet_pass sets it
                ['StaticMesh', 'object', '$mesh'],
                ['eType', 'enum', ['ELadderType', '$type']],        # none for a ladder, the class default
                ['VisibilityBlockingData', 'struct VisibilityBlocking', [['bBlockUnitVisibility', 'bool', False]]],
                ['bCanClimbOver', 'bool', True],
                ['bIgnoreForCover', 'bool', True],
                ['StaticMeshComponent', 'object', '$mesh'],
                ['Location', 'Vector', '$location'],
                ['Rotation', 'Rotator', '$rotation'],               # saved only when turned
                ['bHidden', 'bool', True],
                ['bCollideActors', 'bool', False],
                ['Tag', 'name', 'XComLadder'],
                ['CollisionComponent', 'object', '$mesh'],
            ],
        },
        'mesh': {
            'class': 'Engine.StaticMeshComponent', 'name': 'StaticMeshComponent',
            'archetype': 'XComGame.Default__XComLadder.StaticMeshComponent0',
            'flags': 0x0007000100000000,
            'preamble': {'kind': 'component', 'templateOwnerClass': 0},
            'properties': [
                ['StaticMesh', 'object', '$staticMesh'],
                ['ReplacementPrimitive', 'object', 0],
                ['CollideActors', 'bool', False],
                ['BlockRigidBody', 'bool', False],
                ['LightingChannels', 'struct LightingChannelContainer', [['bInitialized', 'bool', True],
                                                                         ['Static', 'bool', True]]],
            ],
            'tail': '00' * 46,
        },
        # the box StaticMesh saves no tagged property: no BodySetup
        'box': {'properties': []},
        'types': dict(TYPES),
    },
}


def recipe(version):
    if isinstance(version, bool) or not isinstance(version, int) or version not in RECIPES:
        raise ValueError(f'unknown invisible ladder recipe version {version!r} (this factory knows {sorted(RECIPES)})')
    return RECIPES[version]


def recipe_digest(version):
    """SHA-256 of a recipe's canonical JSON (the tests pin it: a version once checked stays as it is)."""
    text = json.dumps(recipe(version), sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def mesh_box(height):
    """(lo, hi) of a ladder's box mesh in the actor's frame: BOX across, from its place up to `height` + MESH_OVER."""
    return [BOX[0], BOX[2], 0.0], [BOX[1], BOX[3], float(height) + MESH_OVER]


def mesh_name(height):
    """The box mesh's name: its top, so ladders of one height share it (Ladder_222)."""
    # (to a thousandth, the record's precision: %g's six figures put 1030.001 and 1030.004 in one mesh)
    top = ('%.3f' % (float(height) + MESH_OVER)).rstrip('0').rstrip('.')
    return 'Ladder_' + top.replace('.', 'p')


def game_height(height):
    """The ladder's GetHeight: its box's bounds grown by 1 each way, against its place (ladders.height)."""
    import ladders
    lo, hi = mesh_box(height)
    centre, half = (lo[2] + hi[2]) / 2, (hi[2] - lo[2]) / 2
    return ladders.height([0, 0, centre, 0, 0, half, 0])


def loops(height, climb=None, parapet=False):
    """The LoopAnimations an invisible ladder is written with: its climb (`climb`, storeys from its foot tile to its top
    tile) less 3, or less 2 over a parapet (`parapet`: the get-off over it drops a storey), never under 0; with no
    climb (it links nothing), by its height in storeys. The sized ladders' rule (native_copy.loops_by_storeys) with
    the climb as its nominal height."""
    import native_copy
    if climb is None:
        return native_copy.loops_by_storeys(float(height) / STOREY)
    return native_copy.loops_by_storeys(int(climb) + (1 if parapet else 0))


def tile_box(tile, grid):
    """The world box [x0, x1, y0, y1, z0, z1] of tile (x, y, z), counted from the game's corner (tx, ty, tz), a unit
    inside each face: the box add_tiles_box seeds and rebuilds for the foot tile alone."""
    tx, ty, tz = grid['tx'], grid['ty'], grid['tz']
    x0, y0, z0 = tx + tile[0] * 96.0, ty + tile[1] * 96.0, tz + tile[2] * STOREY
    return [x0 + 1, x0 + 95, y0 + 1, y0 + 95, z0 + 1, z0 + STOREY - 1]


def check(ladder):
    """A ladder record as the factory takes it, else a ValueError."""
    name = ladder.get('name')
    version = ladder.get('version', 1)
    rec = recipe(version)
    if ladder.get('type') not in rec['types']:
        raise ValueError(f'{name}: no invisible ladder type {ladder.get("type")!r} (the types are {sorted(rec["types"])})')
    height = ladder.get('height')
    if isinstance(height, bool) or not isinstance(height, (int, float)) or not math.isfinite(height) or height <= 0:
        raise ValueError(f'{name}: an invisible ladder\'s height is a number over 0, not {height!r}')
    return rec


def add_ladders(g, p, ladders, tiles=True):
    """The invisible `ladders` (the compiler's) made in the map being grown (`g`, over the pristine map `p`): a box mesh
    for each height under PACKAGE, then each ladder's actor and mesh component, and with `tiles` its foot tile seeded
    under a rebuild volume and its linked top tile under a one-tile volume (a ladder with no climb gets none). Returns
    (actors to add to the level: each ladder's actor and its foot's rebuild volume, the top tiles' volumes to put
    first in the level's list, the climbs for native_copy.ladder_order ({actor, export, foot, top, topVolume}), records:
    dict(name, type, actor, component, mesh (export indices), location, rotation, height, gameHeight, loops, climb,
    ends, tiles, topVolume))."""
    import native_copy
    if not ladders:
        return [], [], [], []
    recs = [check(l) for l in ladders]
    rec = recipe(max(l.get('version', 1) for l in ladders))
    level = p.by_name.get(LEVEL)
    if level is None or p.cls(level) != 'Level':
        raise ValueError(f'the map has no {LEVEL}')
    found, _ = cover_blocks.recipe_imports(g, rec)
    shapes = sorted({mesh_name(l['height']): float(l['height']) for l in ladders}.items())
    package = cover_blocks._package(g, p, [n for n, _ in shapes], name=PACKAGE, objects=len(shapes) + 1)
    mesh_template = cover_blocks.export_template(g, p, 'StaticMesh')
    meshes = {}
    for net, (name, height) in enumerate(shapes, 1):
        lo, hi = mesh_box(height)
        guid = hashlib.md5(('%s.%s' % (PACKAGE, name)).encode()).digest()
        head = struct.pack('<i', net) + cover_blocks._properties(g, rec['box']['properties'], {})
        data = head + cover_blocks.box_mesh_native(lo, hi, guid, g.next_offset() + len(head), body_setup=0)
        index = g.add_export(mesh_template, data, number=0, name_index=g.name(name))
        g.entries[index - 1].put('<i', 8, package)
        g.entries[index - 1].put('<i', 0, found['Engine.StaticMesh'])
        meshes[name] = index
    grid = native_copy.level_grid(p) if tiles else None
    actors, firsts, climbs, records = [], [], [], []
    for l, own in zip(ladders, recs):
        actor = len(g.entries) + 1
        rotation = [int(v) for v in l['rotation']]
        count = loops(l['height'], l.get('climb'))
        values = dict(mesh=actor + 1, staticMesh=meshes[mesh_name(l['height'])], loops=count,
                      type=own['types'][l['type']], location=[float(v) for v in l['location']],
                      rotation=rotation if any(rotation) else None)
        for spec, index, outer in ((rec['actor'], actor, level), (rec['mesh'], actor + 1, actor)):
            cls = found[spec['class']]
            data = (light_factory.preamble(spec, cls, g.next_net_index(outer))
                    + cover_blocks._properties(g, spec['properties'], values) + bytes.fromhex(spec.get('tail', '')))
            archetype = found[spec['archetype']] if spec['archetype'] else 0
            if g.new_export(cls, outer, spec['name'], data, archetype=archetype, flags=spec['flags']) != index:
                raise RuntimeError('the invisible ladder exports did not get the planned indices')
        ends, tile_info, top = l.get('ends'), None, None
        if tiles and ends:
            tile_info = native_copy.add_tiles_box(g, p, tile_box(ends['foot'], grid))
            top = native_copy.tile_volume(g, p, ends['top'], grid)
            firsts.append(top['export'])
            climbs.append(dict(actor=l['name'], export=actor, foot=list(ends['foot']), top=list(ends['top']),
                               topVolume=top))
        actors += [actor] + ([tile_info['volume']['export']] if tile_info else [])
        records.append(dict(name=l['name'], type=l['type'], actor=actor, component=actor + 1,
                            mesh=meshes[mesh_name(l['height'])], location=values['location'], rotation=rotation,
                            height=float(l['height']), gameHeight=game_height(l['height']), loops=count,
                            climb=l.get('climb'), ends=ends, tiles=tile_info, topVolume=top))
    return actors, firsts, climbs, records


def read_back(q, records):
    """Each invisible ladder read back from the written map `q` (a lighting.Package): its type, its loops, its mesh's
    height as the game reads it (GetHeight from the mesh's bounds) and no scale on actor or component, else a
    ValueError; the writer's own checks hold the bytes, this the values the game reads."""
    import ladders as ladder_rules
    for r in records:
        actor, comp = r['actor'], r['component']
        want_type = TYPES[r['type']]
        got_type = q.effective(actor, 'eType', None)
        if (got_type or None) != want_type and not (want_type is None and got_type in (None, 0, 'eLadderType_Ladder')):
            raise ValueError(f"{r['name']}: its ladder reads type {got_type!r}, not the {want_type or 'default'} written")
        got_loops = q.own(actor, 'LoopAnimations', None)
        if got_loops != r['loops']:
            raise ValueError(f"{r['name']}: its ladder reads LoopAnimations {got_loops}, not the {r['loops']} written")
        mesh = q.effective(comp, 'StaticMesh', 0)
        if mesh != r['mesh']:
            raise ValueError(f"{r['name']}: its ladder's component draws {mesh}, not its box mesh {r['mesh']}")
        bounds = list(q.native(mesh).unpack('7f'))
        height = ladder_rules.height(bounds)
        if abs(height - r['gameHeight']) > 1e-3:
            raise ValueError(f"{r['name']}: its ladder's mesh gives a height of {height}, not {r['gameHeight']}")
        for export, prop in ((actor, 'DrawScale3D'), (actor, 'DrawScale'), (comp, 'Scale3D'), (comp, 'Scale')):
            if q.own(export, prop, None) is not None:
                raise ValueError(f"{r['name']}: its ladder saves a {prop}, which it is made without")
        if q.own(actor, 'bHidden', None) is not True or q.own(actor, 'bCollideActors', None) is not False:
            raise ValueError(f"{r['name']}: its ladder is not saved hidden with its collision off")


# ---------------------------------------------------------------- the parapet at the top
# The game picks a climb's get-off by one level line at the top (XGUnitNativeBase.DoClimbOverCheck, the exe's
# 0x848950; research/native/ladder-links.md, "The climb itself"): zero extent, PARAPET_LIFT over the top floor,
# against the world's geometry but ladders. Going up it runs from the foot point toward the top point, going down
# from the top point back, along the ladder's facing from its place. A hit picks the get-off over a parapet (StopB,
# StartB going down), which drops a storey after it rises.
PARAPET_LIFT = 32.0
UP_LINE, DOWN_LINE = (-16.0, 48.0), (76.0, 12.0)


def parapet_lines(location, rotation, floor_z):
    """The game's two lines at a ladder's top, (up, down), each (start, end): along its facing (its yaw) from its
    place, PARAPET_LIFT over `floor_z`, the top floor's height."""
    yaw = int(rotation[1]) * 2 * math.pi / 65536
    fx, fy = math.cos(yaw), math.sin(yaw)
    z = float(floor_z) + PARAPET_LIFT

    def at(a):
        return (float(location[0]) + a * fx, float(location[1]) + a * fy, z)
    return (at(UP_LINE[0]), at(UP_LINE[1])), (at(DOWN_LINE[0]), at(DOWN_LINE[1]))


def over_parapet(world, location, rotation, floor_z):
    """What the game's two lines meet at a ladder's top in `world` (a tile_world.World: its engine trace, the
    world's geometry, ladders passed over): dict(up, down), each the name of the piece met, or None."""
    up, down = parapet_lines(location, rotation, floor_z)

    def skip(piece):
        return piece.cls == 'XComLadder'
    hits = [world.trace(a, b, kind='engine', skip=skip) for a, b in (up, down)]
    return dict(up=hits[0]['piece'].name if hits[0] else None, down=hits[1]['piece'].name if hits[1] else None)


def top_floor_z(m, tile):
    """The top floor's height at a climb's linked top `tile` (tile_links.Map `m`: its floor record), or, for a tile
    whose floor the battle's rebuild makes (a floor the project adds), 16 over the tile's bottom, as the maps'
    ground stands."""
    z = m.floor_z(m.wrapped(tuple(tile)) or tuple(tile))
    return float(z) if z is not None else m.corner[2] + STOREY * int(tile[2]) + 16.0


def parapets(path, climbs):
    """{export: dict(up, down, floorZ)}: the game's lines at the top of each climb ([{export, top}]: a ladder of the
    written map at `path` and its linked top tile), against every piece of that map (tile_world.World)."""
    import lighting_records
    import tile_links
    import tile_world
    p = lighting_records.Package(Path(path))
    m = tile_links.Map(p)
    lines = {}
    for c in climbs:
        z = top_floor_z(m, c['top'])
        lines[c['export']] = (p.effective(c['export'], 'Location', [0.0, 0.0, 0.0]),
                              p.effective(c['export'], 'Rotation', [0, 0, 0]), z)
    boxes = []
    for location, rotation, z in lines.values():
        pts = [q for line in parapet_lines(location, rotation, z) for q in line]
        boxes.append(([min(q[k] for q in pts) - 8.0 for k in range(3)], [max(q[k] for q in pts) + 8.0 for k in range(3)]))
    # only the pieces whose bounds reach a line: a whole map's collision (a battleship's hull, per triangle) is many
    # gigabytes in the trace engine, and only the roof edges count here
    world = tile_world.World(p, include=lambda a: near_boxes(p, a, boxes))
    return {export: dict(over_parapet(world, *line), floorZ=line[2]) for export, line in lines.items()}


BACKDROP = 16384.0      # wider than this across, a piece is a backdrop round the map (the census's rule)


def near_boxes(p, actor, boxes):
    """Whether any mesh component of `actor` has its mesh's bounds box, placed in the world, meeting one of `boxes`
    ([(lo, hi)]): the octree's test, as tile_world places a component. A backdrop (a box over BACKDROP across: a sky
    dome, a black ground plane, background mountains) holds every top in its box and would fill the trace engine's
    cell index with tens of millions of cells (the census's audit_ladders.near_tops); it is left out."""
    import lightmap_texels
    import numpy as np
    stack = list(p.children.get(actor, []))
    while stack:
        c = stack.pop()
        stack.extend(p.children.get(c, []))
        if p.cls(c) not in ('StaticMeshComponent', 'FracturedStaticMeshComponent', 'XComMapEdMeshComponent'):
            continue
        mi = p.effective(c, 'StaticMesh', 0) or 0
        if mi <= 0:
            continue
        try:
            mtx = lightmap_texels.world_matrix(p, c)
            ox, oy, oz, ex, ey, ez, _ = p.native(mi).unpack('7f')
        except (ValueError, KeyError, IndexError):
            continue
        corners = np.array([[ox + sx * ex, oy + sy * ey, oz + sz * ez] for sx in (-1, 1) for sy in (-1, 1)
                            for sz in (-1, 1)]) @ mtx[:3, :3].T + mtx[:3, 3]
        lo, hi = corners.min(0), corners.max(0)
        if max(hi[0] - lo[0], hi[1] - lo[1]) > BACKDROP:
            continue        # a backdrop round the map (a sky dome, a ground plane, mountains): not at a roof's edge
        if any((lo <= np.array(b_hi)).all() and (hi >= np.array(b_lo)).all() for b_lo, b_hi in boxes):
            return True
    return False


def set_loops(path, loops):
    """The written map at `path` with each ladder's LoopAnimations set ({export: count}): set in place, or added where
    the ladder saves none, and the map grown again into the same file (as diagonal_keep's refit is)."""
    import os
    import lighting_records
    import native_copy
    import native_lights
    import package_grow
    if not loops:
        return
    p = lighting_records.Package(Path(path))
    g = package_grow.Grower(str(path))
    walker = native_copy.Walker(p, g)
    for export, count in sorted(loops.items()):
        data = bytearray(g.export_data(export))
        start = native_lights.props_start(p, export)
        data = native_lights.set_property(walker, g, data, start, 'LoopAnimations', 'IntProperty', None,
                                          struct.pack('<i', int(count)))
        g.relocate(export, bytes(data))
    tmp = Path(str(path) + '.loops')
    g.write(str(tmp))
    del g, p
    os.replace(tmp, path)
