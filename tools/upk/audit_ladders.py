"""A research tool (not shipped): every ladder of the game's maps, the invisible ladder plan's census (its stage L0).
The Build's rule for a sized ladder's climb (native_copy.ladder_loops, F-325) and the invisible ladder's recipe stand
on what it counts.

  python -B tools/upk/audit_ladders.py [--game <install>] [--out <file.json>] [--jobs N] [--maps <name> ...]
                                       [--no-climb | --no-climb-on <name> ...] [--memory-cap <GB>]

The packages are the install's donor maps (library.donors: the base maps and streams its maps list names, cooked by
Firaxis), or those --maps names. A ladder is an XComLadder actor of a package's persistent level. Of each:
- type: its eType, Ladder where it saves none (the enum's first value, the class default); its LoopAnimations (none
  saved: 0) and where it is saved (on the actor, on its archetype, or nowhere);
- its mesh (its StaticMeshComponent's StaticMesh), the mesh's bounds (the export's seven floats) and its height
  (ladders.height: the game's GetHeight); loopsHeight, the height its loops play, (loops + 3) x 64 (native_copy's
  nominal height);
- the loop rule, checked on every one: LoopAnimations = nominal height / 64 - 3, never under 0. The nominal height is
  the number the mesh's name carries (LadderMetalA_448, DrainPipeA_128, BulletTrainLadder192), else its height's whole
  storeys. The height alone can't always say: a mesh stands up to about 74 units over its nominal height (its rails
  over a parapet), so BulletTrainLadder192 stands 265 tall;
- its scale: the actor's DrawScale and DrawScale3D and its mesh component's Scale and Scale3D (each None when nothing
  saves it: 1), and the component's Translation and Rotation;
- its flags, as the actor or its archetype saves them (None: the class default): ACTOR_FLAGS and COMPONENT_FLAGS,
  and its VisibilityBlockingData's values;
- its archetype, the names of the properties it saves itself (in their order) and those its archetype saves, its
  children's classes, and whether a floor component is its own child or its archetype's;
- where its point (its Location) stands in its foot tile, the tile of the climb's foot point (ladders.points): along
  its facing and across it, from the tile's middle, counted from the game's corner (scene_metadata.game_grid's
  `tiles`, compiler_tables.tile_corner) and from the editor's grid (`origin`, a unit over it, where the maps' own
  pieces stand on whole tiles); and how far its yaw is from the nearest quarter turn, in rotator units;
- its climb and the get-off the game picks for it (`climb`; --no-climb leaves it out). The map's own tile data
  (tools/bake/tile_links.Map) gives the foot tile and the linked top tile as the rebuild links them (the top point's
  tile, or the one under it, each with floor), so n = the storeys between them. The get-off is the native
  DoClimbOverCheck's (research/native/ladder-links.md, "The climb itself"): a level zero-extent line 32 over the top
  floor, against the world-geometry pieces but ladders (tools/bake/tile_world.World, kind 'engine'), going up 64 along
  the facing from the foot point, going down 64 back from the top point. A hit picks StopB, whose rise is 32 rather
  than 96, so the climb lands with LoopAnimations = n - 3 without a hit and n - 2 with one. The prediction goes by
  the up line; the down line's and either line's predictions are kept beside it, to see which fits. The top floor is
  the linked top tile's floor record, else the tile's bottom + 16. A lift (AirLift) has get-offs of its own and no
  choice (ChooseAnims): it is predicted n - 3 and counted apart. Only the pieces whose world box comes within NEAR_TOP
  of a ladder's top point are read (both lines lie within about 100 of it): a whole map's pieces took one worker past
  48 GB. A backdrop piece (a box wider than BACKDROP in x or y: sky domes, ground planes, background mountains) is
  left out and counted (climbBackdrop): its box would fill World's 128-unit index with millions of cells, and no map
  is that wide.

Writes the records and a summary as JSON to --out and prints the summary: counts by type and by map, how many follow
the loop rule (and which do not), how many stand within NEAR_MIDDLE units of their foot tile's middle along the
facing, how many within NEAR_QUARTER rotator units of a quarter turn, and the get-off check (how many climb, how
many the up line's prediction fits, the misfits, how often the two lines disagree). No folder of this computer is written: the
install is named by its kind, each package by its file name.
"""
import argparse
from collections import Counter, defaultdict
import json
import math
import multiprocessing
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import paths  # noqa: E402
paths.use('upk', 'viewer')
import ladders  # noqa: E402

LEVEL = 'TheWorld.PersistentLevel.'
TYPES = {'eLadderType_Ladder': 'Ladder', 'eLadderType_Pipe': 'Pipe', 'eLadderType_AirLift': 'AirLift'}
DEFAULT_TYPE = 'Ladder'         # eLadderType_Ladder, the enum's first value: what a ladder saving no eType is
STOREY = 64                     # a half loop of the climb (XGAction_ClimbLadder)
TILE = 96
QUARTER, TURN = 16384, 65536    # rotator units
NEAR_MIDDLE = 2.0               # units: a point this near its foot tile's middle along its facing counts as there
NEAR_QUARTER = 8                # rotator units: a yaw this near a quarter turn counts as at one
ACTOR_FLAGS = ('bHidden', 'bIgnoreForCover', 'bCanClimbOver', 'bCanClimbOnto', 'bIsValidDestination',
               'bCollideActors', 'bBlockActors', 'bCollideWorld', 'bPathColliding')
COMPONENT_FLAGS = ('HiddenGame', 'CollideActors', 'BlockActors', 'BlockZeroExtent', 'BlockNonZeroExtent',
                   'BlockRigidBody')
NAMED = re.compile(r'(?<!\d)(\d{3})(?!\d)')
FLOOR = 0x2000                  # a tile's static flag: it has floor (tile_links.FLOOR)
OVER_FLOOR, REACH = 32.0, 64.0  # DoClimbOverCheck's line: its height over the top floor, its length
FLOOR_LIFT = 16.0               # a top tile with no floor record: its floor taken this far over the tile's bottom
FITS = ('up', 'down', 'either')
NEAR_TOP = 600.0                # units: the check reads only the pieces whose world box comes this near a ladder's top
BACKDROP = 16384.0              # units: a piece whose box is wider than this in x or y is a backdrop, never read
MEMORY_CAP = 4                  # GB a worker may use (--memory-cap): a map past it is listed, its climbs left out


# ---------------------------------------------------------------- the rules (pure)
def ladder_type(saved):
    """The type a ladder's saved eType gives: Ladder, Pipe or AirLift (DEFAULT_TYPE when it saves none); a value
    of no known name is given as saved."""
    return DEFAULT_TYPE if saved is None else TYPES.get(saved, saved)


def named_height(mesh):
    """The nominal height a mesh's name carries: its last number of three digits that is a whole number of storeys
    from 128 up (LadderMetalB_320Long 320, BulletTrainLadder192 192), or None (APCLadder, fishMarketLaddder)."""
    if not mesh:
        return None
    found = [int(n) for n in NAMED.findall(mesh.rsplit('.', 1)[-1])]
    found = [n for n in found if n >= 2 * STOREY and n % STOREY == 0]
    return found[-1] if found else None


def nominal_height(mesh, height):
    """(the ladder's nominal height, 'name' or 'height'): its mesh's named height, else its height's whole storeys;
    (None, None) with neither."""
    named = named_height(mesh)
    if named is not None:
        return named, 'name'
    if height is None:
        return None, None
    return STOREY * int(math.floor(height / STOREY)), 'height'


def rule_loops(nominal):
    """The LoopAnimations the rule gives a nominal height: nominal / 64 - 3, never under 0."""
    return max(0, int(nominal) // STOREY - 3)


def loop_rule(loops, mesh, height):
    """The loop rule on one ladder: dict(nominal, by, expected, holds, over (its height over the nominal height));
    None for the values it can't have (no mesh and no height)."""
    nominal, by = nominal_height(mesh, height)
    if nominal is None:
        return dict(nominal=None, by=None, expected=None, holds=None, over=None)
    expected = rule_loops(nominal)
    return dict(nominal=nominal, by=by, expected=expected, holds=int(loops) == expected,
                over=None if height is None else round(height - nominal, 2))


def facing(rotation):
    """The unit vector (x, y) a yaw faces (pitch and roll are 0 on every ladder)."""
    yaw = int(rotation[1]) * 2 * math.pi / TURN
    return math.cos(yaw), math.sin(yaw)


def tile_place(location, rotation, corner):
    """Where a ladder's point stands in its foot tile (the tile of the climb's foot point, ladders.points) on the
    grid whose corner is `corner` [x, y, z]: dict(footTile, along (its facing's share of the point's offset from the
    tile's middle), across (the share at a quarter turn to its left)); None without a corner."""
    if not corner:
        return None
    _, foot = ladders.points(location, rotation, 0.0)
    tile = ladders.tile_of(foot, corner)
    dx = location[0] - (corner[0] + TILE * tile[0] + TILE / 2)
    dy = location[1] - (corner[1] + TILE * tile[1] + TILE / 2)
    fx, fy = facing(rotation)
    return dict(footTile=list(tile), along=round(dx * fx + dy * fy, 2) + 0.0, across=round(-dx * fy + dy * fx, 2) + 0.0)


def yaw_off(rotation):
    """How far a yaw is from the nearest quarter turn, in rotator units, signed (-8192 to 8192)."""
    yaw = int(rotation[1]) % TURN
    off = yaw % QUARTER
    return off - QUARTER if off > QUARTER // 2 else off


def scaled(value):
    """Whether a saved scale (a number or a vector; None for none saved) is other than 1."""
    if value is None:
        return False
    values = value if isinstance(value, (list, tuple)) else [value]
    return any(abs(float(v) - 1) > 1e-6 for v in values)


# ---------------------------------------------------------------- the climb's get-off (pure, on a map given)
def linked_tiles(m, top, foot):
    """(foot tile, linked top tile) of a climb from `foot` to `top` (ladders.points) on map `m` (tile_links.Map, or
    one with its at, raw_flag and dims), as the rebuild links them (tile_links.Predictor.ladders): the top point's tile
    when it has floor, else the one under it; the foot point's tile when it has floor. Either is None when it has
    none."""
    nz = m.dims[2]
    top_tile = m.at(top)
    if not (-1 < top_tile[2] < nz and m.raw_flag(top_tile) & FLOOR):
        top_tile = (top_tile[0], top_tile[1], top_tile[2] - 1)
        if not (0 < top_tile[2] < nz and m.raw_flag(top_tile) & FLOOR):
            top_tile = None
    foot_tile = m.at(foot)
    if not (-1 < foot_tile[2] < nz and m.raw_flag(foot_tile) & FLOOR):
        foot_tile = None
    return foot_tile, top_tile


def top_floor_z(m, tile):
    """(the top floor's height, whether the tile saves a floor record): the record's (read where the store read
    wraps to, as the rebuild writes it), else the tile's bottom + FLOOR_LIFT."""
    z = m.floor_z(m.wrapped(tile))
    if z is None:
        return m.corner[2] + 64.0 * tile[2] + FLOOR_LIFT, False
    return float(z), True


def check_lines(location, rotation, height, floor_z):
    """DoClimbOverCheck's two lines for a ladder whose top floor stands at `floor_z`: ((start, end) going up, (start,
    end) going down), each level, OVER_FLOOR over the floor and REACH long: up from the foot point toward the top
    point (-16 to +48 along the facing from the ladder's place), down from the top point back (+76 to +12)."""
    top, foot = ladders.points(location, rotation, height)
    fx, fy = facing(rotation)
    z = floor_z + OVER_FLOOR
    up = ((foot[0], foot[1], z), (foot[0] + REACH * fx, foot[1] + REACH * fy, z))
    down = ((top[0], top[1], z), (top[0] - REACH * fx, top[1] - REACH * fy, z))
    return up, down


def box_near(lo, hi, point, radius):
    """Whether the box lo..hi comes within `radius` of `point` (3D)."""
    return sum(max(lo[k] - point[k], 0.0, point[k] - hi[k]) ** 2 for k in range(3)) <= radius * radius


def predicted_loops(n, hit):
    """The LoopAnimations a climb of `n` storeys lands with: n - 3, one more when the get-off is StopB (`hit`),
    never under 0."""
    return max(0, n - 3 + (1 if hit else 0))


def climb_record(m, trace, location, rotation, height, loops, lift=False):
    """A ladder's climb and get-off: dict(climbs, footTile, topTile) and, when it climbs, n, topFloorZ, topFloorSaved,
    up and down (the name of the piece each line meets first, or None), getOff ('StopB' when the up line meets a
    piece, else 'StopA'; 'lift' for a `lift`, whose get-off has no such choice), predicted (n - 3, one more for StopB),
    matches (against `loops`), fits ({up, down, either: whether n - 3, one more when that line meets a piece, is
    `loops`}). `trace(start, end)` gives the name of the first world-geometry piece but a ladder that a zero-extent
    line meets, or None."""
    top, foot = ladders.points(location, rotation, height)
    foot_tile, top_tile = linked_tiles(m, top, foot)
    out = dict(climbs=foot_tile is not None and top_tile is not None,
               footTile=foot_tile and list(foot_tile), topTile=top_tile and list(top_tile))
    if not out['climbs']:
        return out
    n = top_tile[2] - foot_tile[2]
    z, saved = top_floor_z(m, top_tile)
    up_line, down_line = check_lines(location, rotation, height, z)
    up, down = trace(*up_line), trace(*down_line)
    by = dict(up=predicted_loops(n, up), down=predicted_loops(n, down), either=predicted_loops(n, up or down))
    predicted = predicted_loops(n, False) if lift else by['up']
    out.update(n=n, topFloorZ=round(z, 2), topFloorSaved=saved, up=up, down=down,
               getOff='lift' if lift else 'StopB' if up else 'StopA', predicted=predicted, matches=predicted == loops,
               fits={k: v == loops for k, v in by.items()})
    return out


def climb_summary(records):
    """The get-off check over `records` ([(map, ladder record)]): dict(checked, climbs, noClimb, matches,
    mismatches ([[map, actor, type, n, saved loops, up hit, down hit, top floor z]]), notChecked (ladders with no
    climb record: no mesh, no tile data, or the map left out), lifts (dict(climbs, matches): the AirLift ladders,
    predicted n - 3), and over the others (ladders and pipes, whose get-off the lines pick): ladders, disagree (those
    whose two lines disagree), fits ({up, down, either: how many that line's rule fits}), stopB (how many the up line
    gives StopB), stopBMatch (of those, how many match)."""
    rows = [(name, r, r['climb']) for name, r in records if r.get('climb')]
    climbs = [(name, r, c) for name, r, c in rows if c['climbs']]
    lifts = [x for x in climbs if x[1]['type'] == 'AirLift']
    others = [x for x in climbs if x[1]['type'] != 'AirLift']
    return dict(checked=len(rows), noClimb=len(rows) - len(climbs), climbs=len(climbs),
                matches=sum(1 for _, _, c in climbs if c['matches']),
                mismatches=[[name, r['actor'], r['type'], c['n'], r['loops'], c['up'], c['down'], c['topFloorZ']]
                            for name, r, c in climbs if not c['matches']],
                notChecked=len(records) - len(rows),
                lifts=dict(climbs=len(lifts), matches=sum(1 for _, _, c in lifts if c['matches'])),
                ladders=len(others), disagree=sum(1 for _, _, c in others if bool(c['up']) != bool(c['down'])),
                fits={k: sum(1 for _, _, c in others if c['fits'][k]) for k in FITS},
                stopB=sum(1 for _, _, c in others if c['up']),
                stopBMatch=sum(1 for _, _, c in others if c['up'] and c['matches']))


# ---------------------------------------------------------------- the summary (pure)
def span(values):
    values = [v for v in values if v is not None]
    return [min(values), max(values)] if values else None


def summarise(maps):
    """The summary of `maps` ([dict(map, role, file, ladders | error)]): packages, ladders, byType ({type: dict(ladders,
    maps)}), byMap ({map: {type: ladders}}), rule (dict(holds, breaks: [[map, actor, mesh, loops, expected]], byName,
    byHeight, over: [min, max] for nominal heights of 192 and up)), place and gridPlace (dict(read, nearMiddle,
    nearMiddleAcross, along: [min, max] of the rest, noGrid)), yaw (dict(atQuarter, nearQuarter, maxOff, tilted:
    ladders with a pitch or roll)), hidden, scaled (dict(actor, component)), loopsSaved ({where: ladders}), floor
    ({where: ladders}), visibility ({VisibilityBlockingData's values: ladders}), flags ({flag: {value: ladders}}),
    climb (climb_summary), errors."""
    records = [(m['map'], r) for m in maps for r in m.get('ladders') or []]
    by_type, by_map = defaultdict(lambda: dict(ladders=0, maps=set())), defaultdict(Counter)
    breaks, over = [], []
    for name, r in records:
        by_type[r['type']]['ladders'] += 1
        by_type[r['type']]['maps'].add(name)
        by_map[name][r['type']] += 1
        rule = r['rule']
        if rule['holds'] is False:
            breaks.append([name, r['actor'], r['mesh'], r['loops'], rule['expected']])
        if rule['nominal'] is not None and rule['nominal'] >= 3 * STOREY and rule['over'] is not None:
            over.append(rule['over'])

    def places(key):
        got = [r[key] for _, r in records if r.get(key)]
        near = [p for p in got if abs(p['along']) <= NEAR_MIDDLE]
        return dict(read=len(got), nearMiddle=len(near),
                    nearMiddleAcross=sum(1 for p in got if abs(p['across']) <= NEAR_MIDDLE),
                    along=span([p['along'] for p in got if abs(p['along']) > NEAR_MIDDLE]),
                    noGrid=len(records) - len(got))

    flags = defaultdict(Counter)
    for _, r in records:
        for part in ('actorFlags', 'componentFlags'):
            for k, v in r[part].items():
                flags[k][json.dumps(v)] += 1
    rules = [r['rule'] for _, r in records]
    return dict(
        packages=len(maps), packagesWithLadders=sum(1 for m in maps if m.get('ladders')), ladders=len(records),
        byType={t: dict(ladders=v['ladders'], maps=len(v['maps']))
                for t, v in sorted(by_type.items(), key=lambda kv: -kv[1]['ladders'])},
        byMap={name: dict(sorted(c.items())) for name, c in sorted(by_map.items(), key=lambda kv: kv[0].casefold())},
        rule=dict(holds=sum(1 for x in rules if x['holds']), breaks=breaks,
                  byName=sum(1 for x in rules if x['by'] == 'name'), byHeight=sum(1 for x in rules if x['by'] == 'height'),
                  over=span(over)),
        place=places('place'), gridPlace=places('gridPlace'),
        yaw=dict(atQuarter=sum(1 for _, r in records if r['yawOff'] == 0),
                 nearQuarter=sum(1 for _, r in records if abs(r['yawOff']) <= NEAR_QUARTER),
                 maxOff=max((abs(r['yawOff']) for _, r in records), default=None),
                 tilted=sum(1 for _, r in records if r['rotation'][0] or r['rotation'][2])),
        hidden=sum(1 for _, r in records if r['actorFlags'].get('bHidden')),
        scaled=dict(actor=sum(1 for _, r in records if scaled(r['drawScale']) or scaled(r['drawScale3D'])),
                    component=sum(1 for _, r in records if scaled(r['meshScale']) or scaled(r['meshScale3D']))),
        loopsSaved=dict(Counter(str(r['loopsSaved']) for _, r in records)),
        typeSaved=dict(Counter(str(r['typeSaved']) for _, r in records)),
        floor=dict(Counter(str(r['floor']) for _, r in records)),
        visibility=dict(Counter(json.dumps(r['visibility'], sort_keys=True) for _, r in records)),
        flags={k: dict(v) for k, v in sorted(flags.items())},
        climb=climb_summary(records),
        backdrops={m['map']: len(m['climbBackdrop']) for m in maps if m.get('climbBackdrop')},
        errors=[[m['map'], m['error']] for m in maps if m.get('error')]
        + [[m['map'], 'climb: ' + m['climbError']] for m in maps if m.get('climbError')])


def report(summary):
    """The summary as text (main prints it)."""
    s = summary
    lines = ['Ladders of the game\'s maps (tools/upk/audit_ladders.py)', '',
             '%d packages read, %d with ladders; %d ladders.' % (s['packages'], s['packagesWithLadders'], s['ladders'])]
    lines.append('By type: ' + ', '.join('%s %d on %d maps' % (t, v['ladders'], v['maps'])
                                         for t, v in s['byType'].items()))
    rule = s['rule']
    lines.append('Loop rule (LoopAnimations = nominal height / 64 - 3): %d of %d hold (nominal height by the mesh\'s '
                 'name %d, by the height %d); the mesh stands %s units over a nominal height of 192 or more.' % (
                     rule['holds'], s['ladders'], rule['byName'], rule['byHeight'],
                     ' to '.join('%g' % v for v in rule['over'] or [])))
    for b in rule['breaks']:
        lines.append('  breaks it: %s %s (%s): %s loops, the rule %s' % tuple(b))
    for key, what in (('place', "the game's tile middle"), ('gridPlace', "the editor's grid's tile middle")):
        p = s[key]
        rest = ('; the rest %s units off along it' % ' to '.join('%g' % v for v in p['along'])) if p['along'] else ''
        lines.append('Point within %g units of %s along the facing: %d of %d (across it: %d)%s%s.' % (
            NEAR_MIDDLE, what, p['nearMiddle'], p['read'], p['nearMiddleAcross'], rest,
            '; %d with no grid' % p['noGrid'] if p['noGrid'] else ''))
    y = s['yaw']
    lines.append('Yaw: %d at a quarter turn, %d within %d rotator units of one (the most off: %s); %d tilted.' % (
        y['atQuarter'], y['nearQuarter'], NEAR_QUARTER, y['maxOff'], y['tilted']))
    lines.append('Hidden: %d. Scaled: %d by the actor, %d by the mesh component. LoopAnimations saved: %s. eType saved: '
                 '%s. Floor component: %s.' % (
                     s['hidden'], s['scaled']['actor'], s['scaled']['component'],
                     ', '.join('%s %d' % kv for kv in sorted(s['loopsSaved'].items())),
                     ', '.join('%s %d' % kv for kv in sorted(s['typeSaved'].items())),
                     ', '.join('%s %d' % kv for kv in sorted(s['floor'].items()))))
    c = s['climb']
    if c['checked']:
        lines.append('Get-off (LoopAnimations = n - 3, + 1 when the up line meets a piece; a lift n - 3): %d of %d checked '
                     'ladders climb, %d match their saved loops. Ladders and pipes: %d, the up line\'s rule fits %d, the '
                     'down line\'s %d, either line\'s %d; the lines disagree on %d; StopB on %d, %d of them matching. '
                     'Lifts: %d, %d match. Not checked: %d.' % (
                         c['climbs'], c['checked'], c['matches'], c['ladders'], c['fits']['up'], c['fits']['down'],
                         c['fits']['either'], c['disagree'], c['stopB'], c['stopBMatch'], c['lifts']['climbs'],
                         c['lifts']['matches'], c['notChecked']))
        for row in c['mismatches']:
            lines.append('  mismatch: %s %s (%s): n %s, saved %s loops, up %s, down %s, top floor %s' % tuple(row))
        if s.get('backdrops'):
            lines.append('  backdrop pieces left out (wider than %g): %d on %d maps' % (
                BACKDROP, sum(s['backdrops'].values()), len(s['backdrops'])))
    lines += ['', 'By map:']
    lines += ['  %s: %s' % (name, ', '.join('%s %d' % kv for kv in c.items())) for name, c in s['byMap'].items()]
    if s['errors']:
        lines += ['', 'Not read: ' + '; '.join('%s (%s)' % tuple(e) for e in s['errors'])]
    return '\n'.join(lines) + '\n'


SHORT_LIST = re.compile(r'\[\s+([^\[\]{}]*?)\s+\]')


def dump(result):
    """The result as JSON text: its head laid out (a list of plain values on one line), each package's own fields on
    a line, and each of its ladders on one."""
    head = json.dumps(dict(result, maps='@maps@'), indent=1)
    head = SHORT_LIST.sub(lambda m: json.dumps(json.loads('[%s]' % m.group(1))), head)
    parts = []
    for m in result['maps']:
        own = json.dumps({k: v for k, v in m.items() if k != 'ladders'})[:-1] + ', "ladders": '
        rows = [json.dumps(r) for r in m.get('ladders') or []]
        parts.append('  ' + own + ('[\n%s\n  ]}' % ',\n'.join('   ' + r for r in rows) if rows else '[]}'))
    return head.replace('"@maps@"', '[\n%s\n ]' % ',\n'.join(parts), 1) + '\n'


# ---------------------------------------------------------------- the packages
def saved_where(p, index, key):
    """'actor' when the export saves `key` itself, 'archetype' when an archetype of it in the package does, else
    None."""
    if p.own(index, key) is not None:
        return 'actor'
    return 'archetype' if p.effective(index, key) is not None else None


def name_or_none(p, ref):
    return p.name(ref) if ref else None


def struct_values(p, raw):
    """A saved struct's tagged values ({name: value}), or None for none saved."""
    from package import Reader
    return None if raw is None else {k: v['value'] for (k, _), v in p.tagged(Reader(raw)).items()}


def mesh_component(p, actor):
    """The ladder's StaticMeshComponent: the one its StaticMeshComponent property names (its own or its archetype's
    where that is its child), else its first such child; None without one."""
    kids = [c for c in p.children.get(actor, []) if p.cls(c) == 'StaticMeshComponent']
    ref = p.effective(actor, 'StaticMeshComponent', 0) or 0
    return ref if ref in kids else (kids[0] if kids else None)


def engine_trace(world):
    """climb_record's trace on a tile_world.World: the name of the first piece but a ladder that a zero-extent
    engine line meets, or None."""
    def trace(start, end):
        hit = world.trace(start, end, kind='engine', skip=lambda piece: piece.cls == 'XComLadder')
        return hit['piece'].name.rsplit('.', 1)[-1] if hit else None
    return trace


def ladder_record(p, actor, grid):
    """What the census keeps of the ladder `actor` (an export of package `p`'s persistent level); `grid` is the map's
    scene_metadata.game_grid, or None. Its `climb` is None here: survey adds it."""
    location = [float(v) for v in p.effective(actor, 'Location', [0.0, 0.0, 0.0])]
    rotation = [int(v) for v in p.effective(actor, 'Rotation', [0, 0, 0])]
    saved = p.effective(actor, 'eType')
    loops = int(p.effective(actor, 'LoopAnimations', 0) or 0)
    arch = p.exports[actor - 1]['arch']
    rec = dict(actor=p.name(actor).rsplit('.', 1)[-1], type=ladder_type(saved), typeSaved=saved_where(p, actor, 'eType'),
               loops=loops, loopsSaved=saved_where(p, actor, 'LoopAnimations'), loopsHeight=STOREY * (loops + 3),
               location=location, rotation=rotation, archetype=name_or_none(p, arch),
               own=[k if slot == 0 else '%s[%d]' % (k, slot) for k, slot in p.properties(actor)[0]],
               archetypeOwn=[k for k, _ in p.properties(arch)[0]] if arch > 0 else None,
               children=[p.cls(c) for c in p.children.get(actor, [])],
               drawScale=p.effective(actor, 'DrawScale'), drawScale3D=p.effective(actor, 'DrawScale3D'),
               actorFlags={k: p.effective(actor, k) for k in ACTOR_FLAGS}, tag=p.effective(actor, 'Tag'),
               visibility=struct_values(p, p.effective(actor, 'VisibilityBlockingData')),
               visibilitySaved=saved_where(p, actor, 'VisibilityBlockingData'))
    if 'XComFloorComponent' in rec['children']:
        rec['floor'] = 'own'
    elif arch > 0 and any(p.cls(c) == 'XComFloorComponent' for c in p.children.get(arch, [])):
        rec['floor'] = 'archetype'
    else:
        rec['floor'] = None
    comp = mesh_component(p, actor)
    mesh = (p.effective(comp, 'StaticMesh', 0) or 0) if comp else 0
    rec.update(mesh=name_or_none(p, mesh), bounds=None, height=None,
               meshScale=p.effective(comp, 'Scale') if comp else None,
               meshScale3D=p.effective(comp, 'Scale3D') if comp else None,
               meshTranslation=p.effective(comp, 'Translation') if comp else None,
               meshRotation=p.effective(comp, 'Rotation') if comp else None,
               componentFlags={k: p.effective(comp, k) for k in COMPONENT_FLAGS} if comp else {})
    if mesh > 0 and p.cls(mesh) == 'StaticMesh':
        rec['bounds'] = [round(v, 4) for v in p.native(mesh).unpack('7f')]
        rec['height'] = round(ladders.height(rec['bounds']), 2)
    rec['rule'] = loop_rule(loops, rec['mesh'], rec['height'])
    rec['place'] = tile_place(location, rotation, grid and grid['tiles'])
    rec['gridPlace'] = tile_place(location, rotation, grid and grid['origin'])
    rec['yawOff'] = yaw_off(rotation)
    rec['climb'] = None
    return rec


def near_tops(p, tops, radius=NEAR_TOP, backdrop=BACKDROP):
    """A tile_world.World `include`: an actor with a mesh component whose world box (its mesh's bounds box moved
    with it, as World places it) comes within `radius` of one of the points `tops`, and none wider than `backdrop` in
    x or y (a backdrop's export index is put on the predicate's list `backdrops`)."""
    import lightmap_texels
    import tile_world

    def include(a):
        near = False
        stack = list(p.children.get(a, []))
        while stack:
            c = stack.pop()
            stack.extend(p.children.get(c, []))
            mi = (p.effective(c, 'StaticMesh', 0) or 0) if p.cls(c) in tile_world.MESH_COMPONENTS else 0
            if mi <= 0:
                continue
            try:
                m = lightmap_texels.world_matrix(p, c)
            except (ValueError, KeyError, IndexError):
                return True         # World counts it unreadable
            ox, oy, oz, ex, ey, ez, _ = p.native(mi).unpack('7f')
            corners = [[ox + sx * ex, oy + sy * ey, oz + sz * ez] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
            world = [[sum(m[r][k] * v[k] for k in range(3)) + m[r][3] for r in range(3)] for v in corners]
            lo = [min(v[r] for v in world) for r in range(3)]
            hi = [max(v[r] for v in world) for r in range(3)]
            if hi[0] - lo[0] > backdrop or hi[1] - lo[1] > backdrop:
                include.backdrops.append(a)
                return False
            near = near or any(box_near(lo, hi, q, radius) for q in tops)
        return near
    include.backdrops = []
    return include


def climb_context(p, tops):
    """(the map's tile_links.Map, an engine_trace of a tile_world.World of the pieces near the points `tops`) for
    climb_record."""
    paths.use('bake')
    import tile_links
    import tile_world
    include = near_tops(p, tops)
    world = tile_world.World(p, include=include)
    trace = engine_trace(world)
    trace.backdrops = include.backdrops
    return tile_links.Map(p), trace


def cap_memory(gb):
    """Hold this process to `gb` GB (Windows: a job object's process memory limit; an allocation past it raises
    MemoryError). Elsewhere, or when it can't be set, nothing; gives whether it was set."""
    if sys.platform != 'win32' or not gb:
        return False
    import ctypes
    from ctypes import wintypes

    class Basic(ctypes.Structure):
        _fields_ = [('PerProcessUserTimeLimit', ctypes.c_int64), ('PerJobUserTimeLimit', ctypes.c_int64),
                    ('LimitFlags', wintypes.DWORD), ('MinimumWorkingSetSize', ctypes.c_size_t),
                    ('MaximumWorkingSetSize', ctypes.c_size_t), ('ActiveProcessLimit', wintypes.DWORD),
                    ('Affinity', ctypes.c_size_t), ('PriorityClass', wintypes.DWORD),
                    ('SchedulingClass', wintypes.DWORD)]

    class Counters(ctypes.Structure):
        _fields_ = [(k, ctypes.c_uint64) for k in ('ReadOps', 'WriteOps', 'OtherOps', 'ReadBytes', 'WriteBytes',
                                                   'OtherBytes')]

    class Extended(ctypes.Structure):
        _fields_ = [('BasicLimitInformation', Basic), ('IoInfo', Counters), ('ProcessMemoryLimit', ctypes.c_size_t),
                    ('JobMemoryLimit', ctypes.c_size_t), ('PeakProcessMemoryUsed', ctypes.c_size_t),
                    ('PeakJobMemoryUsed', ctypes.c_size_t)]

    k32 = ctypes.WinDLL('kernel32', use_last_error=True)
    k32.CreateJobObjectW.restype = wintypes.HANDLE
    k32.GetCurrentProcess.restype = wintypes.HANDLE
    job = k32.CreateJobObjectW(None, None)
    info = Extended()
    info.BasicLimitInformation.LimitFlags = 0x100            # JOB_OBJECT_LIMIT_PROCESS_MEMORY
    info.ProcessMemoryLimit = int(gb * (1 << 30))
    ok = job and k32.SetInformationJobObject(wintypes.HANDLE(job), 9, ctypes.byref(info), ctypes.sizeof(info))
    return bool(ok and k32.AssignProcessToJobObject(wintypes.HANDLE(job), wintypes.HANDLE(k32.GetCurrentProcess())))


def survey(job):
    """One package's ladders: dict(map, role, file, ladders), or with `error` when it can't be read, and with
    `climbError` when its tile data or pieces can't be read for the get-off check. `job`: (map, role, package path)
    and, optionally, whether to check the climbs (default yes)."""
    name, role, path = job[:3]
    with_climb = job[3] if len(job) > 3 else True
    from package import Package
    import scene_metadata
    out = dict(map=name, role=role, file=Path(path).name)
    try:
        p = Package(Path(path))
        actors = [i for i, full in enumerate(p.paths, 1)
                  if full.startswith(LEVEL) and full.count('.') == 2 and p.cls(i) == 'XComLadder']
        grid = scene_metadata.game_grid(p) if actors else None
        if grid:
            grid.pop('notes', None)
        out['grid'] = grid and dict(tiles=grid['tiles'], origin=grid['origin'])
        out['ladders'] = [ladder_record(p, i, grid) for i in actors]
        if with_climb:
            add_climbs(p, out)
    except (OSError, ValueError, IndexError, KeyError, MemoryError) as error:
        # (the file's name only: the census is committed, and no folder of one computer goes into it)
        out.update(error='%s: %s' % (type(error).__name__, str(error).replace(str(Path(path)), Path(path).name)
                                     .replace(str(path), Path(path).name)), ladders=[])
    return out


def add_climbs(p, out):
    """Each of `out`'s ladders with a height given its climb (climb_record), on a World of the pieces near their top
    points, and `out['climbBackdrop']` the backdrop pieces left out (near_tops); `out['climbError']` instead when the
    map's tile data or pieces can't be read, or the worker's memory cap is met (the climbs are then left as None)."""
    rows = [r for r in out['ladders'] if r['height'] is not None]
    if not rows:
        return
    tops = [ladders.points(r['location'], r['rotation'], r['height'])[0] for r in rows]
    try:
        m, trace = climb_context(p, tops)
        climbs = [climb_record(m, trace, r['location'], r['rotation'], r['height'], r['loops'],
                               lift=r['type'] == 'AirLift') for r in rows]
        out['climbBackdrop'] = sorted(p.name(a).rsplit('.', 1)[-1] for a in getattr(trace, 'backdrops', ()))
    except MemoryError:
        out['climbError'] = 'MemoryError: past the worker\'s memory cap'
        return
    except (OSError, ValueError, IndexError, KeyError, TypeError) as error:
        out['climbError'] = '%s: %s' % (type(error).__name__, error)
        return
    for r, c in zip(rows, climbs):
        r['climb'] = c


def worker_start(gb):
    """A worker's start: its memory cap (cap_memory)."""
    cap_memory(gb)


def jobs_of(game, names=None):
    """[(map, role, package path)]: the install's donor maps (library.donors), or the packages `names` of its cooked
    folders."""
    import library
    if not names:
        return [(n, r, str(path)) for n, r, path in library.donors(Path(game))]
    import settings
    out = []
    for name in names:
        found = [f / (name + '.upk') for f in settings.cooked_folders(game) if (f / (name + '.upk')).is_file()]
        if not found:
            sys.exit('%s: no package of that name in the install' % name)
        out.append((name, 'named', str(found[0])))
    return out


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    a.add_argument('--game', type=Path, help="the game install (default: the settings' game install)")
    a.add_argument('--out', type=Path, default=Path('.scratch') / 'audit' / 'ladders.json', help='the JSON written')
    a.add_argument('--jobs', type=int, default=4, help='packages read at once')
    a.add_argument('--maps', nargs='+', help='only these packages (names without .upk)')
    a.add_argument('--no-climb', action='store_true', help='leave out the climbs and their get-off check')
    a.add_argument('--no-climb-on', nargs='+', default=[], metavar='MAP',
                   help='leave out the climbs of these packages (maps that met the memory cap)')
    a.add_argument('--memory-cap', type=float, default=MEMORY_CAP, help='GB a worker may use (0: no cap)')
    args = a.parse_args(argv)
    import settings
    game = args.game or settings.game_install(settings.load_settings())[0]
    if game is None:
        sys.exit('no game install: give --game, or set it (python tools/viewer/viewer.py settings --game <folder>)')
    skip = {n.casefold() for n in args.no_climb_on}
    jobs = [job + (not args.no_climb and job[0].casefold() not in skip,) for job in jobs_of(Path(game), args.maps)]
    if args.jobs > 1:
        with multiprocessing.get_context('spawn').Pool(args.jobs, initializer=worker_start,
                                                       initargs=(args.memory_cap,)) as pool:
            maps = pool.map(survey, jobs, chunksize=1)
    else:
        cap_memory(args.memory_cap)
        maps = [survey(job) for job in jobs]
    for m in maps:
        if m['map'].casefold() in skip and m.get('ladders'):
            m['climbError'] = 'left out (--no-climb-on)'
    maps.sort(key=lambda m: m['map'].casefold())
    summary = summarise(maps)
    result = dict(tool='tools/upk/audit_ladders.py', game=settings.kind_label(game), nearMiddle=NEAR_MIDDLE,
                  nearQuarter=NEAR_QUARTER, summary=summary, maps=maps)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(dump(result), encoding='utf-8', newline='\n')
    sys.stdout.write(report(summary))


if __name__ == '__main__':
    main()
