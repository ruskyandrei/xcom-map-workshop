"""EXP-136's two projects (private/plans/todo/patch-levels-plan.md, Part A, game facts G1 to G6): Long War's patch level
patch_bar edited in the variant's own copy of it, on URB_Bar, before the editor can make such a copy itself.

The compiler refuses a stream override of a level of kind `lwr`, so the projects hold only what the editor can save
today (variant a's three diagonal cover marks); the rest is put into the Build here (PatchBuild):
- the patch level's moves and its one delete go into the compiled native edit (streamMoves, streamHides of
  patch_bar) as compiler.native_split hands it over, so the Build's own stages copy the level (stream_copy.py) and
  rebuild the base map's tiles where a piece stood and seed and rebuild them where it stands (streamTiles);
- a deleted block's old box is added to streamTiles (stream_copy.tile_boxes gives a hidden actor one only for a class
  that fills tiles by a footprint);
- what stream_copy.py can't do yet is written into the copy right after it is made, before the Build compresses the
  packages and hashes them for the manifest: two rework areas (Location and a uniform DrawScale3D for a centre and a
  radius, native_copy.reach_box and volume_pose) and a Kismet link (its LinkedOp written in place), each read back.

Variant a (Patch136a):
- G1: van 3's four hidden cover blocks (XComLevelActor_31, _37, _38, _39) moved four tiles south (0, -384, 0) onto open
  ground; G2: the dumpster block XComLevelActor_3 deleted, its dumpster XComDestructibleActor_62 kept; G3: PointLight_4
  moved 480 west; G4: the hidden ladder XComLadder_15 moved one tile east along the bar's north wall;
- G5: diagonal cover marks A, B and C (the project's own); rework area XComRebuildWorldDataVolume_9 moved away from A
  (seven tiles south), _7 sized down (its radius 190, its centre kept) so that B lies outside it; C stays inside _6;
- G6a: the dumpster blocks' change skipped: GetAllActors_2's link to GetActorsTouchingVolume_1 re-pointed to
  GetAllActors_1 (input 0, as AddDestructibleActorEvent_1's link has it).
Variant b (Patch136b): G6b only: AddDestructibleActorEvent_1's link to GetAllActors_1 written as None (LinkedOp 0, in
place; the engine passes a None link over: research/native/kismet-links.md), so the fences' change no longer runs.
The level is copied by a move of PointLight_6 to its own place (its bytes unchanged), so the Build makes and ships it.

Each place is checked against the base map's baked tiles and every area the battle reworks, and both builds are read
back: the copy's actor list and places, the areas' spheres, the marks against every area streamed and the map's own
rebuild volumes, the tiles the Build rebuilt, the script's ops reached from Level Loaded, the variant's records.

Usage: exp136_project.py <out> --game <install> [--compile] [--projects <folder>] [--builds <folder>] [--cache <folder>]
<out> gets plan.json (every place) and result.json (what the builds and checks found). --game is the install the
Build reads, named on purpose (the LWR v3 lab copy the run is played on: the settings' game may be a player's own
install, which an experiment leaves alone); --projects and --builds are the project store and builds folder (default
<out>/projects and <out>/builds); --cache the viewer cache (default the settings'). --compile stops after the compile.
Run again from scratch at will: the projects are saved as their next revision and each build replaces the project's
last."""
import copy
import hashlib
import json
import math
import struct
import sys
from pathlib import Path

from exalt_runs import PL, Run, build_summary, short

REPO = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(REPO / 'tools' / 'bake'), str(REPO / 'tools' / 'upk')]
import build  # noqa: E402
import compiler  # noqa: E402
from compiler_tables import tile_corner  # noqa: E402
import kismet_talk  # noqa: E402
import ladders  # noqa: E402
import lighting_records as lighting  # noqa: E402
import native_copy  # noqa: E402
import package_grow  # noqa: E402
import projects  # noqa: E402
import props as legacy_props  # noqa: E402
import settings as settings_module  # noqa: E402
import stream_copy  # noqa: E402
import world_links  # noqa: E402

MAP, LEVEL, SHARED = 'URB_Bar', 'patch_bar', 'patch_hide_randomized_objects'
SEQ = 'Main_Sequence.'
SIZE = (96.0, 96.0, 64.0)
# G1: van 3's blocks (they fill tiles (48..49, 33..34) inside the van), moved four tiles south
VAN, VAN_SHIFT = ('XComLevelActor_31', 'XComLevelActor_37', 'XComLevelActor_38', 'XComLevelActor_39'), (0.0, -384.0, 0.0)
BLOCK, DUMPSTER = 'XComLevelActor_3', 'XComDestructibleActor_62'                    # G2: deleted, kept
OTHER_BLOCK, OTHER_DUMPSTER = 'XComLevelActor_1', 'XComDestructibleActor_61'        # the control
LIGHT, LIGHT_SHIFT = 'PointLight_4', (-480.0, 0.0, 0.0)                 # G3
LADDER, LADDER_SHIFT = 'XComLadder_15', (96.0, 0.0, 0.0)                # G4: along the bar's north wall
CONTROL_LIGHT = 'PointLight_6'          # variant b's move to its own place
# G5: X moved away, Y sized down, the control's area left alone; marks (tile, corner toward the diagonal neighbour)
AREA_X, X_SHIFT = 'XComRebuildWorldDataVolume_9', (0.0, -672.0, 0.0)
AREA_Y, Y_RADIUS = 'XComRebuildWorldDataVolume_7', 190.0
AREA_C = 'XComRebuildWorldDataVolume_6'
MARKS = dict(A=((1, 27, 0), (1, 1), AREA_X), B=((9, 22, 0), (-1, -1), AREA_Y), C=((33, 35, 0), (-1, -1), AREA_C))
# the script's flow as Long War ships it: (from, to, input) for each link, by short name
FLOW = {
    ('SeqEvent_LevelLoaded_0', 'SeqAct_GetAllActors_2', 0),
    ('SeqAct_GetAllActors_2', 'SeqAct_GetAllActors_3', 0), ('SeqAct_GetAllActors_3', 'SeqAct_AddInt_1', 0),
    ('SeqAct_AddInt_1', 'SeqAct_AddInt_0', 0), ('SeqAct_AddInt_0', 'SeqAct_ForLoop_0', 0),
    ('SeqAct_ForLoop_0', 'SeqAct_AccessObjectList_1', 3), ('SeqAct_AccessObjectList_1', 'SeqAct_SetScale3D_1', 0),
    ('SeqAct_SetScale3D_1', 'SeqAct_ForLoop_0', 0),
    ('SeqAct_GetAllActors_2', 'SeqAct_GetActorsTouchingVolume_1', 0),
    ('SeqAct_GetActorsTouchingVolume_1', 'SeqAct_AccessObjectList_3', 1),
    ('SeqAct_AccessObjectList_3', 'SeqAct_AddDestructibleActorEvent_2', 0),
    ('SeqAct_AddDestructibleActorEvent_2', 'SeqAct_GetActorsTouchingVolume_0', 0),
    ('SeqAct_GetActorsTouchingVolume_0', 'SeqAct_AccessObjectList_0', 1),
    ('SeqAct_AccessObjectList_0', 'SeqAct_AddDestructibleActorEvent_1', 0),
    ('SeqAct_AddDestructibleActorEvent_1', 'SeqAct_GetAllActors_1', 0),
    ('SeqAct_GetAllActors_1', 'SeqAct_GetAllActors_4', 0), ('SeqAct_GetAllActors_4', 'SeqAct_GetAllActors_0', 0),
    ('SeqAct_GetAllActors_0', 'SeqAct_AddInt_3', 0), ('SeqAct_AddInt_3', 'SeqAct_AddInt_4', 0),
    ('SeqAct_AddInt_4', 'SeqAct_AddInt_2', 0), ('SeqAct_AddInt_2', 'SeqAct_ForLoop_1', 0),
    ('SeqAct_ForLoop_1', 'SeqAct_AccessObjectList_2', 3), ('SeqAct_AccessObjectList_2', 'SeqAct_SetLOSBlocking_0', 0),
    ('SeqAct_SetLOSBlocking_0', 'SeqAct_ForLoop_1', 0)}
# what the ops act on, as shipped (property, value's short name)
NAMED = {('SeqAct_AddDestructibleActorEvent_2', 'TargetActor'): BLOCK,
         ('SeqAct_AddDestructibleActorEvent_1', 'TargetActor'): OTHER_BLOCK,
         ('SeqAct_GetActorsTouchingVolume_1', 'VolumeName'): 'XComRebuildWorldDataVolume_0',
         ('SeqAct_GetActorsTouchingVolume_0', 'VolumeName'): 'XComRebuildWorldDataVolume_11'}
FILTERS = {'SeqAct_GetAllActors_2': 'ARC_LadderMetalA_448', 'SeqAct_GetAllActors_3': 'ARC_LadderVehicleA_256',
           'SeqAct_GetAllActors_1': 'ARC_MetalFence', 'SeqAct_GetAllActors_4': 'ARC_MetalFence192_DESTRO',
           'SeqAct_GetAllActors_0': 'ARC_MetalFence192Cap_Destro'}
# the link edits: (op, output, link, the op it leads to as shipped, the op it leads to now or None, its input now)
REPOINT = ('SeqAct_GetAllActors_2', 0, 1, 'SeqAct_GetActorsTouchingVolume_1', 'SeqAct_GetAllActors_1', 0)
CUT = ('SeqAct_AddDestructibleActorEvent_1', 0, 0, 'SeqAct_GetAllActors_1', None, 0)
DUMPSTER_OPS = {'SeqAct_GetActorsTouchingVolume_1', 'SeqAct_AccessObjectList_3', 'SeqAct_AddDestructibleActorEvent_2',
                'SeqAct_GetActorsTouchingVolume_0', 'SeqAct_AccessObjectList_0', 'SeqAct_AddDestructibleActorEvent_1'}
FENCE_OPS = {'SeqAct_GetAllActors_1', 'SeqAct_GetAllActors_4', 'SeqAct_GetAllActors_0', 'SeqAct_AddInt_3',
             'SeqAct_AddInt_4', 'SeqAct_AddInt_2', 'SeqAct_ForLoop_1', 'SeqAct_AccessObjectList_2', 'SeqAct_SetLOSBlocking_0'}


def shifted(p, shift):
    return [round(float(p[k]) + shift[k], 4) for k in range(3)]


def edges_after(edits):
    """The flow with `edits` (REPOINT, CUT) made: a link re-pointed leads to its new op, one cut is gone."""
    out = set(FLOW)
    for op, _, _, was, now, index in edits:
        old = next(e for e in FLOW if e[0] == op and e[1] == was)
        out.discard(old)
        if now:
            out.add((op, now, index))
    return out


def reached(edges, start='SeqEvent_LevelLoaded_0'):
    seen, todo = set(), [start]
    while todo:
        a = todo.pop()
        for x, y, _ in edges:
            if x == a and y not in seen:
                seen.add(y)
                todo.append(y)
    return seen - {start}


def level_flow(p):
    """The level's flow as kismet_talk.read_level reads it: {(from, to, input)} by short name (a None link is none)."""
    lv = kismet_talk.read_level(p)
    if lv.unread:
        raise SystemExit('%s: its script reads only in part: %s' % (p.path.name, lv.unread))
    return {(lv.short[i], lv.short[t], k) for i, (_, outs, _, _) in lv.ops.items() for t, k in outs}


class Baked:
    """The base map's baked tiles (its XComWorldDataContainer): static flags and cover words, by tile."""

    def __init__(self, p):
        _, self.blob, self.dims, self.where = native_copy.static_flags(p)
        self.cover = {}
        for c in world_links.parse_container(self.blob)['stores'][1]['chunks']:
            for t in c['tiles']:
                if t['present']:
                    self.cover[tuple(t['tile'])] = struct.unpack_from('<I', self.blob, t['off'])[0]

    def flags(self, t):
        at = self.where.get(tuple(t))
        if at is None:
            return 0
        value, present = struct.unpack_from('<IB', self.blob, at)
        return value if present else 0

    def floor(self, t):
        """Floor and nothing in the tile (static 0x2000, no 0x8000)."""
        f = self.flags(t)
        return bool(f & 0x2000) and not f & 0x8000

    def occupied(self, t):
        return bool(self.flags(t) & 0x8000)


class Places:
    """The run's tiles: the game's corner, a tile's middle, the tiles a sphere reworks (F-150's rule)."""

    def __init__(self, scene):
        self.corner = tile_corner(scene['tileGrid'])

    def tile(self, p):
        return tuple(int(math.floor((p[k] - self.corner[k]) / SIZE[k])) for k in range(3))

    def middle(self, t):
        return [round(self.corner[k] + SIZE[k] * (t[k] + 0.5), 4) for k in range(3)]

    def reach(self, centre, radius):
        lo = [int(math.floor((centre[k] - radius - self.corner[k]) / SIZE[k])) for k in range(3)]
        hi = [int(math.floor((centre[k] + radius - self.corner[k]) / SIZE[k])) for k in range(3)]
        return lo, hi

    def inside(self, t, centre, radius):
        lo, hi = self.reach(centre, radius)
        return all(lo[k] <= t[k] <= hi[k] for k in range(3))


def spheres(p):
    """{volume: (centre, radius)} of a package's XComRebuildWorldDataVolumes in its level's list."""
    return {short(p.name(a)): native_copy.volume_sphere(p, a) for a in native_copy.level_actors(p)
            if a > 0 and p.cls(a) == 'XComRebuildWorldDataVolume'}


def op_index(p, name):
    i = p.by_name.get('TheWorld.PersistentLevel.' + SEQ + name)
    if i is None:
        raise ValueError('%s has no %s' % (p.path.name, name))
    return i


def link_at(walker, data, start, output, link):
    """(the link's bounds in `data`, its LinkedOp's value offset, its InputLinkIdx's or None) for output `output`'s link
    `link` of an op's bytes."""
    field = native_copy.find_prop(walker, data, start, len(data), 'OutputLinks[0]')
    s, e = native_copy.struct_elements(walker, data, field[2], field[3])[output]
    links = native_copy.find_prop(walker, data, s, e, 'Links[0]')
    ls, le = native_copy.struct_elements(walker, data, links[2], links[3])[link]
    op = native_copy.find_prop(walker, data, ls, le, 'LinkedOp[0]')
    index = native_copy.find_prop(walker, data, ls, le, 'InputLinkIdx[0]')
    return (ls, le), op[2], index[2] if index else None


def input_count(p, i):
    item = p.properties(i)[0].get(('InputLinks', 0))
    return len(p.structs(item['value'])) if item else 0


def set_link(g, p, edit):
    """A link's LinkedOp (and InputLinkIdx where it changes) written in place (REPOINT, CUT: None is 0). Returns the
    record."""
    op, output, link, was, now, index = edit
    i = op_index(p, op)
    walker = native_copy.Walker(p, g)
    data = bytearray(g.export_data(i))
    e = p.exports[i - 1]
    start = legacy_props.props_start(p.data, e, p.names) - e['off']
    _, op_at, index_at = link_at(walker, data, start, output, link)
    if struct.unpack_from('<i', data, op_at)[0] != op_index(p, was):
        raise ValueError('%s output %d link %d does not lead to %s' % (op, output, link, was))
    to = op_index(p, now) if now else 0
    if to:
        if p.exports[to - 1]['outer'] != e['outer']:
            raise ValueError('%s is not in %s\'s sequence' % (now, op))
        if not 0 <= index < input_count(p, to):
            raise ValueError('%s has no input %d' % (now, index))
    struct.pack_into('<i', data, op_at, to)
    if to and index_at is not None:
        struct.pack_into('<i', data, index_at, index)
    elif to and index:
        raise ValueError('%s output %d link %d saves no InputLinkIdx to write' % (op, output, link))
    g.relocate(i, bytes(data))
    return dict(op=op, output=output, link=link, was=was, now=now, input=index)


def set_area(g, p, actor, centre, radius):
    """A rework area placed and sized in place: the Location and uniform DrawScale3D whose sphere (volume_sphere) has
    `radius` about `centre` (native_copy.reach_box, volume_pose). Returns the record."""
    i = stream_copy.level_actor(p, actor, p.path)
    if any(p.own(i, 'Rotation', [0, 0, 0])):
        raise ValueError('%s is turned' % actor)
    old = native_copy.volume_sphere(p, i)
    location, scale = native_copy.volume_pose(p, i, native_copy.reach_box(p, actor, centre, radius))
    walker = native_copy.Walker(p, g)
    native_copy.set_pose(walker, g, p, i, location, None)
    if p.own(i, 'DrawScale3D') is not None or any(abs(s - 1.0) > 1e-6 for s in scale):
        e = p.exports[i - 1]
        data = bytearray(g.export_data(i))
        data = native_copy.set_vector(walker, g, data, legacy_props.props_start(p.data, e, p.names) - e['off'],
                                      'DrawScale3D', scale)
        g.relocate(i, bytes(data))
    return dict(actor=actor, old=dict(centre=[round(v, 3) for v in old[0]], radius=round(old[1], 3)),
                new=dict(centre=list(centre), radius=radius), location=[round(v, 4) for v in location],
                scale=[round(v, 6) for v in scale])


def post_edit(path, edits):
    """The Build's copy of the level at `path` with `edits` ({areas: [{actor, centre, radius}], links: [REPOINT or CUT]})
    written, read back and put in its place. Returns the record."""
    p = lighting.Package(path)
    g = package_grow.Grower(str(path))
    record = dict(areas=[set_area(g, p, a['actor'], a['centre'], a['radius']) for a in edits.get('areas') or []],
                  links=[set_link(g, p, e) for e in edits.get('links') or []])
    edited = path.with_name(path.stem + '.edited.upk')
    g.write(str(edited))
    q = lighting.Package(edited)
    got = spheres(q)
    for a in record['areas']:
        c, r = got[a['actor']]
        if abs(r - a['new']['radius']) > 1.0 or any(abs(c[k] - a['new']['centre'][k]) > 1.0 for k in range(3)):
            raise ValueError('%s reads back as %s, radius %g' % (a['actor'], c, r))
        a['readBack'] = dict(centre=[round(v, 3) for v in c], radius=round(r, 3))
    flow = level_flow(q)
    want = edges_after([tuple(e) for e in edits.get('links') or []])
    if flow != want:
        raise ValueError('the copy\'s script reads %s more and %s less than wanted'
                         % (sorted(flow - want), sorted(want - flow)))
    record['reached'] = sorted(reached(flow))
    del q, p
    edited.replace(path)
    return record


class PatchBuild(build.Build):
    """A quick Build with patch_bar's moves and deletes put into its native edit, a deleted block's tiles rebuilt, and
    the copy's areas and links written after stream_copy.py makes it (the module's docstring)."""

    def __init__(self, inputs, moves, hides, post):
        super().__init__(inputs)
        self.exp_moves, self.exp_hides, self.exp_post, self.exp_record = moves, hides, post, None

    def compile(self):
        original = compiler.native_split

        def split(spec):
            patch_spec, native = original(spec)
            for stream, rows in self.exp_moves.items():
                native.setdefault('streamMoves', {}).setdefault(stream, []).extend(copy.deepcopy(rows))
            for stream, names in self.exp_hides.items():
                have = native.setdefault('streamHides', {}).setdefault(stream, [])
                have += [n for n in names if n not in have]
            return patch_spec, native
        compiler.native_split = split
        try:
            super().compile()
        finally:
            compiler.native_split = original

    def stream_tile_boxes(self):
        out = super().stream_tile_boxes()
        for stream, names in sorted(self.exp_hides.items()):
            src = self.stream_file(stream)
            p = lighting.Package(src)
            for name in names:
                i = stream_copy.level_actor(p, name, src)
                if stream_copy.footprint_box(p, i, [0, 0, 0]) is not None or not native_copy.has_mesh(p, i) \
                        or not native_copy.touches_tiles(p, i):
                    continue        # (a footprint class has its box from tile_boxes; a piece that fills no tile none)
                location, rotation = native_copy.placed_pose(p, i)
                out.append(dict(stream=stream, actor=name, new=None,
                                old=native_copy.piece_box(p, i, list(location), list(rotation))))
        return out

    def stream_copies(self, cooked_dir):
        copies = super().stream_copies(cooked_dir)
        if self.exp_post:
            path = Path(cooked_dir) / ('%s.upk' % copies[LEVEL])
            self.exp_record = post_edit(path, self.exp_post)
            self.exp_record['copy'] = copies[LEVEL]
            (self.work / 'exp136-post-edit.json').write_text(json.dumps(self.exp_record, indent=1) + '\n', encoding='utf-8',
                                                             newline='\n')
            self.echo('exp136: %s: %d areas and %d links written in the copy, read back' % (
                copies[LEVEL], len(self.exp_record['areas']), len(self.exp_record['links'])))
        return copies


def move_row(p, name, location, rotation=None):
    i = stream_copy.level_actor(p, name, p.path)
    old = native_copy.placed_pose(p, i)
    return dict(actor=name, location=[float(v) for v in location], rotation=[int(v) for v in (rotation or old[1])],
                old=dict(location=[round(v, 4) for v in old[0]], rotation=list(old[1])), kind='patch', group=None)


class Setup(Run):
    """exalt_runs.Run with the install named on the command line (--game), never looked up in the settings."""

    def __init__(self, argv=None):
        argv = sys.argv[1:] if argv is None else argv
        if not argv or argv[0].startswith('--') or '--game' not in argv:
            raise SystemExit(__doc__.split('Usage: ')[1].split('\n')[0])
        self.out, self.argv = Path(argv[0]), argv
        self.compile_only, self.store, self.results = '--compile' in argv, False, []
        self.game = Path(self.option('--game'))
        if not build.lwr_file(self.game, 'CookedPCConsole', MAP + '.upk').is_file():
            raise SystemExit('%s has no %s.upk' % (self.game, MAP))
        self.settings = settings_module.load_settings() if '--cache' not in argv else None
        self.cache = Path(self.option('--cache') or self.settings['cache'])
        self.library = compiler.Library(self.cache, self.game)


def main():
    run = Setup()
    out = run.out
    store_dir = Path(run.option('--projects') or out / 'projects')
    builds_dir = Path(run.option('--builds') or out / 'builds')
    cooked = build.lwr_file(run.game, 'CookedPCConsole', MAP + '.upk').parent
    files = {n: cooked / ('%s.upk' % n) for n in (MAP, LEVEL, SHARED)}
    digests = {n: hashlib.sha256(f.read_bytes()).hexdigest() for n, f in files.items()}
    print('[exp136] built from %s: URB_Bar.upk %s, patch_bar.upk %s' % (run.game, digests[MAP][:16], digests[LEVEL][:16]))
    sha, export, scene = run.scene(MAP)
    base, pb, shared = (lighting.Package(files[n]) for n in (MAP, LEVEL, SHARED))
    places, baked = Places(scene), Baked(base)

    # ---- the level as shipped: its script, its areas
    flow = level_flow(pb)
    if flow != FLOW:
        raise SystemExit('patch_bar\'s script is not the one this run was written for: %s more, %s less'
                         % (sorted(flow - FLOW), sorted(FLOW - flow)))
    for (op, prop), want in NAMED.items():
        got = pb.own(op_index(pb, op), prop)
        if short(pb.name(got)) != want:
            raise SystemExit('%s %s is %s, not %s' % (op, prop, pb.name(got), want))
    for op, want in FILTERS.items():
        if pb.own(op_index(pb, op), 'ActorFilter') != want:
            raise SystemExit('%s filters by %s, not %s' % (op, pb.own(op_index(pb, op), 'ActorFilter'), want))
    areas = spheres(pb)
    shared_areas = spheres(shared)

    # ---- the places (each checked against the baked tiles)
    def pose(name):
        return native_copy.placed_pose(pb, stream_copy.level_actor(pb, name, files[LEVEL]))

    def box_tiles(name, location=None):
        i = stream_copy.level_actor(pb, name, files[LEVEL])
        loc, rot = native_copy.placed_pose(pb, i)
        b = native_copy.piece_box(pb, i, list(location or loc), list(rot))
        lo = places.tile([b[0], b[2], b[4]])
        hi = places.tile([b[1], b[3], b[5]])
        held = lambda m: b[0] <= m[0] <= b[1] and b[2] <= m[1] <= b[3]  # noqa: E731
        # (the tiles whose middles the box holds, at the ground level)
        return [list(map(round, b))], sorted((x, y, 0) for x in range(lo[0], hi[0] + 1) for y in range(lo[1], hi[1] + 1)
                                             if held(places.middle((x, y, 0))))

    van = []
    for name in VAN:
        loc = list(pose(name)[0])
        new = shifted(loc, VAN_SHIFT)
        old_box, old_tiles = box_tiles(name)
        new_box, new_tiles = box_tiles(name, new)
        for t in new_tiles:
            if not baked.floor(t) or baked.cover.get(t) or any(places.inside(t, c, r) for c, r in areas.values()):
                raise SystemExit('%s\'s new tile %s is not open ground outside every area' % (name, t))
        van.append(dict(actor=name, old=[round(v, 1) for v in loc], new=new, oldTiles=old_tiles, newTiles=new_tiles,
                        oldBox=old_box[0], newBox=new_box[0]))
    near = sorted({(t[0] + dx, t[1] + dy, 0) for v in van for t in v['newTiles'] for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
                  - {tuple(t) for v in van for t in v['newTiles']})
    light_old = [round(v, 4) for v in pose(LIGHT)[0]]
    light_new = shifted(light_old, LIGHT_SHIFT)
    ladder_loc, ladder_rot = pose(LADDER)
    ladder_new = shifted(ladder_loc, LADDER_SHIFT)
    stream_obj = next(o for o in scene['streams'][LEVEL]['objects'] if short(o['actor']) == LADDER)
    h = ladders.height_of(scene, stream_obj)
    floors = ladders.floor_tiles(scene)
    ends = {k: ladders.ends(loc, list(ladder_rot), h, places.corner, floors) for k, loc in (('old', ladder_loc), ('new', ladder_new))}
    for k, e in ends.items():
        if not e['climbs'] or not baked.flags(e['footTile']) & 0x2000 or not baked.flags(e['linkedTop']) & 0x2000:
            raise SystemExit('the ladder\'s %s place does not climb: %s' % (k, e))

    x_centre, x_radius = areas[AREA_X]
    x_new = shifted(x_centre, X_SHIFT)
    y_centre, y_radius = areas[AREA_Y]
    edited = dict(areas)
    edited[AREA_X] = (x_new, x_radius)
    edited[AREA_Y] = (list(y_centre), Y_RADIUS)
    marks = {}
    for key, (t, corner, area) in MARKS.items():
        diag = (t[0] + corner[0], t[1] + corner[1], t[2])
        if not baked.floor(t) or baked.cover.get(t) or not baked.occupied(diag):
            raise SystemExit('mark %s at %s: no clean floor, or nothing at its corner %s' % (key, t, diag))
        if not places.inside(t, *areas[area]):
            raise SystemExit('mark %s at %s is not inside %s' % (key, t, area))
        others = [n for n, (c, r) in areas.items() if n != area and places.inside(t, c, r)]
        others += [SHARED + '.' + n for n, (c, r) in shared_areas.items() if places.inside(t, c, r)]
        if others:
            raise SystemExit('mark %s at %s is inside %s too' % (key, t, others))
        after = [n for n, (c, r) in edited.items() if places.inside(t, c, r)]
        if after != ([area] if key == 'C' else []):
            raise SystemExit('mark %s at %s: the edited areas that hold it are %s' % (key, t, after))
        marks[key] = dict(tile=list(t), at=places.middle(t), toward=list(corner), area=area, corner=list(diag))
    ladder_tiles = [ends['new']['footTile'], ends['new']['linkedTop']]
    if not places.inside(ladder_tiles[0], *edited[AREA_C]):
        raise SystemExit('the moved ladder\'s foot is outside %s' % AREA_C)
    y_ladder = ladders.ends(pose('XComLadder_11')[0], list(pose('XComLadder_11')[1]), h, places.corner, floors)
    if not all(places.inside(t, *edited[AREA_Y]) for t in (y_ladder['footTile'], y_ladder['linkedTop'])):
        raise SystemExit('%s sized down no longer reworks the west ladder\'s ends' % AREA_Y)

    # ---- the projects
    view = dict(camera=[-1500.0, 2600.0, -2600.0], target=[-1200.0, 0.0, 0.0])
    diagonal = dict(marks=[dict(at=m['at'], toward=[m['toward']]) for m in marks.values()], removed=[])
    variants = [
        dict(key='a', id='00000000-0000-4000-8000-00000000136a', ship='Patch136a',
             doc=dict(diagonalCover=diagonal),
             moves=[move_row(pb, v['actor'], v['new']) for v in van] + [move_row(pb, LIGHT, light_new),
                                                                       move_row(pb, LADDER, ladder_new)],
             hides=[BLOCK],
             post=dict(areas=[dict(actor=AREA_X, centre=x_new, radius=x_radius),
                              dict(actor=AREA_Y, centre=list(y_centre), radius=Y_RADIUS)], links=[REPOINT]),
             expect=('diagonal-mark-reworked',)),
        dict(key='b', id='00000000-0000-4000-8000-00000000136b', ship='Patch136b', doc={},
             moves=[move_row(pb, CONTROL_LIGHT, pose(CONTROL_LIGHT)[0])], hides=[], post=dict(links=[CUT]), expect=())]
    plan = dict(map=MAP, export=str(export), install=dict(game=str(run.game), sha256=digests),
                corner=places.corner, van=van, vanNear=near, block=dict(actor=BLOCK, dumpster=DUMPSTER, tiles=box_tiles(BLOCK)[1],
                                                                       box=box_tiles(BLOCK)[0][0]),
                otherBlock=dict(actor=OTHER_BLOCK, dumpster=OTHER_DUMPSTER, tiles=box_tiles(OTHER_BLOCK)[1]),
                light=dict(actor=LIGHT, old=light_old, new=light_new, oldTile=places.tile(light_old), newTile=places.tile(light_new)),
                ladder=dict(actor=LADDER, old=[round(v, 3) for v in ladder_loc], new=ladder_new, rotation=list(ladder_rot),
                            height=h, oldEnds=ends['old'], newEnds=ends['new']),
                areas={n: dict(centre=[round(v, 3) for v in c], radius=round(r, 3), tiles=places.reach(c, r)) for n, (c, r) in areas.items()},
                edited={n: dict(centre=[round(v, 3) for v in c], radius=round(r, 3), tiles=places.reach(c, r))
                        for n, (c, r) in edited.items() if n in (AREA_X, AREA_Y)},
                sharedAreas={n: dict(centre=[round(v, 3) for v in c], radius=round(r, 3), tiles=places.reach(c, r))
                             for n, (c, r) in shared_areas.items()},
                marks=marks, links=dict(a=REPOINT, b=CUT),
                reached={k: sorted(reached(edges_after(e))) for k, e in (('a', [REPOINT]), ('b', [CUT]))})
    out.mkdir(parents=True, exist_ok=True)
    (out / 'plan.json').write_text(json.dumps(plan, indent=1) + '\n', encoding='utf-8', newline='\n')

    store_dir.mkdir(parents=True, exist_ok=True)
    store = projects.ProjectStore(store_dir)
    results = dict(plan=str(out / 'plan.json'), variants={})
    for v in variants:
        doc = run.document(v['id'], v['ship'], MAP, sha, scene, v['ship'], view=view, **v['doc'])
        try:
            revision = store.load(v['id']).get('revision', 0)
        except projects.ProjectError:
            revision = 0
        store.save(v['id'], {k: x for k, x in doc.items() if k not in ('revision', 'savedAt')}, revision)
        doc = store.load(v['id'])
        _, _, report = run.compiled(doc, scene)
        result = dict(ship=v['ship'], project=str(store.path(v['id'])), revision=doc['revision'], ok=report['ok'],
                      errors=[(e['code'], e['message']) for e in report['errors']],
                      warnings=[(w['code'], w['message']) for w in report['warnings']],
                      unexpected=[w['code'] for w in report['warnings'] if w['code'] not in v['expect']],
                      notes=[(n['code'], n['message']) for n in report['notes']])
        results['variants'][v['key']] = result
        print('[exp136 %s] compile %s: %d errors, %d warnings (%d unexpected), %d notes' % (
            v['key'], 'ok' if report['ok'] else 'FAILED', len(result['errors']), len(result['warnings']),
            len(result['unexpected']), len(result['notes'])))
        for code, message in result['errors'] + result['warnings']:
            print('   ', code, message[:240])
        if not report['ok'] or run.compile_only:
            continue
        inputs = build.BuildInputs(store.path(v['id']), run.cache, builds_dir, run.game, None, quick=True, projects=store_dir)
        try:
            m = PatchBuild(inputs, {LEVEL: v['moves']}, {LEVEL: v['hides']} if v['hides'] else {}, v['post']).run()
        except build.BuildError as error:
            print('[exp136 %s] build failed: %s' % (v['key'], error))
            result['buildError'] = str(error)
            continue
        folder = builds_dir / m['variant']
        result.update(package=str(folder), build=build_summary(builds_dir, m),
                      checks=checks(v, folder, m, files, plan, places, digests))
        print('[exp136 %s] built %s; checks: %s' % (v['key'], folder, ', '.join(
            '%s %s' % (k, 'ok' if c.get('ok') else 'FAILED') for k, c in result['checks'].items())))
    (out / 'result.json').write_text(json.dumps(results, indent=1) + '\n', encoding='utf-8', newline='\n')
    bad = [(k, n) for k, r in results['variants'].items() for n, c in (r.get('checks') or {}).items() if not c.get('ok')]
    bad += [(k, 'build') for k, r in results['variants'].items() if r.get('buildError') or not r['ok']]
    print('[exp136] %s; written %s' % ('every check passed' if not bad else 'FAILED: %s' % bad, out / 'result.json'))
    return 1 if bad else 0


def checks(v, folder, m, files, plan, places, digests):
    """The offline checks of one built package folder (the module's docstring), each {ok, ...}."""
    out = {}
    copy_name = m['replaceStreams'][LEVEL]
    q = lighting.Package(folder / 'CookedPCConsole' / ('%s.upk' % copy_name))
    src = lighting.Package(files[LEVEL])
    names = lambda p: {short(p.name(a)) for a in native_copy.level_actors(p) if a > 0}  # noqa: E731
    gone = sorted(names(src) - names(q))
    out['actors'] = dict(ok=gone == sorted(v['hides']) and not names(q) - names(src), missing=gone, count=len(names(q)))
    places_now = {}
    for row in v['moves']:
        loc = native_copy.placed_pose(q, q.by_name[PL + row['actor']])[0]
        places_now[row['actor']] = [round(x, 3) for x in loc]
    out['moved'] = dict(ok=all(all(abs(places_now[r['actor']][k] - r['location'][k]) < 1e-3 for k in range(3)) for r in v['moves']),
                        places=places_now)
    got = spheres(q)
    want = {a['actor']: a for a in v['post'].get('areas') or []}
    out['areas'] = dict(ok=all(abs(got[n][1] - a['radius']) <= 1.0 and all(abs(got[n][0][k] - a['centre'][k]) <= 1.0 for k in range(3))
                               for n, a in want.items())
                        and all(n in want or (abs(got[n][1] - r) < 1e-3) for n, (c, r) in spheres(src).items()),
                        readBack={n: dict(centre=[round(x, 3) for x in c], radius=round(r, 3)) for n, (c, r) in got.items()})
    if v['key'] == 'a':
        shared = spheres(lighting.Package(files[SHARED]))
        variant_map = lighting.Package(folder / 'CookedPCConsole' / ('%s.upk' % m['variant']))
        own = spheres(variant_map)
        rows = {}
        for key, mk in plan['marks'].items():
            t = tuple(mk['tile'])
            rows[key] = dict(tile=mk['tile'], patch=[n for n, (c, r) in got.items() if places.inside(t, c, r)],
                             shared=[n for n, (c, r) in shared.items() if places.inside(t, c, r)],
                             map=[n for n, (c, r) in own.items() if places.inside(t, c, r)])
        ok = (not any(rows[k]['patch'] or rows[k]['shared'] or rows[k]['map'] for k in 'AB')
              and rows['C']['patch'] == [AREA_C] and not rows['C']['shared'] and not rows['C']['map'])
        out['marks'] = dict(ok=ok, rows=rows, mapVolumes=len(own), written=m.get('diagonalCover'))
        tiles = (build_summary(folder.parent, m)['native'].get('streamTiles') or [])
        by = {r['actor']: r for r in tiles}
        out['tiles'] = dict(ok=all(by.get(n, {}).get('old') and by.get(n, {}).get('new') and by[n].get('seeded') is not None for n in VAN)
                            and bool(by.get(BLOCK, {}).get('old')) and by.get(BLOCK, {}).get('new') is None
                            and bool(by.get(LADDER, {}).get('new')),
                            rows=tiles)
    flow = level_flow(q)
    want_edges = edges_after([tuple(e) for e in v['post'].get('links') or []])
    reach = reached(flow)
    skipped = DUMPSTER_OPS if v['key'] == 'a' else FENCE_OPS
    out['script'] = dict(ok=flow == want_edges and not reach & skipped and reach == reached(FLOW) - skipped,
                         reached=sorted(reach), notReached=sorted(reached(FLOW) - reach))
    lines = m['config']['maps']
    out['records'] = dict(ok=bool(lines) and all('"%s"' % copy_name in line and '"%s"' % LEVEL not in line for line in lines)
                          and m['replaceStreams'].get(LEVEL) == copy_name, replaceStreams=m['replaceStreams'], records=len(lines))
    if v['key'] == 'b':
        same = [short(src.name(i)) for i in range(1, len(src.exports) + 1)
                if src.data[src.exports[i - 1]['off']:src.exports[i - 1]['off'] + src.exports[i - 1]['size']]
                != q.data[q.exports[i - 1]['off']:q.exports[i - 1]['off'] + q.exports[i - 1]['size']]]
        out['unchanged'] = dict(ok=same == [CUT[0]], changed=same)
    out['files'] = dict(ok=all(Path(folder / f).is_file() for f in m['files']), files=m['files'],
                        source=dict(map=m['source']['sha256'] == digests[MAP]))
    return out


if __name__ == '__main__':
    sys.exit(main())
