"""Landing zones (private/plans/done/clear-map-plan.md, section 4): LWR's LZArray lines read and written back, and
where a zone puts the landing's actors.

LWR's landing-zone mutator (XComLZMutator, decompiled in the lab's reference folder) picks one of the map's lines at
random when a battle loads and spawns the landing there from the map's own landing actors, found by archetype (one of
each; a second is hidden and destroyed): the drop zone's frame, the evac volume, the player start, a PointInSpace and
six soldier points. Each goes to the line's StartLoc plus a fixed offset turned by StartDir (CalcLocations); the frame
takes StartDir's turn, the others their own yaw turned as the frame's is (AdjRotation), and the soldier points face a
quarter turn on (FaceRot). An "inside" line (ESL_Inside) puts the six points 288 units further back (AdjustOffsets).
A plain Enemy Within install plays the map's own landings where they stand; the Build moves them by the same offsets
(tools/bake/native_spawns.py), so one list of zones gives the same landing both ways, and takes out each landing no
zone holds (unheld, unheld_actors; KNOWN-BUGS.md KB-38).

A zone, as the project saves it (research/editor-contracts.md, `landingZones`):
  {id, location: [x, y, z] (StartLoc), direction: north | east | south | west (StartDir), kind (ESpawnLoc),
   missionType?, councilType?, alternate?: {location, direction} (AltSpawnLoc, AltSpawnDir), lwr?: false, other?,
   mission?: [level, ...]}
A zone's `mission` (the Skyranger place plan, E1; schema 18) ticks the mission levels (packages the variant streams,
whose level brings a landing: an EXALT level's own, or an added kind's donor's) that land at it: each level's landing is
laid out there, beside the zone's other marks, on a zone of kind normal or inside; a level is named by one zone at most.
A zone saved before named one level as a string and stood for that landing alone, with no line and none of the map's
landings (ticked reads it so). The web page has the same rules in web/spawns.js and web/project.js.

  python -B tools/viewer/spawns.py check <DefaultLZMutator.ini>   every line parsed and written back byte for byte
"""
import math
import re
import sys

DIRECTIONS = ('north', 'east', 'south', 'west')      # ELZD_North.. : StartDir's turn is its index times 16384
# ESpawnLoc: the kinds a zone can be (ESL_Default: the map's own landing, the mutator does nothing)
KINDS = {'normal': 'ESL_Normal', 'inside': 'ESL_Inside', 'alternate': 'ESL_Alternate', 'noEvac': 'ESL_NoEvacZone',
         'default': 'ESL_Default'}
KIND_OF = {v: k for k, v in KINDS.items()}
QUARTER = 16384
TURN = 65536
SAME = 4.0     # a zone that lays the landing out this near its own zone's layout leaves the landing unmoved
# XComLZMutator's defaultproperties: each actor's offset from StartLoc, before StartDir's turn
OFFSETS = {
    'playerStart': (8.0, 189.0, 16.0),       # dps
    'volume': (0.0, -47.0, 32.0),            # dbv: the evac zone's building volume
    'frame': (0.0, 0.0, -64.0),              # dla: the drop zone's frame (SoldierSpawns_DrpshipVol_12Arc0)
    'point': (-240.0, 432.0, -64.0),         # DP: the PointInSpace
}
SOLDIERS = ((192.0, 384.0, -16.0), (0.0, 480.0, -16.0), (192.0, 192.0, -16.0),     # dsp1..dsp6
            (0.0, 288.0, -16.0), (-192.0, 384.0, -16.0), (-192.0, 192.0, -16.0))
INSIDE_BACK = 288.0          # AdjustOffsets: an inside (or alternate, or no-evac) zone's points this much back in y
GROUND = 64.0                # a zone's ground is this far under its StartLoc (the frame stands there)
# the evac zone's building volume, as the landing prefab has it: 5 by 3 tiles, 192 high, about its actor
EVAC_SIZE = (480.0, 288.0, 192.0)

_LINE = re.compile(r'^LZArray=\((?P<body>.*)\)$')
_VECTOR = re.compile(r'^\(X=(-?\d+(?:\.\d+)?),Y=(-?\d+(?:\.\d+)?),Z=(-?\d+(?:\.\d+)?)\)$')


def _fields(body):
    """[(name, value)] of a struct's text, splitting at the commas outside parentheses and quotes."""
    out, depth, quoted, start = [], 0, False, 0
    for k, ch in enumerate(body + ','):
        if ch == '"':
            quoted = not quoted
        elif not quoted and ch == '(':
            depth += 1
        elif not quoted and ch == ')':
            depth -= 1
        elif not quoted and depth == 0 and ch == ',':
            part = body[start:k]
            if '=' not in part:
                raise ValueError('not a field: %r' % part)
            name, value = part.split('=', 1)
            out.append((name, value))
            start = k + 1
    if depth or quoted:
        raise ValueError('unbalanced: %r' % body)
    return out


def _number(text):
    v = float(text)
    return int(v) if v == int(v) and '.' not in text else v


def _vector(text):
    m = _VECTOR.match(text)
    if not m:
        raise ValueError('not a vector: %r' % text)
    return [_number(m.group(k)) for k in (1, 2, 3)]


def _direction(text):
    if not text.startswith('ELZD_') or text[5:].lower() not in DIRECTIONS:
        raise ValueError('not a direction: %r' % text)
    return text[5:].lower()


def parse_line(line):
    """(map name, zone without an id) of an LZArray line, or None for a line that isn't one (a comment, another key).
    Fields the editor does not know are kept in the zone's `other`, as written. Raises ValueError for a line that
    says LZArray but can't be read."""
    m = _LINE.match(line.strip())
    if not m:
        return None
    fields = _fields(m.group('body'))
    zone, other, name = {}, [], None
    for key, value in fields:
        if key == 'MapName' and value.startswith('"') and value.endswith('"') and name is None:
            name = value[1:-1]
        elif key == 'MissionType':
            zone['missionType'] = value
        elif key == 'CouncilType':
            zone['councilType'] = value
        elif key == 'ESpawnLoc' and value in KIND_OF:
            zone['kind'] = KIND_OF[value]
        elif key == 'StartLoc':
            zone['location'] = _vector(value)
        elif key == 'StartDir':
            zone['direction'] = _direction(value)
        elif key == 'AltSpawnLoc':
            zone.setdefault('alternate', {})['location'] = _vector(value)
        elif key == 'AltSpawnDir':
            zone.setdefault('alternate', {})['direction'] = _direction(value)
        else:
            other.append('%s=%s' % (key, value))
    if name is None or 'location' not in zone:
        raise ValueError('an LZArray line with no MapName or StartLoc: %r' % line)
    zone.setdefault('direction', 'north')
    zone.setdefault('kind', 'default')
    if 'alternate' in zone:
        zone['alternate'].setdefault('location', [0, 0, 0])
        zone['alternate'].setdefault('direction', 'north')
    order = [k for k, _ in fields]
    if order != _order(zone, other):
        # written in another order than write_line writes: keep the whole line's fields as written
        zone['other'] = m.group('body')
        zone['verbatim'] = True
    elif other:
        zone['other'] = ','.join(other)
    return name, zone


def _order(zone, other):
    return (['MapName'] + (['MissionType'] if 'missionType' in zone else []) + (['CouncilType'] if 'councilType' in zone else [])
            + ['ESpawnLoc', 'StartLoc', 'StartDir'] + (['AltSpawnLoc', 'AltSpawnDir'] if 'alternate' in zone else [])
            + [o.split('=', 1)[0] for o in other])


def _num(v):
    v = float(v)
    if v == int(v):
        return str(int(v))
    return ('%.4f' % v).rstrip('0').rstrip('.')


def _vec(v):
    return '(X=%s,Y=%s,Z=%s)' % tuple(_num(x) for x in v)


def write_line(map_name, zone):
    """The LZArray line (without its line ending) for a zone of the variant `map_name`. Raises ValueError for an
    `other` that would not stay on its line (plain_other)."""
    if not plain_other(zone.get('other', '')):
        raise ValueError('a landing zone\'s other fields hold a line break or a control character')
    if zone.get('verbatim'):
        body = re.sub(r'MapName="[^"]*"', 'MapName="%s"' % map_name, zone['other'], count=1)
        return 'LZArray=(%s)' % body
    parts = ['MapName="%s"' % map_name]
    if zone.get('missionType'):
        parts.append('MissionType=%s' % zone['missionType'])
    if zone.get('councilType'):
        parts.append('CouncilType=%s' % zone['councilType'])
    parts += ['ESpawnLoc=%s' % KINDS[zone.get('kind') or 'normal'], 'StartLoc=%s' % _vec(zone['location']),
              'StartDir=ELZD_%s' % zone['direction'].capitalize()]
    alt = zone.get('alternate')
    if alt:
        parts += ['AltSpawnLoc=%s' % _vec(alt['location']), 'AltSpawnDir=ELZD_%s' % alt['direction'].capitalize()]
    if zone.get('other'):
        parts.append(zone['other'])
    return 'LZArray=(%s)' % ','.join(parts)


def map_lines(text, map_name):
    """The zones (in order, no ids) of an LZMutator ini's live lines for one map (names compared without case, as the
    mutator's ~= does)."""
    out = []
    for line in text.splitlines():
        try:
            got = parse_line(line)
        except ValueError:
            continue
        if got and got[0].casefold() == map_name.casefold():
            out.append(got[1])
    return out


# ---------------------------------------------------------------- where a zone puts the landing
def turn(v, yaw):
    """A vector (x, y, z) turned by a yaw in rotation units, as `v >> Rotator(0, yaw, 0)` turns it."""
    a = yaw * math.pi / 32768.0
    c, s = math.cos(a), math.sin(a)
    if yaw % QUARTER == 0:           # exact for quarter turns
        c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][int(yaw // QUARTER) % 4]
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c, v[2])


def yaw_of(direction):
    return DIRECTIONS.index(direction) * QUARTER


def place(zone):
    """Where the zone puts each of the landing's actors: {frame, volume, playerStart, point: (location, yaw)} and
    soldiers: [(location, yaw)] * 6. The yaw of the volume, the player start and the point is the turn they take on
    top of their own (AdjRotation: their own yaw less the frame's, plus StartDir's); the frame's is StartDir's;
    the soldier points face a quarter turn on from where the points start (FaceRot)."""
    start = [float(v) for v in zone['location']]
    yaw = yaw_of(zone['direction'])
    out = {}
    for name, d in OFFSETS.items():
        o = turn(d, yaw)
        out[name] = ([start[k] + o[k] for k in range(3)], yaw)
    kind = zone.get('kind') or 'normal'
    base, base_yaw = start, yaw
    if kind == 'alternate' and zone.get('alternate'):
        base, base_yaw = [float(v) for v in zone['alternate']['location']], yaw_of(zone['alternate']['direction'])
    back = INSIDE_BACK if kind in ('inside', 'alternate', 'noEvac') else 0.0
    face = (base_yaw + QUARTER) % 65536
    out['soldiers'] = []
    for d in SOLDIERS:
        o = turn((d[0], d[1] - back, d[2]), base_yaw)
        out['soldiers'].append(([base[k] + o[k] for k in range(3)], face))
    return out


def ground(zone):
    """The height of the zone's ground (its frame's)."""
    return float(zone['location'][2]) - GROUND


def evac_box(zone):
    """The evac zone's box [x0, y0, z0, x1, y1, z1] (its building volume about its place, turned by StartDir)."""
    (x, y, z), yaw = place(zone)['volume']
    hx, hy = EVAC_SIZE[0] / 2, EVAC_SIZE[1] / 2
    if (yaw // QUARTER) % 2:
        hx, hy = hy, hx
    return [x - hx, y - hy, z - EVAC_SIZE[2] / 2, x + hx, y + hy, z + EVAC_SIZE[2] / 2]


def zone_of_frame(location, yaw):
    """The zone (no id) whose frame stands at `location` turned by `yaw`: the map's own landing as a zone."""
    turns = int(round(yaw / QUARTER)) % 4
    return dict(location=[float(location[0]), float(location[1]), float(location[2]) + GROUND],
                direction=DIRECTIONS[turns], kind='normal')


def _half_up(v):
    """v rounded to a whole number, halves up (web/spawns.js does the same: Math.floor(v + 0.5))."""
    return float(math.floor(v + 0.5))


LEVEL = 64.0     # a level of the tile grid


def fit_zone(actors, bottom=None):
    """The zone (no id) that best fits a landing with no drop zone frame (the tutorial's Act1_IntroLevel, TempleShip,
    the alien bases, DEMO_SonOfFacemelt): of the four directions, the one whose soldier offsets (SOLDIERS turned)
    leave the least worst distance across from the six points' mean place, ties to the first; the place whole units,
    halves up. Its ground (64 under StartLoc) is the lowest of each soldier point's height less 48 and the
    PointInSpace's height, whole units: a standard landing's points stand 48 over its ground and its PointInSpace on
    it, and the tutorial's points float 94 over the road (its PointInSpace at 48, the road at 18). Given the tile
    grid's `bottom`, that ground goes down to the start of its level (as every LWR line's ground is on a level's
    start: the zone's gizmo moves it by whole levels from there): the tutorial's to 0, its road's level. None without
    soldier points. web/spawns.js fitZone is the twin."""
    by = {a['role']: a for a in actors or []}
    points = [by['soldier%d' % n]['location'] for n in range(1, 7) if 'soldier%d' % n in by]
    offsets = [SOLDIERS[n - 1] for n in range(1, 7) if 'soldier%d' % n in by]
    if not points:
        return None
    best = None
    for direction in DIRECTIONS:
        yaw = yaw_of(direction)
        offs = [turn(d, yaw) for d in offsets]
        start = [sum(p[k] - o[k] for p, o in zip(points, offs)) / len(points) for k in (0, 1)]
        worst = max(max(abs(p[k] - start[k] - o[k]) for k in (0, 1)) for p, o in zip(points, offs))
        if best is None or worst < best[0]:
            best = (worst, direction, start)
    lows = [p[2] - (GROUND - 16.0) for p in points] + ([by['point']['location'][2]] if 'point' in by else [])
    ground = min(lows)
    if bottom is not None:
        ground = bottom + math.floor((ground - bottom + 2.0) / LEVEL) * LEVEL
    return dict(location=[_half_up(best[2][0]), _half_up(best[2][1]), _half_up(ground) + GROUND], direction=best[1],
                kind='normal')


def frame_of(landing, bottom=None):
    """The landing's frame as (location, yaw): its drop zone frame's, or for a landing with none, where the fitted
    zone (fit_zone, on a grid whose bottom is `bottom`) would put one. None for a landing with neither."""
    frame = next((a for a in landing.get('actors') or [] if a.get('role') == 'frame'), None)
    if frame:
        return list(frame['location']), frame['rotation'][1]
    zone = fit_zone(landing.get('actors'), bottom)
    if zone is None:
        return None
    location, yaw = place(zone)['frame']
    return location, yaw


def norm(yaw):
    """A yaw in (-32768, 32768]."""
    yaw = int(round(yaw)) % TURN
    return yaw - TURN if yaw > TURN // 2 else yaw


def unmoved(landing, zone, bottom=None):
    """Whether the zone leaves the landing where the map has it: the zone faces as the landing's own zone (the one its
    frame gives, zone_of_frame) and lays the frame and the six soldier points out within SAME units of where that zone
    lays them. The map's own soldier points are not compared: on 89 of the install's 141 landings with a frame they
    stand off the mutator's layout (the police station's on raised ground, many a third of a tile off), and an
    unmoved landing keeps them as the map has them (KB-13, T-51). web/spawns.js landingUnmoved is the twin."""
    by = {a['role']: a for a in landing['actors']}
    frame = by.get('frame')
    if frame is None:
        fitted = fit_zone(landing['actors'], bottom)
        return fitted is not None and at_own_place(zone, dict(zone=fitted))
    own = zone_of_frame(frame['location'], frame['rotation'][1])
    if zone['direction'] != own['direction']:
        return False
    at, mine = place(zone), place(own)
    pairs = [(mine['frame'][0], at['frame'][0])] + [(mine['soldiers'][k][0], at['soldiers'][k][0]) for k in range(6)]
    return all(all(abs(a[j] - b[j]) <= SAME for j in range(3)) for a, b in pairs)


def landing_move(landing, zone, bottom=None):
    """One landing (a landing_metadata record: scene_metadata.py) moved to `zone`, as tools/bake/native_spawns.py
    moves it: dict(frame=dict(old=[location, yaw], new=[location, yaw]), actors=[dict(path, role, actorClass,
    savesRotation, old: (location, rotation), new: (location, rotation))]), or None where the zone leaves it where it
    stands (unmoved) or it has no frame to move from (frame_of). The frame goes to the zone's place, turned by its
    direction; the evac volume, the player start and the point to their offsets, each turned on as the frame is; the
    six soldier points to their offsets; the grounded Skyranger by the frame's rigid move."""
    by = {a['role']: a for a in landing['actors']}
    here = frame_of(landing, bottom)
    if here is None or unmoved(landing, zone, bottom):
        return None
    at = place(zone)
    f_loc, f_yaw = here
    z_yaw = yaw_of(zone['direction'])
    actors = []

    def move(a, location, yaw):
        actors.append(dict(path=a['path'], role=a['role'], actorClass=a['actorClass'], savesRotation=a['savesRotation'],
                           old=(list(a['location']), list(a['rotation'])),
                           new=([round(v, 4) for v in location], [a['rotation'][0], norm(yaw), a['rotation'][2]])))
    if by.get('frame'):
        move(by['frame'], at['frame'][0], z_yaw)
    for role in ('volume', 'playerStart', 'point'):
        if role in by:
            a = by[role]
            move(a, at[role][0], z_yaw + a['rotation'][1] - f_yaw)
    for n in range(6):
        a = by.get('soldier%d' % (n + 1))
        if a:
            move(a, at['soldiers'][n][0], at['soldiers'][n][1])
    sky = landing.get('skyranger')
    if sky:
        rot = z_yaw - f_yaw
        for a in sky['actors']:
            d = turn([a['location'][j] - f_loc[j] for j in range(3)], rot)
            move(a, [at['frame'][0][j] + d[j] for j in range(3)], a['rotation'][1] + rot)
    return dict(frame=dict(old=[list(f_loc), f_yaw], new=[list(at['frame'][0]), z_yaw]), actors=actors)


def follow(frame, location, rotation):
    """Where a thing at (location, rotation) goes when the landing it stands by moves by `frame` (landing_move's: its
    old and new [location, yaw]): turned about the frame by the frame's turn, as the grounded Skyranger is."""
    (f0, y0), (f1, y1) = frame['old'], frame['new']
    d = turn([location[j] - f0[j] for j in range(3)], y1 - y0)
    return [round(f1[j] + d[j], 4) for j in range(3)], [rotation[0], norm(rotation[1] + y1 - y0), rotation[2]]


def at_own_place(zone, own):
    """Whether `zone` stands where the map's own landing `own` (an own_landings record) has it: the same direction
    and place within half a unit."""
    return bool(own) and zone['direction'] == own['zone']['direction'] and \
        all(abs(float(zone['location'][k]) - float(own['zone']['location'][k])) < 0.5 for k in range(3))


def soldier_spots(zone, own=None):
    """Where the squad stands for `zone`: [(location, yaw)], the six points place() gives, or, for a landing with no
    frame (`own` fitted) whose zone has not moved, the landing's own points as the map has them (their layout is not
    always the mutator's: the tutorial's is its own). web/spawns.js soldierSpots is the twin."""
    if own and own.get('fitted') and at_own_place(zone, own):
        by = {a['role']: a for a in own.get('actors') or []}
        return [(list(by['soldier%d' % n]['location']), by['soldier%d' % n]['rotation'][1])
                for n in range(1, 7) if 'soldier%d' % n in by]
    return place(zone)['soldiers']


ZONE_KEYS = ('id', 'location', 'direction', 'kind', 'missionType', 'councilType', 'alternate', 'lwr', 'ew', 'other',
             'mission', 'flight')
# what a zone saved before schema 18 that stands for a mission level's landing (`mission` one level's name) carries no
# more than: it had no line and held none of the map's landings (ticked reads it as a zone with the tick alone)
MISSION_ZONE_KEYS = ('id', 'location', 'direction', 'kind', 'lwr', 'mission')
# the kinds a zone that missions land at may be (the Skyranger place plan, E1): one place, with an evac
TICK_KINDS = ('normal', 'inside')
# (matched whole, fullmatch: `$` would take a name ending in a line break, which writes a line of its own)
_TYPE = re.compile(r'[A-Za-z0-9_]+')
# A zone's `other` goes into the game's ini as written, so it must stay on its line: no line break of any kind and no
# control character but a tab, and no longer than a line of the ini is likely to be (web/project.js has the twin)
_OTHER = re.compile(r'[^\x00-\x08\x0a-\x1f\x7f\x85\u2028\u2029]{0,4000}\Z')


def plain_other(text):
    """Whether a zone's `other` can be written into an ini line as it is."""
    return isinstance(text, str) and _OTHER.match(text) is not None


def _finite3(v):
    return isinstance(v, list) and len(v) == 3 and all(isinstance(x, (int, float)) and not isinstance(x, bool)
                                                       and math.isfinite(x) for x in v)


def valid_zone(z):
    """Whether a project's landing zone has the shape research/editor-contracts.md gives it (web/project.js
    validLandingZone is the twin; tests/zone_cases.json holds the cases both pass). A field given is one of its
    kind: null is no value of any of them, and a list or an object for a name is no zone (never a TypeError)."""
    if not isinstance(z, dict) or not isinstance(z.get('id'), str) or not z['id'] or set(z) - set(ZONE_KEYS):
        return False
    if not _finite3(z.get('location')) or z.get('direction') not in DIRECTIONS or not (isinstance(z.get('kind', 'normal'), str) and z.get('kind', 'normal') in KINDS):
        return False
    if any(k in z and not (isinstance(z[k], str) and _TYPE.fullmatch(z[k])) for k in ('missionType', 'councilType')):
        return False
    mission = z.get('mission')
    if 'mission' in z:
        if isinstance(mission, str):
            # (a zone saved before schema 18: one level's name, and nothing else of a line)
            if not _TYPE.fullmatch(mission) or set(z) - set(MISSION_ZONE_KEYS):
                return False
        elif not (isinstance(mission, list) and mission and len(set(map(repr, mission))) == len(mission)
                  and all(isinstance(m, str) and _TYPE.fullmatch(m) for m in mission)
                  and z.get('kind', 'normal') in TICK_KINDS and 'alternate' not in z):
            return False
    alt = z.get('alternate')
    if 'alternate' in z and not (isinstance(alt, dict) and set(alt) == {'location', 'direction'} and _finite3(alt['location'])
                                 and alt['direction'] in DIRECTIONS):
        return False
    # (`flight`: the flight the intro plays where the squad lands at this zone, the Skyranger place plan's stage 2, F1)
    return z.get('lwr', False) is False and z.get('ew', True) is True and plain_other(z.get('other', '')) \
        and z.get('flight', '01') in FLIGHTS


def zone_levels(zone):
    """The mission levels whose landing a zone says lands there (the Skyranger place plan, E1: `mission`, a list of
    levels since schema 18, one level's name before): [] for none."""
    mission = zone.get('mission')
    return [mission] if isinstance(mission, str) else list(mission or [])


# a zone saved before schema 18 of a kind a tick can't have: the tick kind that lays its landing out the same (no
# alternate place is saved on one, so alternate and noEvac put the soldier points back as inside does: place)
LEGACY_TICK_KIND = {'inside': 'inside', 'alternate': 'inside', 'noEvac': 'inside'}


def ticked(zone):
    """A valid zone as schema 18 has it: one saved before (`mission` one level's name, the zone standing for that
    level's landing alone) with the tick for its level, neither other mark (`lwr: false`, no Plain EW) and a kind a tick
    can have that lays it out the same (LEGACY_TICK_KIND; normal else), so it builds as it did and stays valid saved
    again (the Codex review; web/project.js tidyLandingZone is the twin, tests/zone_cases.json `legacy`); any other
    zone as it is."""
    if isinstance(zone.get('mission'), str):
        return dict(zone, mission=[zone['mission']], lwr=False, kind=LEGACY_TICK_KIND.get(zone.get('kind'), 'normal'))
    return zone


def mission_only(zone):
    """Whether a zone is there for missions' landings alone: a level ticked, and neither Long War's line nor Plain
    EW's mark."""
    return bool(zone_levels(zone)) and zone.get('lwr', True) is False and zone.get('ew') is not True


def kept_for_mission(zone):
    """Whether a zone is kept for one mission or council mission, or stands for a mission level's own landing (a
    landing of the map's own can't be). Asked of a list that marks no zone Plain EW, which only a project saved before
    the mark has (its zones naming a level stand for that landing alone)."""
    return bool(zone.get('missionType') or zone.get('councilType') or zone.get('mission'))


def explicit(zones):
    """Whether the list says which zones plain EW plays (`ew: true` on them: the panel's Plain EW, since 13 November
    2026) rather than by their order."""
    return any('ew' in z for z in zones)


def own_slots(zones, own_count):
    """The indices of the zones that are also the map's own landings, in order, one for each landing the map has: the
    zones marked `ew: true`, the first own_count of them. A list with no zone marked (a project saved before the mark)
    goes by order: the first zones that name no mission (rule 2 of the plan's "One list of landing zones")."""
    if explicit(zones):
        return [k for k, z in enumerate(zones) if z.get('ew') is True][:own_count]
    out = []
    for k, z in enumerate(zones):
        if len(out) >= own_count:
            break
        if not kept_for_mission(z):
            out.append(k)
    return out


def frame_archetype(archetype):
    """Whether an archetype path is the drop zone's frame's (the landing actor every landing has one of)."""
    return str(archetype or '').split('.')[-1] == 'SoldierSpawns_DrpshipVol_12Arc0'


def own_landings(scene):
    """The map's own landings as zones, in order: export 22's `landings` (each with its group and actors), else the
    drop zone frames among the export's pieces (no group, ordered by actor name). Each: dict(zone, group, frame
    (actor path), actors (export 22's list or None), landing (export 22's record or None)); a landing with no frame
    (fit_zone) has frame None and fitted True."""
    found = []
    bottom = ((scene.get('tileGrid') or {}).get('origin') or [None, None, None])[2]
    for landing in scene.get('landings') or []:
        frame = next((a for a in landing.get('actors') or [] if a.get('role') == 'frame'), None)
        if frame:
            found.append(dict(zone=zone_of_frame(frame['location'], frame['rotation'][1]), group=landing.get('group'),
                              frame=frame['path'], actors=landing.get('actors'), landing=landing))
        else:
            zone = fit_zone(landing.get('actors'), bottom)
            if zone:
                found.append(dict(zone=zone, group=landing.get('group'), frame=None, actors=landing.get('actors'),
                                  fitted=True, landing=landing))
    if found or scene.get('landings') is not None:
        return found
    frames = sorted((o for o in scene.get('objects') or [] if o.get('layer') == 'base' and frame_archetype(o.get('archetype'))),
                    key=lambda o: o['actor'])
    seen = set()
    for o in frames:
        if o['actor'] in seen:
            continue
        seen.add(o['actor'])
        found.append(dict(zone=zone_of_frame(o['location'], o['rotation'][1]), group=None, frame=o['actor'], actors=None,
                          landing=None))
    return found


def unheld(zones, own_count):
    """The map's own landings (their indices among own_landings) that no zone holds: those past the zones own_slots
    gives them, which the Build takes out of the map (KNOWN-BUGS.md KB-38, F-264). None while no zone holds any
    landing (a list that marks none Plain EW): every landing then stays where the map has it. Since own_slots hands
    the landings out in the game's order, these are the last groups, and the groups kept keep their numbers.
    web/spawns.js unheldLandings is the twin."""
    held = len(own_slots(zones, own_count))
    return list(range(held, own_count)) if held else []


def unheld_actors(own, zones):
    """What of the map's landings no zone holds (unheld) goes: dict(prefabs (the landings' and their grounded
    Skyrangers' prefab instances, by name), actors (paths)). A landing takes its grounded Skyranger with it unless a
    landing a zone holds has the same one. `own`: own_landings' list (a landing of an export before 22 has no record,
    and nothing of it is named). web/spawns.js unheldActors is the twin."""
    gone = unheld(zones, len(own))
    kept = {((o.get('landing') or {}).get('skyranger') or {}).get('prefab') for k, o in enumerate(own) if k not in gone}
    prefabs, actors = [], set()
    for k in gone:
        landing = own[k].get('landing')
        if not landing:
            continue
        prefabs.append(landing['prefab'])
        actors |= {a['path'] for a in landing.get('actors') or []}
        sky = landing.get('skyranger')
        if sky and sky.get('prefab') not in kept and sky['prefab'] not in prefabs:
            prefabs.append(sky['prefab'])
            actors |= {a['path'] for a in sky.get('actors') or []}
    return dict(prefabs=prefabs, actors=actors)


# ---------------------------------------------------------------- the map's one Skyranger (the Skyranger place plan)
# A project's `skyranger` (schema 18): {location?: [x, y, z], yaw?, flight?, shown?}, every key optional; `location`
# and `yaw` together are a place set by hand (the grounded Skyranger's mesh's pivot and yaw), `flight` the flight the
# intro plays there, `shown: true` keeps the Skyranger on the map after the landing (S10). web/spawns.js has the twins.
# Rope replaces the dropship intro for the map. Keep its settings so switching back restores them.
SKYRANGER_KEYS = ('location', 'yaw', 'flight', 'shown', 'rope')
FLIGHTS = ('01', '02', '03', '04', '05', '06', '07', '08')
# the grounded Skyranger's mesh (VEH_Skyranger_Grounded_REV) across and along, about its pivot (F-287); its box's
# middle and half sizes in its own axes (its bounds: 317 ahead of the pivot along its own y, from about the ground up)
SKYRANGER_SIZE = (1036.0, 1669.0)
SKYRANGER_BOX = ((0.0, 317.3, 311.6), (518.0, 834.5, 321.2))


def skyranger_footprint(place, box=SKYRANGER_BOX):
    """The ship's box at `place` (skyranger_place's): ([its four corners [x, y] on the ground, in order], [z0, z1]). `box`:
    (middle, half sizes) in the mesh's own axes. web/spawns.js skyrangerFootprint is the twin."""
    (cx, cy, cz), (hx, hy, hz) = box
    x, y, z = place['location']
    corners = []
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        v = turn((cx + sx * hx, cy + sy * hy, 0.0), place['yaw'])
        corners.append([round(x + v[0], 3), round(y + v[1], 3)])
    return corners, [round(z + cz - hz, 3), round(z + cz + hz, 3)]


def valid_skyranger(s):
    """Whether a project's `skyranger` has its shape (web/project.js validSkyranger is the twin; tests/
    skyranger_cases.json holds the cases both pass): a record of the keys above alone, `location` three finite numbers
    and `yaw` a finite number, given together or not at all, `flight` one of FLIGHTS, `shown` and `rope` booleans."""
    if not isinstance(s, dict) or set(s) - set(SKYRANGER_KEYS) or ('location' in s) != ('yaw' in s):
        return False
    if 'location' in s and not (_finite3(s['location']) and isinstance(s['yaw'], (int, float))
                                and not isinstance(s['yaw'], bool) and math.isfinite(s['yaw'])):
        return False
    return s.get('flight', '01') in FLIGHTS and all(isinstance(s.get(k, False), bool) for k in ('shown', 'rope'))


def grounded_mesh(landing):
    """A landing's grounded Skyranger's mesh actor (landing_metadata's skyranger role `mesh`), or None."""
    return next((a for a in ((landing or {}).get('skyranger') or {}).get('actors') or [] if a.get('role') == 'mesh'), None)


def skyranger_place(scene, zones=None, sky=None):
    """Where the map's one Skyranger stands (S2; web/spawns.js skyrangerPlace is the twin): dict(location, yaw, how),
    or None where there is none. `zones`: the project's zones (None: the map's own landings as they are); `sky`: its
    `skyranger`. In order:
    - `hand`: the place the project sets by hand;
    - `landing`: landing 1's grounded Skyranger, carried with the zone that holds that landing (the frame's rigid
      move, follow), or where the map has it while no zone holds a landing;
    - `flight`: else (no grounded Skyranger) the intro's flight place for the map's group 0 (the export's
      `intro.places`; not one saved at the world's origin, F-106), moved with landing 1's zone as today;
    - None: else (the intro has no case for the map either)."""
    sky = sky or {}
    if 'location' in sky and 'yaw' in sky:
        return dict(location=[float(v) for v in sky['location']], yaw=float(sky['yaw']), how='hand')
    own = own_landings(scene)
    bottom = ((scene.get('tileGrid') or {}).get('origin') or [None, None, None])[2]
    landing = own[0].get('landing') if own else None
    slots = own_slots(zones, len(own)) if zones and own else []
    move = landing_move(landing, zones[slots[0]], bottom) if landing and slots else None
    mesh = grounded_mesh(landing)
    if mesh:
        location, rotation = (follow(move['frame'], mesh['location'], mesh['rotation']) if move
                              else ([float(v) for v in mesh['location']], list(mesh['rotation'])))
        return dict(location=location, yaw=float(rotation[1]), how='landing')
    first = first_flight_place(scene)
    if first is None:
        return None
    location, rotation = ([float(v) for v in first['location']], list(first['rotation']))
    if move:
        location, rotation = follow(move['frame'], location, rotation)
    return dict(location=location, yaw=float(rotation[1]), how='flight')


def first_flight_place(scene):
    """The intro's flight place for the map's group 0 (the export's `intro.places`), not one saved at the world's
    origin (F-106); None for none."""
    places = ((scene.get('intro') or {}).get('places')) or []
    return next((x for x in places if x.get('group') in (None, 0)
                 and any(abs(float(v)) > 1e-3 for v in x.get('location') or [])), None)


# the kinds of zone whose Long War line lays the landing out with an evac (ESL_Normal, ESL_Inside, ESL_Alternate): the
# mutator spawns its dropship volume where place() puts it, which the intro reads to tell the zone (stage 2, F-356);
# a default zone keeps the map's own landing, a no-evac zone has no volume
LINE_FLIGHT_KINDS = ('normal', 'inside', 'alternate')
# how much higher than its zone the Build writes such a zone's Long War line (StartLoc's Z), so that the volume the
# mutator spawns for it stands where no volume of plain EW's does: a landing the Build moves for plain EW gets its
# volume at place()'s for the zone (landing_move), and the map's own landings' stand 1.12 below that for their own
# zones (57 of the 60 landings read; the other three further off): F-356. Half a unit is not seen.
LINE_LIFT = 0.5
# the box round a line's volume the intro's chain tells a zone by: across, two units (the mutator puts the volume
# exactly at place()'s for the line, EXP-131, so another zone's line half a tile away stays out: the Codex review);
# up and down, a quarter of a unit, which plain EW's volumes miss
VOLUME_HALF = 2.0
VOLUME_HEIGHT_HALF = 0.25
# the slack a box is read with: the package keeps it as floats of three decimals (the compiler's rounding)
BOX_SLACK = 1e-3
# the missions Long War's landing mutator does not run on (F-336: the two EXALT kinds): a line kept for one of them
# alone lays no landing out
NO_MUTATOR_MISSIONS = ('eMission_CovertOpsExtraction', 'eMission_CaptureAndHold')


def lands_by_line(zone):
    """Whether Long War lands a squad at `zone` by a landing line that lays it out with an evac volume (stage 2, F-356):
    a zone of Long War's list (not `lwr: false`) of a kind in LINE_FLIGHT_KINDS, not kept for a mission the mutator
    does not run on (NO_MUTATOR_MISSIONS). web/spawns.js landsByLine is the twin."""
    return zone.get('lwr', True) is not False and (zone.get('kind') or 'normal') in LINE_FLIGHT_KINDS \
        and zone.get('missionType') not in NO_MUTATOR_MISSIONS


def line_zone(zone):
    """The zone as the Build writes its Long War line: LINE_LIFT higher where it lands by its line (lands_by_line),
    else as it is."""
    if not lands_by_line(zone):
        return zone
    x, y, z = (float(v) for v in zone['location'])
    return dict(zone, location=[x, y, z + LINE_LIFT])


def line_volume(zone):
    """Where Long War's mutator spawns the dropship volume for the zone's line as the Build writes it (place()'s
    `volume` for line_zone: StartLoc + (0, -47, 32) turned by StartDir): [x, y, z]."""
    return [float(v) for v in place(line_zone(zone))['volume'][0]]


def volume_box(zone):
    """The box the intro's chain tells `zone` by (stage 2, F2; F-356): [x0, x1, y0, y1, z0, z1] round line_volume, as
    the package keeps it (three decimals). web/spawns.js volumeBox is the twin."""
    x, y, z = line_volume(zone)
    return [round(v, 3) for v in (x - VOLUME_HALF, x + VOLUME_HALF, y - VOLUME_HALF, y + VOLUME_HALF,
                                  z - VOLUME_HEIGHT_HALF, z + VOLUME_HEIGHT_HALF)]


def in_box(box, v):
    """Whether the point `v` falls in `box` ([x0, x1, y0, y1, z0, z1]) as the chain's compares read it, with BOX_SLACK
    for the package's floats."""
    return all(box[2 * j] - BOX_SLACK <= float(v[j]) <= box[2 * j + 1] + BOX_SLACK for j in range(3))


def plain_volumes(scene, zones):
    """[(landing number, [x, y, z])]: where each of the map's own landings has its dropship volume in the built map, which
    plain EW plays (and keeps until the intro's end, F-337): a landing a zone holds (own_slots) moved with it
    (landing_move: at place()'s volume for the zone, not lifted), else where the map has it; with no zone holding any
    (unheld: none) every landing where the map has it; a landing past those the zones hold is taken out, its volume with
    it. A landing with no record (an export before 22) is left out: its volume is not known. web/spawns.js plainVolumes
    is the twin."""
    own = own_landings(scene)
    bottom = ((scene.get('tileGrid') or {}).get('origin') or [None, None, None])[2]
    slots = own_slots(zones, len(own)) if own else []
    out = []
    for j, o in enumerate(own):
        landing = o.get('landing') or {}
        vol = next((a for a in landing.get('actors') or [] if a.get('role') == 'volume'), None)
        if vol is None or (slots and j >= len(slots)):
            continue
        moved = landing_move(landing, zones[slots[j]], bottom) if slots else None
        got = next((a for a in (moved or {}).get('actors') or [] if a['role'] == 'volume'), None)
        out.append((j + 1, [float(v) for v in (got['new'][0] if got else vol['location'])]))
    return out


def flight_clashes(scene, zones, k):
    """What the chain could take for zone `k`'s volume (the Codex review): dict(plain: the numbers of the map's own
    landings whose volume plain EW plays stands in its box (plain_volumes), zones: the indices of the other zones Long
    War lands at by a line (lands_by_line) whose volume stands in it). Either way the intro could not tell them, and the
    zone is left out of the chain. web/spawns.js flightClashes is the twin."""
    box = volume_box(zones[k])
    return dict(plain=[n for n, v in plain_volumes(scene, zones) if in_box(box, v)],
                zones=[j for j, z in enumerate(zones) if j != k and lands_by_line(z) and in_box(box, line_volume(z))])


def rope_frame(zone):
    """The normal landing frame that puts the six points at this zone's soldier starts.
    An inside or alternate landing moves the soldiers relative to the evac. Recover the frame
    from the first soldier using the same layout as place(), including an alternate direction."""
    start, facing = place(zone)['soldiers'][0]
    yaw = (facing - QUARTER) % TURN
    offset = turn([OFFSETS['frame'][i] - SOLDIERS[0][i] for i in range(3)], yaw)
    return [start[i] + offset[i] for i in range(3)], yaw


def zone_flight_place(scene, zone):
    """Where the intro's flight lands for `zone` (the Skyranger place plan, stage 2: F1): the game's own layout behind
    it, landing 1's grounded Skyranger (else the intro's flight place for group 0) carried by the rigid move from landing
    1's frame to the zone's (follow), whichever landing the zone holds; for an alternate zone with a place of its own,
    to the frame at that place, where Long War puts the squad (AltSpawnLoc, AltSpawnDir: the Codex review), the evac
    staying at the zone's own. dict(location, yaw), or None where the map has no landing or neither place.
    web/spawns.js zoneFlightPlace is the twin."""
    if (zone.get('kind') or 'normal') == 'alternate' and zone.get('alternate'):
        zone = dict(zone, location=zone['alternate']['location'], direction=zone['alternate']['direction'], kind='normal')
    own = own_landings(scene)
    landing = own[0].get('landing') if own else None
    bottom = ((scene.get('tileGrid') or {}).get('origin') or [None, None, None])[2]
    here = frame_of(landing, bottom) if landing else None
    if here is None:
        return None
    mesh = grounded_mesh(landing) or first_flight_place(scene)
    if mesh is None:
        return None
    at = place(zone)['frame'][0]
    location, rotation = follow(dict(old=[list(here[0]), here[1]], new=[at, yaw_of(zone['direction'])]),
                                [float(v) for v in mesh['location']], list(mesh['rotation']))
    return dict(location=location, yaw=float(rotation[1]))


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2 or argv[0] != 'check':
        print(__doc__)
        return 2
    with open(argv[1], encoding='latin-1', newline='') as f:
        text = f.read()
    lines = [l for l in text.splitlines() if l.startswith('LZArray=')]
    bad = []
    for line in lines:
        name, zone = parse_line(line)
        if write_line(name, zone) != line:
            bad.append(line)
    print('%d lines, %d written back byte for byte, %d differ' % (len(lines), len(lines) - len(bad), len(bad)))
    for line in bad[:10]:
        print('  ' + line)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
