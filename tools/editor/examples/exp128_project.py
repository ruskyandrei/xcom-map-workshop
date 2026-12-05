"""EXP-128's project (the EXALT stages plan, private/plans/todo/exalt-stages-plan.md, section 5): data recovery and
covert extraction added to a generated map, with only the parts the EXALT view's list asks for placed, each as its
place mode places it, and nothing else of the donors. It is the map of EXP-127 (exp127_project.py), copied again
under its own id.

Placed, by the project's own records, as the page writes them:
- **Each donor's landing:** a zone with `mission: <donor level>` where the map's own landing stands, or the nearest
  place that fits (as EXP-127). The evac follows it.
- **Each hold area** (data recovery): its group moved so that its volume stands on free floor, its box at its default
  size (the page's holdTemplate: the donor's own width and depth, HOLD_HEIGHT up from the floor), centred on a tile's
  middle; the actor it captures and its camera move with it by the box's offset. The order stays: hold area 1 opens
  first.
- **The operative's start:** moved onto a free tile at its height over its floor on its donor's map.
- **Radar arrays** (covert extraction): three added, copies of the donor's first array, numbered 1, 2 and 4 (its
  values), each on a free block of three by three tiles, ARRAYS_APART tiles from the others. The donor's own arrays are
  not placed, so the Build hides them.
- **Reinforcement points:** added points of each stage (a copy of one of that stage's own points, kept at its height
  over its floor), POINTS[kind][set] of them: a data recovery's first stage 2 and its second 1; a covert extraction's
  wave 1 (array 4's set, set 5) 2 and each other wave 1. The donors' own points are not placed, so the Build hides
  them, and each stage's waves are given its added points alone (D9: shared among each wave's groups in turn).
The donors' pods are left where Long War puts them. The compile must have no error (the minimum met) and add no
warning; a hold area's box must keep half its tiles on floor.

Usage: exp128_project.py <out> [--compile] [--store] [--projects <folder> --builds <folder>] (exalt_runs.py says what
each does)."""
import copy
import json
from pathlib import Path

import exalt_runs
from exalt_runs import Ground, HomeFloor, Run, short, stream_target

SOURCE_PROJECT = 'whiteout_office_park.json'     # (a generated snow office park on URB_OfficePaper, cleared)
PROJECT_ID, SHIP = '00000000-0000-4000-8000-000000000128', 'Whiteout_X128'
KINDS = ('CaptureAndHold', 'CovertOpsExtraction')
DONOR_MAPS = dict(CaptureAndHold='URB_PoliceStation', CovertOpsExtraction='URB_ResearchOutpost')
LANDING_CLEAR, ARRAYS_APART, HOLDS_APART, POINTS_APART, SEARCH = 3, 5, 8, 2, 24
HOLD_HEIGHT = 256           # a placed hold area's height over its floor (exalt_list.js HOLD_HEIGHT)
POINT_OVER = 48.0           # a soldier's point stands this far over its floor (spawns.SOLDIERS' -16 under StartLoc)
ARRAY_NUMBERS = (1, 2, 4)
POINTS = dict(CaptureAndHold={1: 2, 2: 1}, CovertOpsExtraction={5: 2})     # (the rest of a covert extraction's: 1)
SERIAL = 9000               # the added records' names: <template>_copy<SERIAL + n>

run = Run()


def donor_zone(g, home, level):
    """A zone for a donor level's landing: where `home` stands if it fits there, else the nearest place that fits."""
    zone = dict(id='exp128-' + level.split('_')[-1].lower(), location=list(home['location']), direction=home['direction'],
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


def destinations(wave_set):
    return [p for w in wave_set.get('waves') or [] for gr in w.get('groups') or [] for p in gr.get('points') or []]


class Placer:
    """One donor's records: overrides, added records and the plan's rows, on free floor round the grid's middle."""

    def __init__(self, g, home, donor, avoid, serial):
        self.g, self.home, self.donor, self.level = g, home, donor, donor['stream']
        self.objects = donor['missionObjects']
        self.middle = g.clamp([(g.grid[0] + g.grid[3]) / 2, (g.grid[1] + g.grid[4]) / 2])
        self.used, self.avoid, self.taken = set(), set(avoid), []
        self.overrides, self.added, self.rows = [], [], []
        self.serial = serial

    def tile(self, outdoor=True, reach=0, apart=()):
        t = (self.g.nearest(self.middle, used=self.used, avoid=self.avoid, outdoor=outdoor, reach=reach, apart=apart)
             or self.g.nearest(self.middle, used=self.used, avoid=self.avoid, reach=reach, apart=apart))
        if t is None:
            raise SystemExit('no free floor left in %s' % self.level)
        self.used |= {(t[0] + dx, t[1] + dy, t[2]) for dx in range(-reach, reach + 1) for dy in range(-reach, reach + 1)}
        return t

    def holds(self):
        """Each hold area's group moved, its volume at its default size on free floor (B6), in the level's order."""
        placed = []
        groups = sorted({o['group'] for o in self.objects if str(o.get('group') or '').startswith('capture:')})
        for group in groups:
            members = [o for o in self.objects if o.get('group') == group]
            volume = next(o for o in members if o.get('role') == 'volume')
            b = volume['box']
            half = [(b['max'][k] - b['min'][k]) / 2 for k in (0, 1)]
            found = None
            for least in range(0, SEARCH):
                t = self.g.nearest(self.middle, used=self.used, avoid=self.avoid | ring(placed, HOLDS_APART), least=least,
                                   most=least + 1)
                if t is None:
                    continue
                x, y = self.g.centre(t)
                cols = [(cx, cy) for cx in range(self.g.dims[0]) for cy in range(self.g.dims[1])
                        if abs(self.g.centre((cx, cy))[0] - x) <= half[0] and abs(self.g.centre((cx, cy))[1] - y) <= half[1]]
                floored = sum(1 for c in cols if (c[0], c[1], t[2]) in self.g.floor)
                if cols and floored * 2 >= len(cols) and not any(c in self.avoid for c in cols):
                    found = (t, cols, floored)
                    break
            if found is None:
                raise SystemExit('no place for %s' % group)
            t, cols, floored = found
            x, y = self.g.centre(t)
            floor = self.g.floor[t]
            box = [x - half[0], y - half[1], floor, x + half[0], y + half[1], floor + HOLD_HEIGHT]
            mid = [(b['min'][k] + b['max'][k]) / 2 for k in (0, 1)]
            d = [x - mid[0], y - mid[1], floor - b['min'][2]]
            for o in members:
                loc = [round(o['location'][k] + d[k], 4) for k in range(3)]
                rec = dict(target=stream_target(self.level, o['actor']), location=loc, rotation=[int(v) for v in o['rotation']])
                if o is volume:
                    rec['box'] = [round(v, 4) for v in box]
                self.overrides.append(rec)
            self.rows.append(dict(group=group, volume=short(volume['actor']), box=[round(v) for v in box],
                                  tiles=[round(2 * half[0] / 96, 2), round(2 * half[1] / 96, 2)], volumeTiles=len(cols),
                                  floored=floored, captured=[round(v) for v in next(o for o in members if o.get('role') == 'captured')['location']]))
            self.avoid |= set(cols)
            placed.append(t[:2])

    def operative(self):
        for o in (o for o in self.objects if o.get('kind') == 'operative'):
            t = self.tile()
            x, y = self.g.centre(t)
            z = self.g.stand(t, min(self.home.height(o), POINT_OVER))
            self.overrides.append(dict(target=stream_target(self.level, o['actor']), location=[x, y, z], rotation=[int(v) for v in o['rotation']]))
            self.rows.append(dict(operative=short(o['actor']), at=[x, y, z], tile=list(t)))

    def add(self, template, t, kind, over, **fields):
        self.serial += 1
        x, y = self.g.centre(t)
        z = self.g.stand(t, over)
        rec = dict(id='exp128-%s-%d' % (kind, self.serial), actor='%s_copy%d' % (template['actor'], self.serial), kind=kind,
                   location=[x, y, z], rotation=[int(v) for v in template['rotation']], **fields)
        rec['from'] = stream_target(self.level, template['actor'])
        self.added.append(rec)
        return rec

    def arrays(self):
        """Three arrays added, numbered 1, 2 and 4, from the donor's first array."""
        template = next(o for o in self.objects if o.get('kind') == 'radar')
        for n in ARRAY_NUMBERS:
            t = self.tile(reach=1, apart=[(a, ARRAYS_APART) for a in self.taken])
            self.taken.append(t[:2])
            rec = self.add(template, t, 'radar', self.home.height(template, default=0.0), values=dict(array=n))
            self.rows.append(dict(array=n, actor=short(rec['actor']), at=rec['location'], tile=list(t)))

    def points(self, counts, default):
        """Each stage's added points: a copy of one of its own points (else the level's first drop-in point)."""
        drops = [o for o in self.objects if o.get('kind') == 'dropIn']
        for s in self.donor.get('waveSets') or []:
            own = set(destinations(s))
            template = next((o for o in drops if o['actor'] in own), drops[0])
            for _ in range(counts.get(s['set'], default)):
                t = self.tile(apart=[(a, POINTS_APART) for a in self.taken])
                self.taken.append(t[:2])
                rec = self.add(template, t, 'dropIn', min(self.home.height(template), POINT_OVER),
                               stage=dict(system=s['system'], set=s['set']))
                self.rows.append(dict(stage=[s['system'], s['set']], event=s.get('event'), actor=short(rec['actor']),
                                      template=short(template['actor']), at=rec['location'], tile=list(t)))


def project(doc, scene, baseline=()):
    c, _, _ = run.compiled(dict(doc, missions=[dict(record=0)] + [dict(kind=k) for k in KINDS]), scene)
    g = Ground(c)
    zones = list(doc.get('landingZones') or [])
    own = exalt_runs.spawns.own_landings(scene)
    held = next((z for z in zones if z.get('ew') is True), zones[0] if zones else None)
    home = dict(location=held['location'], direction=held['direction']) if held else own[0]['zone']
    added_zones, overrides, added = [], list(doc.get('overrides') or []), list(doc.get('added') or [])
    plan = dict(map=doc['source']['map'], source=SOURCE_PROJECT, donors={})
    serial = SERIAL
    for kind in KINDS:
        donor = scene['donors'][kind]
        zone = donor_zone(g, home, donor['stream'])
        added_zones.append(zone)
        avoid = ring({t[:2] for t in g.landing_tiles(zone)}, LANDING_CLEAR)
        _, _, donor_scene = run.scene(DONOR_MAPS[kind], minimum=56)
        p = Placer(g, HomeFloor(donor_scene), donor, avoid, serial)
        if kind == 'CaptureAndHold':
            p.holds()
        p.operative()
        if kind == 'CovertOpsExtraction':
            p.arrays()
        p.points(POINTS[kind], 1)
        serial = p.serial
        overrides += p.overrides
        added += p.added
        plan['donors'][kind] = dict(level=donor['stream'], zone=zone, placed=p.rows,
                                    sets=[dict(system=s['system'], set=s['set'], event=s.get('event'),
                                               groups=[len(w.get('groups') or []) for w in s.get('waves') or []],
                                               units=[[gr.get('units') for gr in w.get('groups') or []] for w in s.get('waves') or []])
                                          for s in donor.get('waveSets') or []])
    doc = dict(doc, missions=[dict(record=0)] + [dict(kind=k) for k in KINDS], landingZones=zones + added_zones,
               overrides=overrides, added=added, nextSerial=max(doc.get('nextSerial') or 1, serial + 1))
    cc, spec, _ = run.compiled(doc, scene)
    plan['hidden'] = {k: sorted(v) for k, v in cc.stream_hides.items()}
    plan['waves'] = spec.get('streamWaves')
    return run.finish('EXP-128', doc, scene, plan, baseline=baseline)


source = json.loads((Path(run.settings['projects']) / SOURCE_PROJECT).read_text(encoding='utf-8'))
base = source['source']['map']
sha, export, scene = run.scene(base, minimum=56)
if sha != source['source']['sha256']:
    raise SystemExit('%s is not the map %s was made on' % (base, SOURCE_PROJECT))
if not set(KINDS) <= set(scene.get('donors') or {}):
    raise SystemExit('%s has no donors for %s' % (export, ', '.join(KINDS)))
doc = {k: copy.deepcopy(v) for k, v in source.items() if k not in ('file', 'picture', 'created', 'revision', 'savedAt')}
doc.update(id=PROJECT_ID, name='EXP-128 EXALT stages', schemaVersion=exalt_runs.projects.SCHEMA_VERSION,
           output=dict(shipAs=SHIP, patch='patch_' + SHIP.lower()),
           source=dict(source['source'], exporterVersion=scene['exporterVersion']))
_, _, before = run.compiled(doc, scene)
project(doc, scene, baseline=before['warnings'])
