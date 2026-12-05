"""EXP-127's project (the EXALT missions plan, private/plans/todo/exalt-missions-plan.md, section 10: the combined run
of Part E, run R6's): data recovery and covert extraction added to a generated map that has neither, in one project
for one game session.

The project is a copy, under a new id in the store the run saves to, of one of the editor's projects that makes a map
of its own on a cleared base (SOURCE_PROJECT in the settings' projects folder, read only, never written): its pieces,
zones and settings as they are, its missions set to its base map's abduction (record 0), `{kind: CaptureAndHold}`
(donor level URB_PoliceStation_CNH, the export's donors[CaptureAndHold]) and `{kind: CovertOpsExtraction}`
(URB_ResearchOutpost_CovExt). Its base map has neither kind among its records.

Each donor is placed on the map as the plan's E2 and D-4 ask, by the project's own records:
- the donor's landing: a zone with `mission: <donor level>` where the map's own landing stands (the zone marked Plain
  EW on a project that has zones), or the nearest place that fits (the compiler's landing checks pass, the soldier
  points' and evac box's tiles free floor with nothing over them); the evac follows it (the compiler's evac_follow);
- the donor's layout moved as one onto the middle of the grid, then each object to the nearest free floor tile of the
  map's ground level (exalt_runs.Ground), clear of the landings by LANDING_CLEAR tiles and each on a tile of its own:
  a hold area as a group (its volume, the actor it captures and its camera point by one offset, the actor on a free
  block of three by three tiles, at least half the volume's tiles floored), an array on a free block of three by
  three tiles with nothing over it, ARRAYS_APART tiles from the others, the operative's point, every reinforcement
  point and pod; each at its height over its floor on the donor's own map (exalt_runs.HomeFloor) and turned as there.
The compile must say no mission-donor-place and no mission-donor-points; the donor's rebuild volumes leave its copy
and the map's own landings are tagged deleteme (the compiler's donors()).

Usage: exp127_project.py <out> [--compile] [--store] [--projects <folder> --builds <folder>] (exalt_runs.py says what
each does)."""
import copy
import json
from pathlib import Path

import exalt_runs
from exalt_runs import Ground, HomeFloor, Run, short, stream_target

SOURCE_PROJECT = 'whiteout_office_park.json'     # (a generated snow office park on URB_OfficePaper, cleared)
PROJECT_ID, SHIP = '00000000-0000-4000-8000-000000000127', 'Whiteout_X127'
KINDS = ('CaptureAndHold', 'CovertOpsExtraction')
DONOR_MAPS = dict(CaptureAndHold='URB_PoliceStation', CovertOpsExtraction='URB_ResearchOutpost')
LANDING_CLEAR, ARRAYS_APART, HOLDS_APART, SEARCH = 3, 5, 8, 24
POINT_OVER = 48.0           # a soldier's point stands this far over its floor (spawns.SOLDIERS' -16 under StartLoc)
PLACED = ('capturePoint', 'radar', 'operative', 'dropIn', 'pod')

run = Run()


def donor_zone(g, home, level):
    """A zone for a donor level's landing: where `home` (a zone of the map's) stands if it fits there, else the nearest
    place that fits within SEARCH tiles, at its height or a level either way."""
    zone = dict(id='exp127-' + level.split('_')[-1].lower(), location=list(home['location']), direction=home['direction'],
                kind='normal', mission=level)
    if g.zone_fits(zone):
        return zone
    for height in (home['location'][2], home['location'][2] - 16, home['location'][2] + 64, home['location'][2] - 64):
        found = g.place_landing(g.column(home['location']), height, (home['direction'],), 0, SEARCH, id=zone['id'],
                                mission=level)
        if found:
            return found
    raise SystemExit('no place for %s\'s landing within %d tiles of %s' % (level, SEARCH, home['location']))


def ring(columns, reach):
    return {(c[0] + dx, c[1] + dy) for c in columns for dx in range(-reach, reach + 1) for dy in range(-reach, reach + 1)}


def place_donor(g, home, donor, avoid):
    """The stream overrides that put a donor's objects on the map (the module's words), and the plan's rows."""
    level = donor['stream']
    objects = donor['missionObjects']
    placeable = [o for o in objects if o.get('kind') in PLACED and o.get('role') not in ('volume',)]
    mean = [sum(o['location'][k] for o in placeable) / len(placeable) for k in (0, 1)]
    middle = [(g.grid[0] + g.grid[3]) / 2, (g.grid[1] + g.grid[4]) / 2]
    shift = [middle[k] - mean[k] for k in (0, 1)]
    wanted = lambda o: g.clamp([o['location'][0] + shift[0], o['location'][1] + shift[1]])  # noqa: E731
    used, overrides, rows = set(), [], []
    avoid = set(avoid)

    def put(o, t):
        x, y = g.centre(t)
        # (a point on a roof of its own map reads high over a lower roof's floor: no higher than a soldier's point here)
        z = g.stand(t, min(home.height(o), POINT_OVER))
        overrides.append(dict(target=stream_target(level, o['actor']), location=[x, y, z], rotation=[int(v) for v in o['rotation']]))
        rows.append(dict(actor=short(o['actor']), kind=o['kind'], old=[round(v) for v in o['location']], new=[x, y, z],
                         tile=list(t)))
        used.add(t)

    # the hold areas, each as a group
    holds = []
    for group in sorted({o['group'] for o in objects if str(o.get('group') or '').startswith('capture:')}):
        members = [o for o in objects if o.get('group') == group]
        actor = next(o for o in members if o.get('role') == 'captured')
        volume = next(o for o in members if o.get('role') == 'volume')
        box = volume['box']
        found = None
        for least in range(0, SEARCH):
            t = g.nearest(wanted(actor), used=used, avoid=avoid | ring(holds, HOLDS_APART), reach=1, least=least, most=least + 1)
            if t is None:
                continue
            x, y = g.centre(t)
            d = [x - actor['location'][0], y - actor['location'][1]]
            cols = [(cx, cy) for cx in range(g.dims[0]) for cy in range(g.dims[1])
                    if box['min'][0] + d[0] <= g.centre((cx, cy))[0] <= box['max'][0] + d[0]
                    and box['min'][1] + d[1] <= g.centre((cx, cy))[1] <= box['max'][1] + d[1]]
            floored = sum(1 for c in cols if (c[0], c[1], t[2]) in g.floor)
            if cols and floored * 2 >= len(cols) and not any(c in avoid for c in cols):
                found = (t, d, cols, floored)
                break
        if found is None:
            raise SystemExit('no place for %s' % group)
        t, d, cols, floored = found
        dz = g.stand(t, home.height(actor, default=0.0)) - actor['location'][2]
        for o in members:
            x, y = o['location'][0] + d[0], o['location'][1] + d[1]
            z = round(o['location'][2] + dz, 4)
            overrides.append(dict(target=stream_target(level, o['actor']), location=[round(x, 4), round(y, 4), z],
                                  rotation=[int(v) for v in o['rotation']]))
            rows.append(dict(actor=short(o['actor']), kind=o['kind'], role=o.get('role'), group=group,
                             old=[round(v) for v in o['location']], new=[round(x, 1), round(y, 1), z]))
        used |= {(t[0] + dx, t[1] + dy, t[2]) for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
        avoid |= set(cols)
        holds.append(t[:2])
        rows[-1]['volumeTiles'], rows[-1]['floored'] = len(cols), floored
    # the arrays, the operative's point, the reinforcement points and pods
    arrays = []
    order = sorted((o for o in placeable if o['kind'] != 'capturePoint'), key=lambda o: ('radar', 'operative', 'dropIn', 'pod').index(o['kind']))
    for o in order:
        if o['kind'] == 'radar':
            t = g.nearest(wanted(o), used=used, avoid=avoid, outdoor=True, reach=1, apart=[(a, ARRAYS_APART) for a in arrays]) \
                or g.nearest(wanted(o), used=used, avoid=avoid, reach=1, apart=[(a, ARRAYS_APART) for a in arrays])
            if t is not None:
                arrays.append(t[:2])
                used |= {(t[0] + dx, t[1] + dy, t[2]) for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
        else:
            t = g.nearest(wanted(o), used=used, avoid=avoid, outdoor=True) or g.nearest(wanted(o), used=used, avoid=avoid)
        if t is None:
            raise SystemExit('no free floor for %s' % short(o['actor']))
        put(o, t)
    return overrides, rows


def project(doc, scene, baseline=()):
    """The two donors placed on the project `doc` (its zones kept, two added), compiled and built."""
    c, _, _ = run.compiled(dict(doc, missions=[dict(record=0)] + [dict(kind=k) for k in KINDS]), scene)
    g = Ground(c)
    zones = list(doc.get('landingZones') or [])
    own = exalt_runs.spawns.own_landings(scene)
    held = next((z for z in zones if z.get('ew') is True), zones[0] if zones else None)
    home = dict(location=held['location'], direction=held['direction']) if held else own[0]['zone']
    added, overrides = [], list(doc.get('overrides') or [])
    plan = dict(map=doc['source']['map'], source=SOURCE_PROJECT, donors={})
    # (each kind's level streams in its own mission only: the two donors never stand on the map together)
    for kind in KINDS:
        donor = scene['donors'][kind]
        zone = donor_zone(g, home, donor['stream'])
        added.append(zone)
        avoid = ring({t[:2] for t in g.landing_tiles(zone)}, LANDING_CLEAR)
        _, _, donor_scene = run.scene(DONOR_MAPS[kind], minimum=24)
        mine, rows = place_donor(g, HomeFloor(donor_scene), donor, avoid)
        overrides += mine
        plan['donors'][kind] = dict(level=donor['stream'], zone=zone, placed=rows,
                                    landing=[short(a['path']) for la in donor['landings'] for a in la['actors']])
    doc = dict(doc, missions=[dict(record=0)] + [dict(kind=k) for k in KINDS], landingZones=zones + added, overrides=overrides)
    cc, _, report = run.compiled(doc, scene)
    plan['retag'] = cc.stream_edits.retag
    plan['hidden'] = {k: sorted(v) for k, v in cc.stream_hides.items()}
    return run.finish('EXP-127', doc, scene, plan, baseline=baseline)


source = json.loads((Path(run.settings['projects']) / SOURCE_PROJECT).read_text(encoding='utf-8'))
base = source['source']['map']
sha, export, scene = run.scene(base)
if sha != source['source']['sha256']:
    raise SystemExit('%s is not the map %s was made on' % (base, SOURCE_PROJECT))
records = [m.get('kind') for m in scene.get('missions') or []]
if set(records) & set(KINDS):
    raise SystemExit('%s has a record of %s already' % (base, records))
if not set(KINDS) <= set(scene.get('donors') or {}):
    raise SystemExit('%s has no donors for %s: export it again at %d with this exporter' % (export, ', '.join(KINDS), exalt_runs.EXPORT))
doc = {k: copy.deepcopy(v) for k, v in source.items() if k not in ('file', 'picture', 'created', 'revision', 'savedAt')}
doc.update(id=PROJECT_ID, name='EXP-127 EXALT kinds added', schemaVersion=exalt_runs.projects.SCHEMA_VERSION,
           output=dict(shipAs=SHIP, patch='patch_' + SHIP.lower()),
           source=dict(source['source'], exporterVersion=scene['exporterVersion']))
# the project's own warnings as it is (its missions as it has them), which the run does not add
_, _, before = run.compiled(doc, scene)
project(doc, scene, baseline=before['warnings'])
