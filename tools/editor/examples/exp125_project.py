"""EXP-125's project (the EXALT missions plan, private/plans/todo/exalt-missions-plan.md, section 10: the combined data
recovery run, which takes in runs R2, R4's level landing, R5's hold area and R7's values): URB_PoliceStation's data
recovery, everything the plan lets a project do to a data recovery, in one project for one game session.

URB_PoliceStation's data recovery streams URB_PoliceStation_CNH: two hold areas, each a group of a capture volume, the
actor it captures and the camera point the script looks at it from; four arrays; the operative's point; 24
reinforcement points; and a landing of its own (frame XComLevelActor_5, soldier points XComSpawnPoint_19..24), which
the fast-rope intro flies to. This project, the data recovery its only mission:
- **moves hold area 1** (XComCapturePointVolume_1, the transmitter's, first in the order) as EXP-55 does
  (exp55_project.py, run R2): its group by one offset of whole tiles at the same height, to the nearest place at least
  MIN_TILES away, clear of where it was and of hold area 0, inside the police station, with floor at the encoder's
  floor height under every tile of the volume;
- **sizes that volume** by a stream override's `box` round the encoder at its new place, WIDE by NARROW tiles (along x
  if one fits, else along y): the block of that size whose every tile has floor at the encoder's floor height, the
  most of them free, the encoder nearest its middle, its height kept;
- **moves the level's own landing** by a zone with `mission: URB_PoliceStation_CNH` to the nearest place at least
  LEVEL_TILES away whose soldier points' and evac box's tiles are free floor with nothing over them, clear of the hold
  areas (as moved and sized), the arrays and the operative's point, at the height of the map's own lines (64); the
  level's evac follows it, and the Build's copy of CIN_FastropeIntros flies to it (levelLandings);
- **sets the hold areas' values**: hold area 0 (the data relay's, 2 turns by its class, second) to 3 turns and first,
  hold area 1 to second (its 3 turns kept).

Usage: exp125_project.py <out> [--compile] [--store] [--projects <folder> --builds <folder>] (exalt_runs.py says what
each does)."""
import math

import exalt_runs
from exalt_runs import Ground, Run, short, stream_target

MAP, LEVEL = 'URB_PoliceStation', 'URB_PoliceStation_CNH'
PROJECT_ID, SHIP = '00000000-0000-4000-8000-000000000125', 'URB_PoliceS_X125'
GROUP, OTHER = 'capture:XComCapturePointVolume_1', 'capture:XComCapturePointVolume_0'
VOLUME, ENCODER = 'XComCapturePointVolume_1', 'XComCapturePointActor_0'
MIN_TILES, SEARCH = 6, 24
WIDE, NARROW = 9, 4
LEVEL_TILES, LANDING_SEARCH = 10, 30
VALUES = {'XComCapturePointVolume_0': dict(turnsToCapture=3, sequence=0), 'XComCapturePointVolume_1': dict(sequence=1)}
TURNS = {'north': ('east', 'west'), 'south': ('east', 'west'), 'east': ('north', 'south'), 'west': ('north', 'south')}

run = Run()
sha, export, scene = run.scene(MAP)
grid = scene['tileGrid']
(ox, oy), size = grid['origin'][:2], (grid.get('size') or [96, 96, 64])[0]
level = scene['streams'][LEVEL]
objects = level['missionObjects']
by = {short(o['actor']): o for o in objects}
members = [o for o in objects if o.get('group') == GROUP]
volume, encoder = by[VOLUME], by[ENCODER]
other = next(o for o in objects if o.get('group') == OTHER and o['actorClass'] == 'XComCapturePointVolume')
dims = grid['dimensions']
inside = lambda t, b: b['min'][0] <= ox + (t[0] + 0.5) * size <= b['max'][0] and b['min'][1] <= oy + (t[1] + 0.5) * size <= b['max'][1]  # noqa: E731
col = lambda p: (math.floor((p[0] - ox) / size), math.floor((p[1] - oy) / size))  # noqa: E731

# ------------------------------------------------------------ hold area 1 moved (EXP-55's rule)
heights = {}
for f in scene['tactical']['floorTiles']:
    heights.setdefault(col(f['location']), []).append(f['location'][2])
floor_z = encoder['location'][2]
floored = lambda t: any(abs(z - floor_z) <= 6 for z in heights.get(t, ()))  # noqa: E731
here = [(x, y) for x in range(dims[0]) for y in range(dims[1]) if inside((x, y), volume['box'])]
at = col(encoder['location'])
floor_boxes = lambda b: [box for f in b['floors'] if f['bottom'] - 8 <= floor_z <= f['top'] for box in f['boxes']]  # noqa: E731
building = next(b for b in scene['buildings'] if any(inside(t, box) for box in floor_boxes(b) for t in here))
home = floor_boxes(building)
blocked = {(x, y) for x in range(dims[0]) for y in range(dims[1]) if inside((x, y), other['box'])} | set(here)
best = None
for dx in range(-SEARCH, SEARCH + 1):
    for dy in range(-SEARCH, SEARCH + 1):
        if math.hypot(dx, dy) < MIN_TILES:
            continue
        moved = [(x + dx, y + dy) for x, y in here]
        if any(not (0 <= x < dims[0] and 0 <= y < dims[1]) for x, y in moved):
            continue
        if blocked & set(moved) or not all(map(floored, moved)) or not floored((at[0] + dx, at[1] + dy)):
            continue
        if not all(any(inside(t, box) for box in home) for t in moved):
            continue
        if best is None or math.hypot(dx, dy) < math.hypot(*best):
            best = (dx, dy)
if best is None:
    raise SystemExit('no place for hold area 1 in its building with floor under the whole volume')
offset = [best[0] * size, best[1] * size, 0.0]
new_encoder = [encoder['location'][k] + offset[k] for k in range(3)]

# ------------------------------------------------------------ the volume sized round the encoder at its new place
plain = run.document(PROJECT_ID, 'EXP-125 data recovery', MAP, sha, scene, SHIP, missions=[dict(record=2)])
c, _, _ = run.compiled(plain, scene)
g = Ground(c)
free = set()
for t, z in g.floor.items():
    if abs(z - floor_z) <= 6 and g.free(t):
        free.add(col(g.centre(t)))
e = col(new_encoder)
fit = None
for w, h in ((WIDE, NARROW), (NARROW, WIDE)):
    for x0 in range(e[0] - w + 1, e[0] + 1):
        for y0 in range(e[1] - h + 1, e[1] + 1):
            cols = [(x, y) for x in range(x0, x0 + w) for y in range(y0, y0 + h)]
            if not all(floored(t) for t in cols) or set(cols) & {t for t in blocked if t not in here}:
                continue
            score = (0 if w == WIDE else 1, -sum(t in free for t in cols),
                     math.hypot(x0 + w / 2 - (e[0] + 0.5), y0 + h / 2 - (e[1] + 0.5)))
            if fit is None or score < fit[0]:
                fit = (score, x0, y0, w, h, cols)
if fit is None:
    raise SystemExit('no block of %d by %d tiles with floor at %g round the moved encoder' % (WIDE, NARROW, floor_z))
_, x0, y0, w, h, cols = fit
box = [ox + x0 * size, oy + y0 * size, round(volume['box']['min'][2]), ox + (x0 + w) * size, oy + (y0 + h) * size,
       round(volume['box']['max'][2])]
moved_box = dict(min=[volume['box']['min'][k] + offset[k] for k in range(3)], max=[volume['box']['max'][k] + offset[k] for k in range(3)])
sized_box = dict(min=box[:3], max=box[3:])
overrides = []
for o in members:
    if o is volume:
        overrides.append(dict(target=stream_target(LEVEL, o['actor']), box=box, values=VALUES[VOLUME]))
    else:
        overrides.append(dict(target=stream_target(LEVEL, o['actor']), location=[round(o['location'][k] + offset[k], 4) for k in range(3)],
                              rotation=[int(v) for v in o['rotation']]))
overrides.append(dict(target=stream_target(LEVEL, 'XComCapturePointVolume_0'), values=VALUES['XComCapturePointVolume_0']))

# ------------------------------------------------------------ the level's own landing moved
landing = level['landings'][0]
frame = next(a for a in landing['actors'] if a['role'] == 'frame')
start_zone = exalt_runs.spawns.zone_of_frame(frame['location'], frame['rotation'][1])
avoid = set()
for b in (sized_box, other['box']):
    a0, a1 = g.column(b['min']), g.column(b['max'])
    avoid |= {(x, y) for x in range(a0[0] - 2, a1[0] + 3) for y in range(a0[1] - 2, a1[1] + 3)}
for o in objects:
    if o.get('kind') in ('radar', 'operative') or o is encoder:
        p = new_encoder if o is encoder else o['location']
        a0 = g.column(p)
        avoid |= {(a0[0] + dx, a0[1] + dy) for dx in range(-3, 4) for dy in range(-3, 4)}
start = g.column(start_zone['location'])
zone = g.place_landing(start, 64.0, (start_zone['direction'],) + TURNS[start_zone['direction']], LEVEL_TILES, LANDING_SEARCH,
                       avoid=avoid, id='exp125-level', mission=LEVEL)
if zone is None:
    raise SystemExit("no place for the level's landing within %d tiles" % LANDING_SEARCH)

# ------------------------------------------------------------ the project
doc = run.document(PROJECT_ID, 'EXP-125 data recovery', MAP, sha, scene, SHIP, missions=[dict(record=2)],
                   overrides=overrides, landingZones=[zone],
                   view=dict(camera=[new_encoder[0] + 1600, 1900, new_encoder[1] - 900], target=[new_encoder[0], 0, new_encoder[1]]))
cc, _, _ = run.compiled(doc, scene)
moves = cc.stream_moves.get(LEVEL) or []
centre = lambda t: [round(ox + (t[0] + 0.5) * size), round(oy + (t[1] + 0.5) * size)]  # noqa: E731
near = sorted(t for t in heights if floored(t) and math.hypot(t[0] - e[0], t[1] - e[1]) <= 12)
box6 = lambda b: [b['min'][0], b['min'][1], b['min'][2], b['max'][0], b['max'][1], b['max'][2]]  # noqa: E731
inside6 = lambda t, b: b[0] <= ox + (t[0] + 0.5) * size <= b[3] and b[1] <= oy + (t[1] + 0.5) * size <= b[4]  # noqa: E731
plan = dict(map=MAP, mission='data recovery (record 2)', export=str(export),
            holdArea1=dict(group=GROUP, building=building['actor'], offsetTiles=list(best), floorHeight=floor_z,
                           encoder=dict(old=encoder['location'], new=new_encoder),
                           moved=[dict(actor=short(o['actor']), old=o['location'],
                                       new=[round(o['location'][k] + offset[k], 1) for k in range(3)]) for o in members],
                           boxOld=box6(volume['box']), boxMoved=box6(moved_box), boxSized=box, tilesSized=[w, h],
                           freeTiles=sum(t in free for t in cols),
                           onlySized=[centre(t) for t in near if inside6(t, box) and not inside6(t, box6(moved_box))],
                           onlyMoved=[centre(t) for t in near if inside6(t, box6(moved_box)) and not inside6(t, box)]),
            values={k: dict(old={n: ((by[k].get('values') or {}).get(n) or {}).get('value') for n in ('turnsToCapture', 'sequence')},
                            new=v, entered=((by[k].get('values') or {}).get('enteredEvent') or {}).get('value'))
                    for k, v in sorted(VALUES.items())},
            levelLanding=dict(old=start_zone, new=zone, frame=cc.stream_edits.levels.get(LEVEL),
                              tilesAway=round(math.hypot(*[g.column(zone['location'])[k] - start[k] for k in (0, 1)]), 1),
                              moved=[dict(actor=m['actor'], old=[round(v, 1) for v in m['old']['location']],
                                          new=[round(v, 1) for v in m['location']]) for m in moves if m.get('landing')]),
            evac=[dict(actor=m['actor'], old=[round(v, 1) for v in m['old']['location']], new=[round(v, 1) for v in m['location']])
                  for m in moves if m.get('group') == 'evac'])
print(plan['holdArea1']['offsetTiles'], plan['holdArea1']['boxSized'], zone)
run.finish('EXP-125', doc, scene, plan)
