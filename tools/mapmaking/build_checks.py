"""The checks that read a map's built package (a quick build is enough): its buildings' floor lists, its tiles and the
links between them, its ladders, which floors are destinations, the links the game reads before the battle rebuilds
them, and what fills the tiles.

    mapmaker check build <key> [--only <part> ...] [--build-run <run>]
    mapmaker check build --prefab <name> [--only <part> ...]

The summary and coverage.tiles.rebuildQueued count distinct tiles queued by the main map's startup
rebuild volumes. A smaller queue can shorten the wait after the dropship intro. Mission scripts
and streamed levels can add tiles in play. With --json, coverage.tiles.border
compares the expected perimeter perLayer with keptByLayer after that queue,
starting at the bottom. queued counts perimeter tiles due for a rebuild.
interior counts surviving border marks inside the playable area.

In the building list, (UFO) marks each live volume with IsUfo set in the package.
Check data.buildings[].ufo and box against the actual ship. Long War can use
any flagged building for the command pod. Review multiple flags (building-ufo).
On maps with a flagged volume, data.commanderPods lists the enabled fallback
markers and their containing UFO boxes. Check commander-outside-ufo warnings.
An enclosing box alone cannot prove an interior tile is walkable.

Floor findings identify a built actor in the JSON actor field. Quick and baked
builds record which project copy became that actor in the manifest's builtActors.
If an older build leaves several possible copies, the check names the built
actor and mesh. Rebuild to identify the project copy before editing it.

The package is the newest build attempt's, of the project as it is saved now (a build of an earlier save is refused;
--build-run reads a named attempt, one of an earlier save as historical, while its package is still in place),
copied under its guard and proven to be that attempt's build (project_checks.BuiltRun: a build a later one replaced is
refused as stale, and a save or a build while the check runs leaves no pass), or a prefab's newest ready test build
(mapmaker prefab test; refused when the prefab was saved again since). Its parts:

    floors        what each building's floors list, as the Build wrote them: a large piece on two floors' lists (a roof
                  or deck on both stays drawn while the cursor is on the lower one), a piece standing in a floor's
                  boxes that no floor lists (it never hides), a flat piece that collides with nothing on an upper floor
                  (the floor rule leaves it off unless its record asks to hide with its floor), a piece listed on a low
                  floor that stands mostly in the storey above it
    reach         which destinations (floor tiles a unit can end a move on) of each building's storeys and roof, each
                  made deck and the landing a soldier reaches from the ground round the buildings and gets back from,
                  by the game's own links for the build's tiles (tile_links: its link step and its ladders)
    ladders       each ladder's foot and top tiles, whether the game's ladder step links them, and whether both links
                  are still there after the battle's rebuild (it relinks a ladder only when it rebuilds its foot tile,
                  and loses the way down when it rebuilds the top tile after the foot)
    destinations  floor tiles of storeys, decks and the landing that are no destination (their floor piece is not a
                  valid destination: a unit walks across them and never stops there)
    start         the links the package stores, which the game reads before the battle rebuilds them (Long War's spawn
                  check walks them): links naming a piece the Build took out of the level, links to a tile with no
                  floor, destinations the landing reaches over the rebuilt links and not over the stored ones, stored
                  lists that differ from the rebuilt ones where no rebuild volume reaches (kept for the whole battle)
    occupancy     each level's tiles as a plan (kept in the run: build-tiles.txt), and the tiles of each storey that a
                  piece fills whole (nobody stands there)

Tiles are (i, j, level) in the build's tile numbers. Pieces are named as the project names them where the built piece
is one of its records (found by its place and turn), else by their actor's name in the build.
"""
import collections
import math
import sys
import traceback

import paths
paths.use('bake', 'upk', 'viewer', 'editor', 'shapes')

from command_results import UNAVAILABLE, USAGE, Result, Stop, progress
from build_tiles import BuildTiles, nearest, walk
import game_scene
import map_runs
from play_checks import (CLIMB_ONTO, CLIMB_OVER, DROP_DOWN, JUMP_UP, JUMPER, KICK_DOOR, LADDER, LINK_NAMES,  # noqa: F401
                         SOLDIER, WALL_CLIMB, kind_of)
import project_checks
from tile_build import VALID
from tile_links import FLOOR, OCCUPIED, PARTLY, RAMP, full
import workspace

TILE, LEVEL = 96.0, 64.0
P = 'TheWorld.PersistentLevel.'
PARTS = ('floors', 'reach', 'ladders', 'destinations', 'start', 'occupancy')
LIST_AT_MOST = 12
# Long War's spawn check walks to the squad over the stored links, both ways, without jumps, wall climbs and drops
WALKING = (None, CLIMB_OVER, CLIMB_ONTO, LADDER, KICK_DOOR)
# the floor lists: a piece of this many units across or more (its footprint's area, LARGE squared) on two floors is a
# roof or a deck; past HUGE squared it is the ground or a backdrop (the buildings' scripts list such too)
LARGE, HUGE = 150.0, 4000.0
SPAN_OVER = 24.0            # a piece reaching this far over its floor's top, its most part over it, spans the storey
SAME_BOX = 2.0              # a building of the project and a built one are one where their boxes agree to this
DEEP = 14.0                 # (at the bottom, the Build may write a building's floor volumes this far under its box)
SAME = 0.6                  # a built piece within this of a record's place is that record's (cover_checks.SAME)
ROOF_REACH = 3 * LEVEL      # a floor tile this far over a building's top floor box, in its footprint, is its roof's


def tile_list(tiles, limit=LIST_AT_MOST):
    tiles = sorted(tiles, key=lambda t: (t[2], t[1], t[0]))
    return ', '.join(str(list(t)) for t in tiles[:limit]) + (' and %d more' % (len(tiles) - limit) if len(tiles) > limit else '')


def by_level(tiles):
    levels = collections.Counter(t[2] for t in tiles)
    return ', '.join('%d on level %d' % (n, level) for level, n in sorted(levels.items()))


# ---- a built map's tiles, as the checks read them ----------------------------------------------------------------------

def reverse(graph):
    out = collections.defaultdict(list)
    for t, row in graph.items():
        for n, k in row:
            out[n].append((t, k))
    return out


def way_kinds(reached, tile):
    """The kinds of link other than plain steps on the way to `tile`: Counter."""
    kinds, t = collections.Counter(), tuple(tile)
    while t in reached and reached[t][0] is not None:
        prev, k = reached[t]
        if k is not None:
            kinds[LINK_NAMES.get(k, str(k))] += 1
        t = prev
    return kinds


def groups(tile_set):
    """Tiles that touch (across a side or a corner, on one level or the next) gathered: [[tile]]."""
    have, seen, out = set(tile_set), set(), []
    for t in sorted(have):
        if t in seen:
            continue
        group, stack = [], [t]
        seen.add(t)
        while stack:
            a = stack.pop()
            group.append(a)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for dz in (-1, 0, 1):
                        n = (a[0] + dx, a[1] + dy, a[2] + dz)
                        if n in have and n not in seen:
                            seen.add(n)
                            stack.append(n)
        out.append(group)
    return out


# ---- where each tile is: the buildings' storeys and roofs, the decks, the landing ------------------------------------

def inside(point, box, below=24.0, above=0.0):
    """Whether a world point lies in a box [x0, y0, z0, x1, y1, z1] (its floor up to `below` under the box)."""
    return (box[0] <= point[0] <= box[3] and box[1] <= point[1] <= box[4]
            and box[2] - below <= point[2] <= box[5] + above)


def building_name(building, project_buildings):
    """A built building as the project names it (its boxes agree), else as the map's own."""
    for b in project_buildings or []:
        boxes = [v for f in b.get('floors') or [] for v in f.get('boxes') or []]
        if not boxes:
            continue
        lo = [min(v[k] for v in boxes) for k in range(3)]
        hi = [max(v[k + 3] for v in boxes) for k in range(3)]
        box = building['box']
        if box and all(abs(hi[k] - box[k + 3]) < SAME_BOX for k in range(3)) and all(
                abs(lo[k] - box[k]) < (SAME_BOX if k < 2 else DEEP) for k in range(3)):
            return 'the building %r' % b.get('name', '?')
    return 'the map\'s building %s' % building['name']


def storey_of(point, building):
    """The floor of a building whose volume boxes hold a floor point: from 24 under a box's bottom to under its top (a
    floor on the line between two storeys is the upper one's); None when none does."""
    found = [k for k, f in enumerate(building['floors']) for v in f['volumes'] if v['box']
             and v['box'][0] <= point[0] <= v['box'][3] and v['box'][1] <= point[1] <= v['box'][4]
             and v['box'][2] - 24.0 <= point[2] < v['box'][5]]
    return max(found) if found else None


def regions(tiles, buildings, project_buildings=None, made=None, landing=None, roofs=None):
    """Where the map's floor tiles are: [dict(name, kind ('storey', 'roof', 'deck', 'landing'), tiles (set))]. A floor
    tile in a floor's volume boxes is that storey's (the upper where it lies on the line between two); one over a
    building's floors in its footprint, within ROOF_REACH of its top, or on its top floor with a piece of that floor's
    list for its floor (`roofs` {building's name: {floor piece export}}: a building of two floors or more lists its roof
    on its top floor), is its roof's; a tile outside the buildings whose floor is one of `made` ({floor piece export:
    its label}: made slabs, shells, invisible floors) is that deck's; `landing` the soldiers' tiles."""
    out, placed = [], set()
    for b in buildings:
        if not b['floors'] or not b['box']:
            continue
        name = building_name(b, project_buildings)
        storeys = [set() for _ in b['floors']]
        roof = set()
        top, on_top = len(b['floors']) - 1, (roofs or {}).get(b['name']) or set()
        for t in tiles.floors:
            pt = tiles.point(t)
            if not inside(pt, b['box'], above=ROOF_REACH):
                continue
            k = storey_of(pt, b)
            if k is not None and not (k == top > 0 and tiles.floors[t].get('actor') in on_top):
                storeys[k].add(t)
            elif k is not None or pt[2] > b['box'][5] - 24.0:
                roof.add(t)
        for k, s in enumerate(storeys):
            if s:
                out.append(dict(name='%s, floor %d' % (name, k), kind='storey', tiles=s, building=b['name'], floor=k))
        if roof:
            out.append(dict(name='%s, roof' % name, kind='roof', tiles=roof, building=b['name']))
        placed |= set().union(*storeys) | roof
    decks = collections.defaultdict(set)
    for t, rec in tiles.floors.items():
        if t not in placed and (made or {}).get(rec.get('actor')):
            decks[made[rec['actor']]].add(t)
    for label, s in sorted(decks.items()):
        parts = groups(s)
        for n, g in enumerate(parts):
            out.append(dict(name='the deck %s%s' % (label, ' (part %d)' % (n + 1) if len(parts) > 1 else ''), kind='deck', tiles=set(g)))
    if landing:
        out.append(dict(name='the landing', kind='landing', tiles=set(landing)))
    return out


def ground_starts(tiles, placed):
    """The tiles to walk from: in each tile column, the lowest floor tile, where it is a destination outside every
    building and deck (the ground round the buildings)."""
    low = {}
    for t in tiles.standing:
        c = (t[0], t[1])
        if c not in low or t[2] < low[c][2]:
            low[c] = t
    return sorted(t for t in low.values() if t in tiles.stops and t not in placed)


# ---- reach -------------------------------------------------------------------------------------------------------------

def check_reach(result, tiles, areas, starts):
    """Each area's destinations reached from the ground and back, by a soldier's links of the rebuilt tiles."""
    if not starts:
        result.skip('no-ground', 'no ground tile outside the buildings to walk from: no area\'s reach was checked')
        return dict(starts=0)
    soldier = tiles.graph(tiles.rebuilt, SOLDIER)
    out, back = walk(soldier, starts), walk(reverse(soldier), starts)
    jumper = walk(tiles.graph(tiles.rebuilt, JUMPER), starts)
    rows = []
    for area in areas:
        stops = sorted(t for t in area['tiles'] if t in tiles.stops)
        if not stops:
            rows.append(dict(name=area['name'], destinations=0))
            continue
        missed = [t for t in stops if t not in out]
        stranded = [t for t in stops if t in out and t not in back]
        jumped = [t for t in missed if t in jumper]
        where = list(stops[0])
        if missed:
            near = nearest(out, missed)
            words = '%s: %d of its %d destinations are not reached from the ground (%s: %s)%s%s' % (
                area['name'], len(missed), len(stops), by_level(missed), tile_list(missed),
                '; an alien that jumps reaches %d of them' % len(jumped) if jumped else '',
                '; the nearest tile reached is %s, %d tiles away' % (list(near[0]), near[1]) if near else '')
            if area['kind'] == 'landing':
                result.error('landing-unreached', words + ': the squad can\'t leave the landing that way', where)
            elif area['kind'] == 'roof':
                result.judge('roof-unreached', words + ': fine for a roof nobody is meant to stand on; one meant to be '
                             'reached needs a ladder, stairs or a climb onto it', where)
            else:
                result.warn('unreached', words + ': a way in is missing (a door\'s opening, stairs, a ladder), or a '
                            'piece closes it', where)
        if stranded:
            result.warn('no-way-back', '%s: from %d of its destinations there is no way back to the ground (%s)' % (
                area['name'], len(stranded), tile_list(stranded)), list(stranded[0]))
        if not missed and not stranded:
            kinds = way_kinds(out, min(stops, key=lambda t: sum(way_kinds(out, t).values())))
            result.note('reached', '%s: all %d destinations reached from the ground and back%s' % (
                area['name'], len(stops), ' (by %s)' % ', '.join('%s x%d' % kv for kv in sorted(kinds.items())) if kinds else ''),
                where)
        rows.append(dict(name=area['name'], kind=area['kind'], destinations=len(stops), unreached=len(missed),
                         noWayBack=len(stranded), byJumpOnly=len(jumped)))
    return dict(starts=len(starts), areas=rows)


# ---- destinations and occupancy ----------------------------------------------------------------------------------------

def check_destinations(result, tiles, areas, names):
    """Floor tiles of storeys, decks and the landing that are no destination, by their floor piece."""
    count = 0
    for area in areas:
        if area['kind'] == 'roof':
            continue
        lost = collections.defaultdict(list)
        for t in area['tiles']:
            f = tiles.flag(t)
            if f & FLOOR and not f & VALID and not full(f):
                lost[tiles.floors[t].get('actor')].append(t)
        for actor, ts in sorted(lost.items(), key=lambda kv: -len(kv[1])):
            count += len(ts)
            result.warn('not-destination', '%s: %d floor tile(s) on %s are no destination: a unit walks across them and '
                        'never ends a move there (%s); a floor meant to be stood on needs a piece that is a valid '
                        'destination' % (area['name'], len(ts), names.get(actor) or 'piece %s' % actor, tile_list(ts)),
                        list(sorted(ts)[0]))
    return dict(notDestinations=count)


def check_occupancy(result, tiles, areas, names):
    """The tiles of each storey a piece fills whole, counted (nobody stands there)."""
    rows = []
    for area in areas:
        if area['kind'] != 'storey':
            continue
        filled = [t for t in area['tiles'] if full(tiles.flag(t))]
        if filled:
            result.note('filled', '%s: %d of its %d floor tiles are filled whole by a piece (nobody stands there): %s' % (
                area['name'], len(filled), len(area['tiles']), tile_list(filled)), list(sorted(filled)[0]))
        rows.append(dict(name=area['name'], tiles=len(area['tiles']), filled=len(filled)))
    return dict(storeys=rows)


def tile_plan(tiles):
    """Each level's tiles as letters, rows from j 0 down the page, as mapmaker shots top shows the map
    (game_scene.PLAN_WAY): . nothing, F a floor that is a destination, f a floor that is not, R a ramp, O filled
    whole, o partly filled, d a floor partly filled. Lines of text."""
    lines = []
    levels = sorted({t[2] for t in tiles.flags if tiles.flags[t] & (FLOOR | OCCUPIED)})
    for level in levels:
        lines.append('level %d' % level)
        lines.append('      ' + ''.join(str(i % 10) for i in range(tiles.dims[0])))
        for j in range(tiles.dims[1]):
            row = []
            for i in range(tiles.dims[0]):
                f = tiles.flag((i, j, level))
                c = '.'
                if f & FLOOR:
                    c = 'R' if f & RAMP else 'd' if f & OCCUPIED else 'F' if f & VALID else 'f'
                elif f & OCCUPIED:
                    c = 'o' if f & PARTLY else 'O'
                row.append(c)
            lines.append('%5d ' % j + ''.join(row))
    return lines


# ---- the links the game reads before its rebuild ----------------------------------------------------------------------

def link_key(link):
    return (tuple(link['to']), tuple(link.get('types') or ()))


def check_start(result, tiles, starts, live, reach, names, zones=None):
    """The stored links against the rebuilt ones: links to a piece out of the level or to a tile with no floor; the
    destinations cut off from `starts` over the stored links; stored lists that differ where no rebuild reaches
    (`reach`: the tiles a rebuild volume reaches)."""
    stored = {t: rec.get('links') or [] for t, rec in tiles.floors.items()}
    gone, nowhere = collections.defaultdict(list), []
    for t, row in stored.items():
        for link in row:
            if link.get('obj') and link['obj'] not in live:
                gone[link['obj']].append(t)
            n = tuple(link['to'])
            if n not in tiles.floors or not tiles.flag(n) & FLOOR:
                nowhere.append((t, n))
    for obj, ts in sorted(gone.items()):
        result.error('link-gone-actor', '%d stored link(s) name %s, which the build took out of the level (the game frees '
                     'it once the map has loaded): %s' % (len(ts), names.get(obj) or 'export %s' % obj, tile_list(ts)),
                     list(sorted(ts)[0]))
    # (a link that leads off a floor a piece now covers stays until the battle rebuilds its tile; where no rebuild
    # reaches it, it stays all battle)
    for kept, rows in ((True, [x for x in nowhere if x[0] not in reach]), (False, [x for x in nowhere if x[0] in reach])):
        if rows:
            (result.warn if kept else result.note)('link-no-floor', '%d stored link(s) lead to a tile with no floor%s: %s' % (
                len(rows), ', kept all battle (no rebuild reaches them)' if kept else ' (until the battle rebuilds their tiles)',
                ', '.join('%s to %s' % (list(a), list(b)) for a, b in rows[:LIST_AT_MOST])), list(rows[0][0]))
    differ = [t for t in tiles.standing if {link_key(x) for x in stored.get(t, [])} != {link_key(x) for x in tiles.rebuilt.get(t, [])}]
    kept = [t for t in differ if t not in reach]
    # (a floor with no stored link where the link step makes some, and no rebuild to make them: nobody walks onto it
    # all battle; other differences are the game's own bake against this reading of its link step, a few in ten
    # thousand on the game's maps, said as a count)
    bare = [t for t in kept if t in tiles.stops and not stored.get(t) and tiles.rebuilt.get(t)]
    if bare:
        result.warn('no-stored-links', '%d destination(s) store no link and no rebuild volume reaches them, so they have '
                    'none all battle: nobody walks onto them (%s: %s)' % (len(bare), by_level(bare), tile_list(bare)),
                    list(sorted(bare)[0]))
    others = [t for t in kept if t not in bare]
    if others:
        result.note('stored-differs', '%d floor tile(s) no rebuild volume reaches store other links than this reading of '
                    'the game\'s link step makes for them (they keep the stored ones all battle): %s' % (len(others), tile_list(others)),
                    list(sorted(others)[0]))
    out = dict(storedLinks=sum(len(v) for v in stored.values()), differ=len(differ), differKept=len(kept), bare=len(bare),
               goneActors=len(gone), noFloor=len(nowhere))
    if not starts:
        result.skip('start-no-start', 'no landing and no ground tile to walk from: the links at the start were not walked')
        return out
    saved_graph = tiles.graph(stored, WALKING, both_ways=True)
    rebuilt_graph = tiles.graph(tiles.rebuilt, WALKING, both_ways=True)
    if zones and len(zones) > 1:
        rows = []
        for index, group in sorted(zones.items()):
            rows.append(dict(zone=index, **start_paths(result, tiles, saved_graph, rebuilt_graph, group, 'Zone %d. ' % index)))
        out.update(byZone=rows, starts=len(starts), cutOff=sum(r['cutOff'] for r in rows),
                   reachedStored=min(r['reachedStored'] for r in rows), reachedRebuilt=min(r['reachedRebuilt'] for r in rows))
    else:
        out.update(start_paths(result, tiles, saved_graph, rebuilt_graph, starts, ''))
    return out


def start_paths(result, tiles, saved_graph, rebuilt_graph, starts, prefix):
    by_stored = walk(saved_graph, starts)
    by_rebuilt = walk(rebuilt_graph, starts)
    out = {}
    cut = sorted(t for t in tiles.stops if t in by_rebuilt and t not in by_stored)
    if cut:
        result.warn('start-cut-off', prefix + 'before the battle rebuilds its links, %d destination(s) that its links join to the '
                    'start are cut off from it over the stored links (%s: %s): Long War\'s spawn check walks the stored '
                    'links to the squad, and gives up its route test when its tries fail' % (len(cut), by_level(cut), tile_list(cut)),
                    list(cut[0]))
    out.update(starts=len(starts), reachedStored=sum(1 for t in tiles.stops if t in by_stored),
               reachedRebuilt=sum(1 for t in tiles.stops if t in by_rebuilt), cutOff=len(cut))
    return out


# ---- ladders -----------------------------------------------------------------------------------------------------------

def ladder_state(ladder, tiles, order):
    """A ladder's links: by the game's rule over the stored tiles (`rule`), as stored (`stored`: up, down) and after the
    battle's rebuild (`after`: up, down). `ladder`: dict(actor, foot, top (the tile its top link goes to, or None)),
    `order`: the rebuild's work set ({tile: place})."""
    foot, top = ladder.get('foot'), ladder.get('top')
    rule = bool(foot and top and tiles.flag(foot) & FLOOR and tiles.flag(top) & FLOOR)

    def has(at, to):
        return any(kind_of(x) == LADDER and x.get('obj') == ladder['actor'] and tuple(x['to']) == tuple(to)
                   for x in (tiles.floors.get(tuple(at)) or {}).get('links') or [])
    stored = dict(up=bool(rule and has(foot, top)), down=bool(rule and has(top, foot)))
    if foot in order:
        # (the rebuild relinks a ladder at its foot tile's turn; a top tile rebuilt after it loses the way down)
        after = dict(up=rule, down=rule and (top not in order or order[top] < order[foot]))
    else:
        after = dict(up=stored['up'], down=stored['down'] and top not in order)
    return dict(ladder, rule=rule, stored=stored, after=after)


def check_ladders(result, ladders, tiles, order):
    rows = []
    for ladder in ladders:
        name = ladder['label']
        if ladder.get('why'):
            result.error('ladder-unread', '%s: %s: the game makes no climb of it' % (name, ladder['why']), ladder.get('at'))
            rows.append(dict(name=name, rule=False))
            continue
        s = ladder_state(ladder, tiles, order)
        rows.append(dict(name=name, foot=list(s['foot']), top=list(s['top']) if s['top'] else None, rule=s['rule'],
                         stored=s['stored'], after=s['after']))
        if not s['rule']:
            lacks = []
            if not tiles.flag(s['foot']) & FLOOR:
                lacks.append('its foot tile %s has no floor' % list(s['foot']))
            if not s['top'] or not tiles.flag(s['top']) & FLOOR:
                lacks.append('its top tile %s has no floor (nor the tile under it)' % list(ladder['topPoint']))
            result.error('ladder-no-climb', '%s (%.0f high): %s, so the game links no climb: its top must come down onto '
                         'a floor 76 past its face, its foot stand on one' % (name, ladder.get('height') or 0, ' and '.join(lacks)),
                         list(s['foot']))
            continue
        lost = [w for w in ('up', 'down') if not s['after'][w]]
        if lost:
            if s['foot'] in order:
                why = 'the battle\'s rebuild takes its top tile %s after its foot %s, which empties the top\'s links' % (
                    list(s['top']), list(s['foot']))
            elif s['top'] in order:
                why = 'the battle\'s rebuild takes its top tile %s but not its foot %s, which alone relinks it' % (
                    list(s['top']), list(s['foot']))
            else:
                why = 'no rebuild reaches its foot %s and the package stores no such link' % list(s['foot'])
            result.error('ladder-lost', '%s: the way %s is gone once the battle has rebuilt its tiles (%s): a soldier can\'t '
                         'take it; build again, and if it stays, move the ladder a tile' % (name, ' and '.join(lost), why),
                         list(s['foot']))
        elif not (s['stored']['up'] and s['stored']['down']):
            result.warn('ladder-not-stored', '%s: the package stores no %s link: until the battle rebuilds its tiles (and '
                        'during Long War\'s spawn check) the ladder can\'t be taken that way' % (
                            name, ' and no '.join(w for w in ('up', 'down') if not s['stored'][w])), list(s['foot']))
    return dict(ladders=len(ladders), linked=sum(1 for r in rows if r.get('rule')),
                lost=sum(1 for r in rows if r.get('rule') and not all((r.get('after') or {}).values())), rows=rows)


# ---- floor lists -------------------------------------------------------------------------------------------------------

def footprint(box):
    return (box[1] - box[0], box[3] - box[2])


def centre(box):
    return ((box[0] + box[1]) / 2, (box[2] + box[3]) / 2, (box[4] + box[5]) / 2)


def check_floors(result, buildings, pieces, project_buildings=None):
    """The floor lists of the built buildings against the pieces of the level (`pieces`: {actor short name: dict(box
    [x0, x1, y0, y1, z0, z1] or None, label, collides, hidden, mask, record (the project's record or None))})."""
    counts = collections.Counter()
    for b in buildings:
        if not b['floors'] or not b['box']:
            continue
        name = building_name(b, project_buildings)
        top = len(b['floors']) - 1
        on = collections.defaultdict(list)
        for k, f in enumerate(b['floors']):
            for m in f['members']:
                on[m['actor']].append((k, m.get('cutdown', 0), m.get('mask', False)))
        tops = [max((v['box'][5] for v in f['volumes'] if v['box']), default=None) for f in b['floors']]
        bases = [min((v['box'][2] for v in f['volumes'] if v['box']), default=None) for f in b['floors']]
        counts['buildings'] += 1
        counts['listed'] += len(on)
        for actor, ks in sorted(on.items()):
            p = pieces.get(actor)
            if p is None or p['box'] is None:
                continue
            box, floors = p['box'], sorted({k for k, _, _ in ks})
            w, d = footprint(box)
            if len(floors) >= 2 and LARGE * LARGE <= w * d <= HUGE * HUGE:
                roof = top > 0 and top in floors and (bases[top] is None or centre(box)[2] >= bases[top])
                say = (result.error if roof else result.warn)
                say('two-floors', '%s: %s is on floors %s: it stays drawn while the cursor is on the lower one%s; a %s should '
                    'be listed on its own floor alone' % (name, p['label'], floors, ' (a roof that never hides)' if roof else '',
                                                           'roof' if roof else 'deck or floor'), at_tile(box), actor=actor)
                counts['twoFloors'] += 1
                continue
            low, cut, mask = min(ks)
            if low < top and not cut and not mask and tops[low] is not None:
                height = max(box[5] - box[4], 1e-6)
                over = (box[5] - max(box[4], tops[low])) / height
                if box[5] > tops[low] + SPAN_OVER and over >= 0.5:
                    result.judge('spans-up', '%s: %s is on floor %d, but %.0f%% of it stands over that floor\'s top: it stays '
                                 'drawn into the storey above while the cursor is on floor %d' % (name, p['label'], low, 100 * over, low),
                                 at_tile(box), actor=actor)
                    counts['spansUp'] += 1
        for actor, p in sorted(pieces.items()):
            if actor in on or p['box'] is None or p.get('hidden'):
                continue
            c = centre(p['box'])
            k = next((k for k, f in enumerate(b['floors']) for v in f['volumes']
                      if v['box'] and inside((c[0], c[1], p['box'][4]), v['box'], below=8.0)), None)
            if k is None:
                continue
            if not p.get('collides'):
                if k == 0:
                    continue
                advice = ('identify its source before setting hidesWithFloor' if p.get('unmatched')
                          else hide_advice(p.get('record')))
                result.warn('flat-not-listed', '%s: %s stands on floor %d and collides with nothing, so no floor lists it: it '
                            'stays drawn, floating, when its floor hides; %s' % (name, p['label'], k, advice),
                            at_tile(p['box']), actor=actor)
                counts['flatNotListed'] += 1
            elif k > 0 or p.get('mask'):
                result.warn('not-listed', '%s: %s stands in floor %d\'s boxes and no floor lists it: it never %s' % (
                    name, p['label'], k, 'cuts down with its floor' if k == 0 else 'hides with its floor (it stays drawn over '
                    'the storey below while the cursor is there)'), at_tile(p['box']), actor=actor)
                counts['notListed'] += 1
    return dict(counts)


def hide_advice(record):
    """How a piece that collides with nothing is listed with its floor (hidesWithFloor), in the words of the call that
    made it (F-982): a model's hides=True on d.model or p.model; a copy's extra= on d.piece, d.like or d.at_tile, or
    hides=True on p.copy; a made shape's hides=True on d.shell or p.shell; the record's own
    field for the rest, and an override for a piece of the map's own (`record` None)."""
    if record is None:
        return 'list it with its floor (an override of it with hidesWithFloor: true)'
    kind = (record.get('generated') or {}).get('kind')
    if kind == 'model':
        return 'give it hidesWithFloor: in a generator d.model(..., hides=True), or p.model(..., hides=True) in a prefab'
    if kind == 'shell':
        if record['generated'].get('shell', {}).get('role') == 'ground':
            return 'ground shapes never hide with floors. Use a structure for a piece that should hide'
        return 'use d.shell(..., hides=True) in a map generator or p.shell(..., hides=True) in a prefab (hidesWithFloor)'
    if kind is None:
        return ("give its record hidesWithFloor: true (in a generator d.piece(..., extra={'hidesWithFloor': True}), or "
                "the same extra on d.like or d.at_tile; p.copy(..., hides=True) in a prefab)")
    return 'give its record hidesWithFloor: true'


def at_tile(box):
    """Where a box stands: its middle across, its bottom (world units)."""
    c = centre(box)
    return [round(c[0]), round(c[1]), round(box[4])]


# ---- reading the build -------------------------------------------------------------------------------------------------

def copy_sources(pieces, mapping):
    """Index the verified run's copy paths. Reserve even a conflicting or missing source against pose matching."""
    by_source = {}
    for item in pieces.base:
        actor = item['actor']
        if actor in mapping:
            # Several components of one moved actor can have different mesh names.
            by_source[actor] = item if actor not in by_source else dict(item, label="the map's " + project_checks.short(actor))
    for it in pieces.items:
        actor = it['actor']
        by_source[actor] = it if actor not in by_source else None
    by_path = {}
    for source, targets in mapping.items():
        for path in targets if isinstance(targets, list) else [targets]:
            if isinstance(path, str):
                by_path[path] = by_source.get(source) if path not in by_path else None
    return by_path


def compatible_copy(item, cls):
    """Only mesh copies, cover blocks and ladders can account for these actors. Effects can share their pivot."""
    import native_edit
    kind = item['kind']
    if kind == 'ladder':
        return cls == 'XComLadder'
    if kind == 'cover':
        return cls in ('XComLevelActor', 'XComDestructibleActor')
    if kind == 'copy':
        if item['cls']:
            return cls == item['cls']
        return cls in native_edit.NATIVE_CLASSES or cls in ('XComLadder', 'XComInteractiveLevelActor')
    return kind in ('fracWall', 'fracSlab', 'ground', 'shell', 'model') and cls in native_edit.NATIVE_CLASSES


def record_names(p, actors, pieces, manifest):
    """Map live exports to their project pieces. Use the writer's full path, including every part of a split.
    For older builds and helpers without a copy path accept only an unambiguous pose in both directions."""
    import native_copy
    mapping = manifest.get('builtActors')
    mapping = mapping if isinstance(mapping, dict) else {}
    by_path = copy_sources(pieces, mapping)
    originals = {it['actor'] for it in pieces.base}
    index = collections.defaultdict(list)
    for item in pieces.items:
        loc = (item['record'] or {}).get('location')
        if loc and item['actor'] not in mapping:
            index[(int(math.floor(loc[0] / TILE)), int(math.floor(loc[1] / TILE)))].append(item)
    out, guesses = {}, {}
    for a in sorted(set(actors)):
        path = p.name(a)
        if path in by_path:
            if by_path[path] is not None:
                out[a] = by_path[path]
            continue
        if not index or path in originals:
            continue
        try:
            loc, rot = native_copy.placed_pose(p, a)
        except (ValueError, KeyError, IndexError):
            continue
        cx, cy = int(math.floor(loc[0] / TILE)), int(math.floor(loc[1] / TILE))
        found = [it for dx in (-1, 0, 1) for dy in (-1, 0, 1) for it in index.get((cx + dx, cy + dy), ())
                 if all(abs(it['record']['location'][k] - loc[k]) <= SAME for k in range(3))
                 and compatible_copy(it, p.cls(a))
                 and abs(((it['record'].get('rotation') or [0, 0, 0])[1] - rot[1] + 32768) % 65536 - 32768) <= 2]
        if len(found) == 1:
            guesses[a] = found[0]
    uses = collections.Counter(it['actor'] for it in guesses.values())
    out.update((a, it) for a, it in guesses.items() if uses[it['actor']] == 1)
    return out


def level_pieces(p, buildings, matched, originals=()):
    """{actor short name: dict(box, label, collides, hidden, mask, record)} for the level's live pieces of the classes
    a building lists that stand near a building (their place within a tile and a storey of its box)."""
    import buildings as building_tools
    import native_copy
    live = [a for a in native_copy.level_actors(p) if a > 0 and p.cls(a) in building_tools.LISTED]
    boxes = [b['box'] for b in buildings if b['floors'] and b['box']]
    out = {}
    for a in live:
        try:
            loc, rot = native_copy.placed_pose(p, a)
        except (ValueError, KeyError, IndexError):
            continue
        if not any(b[0] - TILE <= loc[0] <= b[3] + TILE and b[1] - TILE <= loc[1] <= b[4] + TILE and b[2] - LEVEL <= loc[2] <= b[5] + LEVEL
                   for b in boxes):
            continue
        try:
            box = native_copy.piece_box(p, a, loc, rot)
        except Exception:  # noqa: BLE001 (a piece whose mesh the reader does not take is left out, as the Build leaves it)
            box = None
        mesh = building_tools.main_mesh(p, a)
        item = matched.get(a)
        short = p.name(a).split('.')[-1]
        mesh_name = ''
        sm = p.effective(mesh, 'StaticMesh', 0) if mesh else 0
        if sm:
            try:
                mesh_name = ' (%s)' % p.name(sm).split('.')[-1]
            except (IndexError, KeyError):
                mesh_name = ''
        out[short] = dict(box=box, label=item['label'] if item else 'the build\'s %s%s' % (short, mesh_name),
                          unmatched=item is None and p.name(a) not in originals,
                          collides=native_copy.collides(p, a), hidden=bool(p.own(a, 'bHidden', False)),
                          mask=bool(mesh and p.effective(mesh, 'bCutoutMask', False)), record=item['record'] if item else None)
    return out


def read_ladders(p, m, world, names):
    """[dict(actor, label, at, height, foot, top (the tile the top link goes to: the top point's tile or the one under
    it, by the game's ladder step), topPoint (the top point's own tile), why (no mesh))] for the level's ladders."""
    import native_copy
    import tile_links
    predictor = tile_links.Predictor(m, world, p)
    nz = m.dims[2]
    out = []
    for a in native_copy.level_actors(p):
        if a <= 0 or p.cls(a) != 'XComLadder':
            continue
        label = names.get(a) or 'the ladder %s' % p.name(a).split('.')[-1]
        at = [round(v) for v in native_copy.placed_pose(p, a)[0]]
        try:
            mtx, h = predictor.ladder_frame(a)
        except Exception as error:  # noqa: BLE001 (a ladder whose mesh does not read: said, never passed)
            out.append(dict(actor=a, label=label, at=at, why='its mesh can\'t be read (%s)' % error))
            continue
        if h is None:
            out.append(dict(actor=a, label=label, at=at, why='it has no mesh'))
            continue
        top_point, foot_point = tile_links.ladder_points(mtx, h)
        tt = m.at(top_point)
        top = m.wrapped(tt) if -1 < tt[2] < nz and m.raw_flag(tt) & FLOOR else None
        if top is None:
            under = (tt[0], tt[1], tt[2] - 1)
            top = m.wrapped(under) if 0 < under[2] < nz and m.raw_flag(under) & FLOOR else None
        bt = m.at(foot_point)
        foot = m.wrapped(bt) if -1 < bt[2] < nz else None
        out.append(dict(actor=a, label=label, at=at, height=h, foot=foot or bt, top=top, topPoint=tt))
    return out


class BuiltMap:
    """Everything the parts read of a build, read once: the package, its world and tiles, the rebuilt links, the
    buildings' lists, the project's names for the built pieces. `run`: what was built (project_checks.BuiltRun, or a
    prefab test's PrefabBuild): its upk, document, scene, sources and tags; `rename` {an actor's short name in the
    document: what to call it} where the document's names are not the ones a person knows (a prefab test's stage)."""

    def __init__(self, run, rename=None):
        import buildings as building_tools
        import cover_checks
        import native_copy
        import play_checks_map
        import tile_links
        self.run = run
        built = cover_checks.Built(run.upk, ws=getattr(run, 'ws', None))
        self.p, self.world = built.p, built.world
        m = tile_links.Map(self.p)
        self.m = m
        progress('working out the game\'s links for the build\'s tiles')
        play = play_checks_map.PlayMap(m, self.world, self.p)
        self.notes = list(play.notes)
        self.tiles = BuildTiles(m.dims, m.corner, m.static, m.floor, play.links)
        self.live = set(a for a in native_copy.level_actors(self.p) if a > 0)
        import model_assets
        ws = getattr(run, 'ws', None)
        self.pieces = project_checks.Pieces(run.document, run.scene, run.sources, run.tags, None, None,
                                            model_assets.Assets.of(ws) if ws is not None else None)
        for item in self.pieces.items:
            own = (rename or {}).get(project_checks.short(item['actor']))
            if own:
                item['label'] = 'the prefab\'s %s' % own
        self.matched = record_names(self.p, self.live, self.pieces, run.manifest)
        self.names = {a: item['label'] for a, item in self.matched.items()}
        self.buildings = building_tools.survey(self.p)
        self.order = native_copy.rebuild_order(self.p)
        self.reach = set(native_copy.rebuild_order(self.p, queued=False))
        # (the decks: made floors and shapes, invisible floors, a model whose Floor is on; made ground is ground)
        made = {}
        for a, item in self.matched.items():
            if (item['kind'] in ('fracSlab', 'shell') or item['kind'] == 'cover' and (item['record'].get('cover') or {}).get('type') == 'floor'
                    or item['kind'] == 'model' and (item.get('roles') or {}).get('floor')):
                made[a] = item['label']
        self.made = made
        self.zones = collections.defaultdict(list)
        for index, _, tile, _ in play_checks_map.landing_tiles(run.document, run.scene, play):
            if tile is not None:
                self.zones[index].append(tile)
        landing = [tile for group in self.zones.values() for tile in group]
        roofs = {b['name']: {self.p.by_name.get(P + m['actor']) for m in b['floors'][-1]['members']}
                 for b in self.buildings if len(b['floors']) > 1}
        self.areas = regions(self.tiles, self.buildings, run.document.get('buildings'), made, landing, roofs)
        placed = set().union(*(a['tiles'] for a in self.areas if a['kind'] != 'landing')) if self.areas else set()
        self.starts = ground_starts(self.tiles, placed)
        self.landing = landing


def check_build(result, built, parts=PARTS):
    """The parts asked for on a BuiltMap; coverage in result.data['coverage']. A part that fails to run is an error."""
    coverage = result.data.setdefault('coverage', {})
    tiles = built.tiles
    run = {
        'floors': lambda: check_floors(result, built.buildings, level_pieces(
            built.p, built.buildings, built.matched, {it['actor'] for it in built.pieces.base}), built.run.document.get('buildings')),
        'reach': lambda: check_reach(result, tiles, built.areas, built.starts),
        'ladders': lambda: check_ladders(result, read_ladders(built.p, built.m, built.world, built.names), tiles, built.order),
        'destinations': lambda: check_destinations(result, tiles, built.areas, built.names),
        'start': lambda: check_start(result, tiles, built.landing or built.starts, built.live, built.reach, built.names, getattr(built, 'zones', None)),
        'occupancy': lambda: check_occupancy(result, tiles, built.areas, built.names),
    }
    for part in parts:
        progress('checking the build: %s' % part)
        try:
            coverage[part] = run[part]()
        except Exception as error:      # noqa: BLE001 (a part that could not run fails the check, said with its reason)
            traceback.print_exc(file=sys.stderr)
            coverage[part] = None
            result.error('part-failed', 'the %s part could not run (%s: %s): nothing it checks is known' % (part, type(error).__name__, error))
    for note in built.notes:
        result.warn('ladders-unread', note)
    import playable_border
    coverage['tiles'] = dict(floors=len(tiles.standing), destinations=len(tiles.stops), buildings=len(built.buildings),
                             areas=len(built.areas), groundStarts=len(built.starts), landing=len(built.landing),
                             rebuildQueued=len(built.order),
                             border=playable_border.coverage(tiles.dims, tiles.flags, built.order))
    return coverage


# ---- the command -------------------------------------------------------------------------------------------------------

class PrefabBuild:
    """A prefab's newest ready test build, as the parts read it (prefab_commands.test_build: refused when the prefab was
    saved again since, or the package is no longer the test's): the stage's package and project, the stage map's
    export when the workspace has it, the stage's names of the prefab's pieces, and the translation from the prefab's
    space to the stage's (add it). A prefab test is told by its own identity, apart from a map's build attempts: the
    test's id, the prefab's id and revision, the snapshot it built, quick or full, the build's id and the translation;
    `label` says them in the answer and `finish` proves the test again as the check ends."""

    def __init__(self, ws, prefab):
        import prefab_commands
        import prefabs
        self.ws, self.prefab = ws, prefab
        folder, self.manifest, self.shift = prefab_commands.test_build(ws, prefab)
        entry = prefab_commands.find_prefab(prefabs.PrefabStore(ws.prefabs).list(), prefab)
        record = next((r for r in prefab_commands.test_records(ws, entry['id'])
                       if r.get('phase') == 'ready' and str(r.get('folder')) == str(folder)), None)
        if record is None or not record.get('project'):
            raise Stop(UNAVAILABLE, 'the prefab %r\'s test keeps no stage project to read its pieces by' % prefab, code='no-test',
                       next='mapmaker prefab test %s --quick' % ('"%s"' % prefab if ' ' in prefab else prefab))
        self.record, self.package = record, folder
        self.name, self.test = entry.get('name'), record['test']
        self.folder = prefab_commands.tests_folder(ws, entry['id'])
        import settings as editor_settings
        self.upk = folder / editor_settings.COOKED / ('%s.upk' % (self.manifest.get('variant') or folder.name))
        if not self.upk.is_file():
            raise Stop(UNAVAILABLE, 'the test %s has no map package (%s)' % (self.test, self.upk), code='no-package')
        self.document = map_runs.read_json(record['project'])
        try:
            self.scene = game_scene.scene_of(ws, self.document)
        except Stop:
            self.scene = None           # (the stage map's own pieces then go unnamed)
        self.sources, self.tags = None, None
        self.names = record.get('names') or {}
        self.tile = record.get('tile')          # the stage's tile of the prefab's tile (0, 0)

    def stage_words(self):
        """How the test's places and tiles turn into the prefab's own (prefab_commands.stage_words)."""
        import prefab_commands
        return prefab_commands.stage_words(self.shift, self.tile)

    def label(self, result):
        """The answer named for the test it reads (data.inspected)."""
        prefab = self.record.get('prefab') or {}
        result.run, result.revision = self.test, prefab.get('revision')
        result.data['inspected'] = dict(test=self.test, prefab=prefab.get('id'), prefabRevision=prefab.get('revision'),
                                        snapshotHash=self.record.get('snapshotHash'), mode='quick' if self.record.get('quick') else 'full',
                                        buildId=self.manifest.get('buildId'), variant=self.manifest.get('variant'),
                                        translation=self.shift, tile=self.tile, files=self.record.get('files'))

    def finish(self, result):
        """The test proven again as the check ends: when the prefab was saved or the test's package changed meanwhile,
        the answer is a conflict, never a pass."""
        import prefab_commands
        stale = None
        try:
            folder, manifest, shift = prefab_commands.test_build(self.ws, self.prefab)
            if (str(folder), manifest.get('buildId'), shift) != (str(self.package), self.manifest.get('buildId'), self.shift):
                stale = ('stale-test', 'the prefab %r has another ready test now' % self.name)
        except Stop as stop:
            stale = (stop.code or 'stale-test', stop.message)
        return project_checks.ended(result, stale, 'mapmaker prefab test %s --quick, then the checks again' % (
            '"%s"' % self.prefab if ' ' in self.prefab else self.prefab))


def building_rows(built):
    """The build's buildings by name: [dict(name (as the project or the map names it), volume, ufo, floors, pieces, box)],
    and the base map's buildings the build does not have (deleted or cleared), by their volume's name."""
    rows = []
    for b in built.buildings:
        rows.append(dict(name=building_name(b, built.run.document.get('buildings')), volume=b['name'],
                         ufo=bool(b.get('flags', {}).get('IsUfo')), floors=len(b['floors']),
                         pieces=sum(len(f.get('members') or []) for f in b['floors']), box=b.get('box')))
    scene = getattr(built.run, 'scene', None)
    base = [project_checks.short(b.get('actor') or b.get('name')) for b in ((scene.s.get('buildings') if scene else None) or [])]
    have = {b['name'] for b in built.buildings}
    return rows, [name for name in base if name not in have]


def report_commander_points(result, built, ships):
    """Long War can keep the map's own commander point when it finds no replacement."""
    import native_spawns
    p = built.p
    points = result.data['commanderPods'] = []
    for i in sorted(built.live):
        if native_spawns.spawn_kind(p.cls(i)) != 'pod' or not p.effective(i, 'bCommanderPod', False):
            continue
        if not p.effective(i, 'bUse', True):
            continue
        name = project_checks.short(p.name(i))
        at = p.effective(i, 'Location')
        volumes = [r['volume'] for r in ships if at and r['box'] and inside(at, r['box'], below=0)]
        points.append(dict(actor=name, location=at, volumes=volumes))
        if not at or any(not r['box'] for r in ships):
            result.skip('commander-location', 'Cannot compare %s with every UFO volume. Check its position.' % name)
        elif not volumes:
            result.warn('commander-outside-ufo', '%s at %s is outside every UFO box. Long War can use this fallback '
                        'when the spawn search fails. Check for a reachable tile inside the ship.' % (name, at),
                        actor=name, location=at)


def report_buildings(result, built):
    rows, gone = building_rows(built)
    result.data['buildings'] = rows
    result.data['baseBuildingsGone'] = gone
    words = '; '.join('%s (%s%d floor%s, %d piece%s listed)%s' % (
        r['name'], '' if r['volume'] in r['name'] else r['volume'] + ': ', r['floors'], '' if r['floors'] == 1 else 's',
        r['pieces'], '' if r['pieces'] == 1 else 's', ' (UFO)' if r['ufo'] else '') for r in rows)
    result.note('buildings', 'the build has %d building(s): %s%s' % (
        len(rows), words or 'none', '. The base map\'s buildings it does not have: %s' % ', '.join(gone) if gone else ''))
    ships = [r for r in rows if r['ufo']]
    if len(ships) > 1:
        volumes = [r['volume'] for r in ships]
        result.warn('building-ufo', 'Multiple building volumes carry the UFO flag. Long War can place the command pod '
                    'in any of them. Check that each belongs to the ship and rebuild older packages. '
                    'Flagged volumes include ' + ', '.join(volumes), volumes=volumes)
    if ships:
        report_commander_points(result, built, ships)


def finish(result, built, parts, where, key):
    """The answer's summary, its tile plan (kept in `where`) and its next step."""
    report_buildings(result, built)
    c = result.data.get('coverage') or {}
    if 'occupancy' in parts:
        path = where / 'build-tiles.txt'
        path.write_text('\n'.join(['Each level of the build\'s tiles: . nothing, F a floor a unit can end a move on, f a '
                                   'floor it can\'t, R a ramp, d a floor partly filled, O filled whole, o partly filled.',
                                   game_scene.PLAN_WAY + '.'] + tile_plan(built.tiles)) + '\n',
                        encoding='utf-8', newline='\n')
        result.keep(path, 'the build\'s tiles, level by level')
    reach = c.get('reach') or {}
    result.summary = project_checks.summary_line([
        ('buildings', len(built.buildings)), ('floor tiles', len(built.tiles.standing)),
        ('destinations', len(built.tiles.stops)), ('areas checked for reach', len(reach.get('areas') or [])),
        ('ladders', (c.get('ladders') or {}).get('ladders')), ('startup tiles', len(built.order))], result)
    if result.count('error') or result.count('warning'):
        result.next = ('mapmaker cover why %s <i> <j> <level> --hits names what stands at a tile; fix the generator, '
                       'generate, build again and check again' % key if key else
                       'fix the prefab, then mapmaker prefab test <prefab> --quick and check it again')
    elif key:
        result.next = 'mapmaker check cover %s, mapmaker check play %s' % (key, key)


def run_check_build(args):
    ws = workspace.current(args)
    if bool(args.key) == bool(args.prefab):
        raise Stop(USAGE, 'check build takes a map\'s key, or --prefab with a prefab\'s name, not both')
    parts = PARTS if not args.only else tuple(p for p in PARTS if p in args.only)
    if args.prefab:
        build = PrefabBuild(ws, args.prefab)
        result = Result('check build', build.name)
        build.label(result)
        progress('reading the test build %s of %s (%s)' % (build.test, build.name, build.upk.name))
        built = BuiltMap(build, rename=build.names)
        check_build(result, built, parts)
        result.data.update(translation=build.shift, tile=build.tile)
        result.note('stage', build.stage_words())
        build.folder.mkdir(parents=True, exist_ok=True)
        finish(result, built, parts, build.folder, None)
        build.finish(result)
        path = map_runs.write_json(build.folder / ('build-check-%s.json' % build.test), result.as_dict())
        result.keep(path, 'the build check\'s report')
        return result
    with project_checks.BuiltRun(ws, args.key, getattr(args, 'build_run', None)) as run:
        result = Result('check build', args.key)
        run.label(result)
        progress('reading the build of run %s (%s)' % (run.run.name, run.upk.name))
        built = BuiltMap(run)
        check_build(result, built, parts)
        finish(result, built, parts, run.run.folder, args.key)
        return run.finish(result, 'build', 'build-check-report.json')


def add_commands(commands):
    commands.group('check', 'Check a map: its saved project, or its build')
    p = commands.leaf('build', run_check_build, 'Check the newest build\'s floor lists, tiles, links, ladders and '
                      'destinations', group='check', description=__doc__.split('\n\n', 1)[1].replace(
                          '    mapmaker check build <key> [--only <part> ...] [--build-run <run>]\n'
                          '    mapmaker check build --prefab <name> [--only <part> ...]\n\n', ''))
    p.epilog = 'Use mapmaker tactical --help for built tile, pair, route and area queries.'
    p.add_argument('key', nargs='?', help='the map\'s key')
    p.add_argument('--prefab', metavar='<name>', help='a prefab\'s newest ready test build instead of a map\'s '
                   '(mapmaker prefab test <name> --quick)')
    p.add_argument('--only', nargs='+', choices=PARTS, metavar='<part>', help='only these parts (%s)' % ', '.join(PARTS))
    p.add_argument('--build-run', metavar='<run>', help=project_checks.BUILD_RUN_HELP)
