"""EXP-126's project (the EXALT missions plan, private/plans/todo/exalt-missions-plan.md, section 10: the combined
covert extraction run, which takes in runs R3, R4's moved landing, R5's moved reinforcement set and R7's arrays):
URB_LiquorStore's covert extraction with the triggers cleared, everything the plan lets a project do to a covert
extraction, in one project for one game session.

URB_LiquorStore's covert extraction streams URB_LiquorStore_CovExt: four radar arrays (XComRadarArrayActor_0..3,
arrays 2, 3, 4 and 1 by their events), each calling its own reinforcement set (SpawnArray<N>Reinforcements); the
operative's point on a roof; the evac (floor marker, pisEvac, icon emitter and three trigger volumes: evac-sized,
reminder, reinforcements). The level brings no landing: the squad lands at the map's one landing and leaves from the
evac beside it. This project, the covert extraction its only mission, the map's triggers cleared
(`cleared: {triggers: {}}`: the clear takes the reminder volume and what only speaks, and keeps the arrays'
reinforcement sets, F-330), with each edit in its own part of the map:
- **the landing** (south-east): the map's landing moved by a zone marked Plain EW to the nearest place at least
  LANDING_TILES away, turned a quarter, whose soldier points' and evac box's tiles are free floor with nothing over
  them, at the height of Long War's lines for the map (48), its grounded Skyranger kept off the grid; the evac follows
  it (the compiler's evac_follow);
- **array 4 and the operative** (east, and west of the middle), as EXP-124 does (exp124_project.py, run R3): array 4
  (XComRadarArrayActor_2) by whole tiles at its height to the nearest block of three by three tiles with floor at its
  floor height, at least ARRAY_TILES away and MIN_APART from the other arrays; the operative's point from its roof to
  the nearest such block on the ground at least OPERATIVE_TILES away, its height over its floor kept;
- **array 1's reinforcement set** (north-east): the points of SpawnArray1Reinforcements, north-east of array 1
  (XComRadarArrayActor_3), moved to free ground tiles with nothing over them, clear of every other set's points, round
  a middle SET_SHIFT tiles from the array on the open street east of them, in their layout, each its height over its
  floor and its turn kept;
- **array 3 deleted, a fifth array added** (south-west): array 3 (XComRadarArrayActor_1) deleted, and a copy of
  array 1 numbered 3, so that it calls the deleted array's set, which no other array calls, on the free ground block
  of three by three tiles with nothing over it nearest the middle of that set's points, at least DELETED_APART tiles
  from the deleted array's place and MIN_APART from the other arrays. Four arrays are left, all four sets in use, so
  Long War can switch three on.

Usage: exp126_project.py <out> [--compile] [--store] [--projects <folder> --builds <folder>] (exalt_runs.py says what
each does)."""
import math

import exalt_runs
from exalt_runs import PL, Ground, HomeFloor, Run, short, stream_target

MAP, LEVEL = 'URB_LiquorStore', 'URB_LiquorStore_CovExt'
PROJECT_ID, SHIP = '00000000-0000-4000-8000-000000000126', 'URB_Liquor_X126'
ARRAY, OPERATIVE = 'XComRadarArrayActor_2', 'XComSpawnPoint_0'
SET_ARRAY, SET_SHIFT = 'XComRadarArrayActor_3', (14, -1)     # (the open street east of the old points)
DELETED, TEMPLATE, NUMBER = 'XComRadarArrayActor_1', 'XComRadarArrayActor_3', 3
COPY = TEMPLATE + '_copy1'
LANDING_TILES, LANDING_SEARCH = 6, 30
ARRAY_TILES, OPERATIVE_TILES, MIN_APART, SEARCH = 5, 6, 5, 20      # (exp124_project.py's)
DELETED_APART = 6
TURNS = {'north': ('east', 'west'), 'south': ('east', 'west'), 'east': ('north', 'south'), 'west': ('north', 'south')}

run = Run()
sha, export, scene = run.scene(MAP)
level = scene['streams'][LEVEL]
objects = level['missionObjects']
by = {short(o['actor']): o for o in objects}
plain = run.document(PROJECT_ID, 'EXP-126 covert extraction', MAP, sha, scene, SHIP, missions=[dict(record=1)],
                     cleared=dict(triggers={}))
c, _, _ = run.compiled(plain, scene)
g = Ground(c)
home = HomeFloor(scene)

# ------------------------------------------------------------ the landing (south-east)
own = exalt_runs.spawns.own_landings(scene)[0]
sky = next((a['path'] for a in (own['landing'].get('skyranger') or {}).get('actors') or [] if a['actorClass'] == 'XComLevelActor'), None)


def off_grid(zone):
    """The landing's grounded Skyranger, carried with it, stands off the grid (with six tiles to spare)."""
    m = exalt_runs.spawns.landing_move(own['landing'], zone, g.origin[2])
    at = next((a['new'][0] for a in m['actors'] if a['path'] == sky), None) if m and sky else None
    return at is None or not (g.grid[0] - 576 <= at[0] <= g.grid[3] + 576 and g.grid[1] - 576 <= at[1] <= g.grid[4] + 576)


start = g.column(own['zone']['location'])
zone = g.place_landing(start, 48.0, TURNS[own['zone']['direction']], LANDING_TILES, LANDING_SEARCH, keep=off_grid,
                       id='exp126-landing', ew=True)
if zone is None:
    raise SystemExit('no place for the landing within %d tiles' % LANDING_SEARCH)
landing_cols = {t[:2] for t in g.landing_tiles(zone)}
taken = {(x + dx, y + dy) for x, y in landing_cols for dx in range(-3, 4) for dy in range(-3, 4)}

# ------------------------------------------------------------ array 4 and the operative (EXP-124's rule)
grid = scene['tileGrid']
(ox, oy, oz), (sx, sy, sz) = grid['origin'][:3], (grid.get('size') or [96, 96, 64])[:3]
dims = grid['dimensions']
floors = {}
for f in scene['tactical']['floorTiles']:
    floors.setdefault(tuple(f['tile'][:2]), []).append(f['location'][2])
full = {(x, y, z) for x, y, z0, z1 in scene['tactical'].get('fullTiles') or [] for z in range(z0, z1 + 1)}
column = lambda p: (math.floor((p[0] - ox) / sx), math.floor((p[1] - oy) / sy))  # noqa: E731
lvl = lambda z: math.floor((z - oz) / sz)  # noqa: E731


def floor_under(p):
    c0 = column(p)
    for reach in (0, 1, 2):
        under = [z for dx in range(-reach, reach + 1) for dy in range(-reach, reach + 1)
                 for z in floors.get((c0[0] + dx, c0[1] + dy), ()) if z <= p[2] + 24]
        if under:
            return max(under)
    raise SystemExit('no floor under %s' % (p,))


def free24(t, floor_z):
    if not (0 <= t[0] < dims[0] and 0 <= t[1] < dims[1]) or not any(abs(z - floor_z) <= 8 for z in floors.get(t, ())):
        return False
    lv = lvl(floor_z + 1)
    return (t[0], t[1], lv) not in full and (t[0], t[1], lv + 1) not in full


def nearest24(start_t, floor_z, least, avoid=()):
    best = None
    for dx in range(-SEARCH, SEARCH + 1):
        for dy in range(-SEARCH, SEARCH + 1):
            d = math.hypot(dx, dy)
            t = (start_t[0] + dx, start_t[1] + dy)
            if d < least or not all(free24((t[0] + i, t[1] + j), floor_z) for i in (-1, 0, 1) for j in (-1, 0, 1)):
                continue
            if any(math.hypot(t[0] - a[0], t[1] - a[1]) < MIN_APART for a in avoid):
                continue
            if best is None or d < best[0]:
                best = (d, t)
    if best is None:
        raise SystemExit('no free place found near tile %s' % (start_t,))
    return best[1]


array, operative = by[ARRAY], by[OPERATIVE]
others = [o for o in objects if o['kind'] == 'radar' and o is not array]
a_floor, a_tile = floor_under(array['location']), column(array['location'])
a_new = nearest24(a_tile, a_floor, ARRAY_TILES, [column(o['location']) for o in others])
a_at = [round(array['location'][0] + (a_new[0] - a_tile[0]) * sx, 4), round(array['location'][1] + (a_new[1] - a_tile[1]) * sy, 4),
        round(array['location'][2], 4)]
o_floor = floor_under(operative['location'])
ground = min(z for zs in floors.values() for z in zs if abs(z - a_floor) <= 8)
o_tile = column(operative['location'])
o_new = nearest24(o_tile, ground, OPERATIVE_TILES, [a_new])
o_at = [round(operative['location'][0] + (o_new[0] - o_tile[0]) * sx, 4), round(operative['location'][1] + (o_new[1] - o_tile[1]) * sy, 4),
        round(operative['location'][2] + ground - o_floor, 4)]
overrides = [dict(target=stream_target(LEVEL, array['actor']), location=a_at, rotation=[int(v) for v in array['rotation']]),
             dict(target=stream_target(LEVEL, operative['actor']), location=o_at, rotation=[int(v) for v in operative['rotation']])]
for p in (a_at, o_at):
    cp = g.column(p)
    taken |= {(cp[0] + dx, cp[1] + dy) for dx in range(-2, 3) for dy in range(-2, 3)}


def set_points(number):
    wave = next(s for s in level['waveSets'] if s.get('event') == 'SpawnArray%dReinforcements' % number)
    names = list(dict.fromkeys(short(p) for w in wave.get('waves') or [] for gr in w.get('groups') or [] for p in gr.get('points') or []))
    return wave['event'], [by[n] for n in names]


# ------------------------------------------------------------ array 1's set moved (north-west)
set_array = by[SET_ARRAY]
set_event, points = set_points(set_array['array'])
mean = [sum(p['location'][k] for p in points) / len(points) for k in (0, 1)]
sa = g.column(set_array['location'])
middle = (sa[0] + SET_SHIFT[0], sa[1] + SET_SHIFT[1])
old_cols = {g.column(p['location']) for p in points}
# (clear of every other set's points too, so that a wave tells which set it is)
other_points = {g.column(o['location']) for o in objects if o.get('kind') == 'dropIn' and o not in points}
other_points = {(x + dx, y + dy) for x, y in other_points for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
used, moved_set = set(), []
for p in points:
    want = (middle[0] + round((p['location'][0] - mean[0]) / g.size[0]), middle[1] + round((p['location'][1] - mean[1]) / g.size[1]))
    t = g.nearest(want, used=used, avoid=old_cols | taken | other_points, outdoor=True, most=6)
    if t is None:
        raise SystemExit('no free floor near %s for %s' % (want, short(p['actor'])))
    used.add(t)
    x, y = g.centre(t)
    at = [x, y, g.stand(t, home.height(p))]
    overrides.append(dict(target=stream_target(LEVEL, p['actor']), location=at, rotation=[int(v) for v in p['rotation']]))
    moved_set.append(dict(actor=short(p['actor']), old=[round(v, 1) for v in p['location']], new=at,
                          tilesFromArray=round(math.hypot(t[0] - sa[0], t[1] - sa[1]), 1)))
taken |= {(t[0] + dx, t[1] + dy) for t in used for dx in range(-2, 3) for dy in range(-2, 3)}

# ------------------------------------------------------------ array 3 deleted, a copy of array 1 numbered 3 (south-west)
deleted, template = by[DELETED], by[TEMPLATE]
copy_event, copy_points = set_points(NUMBER)
cmean = [sum(p['location'][k] for p in copy_points) / len(copy_points) for k in (0, 1)]
arrays_now = [g.column(a_at)] + [g.column(o['location']) for o in others if short(o['actor']) != DELETED]
apart = [(a, MIN_APART) for a in arrays_now] + [(g.column(deleted['location']), DELETED_APART)]
t = g.nearest(g.column(cmean), avoid=taken, outdoor=True, reach=1, apart=apart, most=16)
if t is None:
    raise SystemExit("no free block of three by three tiles near array %d's set" % NUMBER)
x, y = g.centre(t)
copy_at = [x, y, g.stand(t, home.height(template, default=-16.0))]
overrides.append(dict(target=stream_target(LEVEL, DELETED), deleted=True))
added = [{'id': 'exp126-array', 'actor': PL + COPY, 'kind': 'radar', 'from': stream_target(LEVEL, TEMPLATE),
          'location': copy_at, 'rotation': [int(v) for v in template['rotation']], 'values': {'array': NUMBER}}]

# ------------------------------------------------------------ the project
doc = run.document(PROJECT_ID, 'EXP-126 covert extraction', MAP, sha, scene, SHIP, missions=[dict(record=1)],
                   cleared=dict(triggers={}), landingZones=[zone], overrides=overrides, added=added, nextSerial=2,
                   view=dict(camera=[1400, 2600, -900], target=[0, 0, 0]))
cc, _, _ = run.compiled(doc, scene)
moves = cc.stream_moves.get(LEVEL) or []
tiles = lambda a, b: round(math.hypot(a[0] - b[0], a[1] - b[1]) / g.size[0], 1)  # noqa: E731
plan = dict(map=MAP, mission='covert extraction (record 1), triggers cleared', export=str(export),
            landing=dict(old=own['zone'], new=zone, tilesAway=round(math.hypot(*[g.column(zone['location'])[k] - start[k] for k in (0, 1)]), 1)),
            evac=[dict(actor=m['actor'], old=[round(v, 1) for v in m['old']['location']], new=[round(v, 1) for v in m['location']],
                       yaw=[m['old']['rotation'][1], m['rotation'][1]]) for m in moves if m.get('group') == 'evac'],
            array4=dict(actor=ARRAY, number=array.get('array'), old=array['location'], new=a_at,
                        offsetTiles=[a_new[0] - a_tile[0], a_new[1] - a_tile[1]]),
            operative=dict(actor=OPERATIVE, old=operative['location'], new=o_at, offsetTiles=[o_new[0] - o_tile[0], o_new[1] - o_tile[1]]),
            set=dict(array=SET_ARRAY, number=set_array.get('array'), arrayAt=set_array['location'], event=set_event, points=moved_set),
            deleted=dict(actor=DELETED, number=deleted.get('array'), at=deleted['location']),
            added=dict(actor=COPY, template=TEMPLATE, templateNumber=template.get('array'), number=NUMBER, at=copy_at,
                       yaw=template['rotation'][1], event=copy_event,
                       setPoints=[dict(actor=short(p['actor']), at=[round(v) for v in p['location']]) for p in copy_points],
                       tilesFromSetMiddle=tiles(copy_at, cmean), tilesFromDeleted=tiles(copy_at, deleted['location'])),
            arrays=[dict(actor=short(o['actor']), number=o.get('array'), at=[round(v) for v in (a_at if o is array else o['location'])])
                    for o in [array] + others if short(o['actor']) != DELETED] + [dict(actor=COPY, number=NUMBER, at=[round(v) for v in copy_at])])
print(zone, a_at, o_at, copy_at)
run.finish('EXP-126', doc, scene, plan)
