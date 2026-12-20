"""The play checks of a built map (a quick build is enough): can the squad get where the map is meant to take it, both
ways, through its doors and gaps, and see or not see what it should.

    mapmaker check play <key> [--intent <file>]

Every map gets the landing's check: each soldier's spot stands on a floor a soldier can end a move on, and which of
the map's destinations (floor tiles a unit can end a move on) the squad reaches from the landing and back, by the
game's own links (tile_links: the link step of its tile build, ladders included) as a soldier takes them: plain
steps, climbing over and onto things, ladders, dropping down and opening doors (tools/shapes/play_checks.SOLDIER).
A destination that is not reached is listed to judge: it can be the top of a thing, never the floor of a room.

What the map is meant to give is said in an intent: a JSON file (--intent), or the one the generator declared with
ctx.intent(...) beside the run (intent.json). Tiles are [i, j, level] in the build's tile numbers; a box of tiles is
[i0, j0, i1, j1, level], ends included. A place is "landing" (each zone tested independently),
"landing:2" (only the second zone, counted from 1), "room:<name>"
(a room's destinations), a tile, or {"tiles": a box or a list of tiles}.

    {"start": "landing",                                   where rooms are reached from (default: the landing)
     "rooms": [{"name": "shed", "tiles": [28, 15, 33, 19, 0], "from": <place>}],
         every destination of the room is reached from its start and gets back to it; a room with none fails
     "doors": [{"name": "shed door", "a": [30, 14, 0], "b": [30, 15, 0]}],
         a link from a to b and one back; a missing link is said apart from drawn geometry standing in a soldier's way
         across the opening (which does not stop him, and is to judge)
     "routes": [{"name": "landing to the shed", "from": <place>, "to": <place>, "via": [<place>, ...], "oneWay": false}],
         a way from a tile of `from` to a tile of `to`, and back unless oneWay; across levels. `via`: places it
         passes in turn, which is how two routes between the same ends are told apart (one through the building,
         one round it): each stretch is the shortest way. Its moves are given, each climb, drop, ladder and door on
         it by the two tiles it joins, and how many of its tiles have full cover, low cover or none; the answer's
         data (coverage.routes.ways) lists each way's tiles and links
     "sight": [{"name": "...", "from": [i, j, l], "to": [i, j, l], "sees": true, "eye": "standing"}],
         a line from one tile's eye to the other's, at the floors' own heights ("standing" 99 over the floor,
         "crouching" 52, the cover rule's sweep, which low cover stands across), against what blocks sight
     "clearances": [{"name": "aisle", "tiles": [[21, 21, 0], [21, 22, 0]]}]}
         each tile a destination and each next one linked both ways; drawn geometry in a soldier's room (38 across,
         23 to 123 over the floor) at a tile or across a step is a tight space, to judge

Anything else in an intent is said as not checked. Sight here is a straight line at fixed heights: a layout check,
not the battle's (which adds stepping out, range and fog). Each assertion is counted in the answer's data, and a map
with no rooms declared makes no claim about its rooms. A 60 by 60 map takes up to a couple of minutes (the drawn
geometry is read only when the intent has doors or clearances).
"""
import collections
import json
import math
from pathlib import Path
import sys
import traceback

import numpy as np

import paths
paths.use('bake', 'upk', 'viewer', 'editor', 'shapes')

from command_results import CONFLICT, USAGE, Result, Stop, progress
import cover_checks
import project_checks
import workspace

FLOOR, RAMP, OCCUPIED, PARTLY, VALID = 0x2000, 0x4000, 0x8000, 0x10000, 0x400000
EYES = {'standing': 99.0, 'crouching': 52.0}
BODY = (19.0, 23.0, 123.0)          # a soldier's room: half its width, from and to over the floor (a layout figure)
KINDS = ('rooms', 'doors', 'routes', 'sight', 'clearances', 'pairs')
PAIR_FIELDS = ('los', 'flank', 'shooterLean', 'firingTile', 'effectiveCover', 'selectedFace', 'selectedHeight', 'coverReason')
LIST_AT_MOST = 12


def full(flags):
    return bool(flags & OCCUPIED) and not flags & PARTLY


class PlayMap:
    """A built map's floor tiles and the game's links between them, as a soldier takes them. `m`: its tiles
    (tile_links.Map, or one made up), `world`: its pieces (tile_world.World), `p`: its package (None: no ladders read),
    `drawn`: a function giving its drawn triangles (geometry.Scene), read when first asked; `names`: {actor export:
    the project's label}."""

    def __init__(self, m, world, p=None, drawn=None, names=None):
        import play_checks
        import tile_links
        self.m, self.world, self.p = m, world, p
        self._drawn, self._scene = drawn, None
        self.names = names or {}
        self.floors = {t for t in m.floor if m.flag(t) & FLOOR}
        self.stops = {t for t in self.floors if m.flag(t) & VALID and not full(m.flag(t))}
        predictor = tile_links.Predictor(m, world, p)
        self.links = {t: predictor.tile(t) for t in sorted(self.floors)}
        self.notes = []
        if p is not None:
            ladders = {}
            try:
                predictor.ladders(ladders)
            except Exception as error:  # noqa: BLE001 (a ladder that does not read leaves its links out, said)
                self.notes.append('the ladders\' links were not read (%s)' % error)
            for t, extra in ladders.items():
                self.links[t] = self.links.get(t, []) + extra
        self.kinds = play_checks.SOLDIER
        self.forward = collections.defaultdict(list)
        self.back = collections.defaultdict(list)
        for t, out in self.links.items():
            for link in out:
                k = play_checks.kind_of(link)
                n = tuple(link['to'])
                if k in self.kinds and n in self.floors:
                    self.forward[t].append((n, k))
                    self.back[n].append((t, k))

    def drawn(self):
        if self._scene is None and self._drawn is not None:
            self._scene = self._drawn()
        return self._scene

    def label(self, piece):
        """A built piece (tile_world's or geometry's) as the project names it, else by its own name."""
        return self.names.get(getattr(piece, 'actor', None)) or piece.name

    def floor_z(self, t):
        return self.m.floor_z(tuple(t))

    def walk(self, starts, backward=False):
        """{tile: (the tile it was reached from, the link's kind)} from `starts`, breadth first (a shortest way)."""
        graph = self.back if backward else self.forward
        reached = {tuple(s): (None, None) for s in starts}
        queue = collections.deque(reached)
        while queue:
            t = queue.popleft()
            for n, k in graph.get(t, ()):
                if n not in reached:
                    reached[n] = (t, k)
                    queue.append(n)
        return reached

    def linked(self, a, b):
        """The kinds of soldier link from a to b."""
        return [k for n, k in self.forward.get(tuple(a), ()) if n == tuple(b)]

    def why_no_link(self, a, b):
        """Why the game gives no link from tile a to tile b: its floor, what fills it, the pathing sweep between them,
        the step's height."""
        import tile_build
        import tile_links
        m = self.m
        a, b = tuple(a), tuple(b)
        for t, name in ((a, 'a'), (b, 'b')):
            if not m.inside(t):
                return '%s %s is outside the grid' % (name, list(t))
            if not m.flag(t) & FLOOR:
                return '%s %s has no floor' % (name, list(t))
            if full(m.flag(t)):
                inside = self.world.overlaps(m.position(t) + (0, 0, 28.0), (48.0, 48.0, 32.0), 'occupancy')
                return '%s %s is filled by %s' % (name, list(t), ', '.join(sorted({self.label(pc) for pc, _ in inside})) or 'a piece')
        d = (b[0] - a[0], b[1] - a[1])
        if max(abs(d[0]), abs(d[1])) != 1:
            return 'the tiles are not side by side'
        if abs(m.floor_z(a) - m.floor_z(b)) >= 32 and not (m.flag(a) | m.flag(b)) & RAMP:
            return 'a step of %.0f between their floors (a plain step takes less than 32)' % abs(m.floor_z(a) - m.floor_z(b))
        start = np.array(m.floor[a]['loc'], float) + (0, 0, 64.0)
        end = np.array(m.floor[b]['loc'], float) + (0, 0, 64.0)
        met = self.world.trace_all(start, end, tile_build.BLOCK_EXTENT, 'pathing')
        if met:
            return 'the walking sweep between them meets %s' % ', '.join(sorted({self.label(h['piece']) for h in met}))
        row = next((r for r in tile_links.DIRS if r[0] == d), None)
        if row and (m.flag(a) & row[1] or m.flag(b) & row[2]):
            return 'the tiles\' stored walking bits close the step'
        return 'the game\'s link step gives none'

    def in_the_way(self, a, b=None, skip=()):
        """The drawn pieces standing in a soldier's room at tile a, or across the step from a to b: [label]."""
        scene = self.drawn()
        if scene is None or not len(scene.tris):
            return []
        pa = np.array(self.m.floor[tuple(a)]['loc'], float)
        pb = np.array(self.m.floor[tuple(b)]['loc'], float) if b is not None else pa
        half, low, high = BODY
        base = max(pa[2], pb[2])
        lo = np.array([min(pa[0], pb[0]) - half, min(pa[1], pb[1]) - half, base + low])
        hi = np.array([max(pa[0], pb[0]) + half, max(pa[1], pb[1]) + half, base + high])
        out = set()
        for k in np.unique(scene.owner[boxed(scene.tris, lo, hi)]):
            pc = scene.pieces[int(k)]
            if pc.cls not in skip:
                out.add(self.label(pc))
        return sorted(out)


def boxed(tris, lo, hi):
    """(n,) bool: the triangles that meet the box lo..hi (a separating-axis test: the box's axes, the triangle's
    normal and its edges crossed with the axes)."""
    tris = np.asarray(tris, float)
    if not len(tris):
        return np.zeros(0, bool)
    centre, radius = (lo + hi) / 2, (hi - lo) / 2
    a = tris - centre
    near = (a.min(1) <= radius).all(1) & (a.max(1) >= -radius).all(1)
    out = np.zeros(len(tris), bool)
    idx = np.nonzero(near)[0]
    if not len(idx):
        return out
    a = a[idx]
    edges = a[:, [1, 2, 0]] - a
    axes = np.concatenate([np.cross(edges[:, 0], edges[:, 1])[:, None],
                           np.cross(edges[:, :, None], np.eye(3)[None, None]).reshape(-1, 9, 3)], axis=1)
    p = axes @ a.transpose(0, 2, 1)
    out[idx] = (np.maximum(p.min(2), -p.max(2)) <= (abs(axes) @ radius) + 1e-7).all(1)
    return out


# ---- places -------------------------------------------------------------------------------------------------------

def is_tile(v):
    return isinstance(v, (list, tuple)) and len(v) == 3 and all(isinstance(x, int) and not isinstance(x, bool) for x in v)


def tile_set(v):
    """Tiles from a box [i0, j0, i1, j1, level] (ends included) or a list of tiles; None when it is neither."""
    if isinstance(v, (list, tuple)) and len(v) == 5 and all(isinstance(x, int) and not isinstance(x, bool) for x in v):
        i0, j0, i1, j1, level = v
        return [(i, j, level) for i in range(min(i0, i1), max(i0, i1) + 1) for j in range(min(j0, j1), max(j0, j1) + 1)]
    if isinstance(v, (list, tuple)) and v and all(is_tile(t) for t in v):
        return [tuple(t) for t in v]
    return None


def landing_tiles(document, scene, play):
    """The tile each soldier of each landing zone stands on: [(zone number, soldier number, tile or None, the spot)]
    (None: no floor of the build under the spot)."""
    import spawns
    zones = document.get('landingZones') or []
    found = spawns.own_landings(scene.s) if scene is not None else []
    if document.get('landingZones') is None:
        zones = [row['zone'] for row in found]
    mine = {k: found[j] for j, k in enumerate(spawns.own_slots(zones, len(found)))} if found else {}
    out = []
    m = play.m
    for k, z in enumerate(zones):
        for n, (spot, _) in enumerate(spawns.soldier_spots(z, mine.get(k))):
            i, j, _ = m.at(spot)
            best = None
            for t in play.floors:
                if t[0] == i and t[1] == j:
                    fz = m.floor_z(t)
                    if spot[2] - 112.0 <= fz <= spot[2] + 16.0 and (best is None or fz > m.floor_z(best)):
                        best = t
            out.append((k + 1, n + 1, best, [round(v, 1) for v in spot]))
    return out


class Places:
    """What an intent's places stand for, worked out once: the landing's tiles and the rooms' destinations."""

    def __init__(self, play, document, scene, rooms):
        self.play = play
        self.zones = collections.defaultdict(list)
        for zone, _, tile, _ in landing_tiles(document, scene, play) if document else []:
            if tile in play.stops:
                self.zones[zone].append(tile)
        self.zone_count = max(len((document or {}).get('landingZones') or []), max(self.zones, default=0))
        self.rooms = {r['name']: r for r in rooms if isinstance(r, dict) and isinstance(r.get('name'), str)}

    def tiles(self, place):
        """(tiles, words for it) of a place, or raise ValueError saying what is wrong with it."""
        if place == 'landing' or isinstance(place, str) and place.startswith('landing:'):
            zone = 1 if place == 'landing' else int(place[8:])
            if not self.zones.get(zone):
                raise ValueError('the project has no landing zone with a soldier\'s spot on a floor')
            return self.zones[zone], 'the landing' if place == 'landing' else 'landing zone %d' % zone
        if isinstance(place, str) and place.startswith('room:'):
            room = self.rooms.get(place[5:])
            if room is None:
                raise ValueError('no room called %r is declared' % place[5:])
            return [t for t in tile_set(room['tiles']) or [] if t in self.play.stops], 'room %s' % place[5:]
        if is_tile(place):
            return [tuple(place)], 'tile %s' % list(place)
        if isinstance(place, dict) and tile_set(place.get('tiles')) is not None:
            return tile_set(place['tiles']), 'tiles %s' % place['tiles']
        raise ValueError('%r is not a place ("landing", "room:<name>", [i, j, level] or {"tiles": ...})' % (place,))


# ---- the intent -----------------------------------------------------------------------------------------------------

def read_intent(value):
    """An intent's assertions by kind, checked for form: ({kind: [entry]}, start, [(kind or key, entry, why)] of what
    is not in a form check play takes, [key] it does not know)."""
    if not isinstance(value, dict):
        return {}, None, [('intent', value, 'an intent is a JSON object')], []
    unknown = sorted(k for k in value if k not in KINDS + ('start',))
    bad, out = [], {}
    for kind in KINDS:
        entries = value.get(kind) or []
        if not isinstance(entries, list):
            bad.append((kind, entries, 'a list of assertions is wanted'))
            continue
        for e in entries:
            why = entry_problem(kind, e)
            if why:
                bad.append((kind, e, why))
            else:
                out.setdefault(kind, []).append(e)
    return out, value.get('start', 'landing'), bad, unknown


def entry_problem(kind, e):
    if not isinstance(e, dict):
        return 'an assertion is a JSON object'
    if kind == 'rooms':
        if not isinstance(e.get('name'), str) or tile_set(e.get('tiles')) is None:
            return 'a room needs a name and tiles (a box [i0, j0, i1, j1, level] or a list of tiles)'
    elif kind == 'doors':
        if not (is_tile(e.get('a')) and is_tile(e.get('b'))):
            return 'a door needs its two tiles, a and b, as [i, j, level]'
    elif kind == 'routes':
        if 'from' not in e or 'to' not in e:
            return 'a route needs from and to'
        if 'via' in e and not isinstance(e['via'], list):
            return 'a route\'s via is a list of places, in the order they are passed'
    elif kind == 'pairs':
        if not all(is_tile(e.get(k)) for k in ('from', 'to')) or not any(k in e for k in PAIR_FIELDS):
            return 'a pair needs from and to tiles and at least one expected result'
        if 'occupied' in e and not is_tile(e['occupied']):
            return 'occupied must be one tile'
        if 'firingTile' in e and e['firingTile'] is not None and not is_tile(e['firingTile']):
            return 'firingTile must be a tile or null'
        if set(e) - set(PAIR_FIELDS) - {'name', 'from', 'to', 'occupied'}:
            return 'unknown pair assertion field'
    elif kind == 'sight':
        if not (is_tile(e.get('from')) and is_tile(e.get('to')) and isinstance(e.get('sees'), bool)):
            return 'a sight pair needs from and to as [i, j, level] and sees (true or false)'
        if e.get('eye', 'standing') not in EYES:
            return 'eye is %s' % ' or '.join(EYES)
    elif kind == 'clearances':
        tiles = e.get('tiles')
        if not (isinstance(tiles, list) and tiles and all(is_tile(t) for t in tiles)):
            return 'a clearance needs tiles, a list of [i, j, level]'
    return None


def name_of(kind, e, n):
    return e.get('name') or '%s %d' % (kind[:-1] if kind.endswith('s') else kind, n + 1)


# ---- the checks -----------------------------------------------------------------------------------------------------

def check_landing(result, play, document, scene):
    """Each soldier's spot on a destination, and the map's destinations reached from the landing and back."""
    spots = landing_tiles(document, scene, play)
    if not spots:
        result.skip('no-landing', 'the project has no landing zone: the squad\'s reach was not checked')
        return dict(zones=0)
    starts = collections.defaultdict(list)
    for zone, n, t, spot in spots:
        starts.setdefault(zone, [])
        if t is None:
            result.error('landing-no-floor', 'landing zone %d: soldier %d\'s spot %s has no floor of the build under it'
                         % (zone, n, spot), spot)
        elif t not in play.stops:
            result.error('landing-not-destination', 'landing zone %d: soldier %d stands on %s, a floor no unit can end a move '
                         'on (filled, or not a valid destination)' % (zone, n, list(t)), list(t))
        else:
            starts[zone].append(t)
    reached, unreachable, stranded, rows = set(play.stops), set(), set(), []
    for zone, tiles in starts.items():
        missed, stuck = reach_zone(result, play, tiles, zone)
        reached.difference_update(missed, stuck)
        unreachable.update(missed)
        stranded.update(stuck)
        rows.append(dict(zone=zone, onFloor=len(tiles), reached=len(play.stops) - len(missed) - len(stuck),
                         unreached=len(missed), stranded=len(stuck)))
    return dict(zones=len(rows), spots=len(spots), onFloor=sum(map(len, starts.values())), destinations=len(play.stops),
                reached=len(reached), unreached=len(unreachable), stranded=len(stranded - unreachable), byZone=rows)


def reach_zone(result, play, starts, zone):
    out = play.walk(starts)
    back = play.walk(starts, backward=True)
    unreached = sorted(play.stops - set(out))
    stranded = sorted(t for t in play.stops if t in out and t not in back)
    for words, tiles, code in (('no way to them from the landing', unreached, 'unreached'),
                               ('reached from the landing with no way back to it', stranded, 'stranded')):
        if not tiles:
            continue
        levels = collections.Counter(t[2] for t in tiles)
        result.judge(code, ('zone %d: ' % zone) + '%d destination(s) with %s (%s): each must be the top of a thing, never the floor of a room or '
                     'a roof meant to be reached; the first: %s' % (
                         len(tiles), words, ', '.join('%d on level %d' % (v, k) for k, v in sorted(levels.items())),
                         ', '.join(str(list(t)) for t in tiles[:LIST_AT_MOST])), [list(t) for t in tiles[:LIST_AT_MOST]])
    return unreached, stranded


def way_words(play, reached, tile):
    """The kinds of link other than plain steps on the way to `tile`."""
    import play_checks
    kinds, t = collections.Counter(), tuple(tile)
    steps = 0
    while t in reached and reached[t][0] is not None:
        prev, k = reached[t]
        steps += 1
        if k is not None:
            kinds[play_checks.LINK_NAMES.get(k, str(k))] += 1
        t = prev
    return steps, kinds


def way_links(reached, tile):
    """The links other than plain steps on the way to `tile`, in order: [(kind, from tile, to tile)], each a climb, a
    drop, a ladder or a door with the two tiles it joins."""
    import play_checks
    out, t = [], tuple(tile)
    while t in reached and reached[t][0] is not None:
        prev, k = reached[t]
        if k is not None:
            out.append((play_checks.LINK_NAMES.get(k, str(k)), prev, t))
        t = prev
    return out[::-1]


LINKS_SAID = 8                  # the most links a note names by their tiles (the data lists them all)


def links_words(links):
    """The links of a way in words, each with its tiles: "by ClimbOnto [3, 4, 0] to [3, 5, 1], DropDown ...", or ''."""
    if not links:
        return ''
    shown = ', '.join('%s %s to %s' % (k, list(a), list(b)) for k, a, b in links[:LINKS_SAID])
    return ', by %s%s' % (shown, ', and %d more' % (len(links) - LINKS_SAID) if len(links) > LINKS_SAID else '')


def way_tiles(reached, tile):
    """The tiles of the way to `tile`, from its start: [(i, j, level), ...]."""
    out, t = [], tuple(tile)
    while t is not None and t in reached:
        out.append(t)
        t = reached[t][0]
    return out[::-1]


def trace(play, stops):
    """A way through `stops` ([(tiles, words), ...]) in turn, each stretch the shortest from where the last one
    ended: (its tiles, its links other than plain steps in order (way_links), None), or (None, None, (from words, to
    words, the reached tile nearest the stop not reached and how far from it it is))."""
    tiles, links = [], []
    at, said = stops[0]
    for goal, words in stops[1:]:
        out = play.walk(at)
        got = [t for t in goal if t in out]
        if not got:
            return None, None, (said, words, nearest(out, goal))
        steps, _, end = min((way_words(play, out, t) + (t,) for t in got), key=lambda s: s[0])
        stretch = way_tiles(out, end)
        tiles += stretch if not tiles else stretch[1:]
        links += way_links(out, end)
        at, said = [end], words
    return tiles, links, None


def nearest(reached, targets):
    """The reached tile nearest any of `targets` (across, then up), and how many tiles from it."""
    best = None
    for t in reached:
        for g in targets:
            d = max(abs(t[0] - g[0]), abs(t[1] - g[1])) + abs(t[2] - g[2])
            if best is None or d < best[1]:
                best = (t, d)
    return best


def per_zone(places, assertions, start=None):
    # A route with several references to the landing must use the same zone for all of them.
    for entry in assertions:
        points = [entry.get('from', start), entry.get('to')] + (entry.get('via') or [])
        if places.zone_count < 2 or 'landing' not in points:
            yield entry
            continue
        for zone in range(1, places.zone_count + 1):
            replace = lambda p: 'landing:%d' % zone if p == 'landing' else p
            row = dict(entry, name='%s (zone %d)' % (entry.get('name') or 'route', zone),
                       **{'from': replace(points[0])})
            if 'to' in entry:
                row.update(to=replace(points[1]), via=[replace(p) for p in points[2:]])
            yield row


def check_rooms(result, play, places, rooms, start):
    if not rooms:
        result.skip('no-rooms', 'the intent declares no rooms: no claim about any room\'s reach is made')
        return dict(declared=0)
    checked = 0
    for n, room in enumerate(per_zone(places, rooms, start)):
        name = name_of('rooms', room, n)
        box = tile_set(room['tiles'])
        stops = [t for t in box if t in play.stops]
        where = room['tiles']
        if not stops:
            floors = [t for t in box if t in play.floors]
            result.error('room-empty', 'room %s has no tile a soldier can stand on (%d of its %d tiles have a floor%s)'
                         % (name, len(floors), len(box), ', all filled or not destinations' if floors else ''), where)
            continue
        try:
            starts, words = places.tiles(room.get('from', start))
        except ValueError as error:
            (result.error if str(room.get('from', start)).startswith('landing:') else result.skip)('room-no-start', 'room %s: its start can\'t be found (%s)' % (name, error), where)
            continue
        checked += 1
        out, back = play.walk(starts), play.walk(starts, backward=True)
        missed = [t for t in stops if t not in out]
        stuck = [t for t in stops if t in out and t not in back]
        if missed:
            near = nearest(out, missed)
            result.error('room-unreached', 'room %s: %d of its %d destinations are not reached from %s (%s)%s' % (
                name, len(missed), len(stops), words, ', '.join(str(list(t)) for t in missed[:LIST_AT_MOST]),
                '; the nearest tile reached is %s, %d tiles away' % (list(near[0]), near[1]) if near else ''), where)
        if stuck:
            result.error('room-no-way-back', 'room %s: from %d of its destinations there is no way back to %s (%s)' % (
                name, len(stuck), words, ', '.join(str(list(t)) for t in stuck[:LIST_AT_MOST])), where)
        if not missed and not stuck:
            nearest_stop = min(stops, key=lambda t: way_words(play, out, t)[0])
            steps, _ = way_words(play, out, nearest_stop)
            result.note('room', 'room %s: all %d destinations reached from %s and back (the nearest, %s, %d moves away%s)' % (
                name, len(stops), words, list(nearest_stop), steps, links_words(way_links(out, nearest_stop))), where)
    return dict(declared=len(rooms), checked=checked)


def check_doors(result, play, doors):
    if not doors:
        return dict(declared=0)
    for n, door in enumerate(doors):
        name = name_of('doors', door, n)
        a, b = tuple(door['a']), tuple(door['b'])
        ok = True
        for x, y in ((a, b), (b, a)):
            if not play.linked(x, y):
                ok = False
                result.error('door-no-link', '%s: no link from %s to %s: %s' % (name, list(x), list(y), play.why_no_link(x, y)), list(x))
        if ok:
            met = play.in_the_way(a, b, skip=('XComInteractiveLevelActor',))
            if met:
                result.judge('door-tight', '%s: drawn geometry of %s stands in a soldier\'s way across the opening (it does not '
                             'stop him; he shows walking through it)' % (name, ', '.join(met)), list(a))
    return dict(declared=len(doors), drawn=play.drawn() is not None)


COVER_WORDS = (('H', 'full cover'), ('l', 'low cover'), ('.', 'no cover'))


def check_routes(result, play, places, routes, cover=None):
    """Each route's way there, and back unless one way, through its `via` places in turn. `cover`: a function giving
    a floor tile's cover by the game's rule ('H', 'l' or '.'; cover_checks.tile_cover), counted along each way."""
    if not routes:
        return dict(declared=0)
    checked, ways = 0, []
    for n, route in enumerate(per_zone(places, routes)):
        name = name_of('routes', route, n)
        try:
            stops = [places.tiles(p) for p in [route['from']] + list(route.get('via') or []) + [route['to']]]
        except ValueError as error:
            (result.error if any(str(p).startswith('landing:') for p in [route['from'], route['to']] + list(route.get('via') or [])) else result.skip)('route-place', '%s: %s' % (name, error))
            continue
        empty = False
        for k, (tiles, words) in enumerate(stops):
            lost = [t for t in tiles if t not in play.stops]
            stops[k] = ([t for t in tiles if t in play.stops], words)
            if not stops[k][0]:
                result.error('route-empty', '%s: %s has no tile a soldier can stand on%s' % (
                    name, words, ' (%s: %s)' % (', '.join(str(list(t)) for t in lost[:4]), 'no floor, filled or not a '
                                                'valid destination') if lost else ''), list(lost[0]) if lost else None)
                empty = True
                break
        if empty:
            continue
        checked += 1
        for back, order in ((False, stops),) + (() if route.get('oneWay') else ((True, stops[::-1]),)):
            tiles, links, short = trace(play, order)
            passing = ' by way of %s' % ', '.join(words for _, words in order[1:-1]) if len(order) > 2 else ''
            if tiles is None:
                wx, wy, near = short
                result.error('route-none', '%s: no way from %s to %s%s' % (
                    name, wx, wy, '; it gets as far as %s, %d tiles short' % (list(near[0]), near[1]) if near else ''),
                    list(next(t for t, w in order if w == wy)[0]))
                continue
            way = dict(name=name, back=back, moves=len(tiles) - 1, tiles=[list(t) for t in tiles],
                       links=[dict(kind=k, at=list(a), to=list(b)) for k, a, b in links])
            counted = ''
            if cover is not None:
                marks = collections.Counter(cover(t) for t in tiles)
                way['cover'] = {words: marks.get(mark, 0) for mark, words in COVER_WORDS}
                counted = '; its %d tiles: %s' % (len(tiles), ', '.join('%d %s' % (marks.get(mark, 0), words)
                                                                       for mark, words in COVER_WORDS))
            ways.append(way)
            result.note('route', '%s: from %s to %s%s in %d moves%s%s' % (
                name, order[0][1], order[-1][1], passing, len(tiles) - 1, links_words(links), counted))
    return dict(declared=len(routes), checked=checked, ways=ways)


def eye(play, t, height):
    p = np.array(play.m.position(tuple(t)), float)
    p[2] = play.m.floor_z(tuple(t)) + height
    return p


def check_pairs(result, play, pairs):
    from tactical_grid import Grid
    from tactical_queries import query
    grid = Grid(play.m)
    checked = 0
    for n, pair in enumerate(pairs):
        label = name_of('pairs', pair, n)
        answer = query(grid, dict(pair, op='pair'))
        if answer['effectiveCover'] == 'unknown' or answer['coverReason'] == 'invalid-destination':
            result.skip('pair-unresolved', '%s: %s' % (label, answer['coverReason']))
            continue
        checked += 1
        for key in PAIR_FIELDS:
            actual = answer[key]
            if isinstance(actual, tuple):
                actual = list(actual)
            if key in pair and pair[key] != actual:
                result.error('pair', '%s: expected %s %s, got %s' % (label, key, pair[key], actual), pair['to'])
    return dict(declared=len(pairs), checked=checked)


def check_sight(result, play, pairs):
    if not pairs:
        return dict(declared=0)
    checked = 0
    for n, pair in enumerate(pairs):
        name = name_of('sight', pair, n)
        a, b = tuple(pair['from']), tuple(pair['to'])
        lost = [t for t in (a, b) if t not in play.floors]
        if lost:
            result.error('sight-no-floor', '%s: %s %s no floor, so no eye height' % (
                name, ' and '.join(str(list(t)) for t in lost), 'has' if len(lost) == 1 else 'have'), list(lost[0]))
            continue
        checked += 1
        height = EYES[pair.get('eye', 'standing')]
        hit = play.world.trace(eye(play, a, height), eye(play, b, height), kind='sight')
        sees = hit is None
        if sees != pair['sees']:
            result.error('sight', '%s: %s %s %s at %s eye height, %s' % (
                name, list(a), 'sees' if sees else 'does not see', list(b), pair.get('eye', 'standing'),
                'nothing stands between them' if sees else 'the line meets %s' % play.label(hit['piece'])), list(a))
    return dict(declared=len(pairs), checked=checked)


def check_clearances(result, play, clearances):
    if not clearances:
        return dict(declared=0)
    for n, c in enumerate(clearances):
        name = name_of('clearances', c, n)
        tiles = [tuple(t) for t in c['tiles']]
        bad = [t for t in tiles if t not in play.stops]
        for t in bad:
            result.error('clearance-not-destination', '%s: %s is no tile a soldier can stand on (%s)' % (
                name, list(t), 'no floor' if t not in play.floors else 'filled, or not a valid destination'), list(t))
        for x, y in zip(tiles, tiles[1:]):
            if x in bad or y in bad:
                continue
            for s, e in ((x, y), (y, x)):
                if not play.linked(s, e):
                    result.error('clearance-no-link', '%s: no link from %s to %s: %s' % (name, list(s), list(e), play.why_no_link(s, e)), list(s))
        tight = collections.OrderedDict()
        for t in tiles:
            if t not in bad:
                for label in play.in_the_way(t):
                    tight.setdefault(label, []).append(list(t))
        for x, y in zip(tiles, tiles[1:]):
            if x not in bad and y not in bad:
                for label in play.in_the_way(x, y):
                    tight.setdefault(label, []).append([list(x), list(y)])
        for label, at in tight.items():
            result.judge('tight', '%s: drawn geometry of %s stands in a soldier\'s room at %s' % (name, label, at[:4]), at[0])
    return dict(declared=len(clearances), drawn=play.drawn() is not None)


def check_play(result, play, document, scene, intent=None, cover=None):
    """The landing's check and each assertion of the intent; coverage in result.data['coverage']. A part that fails to
    run is an error of its own. `cover`: a tile's cover by the game's rule (check_routes counts it along each way)."""
    coverage = result.data.setdefault('coverage', {})
    assertions, start, bad, unknown = read_intent(intent if intent is not None else {})
    if intent is None:
        result.skip('no-intent', 'no intent: rooms, doors, routes, sight pairs and clearances were not checked, only the '
                    'landing\'s reach (declare them with ctx.intent(...) in the generator, or --intent <file>)')
    for key in unknown:
        result.skip('intent-unknown', 'the intent\'s %r is not an assertion check play takes (%s): not checked' % (key, ', '.join(KINDS)))
    for kind, entry, why in bad:
        result.error('intent-bad', 'the intent\'s %s entry %s: %s' % (kind, json.dumps(entry)[:160], why))
    places = Places(play, document, scene, assertions.get('rooms') or [])
    parts = (('landing', lambda: check_landing(result, play, document, scene)),
             ('rooms', lambda: check_rooms(result, play, places, assertions.get('rooms') or [], start)),
             ('doors', lambda: check_doors(result, play, assertions.get('doors') or [])),
             ('routes', lambda: check_routes(result, play, places, assertions.get('routes') or [], cover)),
             ('sight', lambda: check_sight(result, play, assertions.get('sight') or [])),
             ('clearances', lambda: check_clearances(result, play, assertions.get('clearances') or [])))
    if assertions.get('pairs'):
        parts += (('pairs', lambda: check_pairs(result, play, assertions['pairs'])),)
    for part, run in parts:
        try:
            coverage[part] = run()
        except Exception as error:      # noqa: BLE001 (a part that could not run fails the check, said)
            traceback.print_exc(file=sys.stderr)
            coverage[part] = None
            result.error('part-failed', 'the %s part could not run (%s: %s): nothing it checks is known' % (part, type(error).__name__, error))
    coverage['tiles'] = dict(floors=len(play.floors), destinations=len(play.stops),
                             links=sum(len(v) for v in play.forward.values()))
    for note in play.notes:
        result.warn('ladders', note)
    return coverage


# ---- the command ----------------------------------------------------------------------------------------------------

def run_check_play(args):
    ws = workspace.current(args)
    given = None
    if args.intent:
        path = Path(args.intent)
        try:
            given = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError) as error:
            raise Stop(USAGE, 'the intent %s can\'t be read (%s)' % (path, error))
    with project_checks.BuiltRun(ws, args.key, getattr(args, 'build_run', None)) as run:
        result = Result('check play', args.key)
        run.label(result)
        intent = run.intent
        if given is not None:
            intent = given
            result.keep(path, 'the intent checked')
        elif intent is not None:
            result.keep(run.folder.runs / run.intent_from / 'intent.json', 'the intent checked (the generator\'s%s)' % (
                '' if run.intent_from == run.run.name else ', from run %s: the generation this build stands on' % run.intent_from))
        progress('reading the build of run %s and the game\'s links (%s)' % (run.run.name, run.upk.name))
        import tile_links
        built = cover_checks.Built(run.upk, ws=ws)
        pieces = project_checks.Pieces(run.document, run.scene, run.sources, run.tags)
        names = {pc.actor: label for pc, label in cover_checks.built_names(built, pieces).items()}

        def drawn():
            import geometry
            progress('reading the build\'s drawn geometry')
            return geometry.read_scene(built.p)
        play = PlayMap(tile_links.Map(built.p), built.world, built.p, drawn, names)
        view = built.view()
        c = check_play(result, play, run.document, run.scene, intent, cover=lambda tile: cover_checks.tile_cover(built, view, tile))
        land = c.get('landing') or {}

        def declared(part):
            return (c.get(part) or {}).get('declared', 0)
        result.summary = project_checks.summary_line([
            ('destinations', land.get('destinations')), ('reached from the landing and back', land.get('reached')),
            ('rooms', declared('rooms')), ('doors', declared('doors')), ('routes', declared('routes')),
            ('sight pairs', declared('sight')), ('clearances', declared('clearances'))] +
            ([('tactical pairs', declared('pairs'))] if 'pairs' in c else []), result)
        if result.count('error'):
            result.next = 'mapmaker cover why %s <i> <j> <level> --hits names what stands at a tile; fix, build again and check again' % args.key
        if getattr(args, 'control', False):
            result.note('control', 'Separate control check. The ordinary play report and tiles are unchanged.')
            return run.finish(result, 'play-control', 'play-control-report.json')
        answer = run.finish(result, 'play', 'play-check-report.json')
        if answer.outcome() != CONFLICT and not run.historical:
            import visual_review
            visual_review.save_tiles(run, play)
        return answer


def add_commands(commands):
    commands.group('check', 'Check a map: its saved project, or its build')
    p = commands.leaf('play', run_check_play, 'Routes, doors, rooms, sight and clearance on the newest build, by the game\'s '
                      'own links', group='check', description=__doc__.split('\n\n', 1)[1].replace('    mapmaker check play <key> [--intent <file>]\n\n', ''))
    p.epilog = 'Use mapmaker tactical --help for built tile, pair, route and area queries.'
    p.add_argument('key', help='the map\'s key')
    p.add_argument('--control', action='store_true', help='record a separate control report, retaining failures and leaving the main play result intact')
    p.add_argument('--intent', metavar='<file>', help='an intent file (default: the generator\'s intent.json beside the run, '
                   'else beside the generation the run stands on)')
    p.add_argument('--build-run', metavar='<run>', help=project_checks.BUILD_RUN_HELP)
