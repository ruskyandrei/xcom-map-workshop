"""EXP-137's three projects (private/plans/todo/patch-levels-plan.md, section 10: the closing game run of the patch levels
plan): Long War's patch levels edited by projects that hold only what the editor saves (project schema 19: `patches`,
overrides naming a patch level's part), compiled by the compiler and built by the editor's own quick Build
(tools/editor/patch_edits.py, tools/bake/stream_copy.py --areas and --script, tools/bake/kismet_skip.py, the records'
dropStreams). Nothing is written into a copy here: the script saves, compiles, builds and reads back. Only what EXP-136
did not show (its copies were partly written by hand).

Project a (URB_Bar, Patch137a), the abduction record:
- a change off, cut by the editor: patch_bar's fences' change (SeqAct_SetLOSBlocking_0) in `skip`;
- rule 1: the dumpster block XComLevelActor_3 deleted; the compiler cuts the dumpster blocks' change
  (SeqAct_AddDestructibleActorEvent_2, both dumpsters' events) with it. The two cut changes follow each other on their
  branch, so they fold into one edit: GetAllActors_2's output 0 link 1 written None (the ladders' change, link 0 of
  the same output, still runs);
- a whole script off: patch_hide_randomized_objects' `script: false` (its Level Loaded event off in the copy);
- an area sized by the editor: XComRebuildWorldDataVolume_7 (the west ladder's) given its own centre and a radius of
  190 (an override's `area`: stream_copy.py --areas, its proportions kept), and a diagonal cover mark on (9, 22, 0)
  that the sizing takes out of it (EXP-136 G5's mark B).
Project b (URB_Trainyard, Patch137b), the abduction record:
- a change followed by a fork, off: patch_trainyard's SeqAct_ClearDestructibleActorEvents_2 in `skip`: its way in
  (GetActorsTouchingVolume_3's output 0 link 0) re-pointed to its first next, and links added after the output's own
  for the other two (kismet_skip's fork case);
- a level off: patch_hide_randomized_objects `off: true` (the records stream it no more: dropStreams).
Project c (URB_PoliceStation, Patch137cd), the data recovery record (record 2, which streams URB_PoliceStation_CNH and
patch_policestation, played as EXP-135 was: Play in game, then a hidden session from the play's commands file): the map's
abduction record, started bare under a hidden run, never ends its intro, so the project has the data recovery as its one
mission. It is a project of its own with names of its own: an earlier project on the abduction record built as
Patch137c, and an install that holds that build keeps those names. patch_trainyard has no hidden cover block (its parts are eleven ladders), so the block that adds cover of its
own is patch_policestation's XComLevelActor_2, a 2 by 4 block over a flipped sedan the map fills on 4 of its 8 tiles,
deleted. That record does not stream patch_hide_randomized_objects.

Each place is checked against the base map's baked tiles and the export; each Build is read back: the copies' actors
and areas, the scripts' flow read again from the copy (and the Build's own read-back, kismet_skip.verify, quoted from
its stream-copy report), the records' streams (dropStreams), the tiles the Build rebuilt, the diagonal marks against
every area streamed, and how the build goes into the game, read only: for a and b the lab install's plan of the test
slot (a dry run), for c the record a play installs, under the play's names, with its open line.
It also writes the marked editor shots' files (<out>/EXP-137-shots-<key>.json, tools/viewer/mark_shots.py).

Usage: exp137_project.py <out> --game <install> [--compile] [--only a,b,c] [--projects <folder>] [--builds <folder>] [--cache <folder>]
<out> gets plan.json (every place, world units and storey) and result.json (what the builds and checks found); a run of
some projects (--only) replaces their entries and keeps the others'. --game is the install the Build reads, named on
purpose (the LWR v3 lab copy the run is played on, never the settings' game: T-55); --projects and --builds are the
project store and builds folder (default <out>/projects and <out>/builds); --cache the viewer cache (default the
settings'). --compile stops after the compile; --only builds some projects.
Run again at will: the projects are saved as their next revision and each build replaces the project's last.
Since EXP-141 (rule 1 as played) the compiler keeps project a's dumpster change running for the block it keeps, so a
run now builds a's patch_bar with the fences' change alone cut and fails a's compile expectations: what EXP-137
played came from the compiler before that."""
import hashlib
import json
import math
import sys
from pathlib import Path

from exalt_runs import Run, build_summary, short, stream_target

REPO = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(REPO / 'tools' / 'bake'), str(REPO / 'tools' / 'upk'), str(REPO / 'tools' / 'lab')]
import build  # noqa: E402
import compiler  # noqa: E402
import cover_helpers  # noqa: E402
from exp136_project import FLOW as BAR_FLOW, DUMPSTER_OPS, FENCE_OPS, Baked, Places, level_flow, reached, spheres  # noqa: E402
import kismet_skip  # noqa: E402
import ladders  # noqa: E402
import lighting_records as lighting  # noqa: E402
import native_copy  # noqa: E402
import patch_edits  # noqa: E402
import patch_script  # noqa: E402
import projects  # noqa: E402
import settings as settings_module  # noqa: E402
import stream_copy  # noqa: E402

EXPORT = 59                 # the export with the patch levels' scripts
SHARED = 'patch_hide_randomized_objects'
PL = 'TheWorld.PersistentLevel.'

# ---- project a: URB_Bar
BAR_MAP, BAR = 'URB_Bar', 'patch_bar'
FENCES, DUMPSTERS = 'SeqAct_SetLOSBlocking_0', 'SeqAct_AddDestructibleActorEvent_2'
BLOCK, DUMPSTER, OTHER_BLOCK, OTHER_DUMPSTER = 'XComLevelActor_3', 'XComDestructibleActor_62', 'XComLevelActor_1', 'XComDestructibleActor_61'
BAR_CUT = ('SeqAct_GetAllActors_2', 0, 1, 'SeqAct_GetActorsTouchingVolume_1')     # the folded edit's link, written None
AREA, AREA_RADIUS = 'XComRebuildWorldDataVolume_7', 190.0
MARK, MARK_TOWARD = (9, 22, 0), (-1, -1)
FENCE_ARCHETYPES = ('ARC_MetalFence', 'ARC_MetalFence192_DESTRO', 'ARC_MetalFence192Cap_Destro')
BAR_SOLDIERS = dict(north62=(4, 7, 0), north61=(1, 7, 0), onto62=(4, 6, 0), onto61=(1, 6, 0), fence=(2, 7, 0),
                    fenceAlien=(2, 2, 0))
# ---- project b: URB_Trainyard
YARD_MAP, YARD = 'URB_Trainyard', 'patch_trainyard'
FORK = 'SeqAct_ClearDestructibleActorEvents_2'
FORK_FROM, FORK_WAS = 'SeqAct_GetActorsTouchingVolume_3', ('SeqAct_AccessObjectList_4', 1)
FORK_NEXT = (('SeqAct_GetActorsTouchingVolume_1', 0), ('SeqAct_GetActorsTouchingVolume_2', 0), ('SeqAct_GetAllActors_1', 0))
STACKS = 'SeqAct_ClearDestructibleActorEvents_5'
STACK_ARCHETYPES = ('ARC_BoxStackA', 'ARC_BoxStackB', 'ARC_BoxStackC', 'BoxCarFractured_5Arc3', 'BoxCarFractured_5Arc4',
                    'ARC_woodenCrateA_B', 'ARC_woodenCrateA_C')
VEHICLE_LADDER = 'ARC_LadderVehicleA_256'
# ---- project c: URB_PoliceStation
POLICE_MAP, POLICE = 'URB_PoliceStation', 'patch_policestation'
POLICE_BLOCK, SEDAN = 'XComLevelActor_2', 'XComDestructibleActor_10'
# the soldiers' columns round the sedan, by their number in the brief: beside its open half (the block's own cover), and
# beside the half the map fills; and the tiles a move is ordered onto (its open half, its filled half)
POLICE_SOLDIERS = {(35, 7): 'P1', (33, 6): 'P2', (32, 6): 'P3'}
POLICE_MOVES = dict(open=(34, 7, 0), filled=(32, 7, 0))
POLICE_RECORD, POLICE_LEVEL = 2, 'URB_PoliceStation_CNH'     # the data recovery record and the level it streams

PROJECTS = dict(a=dict(map=BAR_MAP, id='00000000-0000-4000-8000-00000000137a', ship='Patch137a'),
                b=dict(map=YARD_MAP, id='00000000-0000-4000-8000-00000000137b', ship='Patch137b'),
                # (c on the data recovery under names of its own: its first build, on the abduction, keeps Patch137c's)
                c=dict(map=POLICE_MAP, id='00000000-0000-4000-8000-0000000137cd', ship='Patch137cd'))


class Setup(Run):
    """exalt_runs.Run with the install named on the command line (--game), never looked up in the settings (T-55)."""

    def __init__(self, argv=None):
        argv = sys.argv[1:] if argv is None else argv
        if not argv or argv[0].startswith('--') or '--game' not in argv:
            raise SystemExit(__doc__.split('Usage: ')[1].split('\n')[0])
        self.out, self.argv = Path(argv[0]), argv
        self.compile_only, self.store, self.results = '--compile' in argv, False, []
        self.only = (self.option('--only') or 'a,b,c').split(',')
        self.game = Path(self.option('--game'))
        for m in (BAR_MAP, YARD_MAP, POLICE_MAP):
            if not build.lwr_file(self.game, 'CookedPCConsole', m + '.upk').is_file():
                raise SystemExit('%s has no %s.upk' % (self.game, m))
        self.settings = settings_module.load_settings() if '--cache' not in argv else None
        self.cache = Path(self.option('--cache') or self.settings['cache'])
        self.library = compiler.Library(self.cache, self.game)
        self.cooked = build.lwr_file(self.game, 'CookedPCConsole', BAR_MAP + '.upk').parent

    def file(self, name):
        return self.cooked / ('%s.upk' % name)


# ------------------------------------------------------------------ reading helpers
def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rnd(v, n=1):
    return [round(float(x), n) for x in v]


def at(places, t):
    """A tile's middle (world units) and its storey, for the plan and the brief."""
    m = places.middle(t)
    return dict(tile=list(t), at=[round(m[0]), round(m[1])], storey=t[2])


def level_names(p):
    return {short(p.name(a)) for a in native_copy.level_actors(p) if a > 0}


def actors_of(p, cls):
    """[(short name, Location, Layer)] of the level's actors of class `cls`."""
    return [(short(p.name(a)), [round(float(v), 1) for v in p.own(a, 'Location', [0, 0, 0])], p.own(a, 'Layer'))
            for a in native_copy.level_actors(p) if a > 0 and p.cls(a) == cls]


def map_actors(scene):
    """The map's own actors as a chooser sees them, in the export's order: [(short name, {cls, archetype, location,
    box, blocksSight})], an actor's components' boxes united (patch_rules.js actorsOf's reading)."""
    meshes, out, order = scene.get('meshes') or {}, {}, []
    for o in scene.get('objects') or []:
        if o.get('layer') not in (None, 'base'):
            continue
        a = short(o['actor'])
        if a not in out:
            raw = ((o.get('pieceFlags') or {}).get('raw') or {}).get('bBlockUnitVisibility')
            out[a] = dict(cls=o.get('actorClass'), archetype=str(o.get('archetype')).rsplit('.', 1)[-1],
                          location=rnd(o['location']), mesh=(meshes.get(o.get('mesh')) or {}).get('name'),
                          blocksSight=raw[0] if isinstance(raw, list) and raw else None, boxes=[])
            order.append(a)
        b = cover_helpers.box_of(o, meshes)
        if b:
            out[a]['boxes'].append(b)
    rows = []
    for a in order:
        r = out[a]
        r['box'] = [round(v, 1) for v in cover_helpers.union(r.pop('boxes'))] if out[a]['boxes'] else None
        rows.append((a, r))
    return rows


def meets(box, brush):
    """An actor's box [x0, x1, y0, y1, z0, z1] meets a volume's brush box {min, max} (a chooser's `overlaps`)."""
    return all(box[2 * k] <= brush['max'][k] and brush['min'][k] <= box[2 * k + 1] for k in range(3))


def chosen(scene, level, area, family):
    """The map's actors a volume chooser of `level` takes (class `family` or a child: the export's classParents) by
    its area's brush box, in the game's order."""
    info = scene['streams'][level]
    brush = next(r['box'] for r in info['rebuildSpheres'] if short(r['actor']) == area)
    kinds = set((info.get('classParents') or {}).get(family) or [family])
    return [(a, r) for a, r in map_actors(scene) if r['cls'] in kinds and r['box'] and meets(r['box'], brush)]


def tiles_held(places, box, dims):
    """The tiles whose middles a box [x0, x1, y0, y1, z0, z1] holds, on the grid (patch_rules.js tilesUnder)."""
    size = (96.0, 96.0, 64.0)
    span = []
    for k in range(3):
        lo = max(0, math.ceil((box[2 * k] - places.corner[k]) / size[k] - 0.5))
        hi = min(dims[k] - 1, math.floor((box[2 * k + 1] - places.corner[k]) / size[k] - 0.5))
        if lo > hi:
            return []
        span.append(range(lo, hi + 1))
    return sorted((x, y, z) for x in span[0] for y in span[1] for z in span[2])


def block_record(p, name, src, places, baked, full, dims):
    """A hidden block of a patch level: its box, the tiles under it, which of them the map leaves open (rule 8,
    patch_rules.js partAdds read in Python: the map's full tiles), the baked flags of each."""
    i = stream_copy.level_actor(p, name, src)
    loc, rot = native_copy.placed_pose(p, i)
    box = native_copy.piece_box(p, i, list(loc), list(rot))
    under = tiles_held(places, box, dims)
    return dict(actor=name, location=rnd(loc), box=[round(v) for v in box], tiles=[list(t) for t in under],
                open=[list(t) for t in under if t not in full], baked={'%d,%d,%d' % t: baked.flags(t) for t in under})


def column(scene, baked, full, x, y):
    """A column's floors (the export's floor tiles: storey, height) with the baked flags and cover word of each, and the
    storeys the map fills there."""
    floors = sorted((f['tile'][2], round(f['location'][2])) for f in scene['tactical']['floorTiles']
                    if f['tile'][0] == x and f['tile'][1] == y)
    return dict(floors=[dict(storey=z, height=h, baked=baked.flags((x, y, z)), cover=baked.cover.get((x, y, z), 0))
                        for z, h in floors],
                full=sorted(z for (a, b, z) in full if a == x and b == y))


def flow_links(p, op):
    """An op's outputs as walked (patch_script.walk): [[(link, to, input)]] by short name."""
    s = patch_script.walk(p)
    o = next(x for x in s.ops.values() if x.short == op)
    return [[(k, patch_script.short(p.name(t)), w) for k, t, w in links] for links in o.outputs]


def edges_of(p):
    """The level's flow as kismet_skip reads it: ({(from, to, input)}, enabled events)."""
    edges, events = kismet_skip.flow(p)
    return {(a, t, w) for a, outs in edges.items() for t, w in outs}, events


def reach_from(edges, events):
    seen, todo = set(), list(events)
    while todo:
        a = todo.pop()
        for x, y, _ in edges:
            if x == a and y not in seen:
                seen.add(y)
                todo.append(y)
    return seen - set(events)


# ------------------------------------------------------------------ the plans
def plan_bar(run):
    sha256, export, scene = run.scene(BAR_MAP, minimum=EXPORT)
    src = {n: run.file(n) for n in (BAR_MAP, BAR, SHARED)}
    base, pb, shared = (lighting.Package(src[n]) for n in (BAR_MAP, BAR, SHARED))
    places, baked = Places(scene), Baked(base)
    full = ladders.full_tiles(scene) or set()
    if level_flow(pb) != BAR_FLOW:
        raise SystemExit('patch_bar\'s script is not the one this run was written for')
    script = scene['streams'][BAR]['script']
    changes = {c['id']: c for c in script['changes']}
    if BLOCK not in changes[DUMPSTERS]['names'] or changes[FENCES]['entry'][0]['from'] != 'SeqAct_AddDestructibleActorEvent_1':
        raise SystemExit('patch_bar\'s export reads its changes otherwise than this run was written for')
    edit = patch_edits.fold(script['changes'], [FENCES, DUMPSTERS])
    want = [dict(id=DUMPSTERS, folds=[FENCES], entry=[{'from': BAR_CUT[0], 'output': BAR_CUT[1], 'link': BAR_CUT[2],
                                                       'to': BAR_CUT[3]}], next=[])]
    if [{k: e[k] for k in ('id', 'folds', 'entry', 'next')} for e in edit] != want:
        raise SystemExit('the fold of patch_bar\'s two changes is not one None link: %s' % edit)
    copy_edges = BAR_FLOW - {(BAR_CUT[0], BAR_CUT[3], 0)}
    copy_reached = reached(copy_edges)
    if copy_reached != reached(BAR_FLOW) - DUMPSTER_OPS - FENCE_OPS:
        raise SystemExit('the cut does not leave the ladders\' change alone running')

    # the dumpsters, their blocks and the soldiers' tiles
    objects = dict(map_actors(scene))
    dims = scene['tileGrid']['dimensions']
    blocks = {n: block_record(pb, n, src[BAR], places, baked, full, dims) for n in (BLOCK, OTHER_BLOCK)}
    for k, t in BAR_SOLDIERS.items():
        if k.startswith('north') or k.startswith('fence'):
            if not baked.floor(t):
                raise SystemExit('the soldier\'s tile %s (%s) has no clean floor' % (t, k))
    fences = [dict(actor=a, archetype=r['archetype'], location=r['location']) for a, r in objects.items()
              if r['archetype'] in FENCE_ARCHETYPES]
    # the map's ladders (the ladders' change: ARC_LadderMetalA_448 and ARC_LadderVehicleA_256)
    floors = ladders.floor_tiles(scene)
    map_ladders = []
    for o in scene['objects']:
        if o.get('actorClass') == 'XComLadder' and o.get('layer') in (None, 'base'):
            h = ladders.height_of(scene, o)
            e = ladders.ends(o['location'], o['rotation'], h, places.corner, floors)
            map_ladders.append(dict(actor=short(o['actor']), archetype=str(o.get('archetype')).rsplit('.', 1)[-1],
                                    location=rnd(o['location']), foot=at(places, e['footTile']),
                                    top=at(places, e['linkedTop']), climbs=e['climbs']))
    # the area sized and the mark
    areas, shared_areas = spheres(pb), spheres(shared)
    centre, radius = areas[AREA]
    i = stream_copy.level_actor(pb, AREA, src[BAR])
    location, scale = stream_copy.area_pose(pb, i, centre, AREA_RADIUS)
    edited = dict(areas)
    edited[AREA] = (list(centre), AREA_RADIUS)
    t = MARK
    corner = (t[0] + MARK_TOWARD[0], t[1] + MARK_TOWARD[1], t[2])
    if not baked.floor(t) or baked.cover.get(t) or not baked.occupied(corner):
        raise SystemExit('the mark at %s has no clean floor or nothing at its corner %s' % (t, corner))
    holds = lambda spheres_, t=t: sorted(n for n, (c, r) in spheres_.items() if places.inside(t, c, r))  # noqa: E731
    if holds(areas) != [AREA] or holds(edited) or holds(shared_areas):
        raise SystemExit('the mark at %s: as shipped in %s, sized in %s, shared %s' % (t, holds(areas), holds(edited),
                                                                                      holds(shared_areas)))
    west = next(l for l in map_ladders if l['actor'] == 'XComLadder_3')
    if not all(places.inside(tuple(e['tile']), *edited[AREA]) for e in (west['foot'], west['top'])):
        raise SystemExit('%s sized down no longer reworks the west ladder\'s ends' % AREA)
    corner_obj = [a for a, r in objects.items() if r['box'] and r['box'][0] <= places.middle(corner)[0] <= r['box'][1]
                  and r['box'][2] <= places.middle(corner)[1] <= r['box'][3] and r['box'][4] < 80]
    # the shared level: what its script would have done on this record
    shared_script = scene['streams'][SHARED]['script']
    meld_points = actors_of(base, 'XComMeldContainerSpawnPoint')
    plan = dict(
        map=BAR_MAP, ship=PROJECTS['a']['ship'], export=str(export), corner=places.corner,
        dims=scene['tileGrid'].get('dimensions'),
        install=dict(sha256={n: sha(f) for n, f in src.items()}),
        cut=dict(edit=edit, link=dict(op=BAR_CUT[0], output=BAR_CUT[1], link=BAR_CUT[2], was=BAR_CUT[3], now=None),
                 reached=sorted(copy_reached), notReached=sorted(reached(BAR_FLOW) - copy_reached)),
        dumpsters=dict(deleted=dict(blocks[BLOCK], dumpster=DUMPSTER, dumpsterAt=objects[DUMPSTER]['location']),
                       kept=dict(blocks[OTHER_BLOCK], dumpster=OTHER_DUMPSTER, dumpsterAt=objects[OTHER_DUMPSTER]['location']),
                       soldiers={k: dict(at(places, t), baked=baked.flags(t), cover=baked.cover.get(t, 0))
                                 for k, t in BAR_SOLDIERS.items()}),
        fences=fences, ladders=map_ladders,
        area=dict(actor=AREA, old=dict(centre=rnd(centre), radius=round(radius, 3), tiles=places.reach(centre, radius)),
                  new=dict(centre=rnd(centre), radius=AREA_RADIUS, tiles=places.reach(centre, AREA_RADIUS)),
                  pose=dict(location=[round(v, 3) for v in location], scale=[round(v, 6) for v in scale]),
                  westLadder=dict(foot=west['foot'], top=west['top'])),
        mark=dict(at(places, t), toward=list(MARK_TOWARD), corner=list(corner), cornerPieces=corner_obj,
                  baked=baked.flags(t), areasShipped=holds(areas), areasNow=holds(edited), shared=holds(shared_areas)),
        shared=dict(level=SHARED, events=shared_script['events'], whole=shared_script['whole'], why=shared_script['why'],
                    changes=[dict(id=c['id'], action=c['action'], selects=[{k: s.get(k) for k in ('by', 'value', 'fields')}
                                                                          for s in c['selects']],
                                  entry=[(e['from'], e['output']) for e in c['entry']]) for c in shared_script['changes']],
                    dynamicVolumes=actors_of(shared, 'DynamicVolume'), visiblePoints=actors_of(shared, 'SquadVisiblePoint'),
                    areas={n: dict(centre=rnd(c), radius=round(r, 2), tiles=places.reach(c, r)) for n, (c, r) in shared_areas.items()},
                    meldSpawnPoints=meld_points))
    doc = dict(
        patches={BAR: dict(skip=[FENCES]), SHARED: dict(script=False)},
        overrides=[dict(target=stream_target(BAR, BLOCK), deleted=True),
                   dict(target=stream_target(BAR, AREA), area=dict(centre=[float(v) for v in centre], radius=AREA_RADIUS))],
        diagonalCover=dict(marks=[dict(at=places.middle(t), toward=[list(MARK_TOWARD)])], removed=[]))
    view = dict(camera=[-1500.0, 2600.0, -2600.0], target=[-1200.0, 0.0, 0.0])
    return dict(key='a', sha=sha256, scene=scene, src=src, doc=doc, view=view, plan=plan, places=places,
                # (patch-needs-kept: the dumpster change cut with XComLevelActor_3 names the kept XComLevelActor_1 too,
                # F-376; the warning came after the run was played)
                expect=dict(notes={'patch-change-off', 'patch-needs', 'patch-script-off'}, warnings={'patch-needs-kept'}),
                copies={BAR: dict(hidden=[BLOCK], areas={AREA: (list(centre), AREA_RADIUS)}, edges=copy_edges,
                                  reached=copy_reached),
                        SHARED: dict(hidden=[], areas={}, off=True)},
                dropped=[], tiles={BLOCK: 'old'},
                compare=ring_of({tuple(t) for t in blocks[BLOCK]['tiles']}) + [tuple(t) for t in BAR_SOLDIERS.values()])


def ring_of(tiles):
    """Tiles and the tiles round them on the same storeys, sorted."""
    return sorted({(t[0] + dx, t[1] + dy, t[2]) for t in tiles for dx in (-1, 0, 1) for dy in (-1, 0, 1)})


def plan_yard(run):
    sha256, export, scene = run.scene(YARD_MAP, minimum=EXPORT)
    src = {n: run.file(n) for n in (YARD_MAP, YARD, SHARED)}
    base, py = lighting.Package(src[YARD_MAP]), lighting.Package(src[YARD])
    places, baked = Places(scene), Baked(base)
    record = scene['missions'][0]
    if record.get('type') != 'Abduction' or SHARED not in record.get('streams', []):
        raise SystemExit('URB_Trainyard\'s first record is not an abduction that streams %s: %s' % (SHARED, record))
    script = scene['streams'][YARD]['script']
    change = next(c for c in script['changes'] if c['id'] == FORK)
    entry = [(e['from'], e['output'], e['link'], e['to']) for e in change['entry']]
    nexts = [(n['op'], n['input']) for n in change['next']]
    if entry != [(FORK_FROM, 0, 0, FORK_WAS[0])] or nexts != list(FORK_NEXT):
        raise SystemExit('%s is read otherwise than this run was written for: %s, %s' % (FORK, entry, nexts))
    # (check 3 asks for a block of patch_trainyard that adds cover of its own: it has none, so it goes to project c)
    meshes = scene.get('meshes') or {}
    yard_blocks = sorted({short(o['actor']) for o in scene['streams'][YARD]['objects']
                          if cover_helpers.kind_of(str((meshes.get(o.get('mesh')) or {}).get('name')))[0]})
    if yard_blocks:
        raise SystemExit('patch_trainyard has cover blocks %s: check 3 belongs in project b' % yard_blocks)
    edges, events = edges_of(py)
    copy_edges = (edges - {(FORK_FROM, FORK_WAS[0], FORK_WAS[1])}) | {(FORK_FROM, n, w) for n, w in FORK_NEXT}
    was = reach_from(edges, events)
    copy_reached = reach_from(copy_edges, events)
    if copy_reached != was - set(change['ops']):
        raise SystemExit('the cut of %s would leave %s' % (FORK, sorted(was - set(change['ops']) - copy_reached)))
    links_before = flow_links(py, FORK_FROM)[0]
    links_after = [(0, FORK_NEXT[0][0], FORK_NEXT[0][1])] + links_before[1:] + [
        (len(links_before) + k, n, w) for k, (n, w) in enumerate(FORK_NEXT[1:])]
    # what each change takes (the editor's chooser reading, by the export)
    area0 = chosen(scene, YARD, 'XComRebuildWorldDataVolume_0', 'XComDestructibleActor')
    cover = {area: chosen(scene, YARD, area, 'XComLevelActor')
             for area in ('XComRebuildWorldDataVolume_2', 'XComRebuildWorldDataVolume_1')}
    objects = map_actors(scene)
    ladders_taken = [dict(actor=a, location=r['location']) for a, r in objects if r['archetype'] == VEHICLE_LADDER]
    stacks = [dict(actor=a, archetype=r['archetype'], location=r['location']) for a, r in objects
              if r['archetype'] in STACK_ARCHETYPES]
    scale_op = kismet_skip.op_index(py, 'SeqAct_SetScale3D_0')
    scale = py.own(scale_op, 'DrawScale3D')
    taken_cover = {a for rows in cover.values() for a, _ in rows}
    posts = [(a, r) for a, r in objects if r['mesh'] == 'ElectricPost.Meshes.ElectricPostSingle']
    barrels = [(a, r) for a, r in objects if r['archetype'] == area0[0][1]['archetype']] if area0 else []
    floors = ladders.floor_tiles(scene)
    ladder_ends = []
    for o in scene['objects']:
        if o.get('actorClass') == 'XComLadder' and short(o['actor']) in {l['actor'] for l in ladders_taken}:
            h = ladders.height_of(scene, o)
            e = ladders.ends(o['location'], o['rotation'], h, places.corner, floors)
            ladder_ends.append(dict(actor=short(o['actor']), foot=at(places, e['footTile']), top=at(places, e['linkedTop']),
                                    climbs=e['climbs']))
    shared = lighting.Package(src[SHARED])
    plan = dict(
        map=YARD_MAP, ship=PROJECTS['b']['ship'], export=str(export), corner=places.corner,
        dims=scene['tileGrid'].get('dimensions'), record=record,
        install=dict(sha256={n: sha(f) for n, f in src.items()}),
        parts=sorted({'%s %s' % (short(o['actor']), o.get('actorClass')) for o in scene['streams'][YARD]['objects']}),
        cut=dict(change=FORK, entry=entry, next=nexts, ops=change['ops'], linksBefore=links_before, linksAfter=links_after,
                 reached=len(copy_reached), notReached=sorted(was - copy_reached)),
        offChange=dict(area='XComRebuildWorldDataVolume_0', pick='first',
                       chosen=[dict(actor=a, archetype=r['archetype'], location=r['location']) for a, r in area0],
                       sameArchetype=[dict(actor=a, location=r['location']) for a, r in barrels if a != (area0[0][0] if area0 else None)],
                       values=change['values']),
        setCover={area: [dict(actor=a, archetype=r['archetype'], mesh=r['mesh'], location=r['location'],
                              blocksSight=r['blocksSight'], box=r['box']) for a, r in rows] for area, rows in cover.items()},
        posts=[dict(actor=a, location=r['location'], taken=a in taken_cover) for a, r in posts],
        setScale=dict(value=scale, ladders=ladders_taken, ends=ladder_ends),
        stacks=dict(change=STACKS, actors=stacks, count=len(stacks)),
        sharedOff=dict(level=SHARED, dynamicVolumes=len(actors_of(shared, 'DynamicVolume')),
                       visiblePoints=len(actors_of(shared, 'SquadVisiblePoint')),
                       meldSpawnPoints=actors_of(base, 'XComMeldContainerSpawnPoint')))
    doc = dict(patches={YARD: dict(skip=[FORK]), SHARED: dict(off=True)})
    view = dict(camera=[900.0, 2600.0, -2400.0], target=[600.0, 0.0, 0.0])
    return dict(key='b', sha=sha256, scene=scene, src=src, doc=doc, view=view, plan=plan, places=places,
                expect=dict(notes={'patch-change-off', 'patch-level-off'}, warnings=set()),
                copies={YARD: dict(hidden=[], areas={}, edges=copy_edges, reached=copy_reached, fork=links_after)},
                dropped=[SHARED], tiles={})


def plan_police(run):
    sha256, export, scene = run.scene(POLICE_MAP, minimum=EXPORT)
    src = {n: run.file(n) for n in (POLICE_MAP, POLICE, SHARED)}
    base, pp = lighting.Package(src[POLICE_MAP]), lighting.Package(src[POLICE])
    places, baked = Places(scene), Baked(base)
    full = ladders.full_tiles(scene) or set()
    record = scene['missions'][POLICE_RECORD]
    if record.get('type') != 'CaptureAndHold' or sorted(record.get('streams', [])) != sorted([POLICE_LEVEL, POLICE]):
        raise SystemExit('URB_PoliceStation\'s record %d is not a data recovery that streams %s and %s' % (
            POLICE_RECORD, POLICE_LEVEL, POLICE))
    dims = scene['tileGrid']['dimensions']
    block = block_record(pp, POLICE_BLOCK, src[POLICE], places, baked, full, dims)
    if len(block['open']) != 4 or len(block['tiles']) != 8:
        raise SystemExit('%s adds cover on %d of its %d tiles, not 4 of 8' % (POLICE_BLOCK, len(block['open']), len(block['tiles'])))
    found = [b for b in cover_helpers.blocks(scene) if short(b['actor']) == POLICE_BLOCK]
    objects = dict(map_actors(scene))
    sedan = objects[SEDAN]
    script = scene['streams'][POLICE]['script']
    named = [c['id'] for c in script['changes'] if POLICE_BLOCK in (c.get('names') or [])]
    if named:
        raise SystemExit('%s is named by %s: deleting it would cut a change too' % (POLICE_BLOCK, named))
    tiles = {tuple(t) for t in block['tiles']}
    opened = {tuple(t) for t in block['open']}
    cols, open_cols = {t[:2] for t in tiles}, {t[:2] for t in opened}
    xs, ys = sorted({t[0] for t in cols}), sorted({t[1] for t in cols})
    ring = {}
    for t in sorted(cols):
        for dx, dy, side in ((1, 0, 'east'), (-1, 0, 'west'), (0, 1, 'north'), (0, -1, 'south')):
            n = (t[0] + dx, t[1] + dy)
            if n in cols:
                continue
            ring.setdefault(n, set()).add(('open' if t in open_cols else 'filled', side, t))
    neighbours = []
    for n, by in sorted(ring.items()):
        halves = sorted({h for h, _, _ in by})
        c = column(scene, baked, full, *n)
        neighbours.append(dict(column=list(n), at=[round(v) for v in places.middle((n[0], n[1], 0))[:2]],
                               half=halves[0] if len(halves) == 1 else 'both', sides=sorted({s for _, s, _ in by}),
                               toward=sorted({'%d,%d' % t for _, _, t in by}), **c))
    footprint = {'%d,%d' % t: column(scene, baked, full, *t) for t in sorted(cols)}
    for n in neighbours:
        if tuple(n['column']) in POLICE_SOLDIERS:
            n['soldier'] = POLICE_SOLDIERS[tuple(n['column'])]
            if not n['floors'] or n['floors'][0]['storey'] in n['full']:
                raise SystemExit('the soldier\'s column %s has no floor of its own' % n['column'])
    plan = dict(
        map=POLICE_MAP, ship=PROJECTS['c']['ship'], export=str(export), corner=places.corner,
        dims=scene['tileGrid'].get('dimensions'), record=record,
        install=dict(sha256={n: sha(f) for n, f in src.items()}),
        block=dict(block, mesh='CoverPatch.Cover2x4', standsIn=found[0]['pieces'] if found else [],
                   reworked=found[0]['reworked'] if found else [],
                   columns=dict(x=xs, y=ys)),
        sedan=dict(actor=SEDAN, archetype=sedan['archetype'], location=sedan['location'], box=sedan['box']),
        tiles=dict(open=[at(places, t) for t in sorted(opened)], filled=[at(places, t) for t in sorted(tiles - opened)],
                   baked={'%d,%d,%d' % t: dict(flags=baked.flags(t), full=t in full) for t in sorted(tiles)},
                   footprint=footprint),
        neighbours=neighbours,
        moves={k: dict(at(places, t), **column(scene, baked, full, t[0], t[1])) for k, t in POLICE_MOVES.items()},
        area={short(r['actor']): dict(centre=rnd(r['centre']), radius=round(r['radius'], 1),
                                      tiles=places.reach(r['centre'], r['radius']))
              for r in scene['streams'][POLICE]['rebuildSpheres']},
        shared=dict(level=SHARED, streamed=SHARED in record['streams'],
                    meldSpawnPoints=actors_of(base, 'XComMeldContainerSpawnPoint')),
        exalt=exalt_round(scene, sedan['location']))
    doc = dict(missions=[dict(record=POLICE_RECORD)],
               overrides=[dict(target=stream_target(POLICE, POLICE_BLOCK), deleted=True)])
    c = places.middle((32, 7, 0))
    view = dict(camera=[c[0] + 900.0, 1400.0, c[1] - 1100.0], target=[c[0], 0.0, c[1]])
    return dict(key='c', sha=sha256, scene=scene, src=src, doc=doc, view=view, plan=plan, places=places,
                expect=dict(notes=set(), warnings=set()),
                copies={POLICE: dict(hidden=[POLICE_BLOCK], areas={}, edges=None)},
                dropped=[], tiles={POLICE_BLOCK: 'old'}, play=dict(mission=POLICE_RECORD, plain=[POLICE_LEVEL]),
                compare=ring_of({(x, y, z) for x, y in cols for z in (0, 1)}))


def exalt_round(scene, centre):
    """What the data recovery's level (URB_PoliceStation_CNH) puts on the map, with each thing's distance in tiles from
    `centre` (the sedan): its hold areas, the landing, its pods, radar arrays and covert operative's spawn, and every
    drop-in point of its waves with the turns it is used on (the ones nearest first)."""
    level = scene['streams'][POLICE_LEVEL]

    def far(loc):
        return round(math.hypot(loc[0] - centre[0], loc[1] - centre[1]) / 96.0, 1)
    things = [dict(actor=short(m['actor']), kind=m['kind'], cls=m['actorClass'], location=rnd(m['location'], 0),
                   tiles=far(m['location']), group=m.get('group'),
                   **({'aliens': m['values']['numAliens']['value']} if 'numAliens' in (m.get('values') or {}) else {}))
              for m in level['missionObjects']
              if m['kind'] in ('capturePoint', 'landing', 'pod', 'radar', 'operative')]
    turns = {}
    for system in level['waveSets']:
        for wave in system['waves']:
            for g in wave['groups']:
                for point in g['points']:
                    turns.setdefault(short(point), set()).add((system['set'], wave['turn'], g['units']))
    where = {short(m['actor']): m['location'] for m in level['missionObjects'] if m['kind'] == 'dropIn'}
    drops = sorted((dict(actor=n, location=rnd(where[n], 0), tiles=far(where[n]),
                         waves=[dict(set=s, turn=t, units=u) for s, t, u in sorted(turns[n])])
                    for n in turns if n in where), key=lambda d: d['tiles'])
    return dict(level=POLICE_LEVEL, things=sorted(things, key=lambda d: d['tiles']), dropIns=drops,
                waveSets=[dict(set=w['set'], disable=w['disable'], turns=[x['turn'] for x in w['waves']])
                          for w in level['waveSets']])


# ------------------------------------------------------------------ the read-back
def checks(run, p, folder, m):
    """The offline read-back of one built package folder (the module's docstring), each {ok, ...}."""
    out = {}
    work = Path(folder).parent / '.work' / m['buildId']
    summary = build_summary(Path(folder).parent, m)
    rows = {r['stream']: r for r in m.get('streamCopies') or []}
    lines = m['config']['maps']
    for level, want in p['copies'].items():
        copy = rows.get(level, {}).get('copy')
        rec = dict(copy=copy, manifest=rows.get(level))
        if not copy:
            out[level] = dict(ok=False, why='no copy in the manifest', **rec)
            continue
        q = lighting.Package(Path(folder) / 'CookedPCConsole' / ('%s.upk' % copy))
        s = lighting.Package(p['src'][level])
        gone = sorted(level_names(s) - level_names(q))
        rec['actors'] = dict(ok=gone == sorted(want['hidden']) and not level_names(q) - level_names(s), missing=gone,
                             count=len(level_names(q)))
        got, had = spheres(q), spheres(s)
        rec['areas'] = dict(ok=all((n in want['areas'] and abs(got[n][1] - want['areas'][n][1]) <= 1.0
                                    and all(abs(got[n][0][k] - want['areas'][n][0][k]) <= 1.0 for k in range(3)))
                                   or (n not in want['areas'] and abs(got[n][1] - r) < 1e-3
                                       and all(abs(got[n][0][k] - c[k]) < 1e-3 for k in range(3)))
                                   for n, (c, r) in had.items()) and set(got) == set(had),
                            readBack={n: dict(centre=rnd(c, 3), radius=round(r, 3)) for n, (c, r) in got.items() if n in want['areas']})
        if want['areas']:
            i = q.by_name[PL + list(want['areas'])[0]]
            rec['areas']['drawScale3D'] = [round(float(v), 6) for v in q.own(i, 'DrawScale3D', [1, 1, 1])]
            rec['areas']['location'] = rnd(q.own(i, 'Location', [0, 0, 0]), 3)
        edges, events = edges_of(q)
        src_edges, src_events = edges_of(s)
        if want.get('off'):
            rec['script'] = dict(ok=not events and edges == src_edges and bool(src_events), events=events,
                                 sourceEvents=src_events, reached=len(reach_from(edges, events)))
        elif want.get('edges') is not None:
            now = reach_from(edges, events)
            rec['script'] = dict(ok=edges == want['edges'] and now == want['reached'] and events == src_events,
                                 more=sorted(edges - want['edges']), less=sorted(want['edges'] - edges),
                                 reached=len(now), notReached=sorted(reach_from(src_edges, src_events) - now))
            if want.get('fork'):
                links = flow_links(q, FORK_FROM)[0]
                rec['script']['forkLinks'] = links
                rec['script']['ok'] = rec['script']['ok'] and [tuple(x) for x in links] == [tuple(x) for x in want['fork']]
        else:
            rec['script'] = dict(ok=edges == src_edges and events == src_events, unchanged=True)
        report = work / ('stream-copy-%s.json' % level)
        verified = json.loads(report.read_text(encoding='utf-8')).get('script') if report.is_file() else None
        rec['verify'] = verified
        rec['ok'] = all(rec[k]['ok'] for k in ('actors', 'areas', 'script'))
        out[level] = rec
    dropped = p['dropped']
    names = {level: (rows.get(level) or {}).get('copy') for level in p['copies']}
    out['records'] = dict(
        ok=bool(lines) and all(('"%s"' % names[l]) in line and ('"%s"' % l) not in line for line in lines for l in names
                               if names[l] and l in line)
        and not any('"%s"' % d in line for line in lines for d in dropped)
        and sorted(m.get('dropStreams') or []) == sorted(dropped)
        and sorted((m['config'].get('droppedStreams') or [])) == sorted(dropped),
        records=len(lines), dropStreams=m.get('dropStreams'), droppedStreams=m['config'].get('droppedStreams'),
        replaceStreams=m.get('replaceStreams'), lines=lines)
    tiles = summary['native'].get('streamTiles') or []
    by = {r['actor']: r for r in tiles}
    out['tiles'] = dict(ok=all(by.get(a, {}).get('old') and by[a].get('new') is None for a in p['tiles']), rows=tiles)
    out['files'] = dict(ok=all((Path(folder) / f).is_file() for f in m['files']), files=sorted(m['files']),
                        source=m['source']['sha256'] == p['sha'])
    if p.get('compare'):
        # the built map's tiles where a deleted block stood and round it, against the install's map (the Build rebuilt
        # them without the block; the battle reworks them again in the level's own area)
        now = Baked(lighting.Package(Path(folder) / 'CookedPCConsole' / ('%s.upk' % m['variant'])))
        was = Baked(lighting.Package(p['src'][p['plan']['map']]))
        rows = {'%d,%d,%d' % t: dict(built=now.flags(t), coverBuilt=now.cover.get(t, 0), base=was.flags(t),
                                     coverBase=was.cover.get(t, 0)) for t in p['compare']}
        out['tilesNow'] = dict(rows=rows, changed=sorted(k for k, r in rows.items()
                                                         if (r['built'], r['coverBuilt']) != (r['base'], r['coverBase'])))
    if p['key'] == 'a':
        q = lighting.Package(Path(folder) / 'CookedPCConsole' / ('%s.upk' % names[BAR]))
        shared = lighting.Package(Path(folder) / 'CookedPCConsole' / ('%s.upk' % names[SHARED]))
        own = spheres(lighting.Package(Path(folder) / 'CookedPCConsole' / ('%s.upk' % m['variant'])))
        t = tuple(p['plan']['mark']['tile'])
        places = p['places']
        row = dict(patch=[n for n, (c, r) in spheres(q).items() if places.inside(t, c, r)],
                   shared=[n for n, (c, r) in spheres(shared).items() if places.inside(t, c, r)],
                   map=[n for n, (c, r) in own.items() if places.inside(t, c, r)])
        out['mark'] = dict(ok=not any(row.values()) and bool(m.get('diagonalCover')), rows=row, mapVolumes=len(own),
                           written=m.get('diagonalCover'))
    if p.get('play'):
        out['play'] = play_check(run, p, folder, m, names)
    else:
        try:
            import lab_install
            _, slot = lab_install.install(folder, game=run.game, dry=True)
            line = slot['testSlotNew']
            streams = [x.split('"')[0] for x in line.split('MapName="')[1:]]
            out['labSlot'] = dict(ok=all(names[l] in streams for l in names if names[l])
                                  and not any(l in streams for l in names) and not any(d in streams for d in dropped),
                                  streams=streams, replaceStreams=slot.get('replaceStreams'))
        except (OSError, ValueError, KeyError, SystemExit) as error:
            out['labSlot'] = dict(ok=False, error=str(error))
    fixture = work / 'lit' / ('%s.fixture.json' % m['variant'])
    if fixture.is_file():
        # (the Build's own rebuild of the tiles near its changes, written as it reckons the battle's rebuild leaves them)
        out['startTiles'] = (json.loads(fixture.read_text(encoding='utf-8')).get('nativeCopies') or {}).get('startTiles')
    out['summary'] = dict(stages=summary.get('stages'), streamCopies=summary.get('streamCopies'),
                          compileWarnings=summary.get('compileWarnings'), work=summary.get('work'), seconds=m.get('seconds'))
    return out


def play_check(run, p, folder, m, names):
    """How Play in game would put the build into the install, read only (installs.py and play_names.py as a play calls
    them, nothing written): the play's names against what the install holds now, the record it installs for the
    mission, that record's streams, and the commands file's lines but the squad (the open line with the mission's
    options, the aliens' character, saving forced or not)."""
    import gamelaunch
    import installs
    import mapsini
    import missions
    import play_names
    from play import Player
    want = p['play']
    try:
        _, files = installs.read_package(folder, run.game)
        stems = [dst.stem for _, dst, _ in files]
        end = play_names.suffix(stems, installs.play_taken(run.game, m['project']['id']))
        renamed = {stem: stem + end for stem in stems}
        played = play_names.manifest(m, renamed)
        record, mission, label, own = installs.build_record(played, None, want['mission'])
    except (OSError, ValueError, KeyError, installs.InstallError, play_names.PlayNameError) as error:
        return dict(ok=False, error=str(error))
    line = record.decode('latin-1')
    streams = [x.split('"')[0] for x in line.split('MapName="')[1:]]
    setup = missions.play_setup(record, Player.content_text(run.game),
                                lwr=settings_module.game_kind(run.game) == 'lwr')
    text = gamelaunch.play_text(played['variant'], None, aliens=setup['aliens'] or True, lines=setup['lines'],
                                options=setup['options'])
    copies = [renamed[names[level]] for level in names if names[level]]
    ok = (mission == want['mission'] and own and all(c in streams for c in copies)
          and not any(level in streams for level in names) and SHARED not in streams
          and all(level in streams for level in want['plain'])
          and all(s.endswith(end) for s in streams if s.startswith('CIN_'))
          and len(m['config']['maps']) == 1)
    return dict(ok=ok, suffix=end, map=played['variant'], packages=sorted(renamed.values()), mission=mission,
                label=label, own=own, kind=setup['kind'], streams=streams, displayName=mapsini.field(line, 'DisplayName'),
                options=['%s=%s' % o for o in setup['options']], aliens=setup['aliens'], saving=setup['saving'],
                operative=setup['operative'], missing=setup['missing'], commands=text.strip().splitlines(),
                records=len(m['config']['maps']))


# ------------------------------------------------------------------ the shots
def shots(p):
    """The marked editor shots' file for a project (tools/viewer/mark_shots.py): an overview and a close-up of each
    place the run looks at, numbered as the brief numbers them."""
    plan, key, places = p['plan'], p['key'], p['places']
    green, blue, orange, red, white = '#5ad17a', '#5aa9e6', '#f0a030', '#e05050', '#ffffff'

    def z(t):
        return round(places.corner[2] + 64 * t[2] + 16)

    def pt(x, y, zz):
        return [round(x), round(y), round(zz)]

    def square(lo, hi, zz=16):
        return [[lo[0], lo[1], zz], [hi[0], lo[1], zz], [hi[0], hi[1], zz], [lo[0], hi[1], zz], [lo[0], lo[1], zz]]

    def cube(c, r, zz=16):
        return square((c[0] - r, c[1] - r), (c[0] + r, c[1] + r), zz)

    out = []
    if key == 'a':
        d = plan['dumpsters']
        s = d['soldiers']
        mid = [(d['deleted']['dumpsterAt'][0] + d['kept']['dumpsterAt'][0]) / 2, -1300]
        out.append(dict(out='EXP-137-a1-dumpsters.png', title='EXP-137 a1, a2: the dumpster blocks (Patch137a)',
                        target=pt(mid[0], mid[1], 0), camera=[0, -900, 1300], floor='1',
                        marks=[dict(n='1', at=pt(*d['deleted']['location'][:2], 60), color=red,
                                    text='XComLevelActor_3 deleted (dumpster _62 kept)'),
                               dict(n='2', at=pt(*d['kept']['location'][:2], 60), color=orange,
                                    text='XComLevelActor_1 kept: destroy dumpster _61, the block stays'),
                               dict(n='3', at=pt(*s['north62']['at'], 16), color=green, r=30, text='soldier (4, 7): cover read'),
                               dict(n='4', at=pt(*s['north61']['at'], 16), color=green, r=30, text='soldier (1, 7): cover read'),
                               dict(n='5', at=pt(*s['onto61']['at'], 16), color=blue, r=26,
                                    text='move onto (1, 6) after _61 is destroyed: refused?')]))
        fence = [f for f in plan['fences'] if f['location'][1] < -1300]
        out.append(dict(out='EXP-137-a3-fences.png', title='EXP-137 a3: the fences block sight again (Patch137a)',
                        target=pt(-2545, -1440, 0), camera=[700, -1000, 1100], floor='1',
                        marks=[dict(n='1', at=pt(*s['fence']['at'], 16), color=green, r=30, text='soldier (2, 7)'),
                               dict(n='2', at=pt(*s['fenceAlien']['at'], 16), color=red, r=30, text='Sectoid (2, 2): not seen'),
                               *[dict(n=str(3 + k), at=pt(f['location'][0], f['location'][1], 40), color=orange, r=22,
                                      text=('%s: VisibilityBlockingData True' % f['actor']) if k == 0 else None)
                                 for k, f in enumerate(fence[:3])]]))
        a = plan['area']
        w = a['westLadder']
        mk = plan['mark']
        out.append(dict(out='EXP-137-a4-area-mark.png', title='EXP-137 a4, a5: area 7 sized to 190, mark B, the west ladder',
                        target=pt(a['new']['centre'][0] - 100, a['new']['centre'][1] - 100, 0), camera=[-300, -1100, 1300],
                        box=cube(a['new']['centre'], a['new']['radius']),
                        marks=[dict(n='1', at=pt(*mk['at'], 16), color=green, r=30,
                                    text='mark B (9, 22): diagonal cover, now outside the area'),
                               dict(n='2', at=pt(w['foot']['at'][0], w['foot']['at'][1], 16), color=blue, r=30,
                                    text='west ladder foot (11, 23): climb to (12, 23, 6)'),
                               dict(n='3', at=pt(a['new']['centre'][0] + a['new']['radius'], a['new']['centre'][1], 16),
                                    color=white, r=18, text='dashed: the reworked cube now (radius 190, was 350.4)')]))
        bar_ladder = next(l for l in plan['ladders'] if l['actor'] == 'XComLadder_4')
        vps = {v[0]: v for v in plan['shared']['visiblePoints']}
        vp = [vps['SquadVisiblePoint_12'], vps['SquadVisiblePoint_1']]
        out.append(dict(out='EXP-137-a6-shared.png', title='EXP-137 a6: patch_hide_randomized_objects script off',
                        target=pt(1500, 1500, 0), camera=[-600, -1300, 1500],
                        marks=[dict(n='1', at=pt(1321, 1444, 16), color=orange, r=60,
                                    text='its 26 SquadVisiblePoints stay at x 1033..1910, y 1440..1882 (not at 0, 0, -1000)'),
                               dict(n='2', at=pt(bar_ladder['foot']['at'][0], bar_ladder['foot']['at'][1], 16), color=blue, r=30,
                                    text='XComLadder_4 (the bar\'s): DrawScale3D 1.001'),
                               *[dict(n=str(3 + k), at=pt(v[1][0], v[1][1], 16), color=white, r=22,
                                      text='%s (layer %s) at (%d, %d, %d)' % (v[0], v[2], *v[1]))
                                 for k, v in enumerate(vp)]]))
    elif key == 'b':
        off = plan['offChange']['chosen'][0]
        twin = min(plan['offChange']['sameArchetype'],
                   key=lambda b: math.hypot(b['location'][0] - off['location'][0], b['location'][1] - off['location'][1]))
        out.append(dict(out='EXP-137-b1-barrel.png', title='EXP-137 b1: the change off (Patch137b)',
                        target=pt(off['location'][0], off['location'][1], 0), camera=[-500, -900, 1000],
                        marks=[dict(n='1', at=pt(off['location'][0], off['location'][1], 70), color=red,
                                    text='%s: its destruction events as Firaxis made them' % off['actor']),
                               dict(n='2', at=pt(twin['location'][0], twin['location'][1], 70), color=white, r=30,
                                    text='%s: the same barrels, no change takes them (control)' % twin['actor'])]))
        posts = [x for x in plan['posts'] if x['taken']]
        out.append(dict(out='EXP-137-b2-posts.png', title='EXP-137 b2: SetCover_1 and _2 still run (areas 2 and 1)',
                        target=pt(0, 0, 0), camera=[0, -2600, 3800],
                        marks=[dict(n=str(1 + k), at=pt(x['location'][0], x['location'][1], 120), color=green, r=36,
                                    text='%s (electric post): bBlockUnitVisibility False' % x['actor'])
                               for k, x in enumerate(posts)]))
        near = lambda xy: math.hypot(xy[0] - 950, xy[1] - 900)  # noqa: E731
        lad = sorted(plan['setScale']['ends'], key=lambda l: near(l['foot']['at']))[:2]
        st = sorted([x for x in plan['stacks']['actors'] if x['archetype'].startswith('ARC_BoxStack')],
                    key=lambda x: near(x['location']))[:3]
        z3 = round(plan['setScale']['value'][2], 4)
        out.append(dict(out='EXP-137-b3-ladders-stacks.png', title='EXP-137 b3, b4: vehicle ladders and box stacks',
                        target=pt(950, 900, 0), camera=[-400, -1300, 1400],
                        marks=[*[dict(n=str(1 + k), at=pt(l['foot']['at'][0], l['foot']['at'][1], 60), color=blue, r=28,
                                      text='%s (vehicle ladder): DrawScale3D (1, 1, %s)' % (l['actor'], z3))
                                 for k, l in enumerate(lad)],
                               *[dict(n=str(3 + k), at=pt(x['location'][0], x['location'][1], 80), color=orange, r=26,
                                      text='%s (%s): the box stacks\' change ran' % (x['actor'], x['archetype']))
                                 for k, x in enumerate(st)]]))
    else:
        b = plan['block']
        box = b['box']
        mid = [(box[0] + box[1]) / 2, (box[2] + box[3]) / 2]
        marks = [dict(n='1', at=pt(mid[0], box[2] - 70, 16), color=red, r=30,
                      text='XComLevelActor_2 deleted: the dashed 2 x 4 block over the flipped sedan')]
        for k, t in enumerate(plan['tiles']['open']):
            marks.append(dict(n='o%d' % (k + 1), at=pt(t['at'][0], t['at'][1], 16), color=orange, r=22,
                              text='o: (33..34, 7..8), the 4 tiles only the block filled (storey 1)' if k == 0 else None))
        for k, t in enumerate(plan['tiles']['filled']):
            marks.append(dict(n='f%d' % (k + 1), at=pt(t['at'][0], t['at'][1], 16), color=green, r=22,
                              text='f: (31..32, 7..8), the 4 tiles the map fills itself (storeys 0 and 1)' if k == 0 else None))
        out.append(dict(out='EXP-137-c1-sedan.png', title='EXP-137 c1: the sedan\'s block deleted (%s)' % PROJECTS['c']['ship'],
                        target=pt(mid[0], mid[1], 0), camera=[0, -900, 1100], floor='1',
                        box=square((box[0], box[2]), (box[1], box[3]), 20), marks=marks))
        picks = [n for n in plan['neighbours'] if n.get('soldier')]
        out.append(dict(out='EXP-137-c1-soldiers.png', title='EXP-137 c1: the soldiers\' tiles round the sedan',
                        target=pt(mid[0], mid[1], 0), camera=[0, -700, 1200], floor='1',
                        box=square((box[0], box[2]), (box[1], box[3]), 20),
                        marks=[dict(n=n['soldier'], at=pt(n['at'][0], n['at'][1], 16),
                                    color=orange if n['half'] == 'open' else green, r=22,
                                    text='soldier (%d, %d), storey %d: beside the %s half' % (
                                        n['column'][0], n['column'][1], n['floors'][0]['storey'],
                                        'open' if n['half'] == 'open' else 'filled'))
                               for n in picks]))
    for s in out:
        for m_ in s['marks']:
            if m_.get('text') is None:
                m_.pop('text', None)
    # (c's header on its one mission, the data recovery)
    return dict(map=plan['map'], project=PROJECTS[key]['id'], shots=out,
                **({'mission': str(POLICE_RECORD)} if key == 'c' else {}))


# ------------------------------------------------------------------ the run
def earlier(path):
    """A JSON file this script wrote before, or {} (none, or unreadable)."""
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def main():
    run = Setup()
    out = run.out
    store_dir = Path(run.option('--projects') or out / 'projects')
    builds_dir = Path(run.option('--builds') or out / 'builds')
    makers = dict(a=plan_bar, b=plan_yard, c=plan_police)
    plans = {k: makers[k](run) for k in run.only}
    print('[exp137] built from %s' % run.game)
    out.mkdir(parents=True, exist_ok=True)
    # (a run of some projects keeps the others' entries)
    kept = earlier(out / 'plan.json')
    kept.update({k: p['plan'] for k, p in plans.items()})
    (out / 'plan.json').write_text(json.dumps(kept, indent=1) + '\n', encoding='utf-8', newline='\n')
    for k, p in plans.items():
        (out / ('EXP-137-shots-%s.json' % k)).write_text(json.dumps(shots(p), indent=1) + '\n', encoding='utf-8', newline='\n')
    store_dir.mkdir(parents=True, exist_ok=True)
    store = projects.ProjectStore(store_dir)
    results = dict(plan=str(out / 'plan.json'), projects={})
    for k, p in plans.items():
        info = PROJECTS[k]
        doc = run.document(info['id'], 'EXP-137 %s' % info['ship'], info['map'], p['sha'], p['scene'], info['ship'],
                           view=p['view'], **p['doc'])
        try:
            revision = store.load(info['id']).get('revision', 0)
        except projects.ProjectError:
            revision = 0
        store.save(info['id'], {x: v for x, v in doc.items() if x not in ('revision', 'savedAt')}, revision)
        doc = store.load(info['id'])
        c, spec, report = run.compiled(doc, p['scene'])
        _, native = compiler.native_split(spec)
        notes = {n['code'] for n in report['notes']}
        result = dict(ship=info['ship'], project=str(store.path(info['id'])), revision=doc['revision'], ok=report['ok'],
                      errors=[(e['code'], e['message']) for e in report['errors']],
                      warnings=[(w['code'], w['message']) for w in report['warnings']],
                      unexpected=[w['code'] for w in report['warnings'] if w['code'] not in p['expect']['warnings']],
                      notesMissing=sorted(p['expect']['notes'] - notes),
                      notes=[(n['code'], n['message']) for n in report['notes']],
                      patches=report.get('patches'),
                      native={x: native.get(x) for x in ('streamHides', 'streamAreas', 'streamScripts', 'dropStreams')
                              if native.get(x)})
        results['projects'][k] = result
        print('[exp137 %s] compile %s: %d errors, %d warnings (%d unexpected), %d notes%s' % (
            k, 'ok' if report['ok'] else 'FAILED', len(result['errors']), len(result['warnings']), len(result['unexpected']),
            len(result['notes']), (', missing notes %s' % result['notesMissing']) if result['notesMissing'] else ''))
        for code, message in result['errors'] + result['warnings'] + result['notes']:
            print('   ', code, message[:260])
        if not report['ok'] or run.compile_only:
            continue
        inputs = build.BuildInputs(store.path(info['id']), run.cache, builds_dir, run.game, None, quick=True,
                                   projects=store_dir)
        try:
            m = build.Build(inputs).run()
        except build.BuildError as error:
            print('[exp137 %s] build failed: %s' % (k, error))
            result['buildError'] = str(error)
            continue
        folder = builds_dir / m['variant']
        result.update(package=str(folder), buildId=m['buildId'], checks=checks(run, p, folder, m),
                      manifest={x: m.get(x) for x in ('variant', 'replaceStreams', 'dropStreams', 'streamCopies', 'intros',
                                                       'diagonalCover', 'quick')})
        print('[exp137 %s] built %s; checks: %s' % (k, folder, ', '.join(
            '%s %s' % (n, 'ok' if x.get('ok') else 'FAILED') for n, x in result['checks'].items() if isinstance(x, dict) and 'ok' in x)))
    written = dict(results, projects=dict(earlier(out / 'result.json').get('projects') or {}, **results['projects']))
    (out / 'result.json').write_text(json.dumps(written, indent=1, default=list) + '\n', encoding='utf-8', newline='\n')
    bad = [(k, n) for k, r in results['projects'].items() for n, x in (r.get('checks') or {}).items()
           if isinstance(x, dict) and 'ok' in x and not x['ok']]
    bad += [(k, 'compile') for k, r in results['projects'].items() if not r['ok'] or r['unexpected'] or r['notesMissing']]
    bad += [(k, 'build') for k, r in results['projects'].items() if r.get('buildError')]
    print('[exp137] %s; written %s' % ('every check passed' if not bad else 'FAILED: %s' % bad, out / 'result.json'))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
