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
  y -16 to 16) from the actor's place up to `height` + 14. Its bounds grown by 1 each way give GetHeight = `height` +
  16 (ladders.height), so the climb's top point (Location + 76 along its facing, GetHeight + 8 up) stands 24 over the
  top floor, in the top floor's tile or the tile above it, from where the game steps down: the ends the compiler
  works out (floor_edits.ladder_ends, given HEIGHT_OVER more than the path's height) are the ones the game makes.
  Ladders of one height share their mesh;
- its LoopAnimations by the sized ladders' rule (native_copy.loops_by_storeys): the climb plays get-on,
  LoopAnimations half loops of a storey each and get-off, then sets the unit at the link's end (F-325);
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
HEIGHT_OVER = 16.0      # GetHeight over the path's height: the mesh's 14 over it and the bounds' 1 each way
MESH_OVER = 14.0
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
                ['LoopAnimations', 'int', '$loops'],                # none at 0, the class default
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
    """The box mesh's name: its top, so ladders of one height share it (Ladder_206)."""
    top = round(float(height) + MESH_OVER, 3)
    return 'Ladder_' + ('%g' % top).replace('.', 'p')


def game_height(height):
    """The ladder's GetHeight: its box's bounds grown by 1 each way, against its place (ladders.height)."""
    import ladders
    lo, hi = mesh_box(height)
    centre, half = (lo[2] + hi[2]) / 2, (hi[2] - lo[2]) / 2
    return ladders.height([0, 0, centre, 0, 0, half, 0])


def loops(height, climb=None):
    """The LoopAnimations a ladder `height` units tall is written with (native_copy.loops_by_storeys): its height in
    storeys; of the whole storeys either side of it, the one nearer its climb, else the nearer; less 3, never under 0."""
    import native_copy
    return native_copy.loops_by_storeys(float(height) / STOREY, climb)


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
        values = dict(mesh=actor + 1, staticMesh=meshes[mesh_name(l['height'])], loops=count or None,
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
        got_loops = int(q.effective(actor, 'LoopAnimations', 0) or 0)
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
