"""Studying the game's own maps, and what a cleared project still has of its base map: how the game dresses a place,
what its buildings are made of, where a piece is used, before a generator copies any of it.

    mapmaker scene pieces <map> [words] [--kind <word>] [--box i0 j0 i1 j1 [level0 level1]] [--each]
    mapmaker scene plan <map> [--level N | --level all]
    mapmaker scene kit <map> [words | <volume>] [--building <volume>]
    mapmaker scene find [<map>] <words> [--prepared]
    mapmaker scene near <map> <actor | mesh words> [--radius N]
    mapmaker scene left <key>

`scene buildings` (game_scene.py) lists a map's buildings. Each command here reads a prepared map's export from the
workspace's cache: a map that is not prepared stops with `mapmaker prepare <map>`, and no similar map is read in its
place. `scene find` also reads the piece library through the workspace's server. Arguments are plain words, matched
in any case (game_scene.matches); a .cmd launcher mangles pattern signs.

Places are the map's own tiles: tile (i, j) has its low corner at the grid's origin plus 96 i, 96 j, and a level is 64
high from the origin's height. A plan is drawn as the overhead pictures show the map (map_pictures.py `shots top`):
i to the right, j down the page, seen from above. The answer is short (the first rows, with a count of the rest);
--json gives every row.
"""
import collections
import json
import math
from pathlib import Path
import re
import statistics
import types

import paths
paths.use('viewer', 'editor', 'bake')
from mission_edits import CLEAR_PARTS, LEGACY_PARTS, MissionEdits  # noqa: E402

from command_results import FAILED, UNAVAILABLE, USAGE, Result, Stop
import game_scene
from game_scene import LEVEL, TILE, matches, short
import workspace

KINDS = ('piece', 'light', 'effect', 'sound', 'flare', 'decal')
BREAKS = ('XComDestructibleActor', 'XComCollectible', 'XComFracLevelActor', 'XComDecoFracLevelActor')
HIGH = 100              # a cover piece reaching this far over its tile's floor gives high cover, in a plan
STANDING = (8, 96)      # what of a piece over a tile's floor counts in a plan: from a little over it to a storey and a half
LARGE = 8 * TILE        # a piece this wide both ways is ground or a building's shell: no plan mark, no neighbour


# ---- the things a map places ---------------------------------------------------------------------------------------

def yaw_of(record):
    """A record's turn about the vertical in whole degrees, 0 to 359."""
    return round((record.get('rotation') or [0, 0, 0])[1] * 360 / 65536) % 360


def size_of(scene, o):
    """A piece's size at no turn, [x, y, z] in game units (its scale included), from its mesh's bounds."""
    b = scene.local(o, 0)
    return None if b is None else [round(b[1] - b[0]), round(b[3] - b[2]), round(b[5] - b[4])]


def unscaled(record):
    return all(abs(v - 1) < 1e-3 for v in record.get('scale') or [1, 1, 1])


def roles_on(o):
    """The piece's roles switched on (`walking`, `cover`, `sight`, `floor`), as its export reads its flags."""
    roles = (o.get('pieceFlags') or {}).get('roles') or {}
    return [r for r in ('walking', 'cover', 'sight', 'floor') if roles.get(r) == 'on']


def placing_flags(t):
    """One source actor's settings. Copies of the same mesh can differ even within a single map."""
    if t['kind'] != 'piece':
        return {}
    o = t['record']
    roles = roles_on(o)
    collides = (o.get('pieceFlags') or {}).get('collides')
    flags = dict(roles=roles, collides=collides)
    if 'cover' in roles and collides is False:
        flags['coverWarning'] = 'no-collision'
    return flags


def flag_words(flags):
    if flags.get('coverWarning'):
        return 'No cover (Gives cover on, collision off)'
    collision = {True: 'collides', False: 'collision off', None: 'collision unknown'}[flags['collides']]
    return ' '.join([*flags['roles'], collision])


def sound_name(record):
    """A sound's name: its cue's, or for a cue of its own (most maps' ambient sounds) its first wave's."""
    cue = record.get('cue') or {}
    if cue.get('path') and not cue.get('private'):
        return short(cue['path'])
    waves = record.get('waves') or []
    return short(waves[0].split('|')[-1]) if waves else short(record.get('actor'))


def things(scene, kinds=KINDS):
    """Everything the map's own level places that can be studied, as {kind, name, cls, actor, at, yaw, words,
    record}: its pieces (hidden ones and the sky left out), lights, effects, sounds, lens flares and decals. `words`
    is what a --kind word is matched against: the kind, the class, the piece's family and scenery role, its roles
    switched on, `breaks` for a piece that can be destroyed, `collides` for one that does, `landing` for the
    landing's own."""
    s = scene.s
    out = []
    if 'piece' in kinds:
        for o in scene.objs:
            if o.get('layer', 'base') != 'base' or o.get('environment'): continue
            flags = o.get('pieceFlags') or {}
            words = ['piece', o.get('actorClass') or '', flags.get('family') or '', o.get('sceneryRole') or ''] + roles_on(o)
            if o.get('actorClass') in BREAKS: words.append('breaks')
            if flags.get('collides'): words.append('collides')
            out.append(dict(kind='piece', name=scene.mesh(o), cls=o.get('actorClass'), actor=short(o['actor']),
                            at=list(o['location']), yaw=yaw_of(o), words=' '.join(words), record=o))
    for kind, key in (('light', 'lights'), ('effect', 'effects'), ('sound', 'sounds'), ('flare', 'flares'), ('decal', 'decals')):
        if kind not in kinds: continue
        for r in s.get(key) or []:
            if r.get('layer', 'base') != 'base' or r.get('stream') or r.get('listed') is False: continue
            extra = []
            if kind == 'light':
                name, extra = '%s light' % r.get('kind'), [r.get('role') or '']
            elif kind == 'sound':
                name = sound_name(r)
            elif kind == 'decal':
                name = short((s.get('materials', {}).get(str(r.get('material'))) or {}).get('name') or str(r.get('material')))
            else:
                name = short(r.get('template') or r.get('actor'))
            if r.get('landingRole'): extra.append('landing')
            out.append(dict(kind=kind, name=name, cls=r.get('actorClass'), actor=short(r.get('actor')), at=list(r['location']),
                            yaw=yaw_of(r), words=' '.join([kind, r.get('actorClass') or ''] + extra), record=r))
    return out


def tile_of(scene, at):
    """A place as [i, j, level] of the map's grid, fractions kept (to two places)."""
    i, j = scene.tile(at[0], at[1])
    return [round(v, 2) + 0.0 for v in (i, j, (at[2] - scene.origin[2]) / LEVEL)]     # (+ 0.0: never -0)


def in_box(scene, at, box):
    """Whether a place is in a tile box [i0, j0, i1, j1] or [i0, j0, i1, j1, level0, level1]: the tiles and levels
    from the first to the last, each whole (tile 3 is from 3 to 4)."""
    i, j, level = tile_of(scene, at)

    def within(v, a, b):
        return min(a, b) <= v < max(a, b) + 1
    return within(i, box[0], box[2]) and within(j, box[1], box[3]) and (len(box) < 6 or within(level, box[4], box[5]))


def chosen(scene, words=None, kind=None, box=None, kinds=KINDS, *, actor_class=None, after_destruction=None):
    """The things of a map whose name, actor or class holds every word, whose kind words hold `kind`, in `box`."""
    out = []
    for t in things(scene, kinds):
        if words and not matches(words, '%s %s %s' % (t['name'], t['actor'], t['cls'] or '')): continue
        if kind and not matches(kind, t['words']): continue
        if not game_scene.matches_actor(t['record'], actor_class, after_destruction): continue
        if box and not in_box(scene, t['at'], box): continue
        out.append(t)
    return out


def place_words(at):
    """A place in game units, as short words: -1920, -2688, 0."""
    return ', '.join('%g' % (round(v, 1) + 0.0) for v in at)


def common(values, n=3):
    """The commonest values, most first: [[value, count], ...]."""
    return [list(kv) for kv in collections.Counter(values).most_common(n)]


def said(pairs):
    """[[value, count], ...] as words: 90 (x12), 0 (x3)."""
    return ', '.join('%s%s' % (v, '' if n == 1 else ' (x%d)' % n) for v, n in pairs)


def check_box(box):
    if box is None: return None
    if len(box) not in (4, 6):
        raise Stop(USAGE, '--box takes four numbers (i0 j0 i1 j1: tiles) or six (and level0 level1), not %d' % len(box))
    return list(box)


# ---- scene pieces ----------------------------------------------------------------------------------------------------

def piece_groups(scene, found):
    """Group by kind, name, class and destroyed look. Identical meshes can break in different ways."""
    groups = collections.defaultdict(list)
    for t in found:
        groups[(t['kind'], t['name'], t['cls'], game_scene.destroyed_look(t['record']))].append(t)
    w, h = scene.dimensions[:2]
    rows = []
    for (kind, name, cls, look), members in groups.items():
        tiles = [tile_of(scene, t['at']) for t in members]
        first = next((t['record'] for t in members if unscaled(t['record'])), members[0]['record'])
        row = dict(kind=kind, name=name, cls=cls, count=len(members), turns=common([t['yaw'] for t in members]),
                   levels=common([round(tt[2], 1) for tt in tiles]),
                   tiles=[min(tt[0] for tt in tiles), min(tt[1] for tt in tiles), max(tt[0] for tt in tiles), max(tt[1] for tt in tiles)],
                   outside=sum(1 for tt in tiles if not (0 <= tt[0] <= w and 0 <= tt[1] <= h)),
                   placings=[dict(actor=t['actor'], tile=tt, at=[round(v, 1) for v in t['at']], yaw=t['yaw'],
                                  scale=t['record'].get('scale'), floors=t['record'].get('floors') or [], **placing_flags(t))
                             for t, tt in zip(members, tiles)], **game_scene.look_fields(look))
        if kind == 'piece':
            placings = row['placings']
            row.update(size=size_of(scene, first), roles=roles_on(first), collides=(first.get('pieceFlags') or {}).get('collides'),
                       flagsVary=any(p['collides'] != placings[0]['collides'] or p['roles'] != placings[0]['roles'] for p in placings),
                       scaled=sum(1 for t in members if not unscaled(t['record'])), role=first.get('sceneryRole'),
                       inBuildings=sum(1 for t in members if t['record'].get('floors')))
        elif kind == 'light':
            r = members[0]['record']
            row.update(color=r.get('color'), brightness=r.get('brightness'), radius=r.get('radius'), role=r.get('role'))
        elif kind in ('effect', 'flare'):
            row.update(template=members[0]['record'].get('template'))
        rows.append(row)
    return sorted(rows, key=lambda r: (-r['count'], r['kind'], r['name']))


def where_words(row):
    if row['count'] <= 3:
        return ' '.join('(%g, %g)' % (p['tile'][0], p['tile'][1]) for p in row['placings'])
    t = row['tiles']
    return 'tiles %g-%g x %g-%g' % (round(t[0]), round(t[2]), round(t[1]), round(t[3]))


def group_line(row):
    size = row.get('size')
    if row['kind'] == 'piece':
        flags = 'flags vary, see --each' if row['flagsVary'] else flag_words(row['placings'][0])
    else:
        flags = row.get('role') or ''
    return '%-6s %-36s %4d  %-24s %-14s turns %-14s level %-10s %s%s%s%s' % (
        row['kind'], row['name'][:36], row['count'], row['cls'] or '', 'x'.join(str(v) for v in size) if size else '',
        said(row['turns'][:2]), said(row['levels'][:2]), where_words(row),
        '  [%s]' % flags.strip() if flags.strip() else '', '  %d outside the grid' % row['outside'] if row['outside'] else '',
        game_scene.look_label(row.get('destroyedLook')))


def each_line(scene, t):
    i, j, level = tile_of(scene, t['at'])
    size = size_of(scene, t['record']) if t['kind'] == 'piece' else None
    floors = ', '.join('%s:%s' % (f.get('building'), f.get('floor')) for f in t['record'].get('floors') or [])
    flags = placing_flags(t)
    return '%-6s %-34s (%6.2f, %6.2f) level %5.2f  turn %3d  %-22s %-12s %s%s%s%s' % (
        t['kind'], t['name'][:34], i, j, level, t['yaw'], t['cls'] or '', 'x'.join(str(v) for v in size) if size else '',
        t['actor'], '  floors %s' % floors if floors else '', '  [%s]' % flag_words(flags) if flags else '',
        game_scene.look_label(game_scene.destroyed_look(t['record'])))


def run_pieces(args):
    ws = workspace.current(args)
    scene = game_scene.open_scene(ws, args.map)
    words = ' '.join(args.words)
    box = check_box(args.box)
    result = Result('scene pieces', scene.map)
    if args.kind:
        everything = things(scene)
        if not any(matches(args.kind, t['words']) for t in everything):
            kinds = sorted({w for t in everything for w in t['words'].split()}, key=str.lower)
            result.data.update(map=scene.map, found=0, groups=[], kinds=kinds)
            result.summary = ('Nothing %s places is of a kind holding %r. --kind matches, in any case and as part of a word, '
                              'these words of its things (their kind, class, family, scenery role, what they do): %s.'
                              % (scene.map, args.kind, ', '.join(kinds)))
            result.next = 'mapmaker scene pieces %s --kind <one of these>' % scene.map
            return result
    found = chosen(scene, words, args.kind, box, actor_class=args.actor_class, after_destruction=args.after_destruction)
    rows = piece_groups(scene, found)
    result.data.update(map=scene.map, grid=dict(origin=scene.origin, dimensions=scene.dimensions), found=len(found), groups=rows)
    what = ' '.join(filter(None, [words and 'holding "%s"' % words, args.kind and 'of kind "%s"' % args.kind,
                                  args.actor_class and 'of class %s' % args.actor_class,
                                  args.after_destruction and 'matching --after-destruction %s' % args.after_destruction,
                                  box and 'in tiles %s' % ' '.join('%g' % v for v in box)]))
    if not found:
        result.summary = '%s places nothing %s.' % (scene.map, what or 'that can be studied')
        result.next = 'mapmaker scene pieces %s (everything it places), or mapmaker scene find <words> (other maps)' % scene.map
        return result
    head = '%d placing(s) of %d kind(s)%s in %s; tile (0, 0) is at %s.' % (
        len(found), len(rows), ' ' + what if what else '', scene.map, place_words(scene.origin))
    if args.each:
        ordered = sorted(found, key=lambda t: tile_of(scene, t['at'])[1::-1])
        lines = [each_line(scene, t) for t in ordered[:args.limit]]
        if len(ordered) > args.limit: lines.append('... and %d more (--limit, or --json)' % (len(ordered) - args.limit))
    else:
        lines = [group_line(r) for r in rows[:args.limit]]
        if len(rows) > args.limit: lines.append('... and %d more kinds (--limit, or --json)' % (len(rows) - args.limit))
    result.summary = '\n'.join([head] + lines)
    return result


# ---- scene plan ------------------------------------------------------------------------------------------------------

LEGEND = (('.', 'floor tile'), (',', 'floor tile in a building'), ('|', 'a wall or fence along the tile\'s left side (low i)'),
          ('-', 'a wall or fence along its top side (low j)'), ('+', 'walls along both'),
          ('o', 'low cover on the tile'), ('#', 'high cover or a wall across the tile'),
          ('x', 'a piece on the tile that blocks walking and gives no cover'), ('S', 'a soldier\'s landing place'),
          ('P', 'an alien pod'), ('a', 'an alien spawn point'), ('M', 'a Meld canister\'s point'),
          ('n', 'a no-spawn volume'), (' ', 'no floor at this level'))
RANK = {' ': 0, '.': 1, ',': 2, 'n': 3, '|': 4, '-': 4, '+': 5, 'x': 6, 'o': 7, '#': 8, 'a': 9, 'M': 10, 'P': 11, 'S': 12}
SPAWN_MARKS = {'pod': 'P', 'point': 'a', 'meld': 'M', 'soldier': 'S', 'start': 'S'}
THIN = 40               # a piece no thicker than this, standing on a tile's side, is drawn as that side's wall
ON_EDGE = 24            # how far off a tile's side its middle line may be


def tiles_under(scene, x0, x1, y0, y1):
    """The tiles whose middles lie in an area of the map, (i, j) each."""
    ox, oy = scene.origin[:2]
    for i in range(int(math.ceil((x0 - ox) / TILE - 0.5)), int(math.floor((x1 - ox) / TILE - 0.5)) + 1):
        for j in range(int(math.ceil((y0 - oy) / TILE - 0.5)), int(math.floor((y1 - oy) / TILE - 0.5)) + 1):
            yield i, j


def levels_of(scene, z0, z1):
    oz, n = scene.origin[2], scene.dimensions[2]
    return range(max(0, int((z0 - oz) // LEVEL)), min(n, int(math.ceil((z1 - oz) / LEVEL))))


def plan_levels(scene):
    """A tile plan of the map, level by level: ({level: {level, z, rows: [str], counts}}, marks), only the levels
    with floor tiles, and the marks (spawn points, landing places) with their tiles. Read from the export: the game's
    own floor tiles (`tactical`), the building volumes' floor boxes, the pieces that give cover or block walking over
    each tile's middle at a unit's height, and the spawn and landing points."""
    w, h, n = scene.dimensions[:3]
    oz = scene.origin[2]
    floors = {}
    for f in (scene.s.get('tactical') or {}).get('floorTiles') or []:
        i, j, level = f['tile']
        if 0 <= i < w and 0 <= j < h and 0 <= level < n:
            floors[(i, j, level)] = f['location'][2]
    cells = {}

    def put(i, j, level, c):
        old = cells.get((i, j, level), ' ')
        if c in '|-' and old in '|-' and old != c: c = '+'
        if 0 <= i < w and 0 <= j < h and RANK[c] > RANK[old]:
            cells[(i, j, level)] = c

    def standing(box, floor):
        return floor + STANDING[0] <= box[5] and box[4] <= floor + STANDING[1]

    def side(box):
        """A thin piece standing on a tile's side, as ('|', the side's i, the tiles' j range) for a side along j, or
        ('-', the side's j, the tiles' i range); None for any other piece. The wall is drawn in the tile whose low
        side it is: a wall is between two tiles, and a plan has one character a tile."""
        ox, oy = scene.origin[:2]
        for c, (a0, a1, o), (b0, b1, p) in (('|', (box[0], box[1], ox), (box[2], box[3], oy)),
                                           ('-', (box[2], box[3], oy), (box[0], box[1], ox))):
            if a1 - a0 > THIN or b1 - b0 <= THIN: continue
            k = round(((a0 + a1) / 2 - o) / TILE)
            if abs((a0 + a1) / 2 - (o + TILE * k)) > ON_EDGE: continue
            return c, k, range(int(math.floor((b0 - p + ON_EDGE) / TILE)), int(math.floor((b1 - p - ON_EDGE) / TILE)) + 1)
        return None

    for (i, j, level) in floors:
        put(i, j, level, '.')
    for b in scene.s.get('buildings') or []:
        for f in b.get('floors') or []:
            for box in f.get('boxes') or []:
                lo, hi = box['min'], box['max']
                for level in levels_of(scene, lo[2], hi[2]):
                    for i, j in tiles_under(scene, lo[0], hi[0], lo[1], hi[1]):
                        if (i, j, level) in floors: put(i, j, level, ',')
    for o in scene.objs:
        if o.get('layer', 'base') != 'base' or o.get('environment'): continue
        roles = roles_on(o)
        collides = (o.get('pieceFlags') or {}).get('collides')
        cover, blocks = 'cover' in roles and collides is not False, 'walking' in roles and collides
        if not cover and not blocks: continue
        box = scene.box(o)
        if not box or (box[1] - box[0] > LARGE and box[3] - box[2] > LARGE): continue
        edge = side(box)
        if edge:
            c, k, span = edge
            for m in span:
                i, j = (k, m) if c == '|' else (m, k)
                for level in range(n):
                    if standing(box, floors.get((i, j, level), oz + LEVEL * level)): put(i, j, level, c)
            continue
        for i, j in tiles_under(scene, box[0], box[1], box[2], box[3]):
            for level in range(n):
                floor = floors.get((i, j, level), oz + LEVEL * level)
                if standing(box, floor):
                    put(i, j, level, ('#' if box[5] - floor >= HIGH else 'o') if cover else 'x')
    marks, seen = [], set()

    def mark(kind, actor, at, c):
        """A spawn or landing point, on the level of the floor it stands over: a unit's point stands up to a storey
        over its floor (a soldier's place 48 over the ground, an alien's spawn point 64)."""
        if actor in seen: return
        seen.add(actor)
        tile = tile_of(scene, at)
        i, j = int(math.floor(tile[0])), int(math.floor(tile[1]))
        under = [level for level in range(n) if (i, j, level) in floors and floors[(i, j, level)] <= at[2] + 2]
        level = max(under) if under else max(0, int(math.floor((at[2] - oz) / LEVEL - 0.5)))
        marks.append(dict(kind=kind, actor=short(actor), tile=tile, level=level))
        put(i, j, level, c)

    for landing in scene.s.get('landings') or []:
        for a in landing.get('actors') or []:
            if str(a.get('role') or '').startswith('soldier'):
                mark('landing', a.get('path'), a['location'], 'S')
    for sp in scene.s.get('spawns') or []:
        if sp.get('listed') is False: continue
        if sp.get('kind') == 'noSpawn' and sp.get('box'):
            lo, hi = sp['box']['min'], sp['box']['max']
            for level in levels_of(scene, lo[2] - LEVEL, hi[2]):
                for i, j in tiles_under(scene, lo[0], hi[0], lo[1], hi[1]):
                    if cells.get((i, j, level), ' ') in ' .,': put(i, j, level, 'n')
        elif sp.get('kind') in SPAWN_MARKS:
            mark(sp['kind'], sp['actor'], sp['location'], SPAWN_MARKS[sp['kind']])
    levels = {}
    for level in sorted({k[2] for k in floors}):
        rows = [''.join(cells.get((i, j, level), ' ') for i in range(w)) for j in range(h)]
        count = collections.Counter(''.join(rows))
        levels[level] = dict(level=level, z=[round(oz + LEVEL * level, 1) + 0.0, round(oz + LEVEL * (level + 1), 1) + 0.0], rows=rows,
                             floorTiles=sum(1 for k in floors if k[2] == level),
                             counts={c: count[c] for c, _ in LEGEND if c != ' ' and count[c]})
    return levels, marks


def plan_text(level):
    """A level's rows with the tile numbers along the top (tens, then units) and each row's j on the left."""
    w = len(level['rows'][0]) if level['rows'] else 0
    tens = ''.join(str(i // 10 % 10) if i % 10 == 0 else ' ' for i in range(w))
    units = ''.join(str(i % 10) for i in range(w))
    return ['     ' + tens, '     ' + units] + ['%4d %s' % (j, row) for j, row in enumerate(level['rows'])]


def run_plan(args):
    ws = workspace.current(args)
    scene = game_scene.open_scene(ws, args.map)
    levels, marks = plan_levels(scene)
    result = Result('scene plan', scene.map)
    result.data.update(map=scene.map, grid=dict(origin=scene.origin, dimensions=scene.dimensions), legend=dict(LEGEND),
                       levels=[levels[k] for k in sorted(levels)], marks=marks)
    if not levels:
        result.summary = '%s has no floor tiles in its export (its tile data was not read): nothing to draw.' % scene.map
        result.next = 'mapmaker prepare %s again, then mapmaker scene pieces %s' % (scene.map, scene.map)
        return result
    if args.level == 'all':
        shown = sorted(levels)
    else:
        try:
            want = int(args.level) if args.level is not None else min(levels)
        except ValueError:
            raise Stop(USAGE, '--level takes a level number or all, not %r' % args.level)
        if want not in levels:
            result.summary = '%s has no floor tiles on level %d; its levels with floors: %s.' % (
                scene.map, want, ', '.join(str(k) for k in sorted(levels)))
            return result
        shown = [want]
    lines = ['%s: %d by %d tiles; tile (0, 0) at %s.' % (scene.map, scene.dimensions[0], scene.dimensions[1],
                                                           place_words(scene.origin)), game_scene.PLAN_WAY + '.']
    for k in shown:
        lv = levels[k]
        lines.append('Level %d (z %g to %g), %d floor tiles: %s.' % (k, lv['z'][0], lv['z'][1], lv['floorTiles'], ', '.join(
            '%r %d' % (c, v) for c, v in lv['counts'].items())))
        lines += plan_text(lv)
    others = [k for k in sorted(levels) if k not in shown]
    if others:
        lines.append('Other levels with floors: %s (--level N, or --level all).' % ', '.join(
            '%d (%d floor tiles)' % (k, levels[k]['floorTiles']) for k in others))
    lines.append('Legend: ' + '; '.join('%r %s' % (c, words) for c, words in LEGEND))
    result.summary = '\n'.join(lines)
    return result


# ---- scene kit -------------------------------------------------------------------------------------------------------

PART_WORDS = (('door', ('door',)), ('window', ('window',)), ('stair', ('stair', 'step')),
              ('ladder', ('ladder',)), ('railing', ('railing', 'fence', 'banister', 'balust')),
              ('roof', ('roof', 'skylight', 'gutter', 'eave', 'parapet')), ('floor', ('floor', 'ceiling')),
              ('column', ('column', 'pillar', 'beam')),
              ('wall', ('wall', 'facade', 'brick', 'corner', 'trim')))
PART_ORDER = ['wall', 'floor', 'roof', 'door', 'window', 'stair', 'ladder', 'railing', 'column', 'other']


def name_words(name):
    """A mesh name's words, in lower case: URB_BarIntWallA gives urb, bar, int, wall, a."""
    return [w.lower() for w in re.findall(r'[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+', name)]


def part_of(name, cls, size):
    """What a building piece is: by the words of its mesh's name (a word starting with a part's word), else by its
    shape (a pane of glass: a window; thin and tall: a wall; flat and wide: a floor), else `other` (furniture,
    fittings)."""
    low, words_of_name = name.lower(), name_words(name)
    if cls == 'XComLadder': return 'ladder'
    for part, words in PART_WORDS:
        if any(n.startswith(w) for n in words_of_name for w in words): return part
    if size:
        x, y, z = size
        thin = min(x, y) <= 24 and max(x, y) >= 64
        if thin and 'glass' in low and z >= 48: return 'window'
        if thin and z >= 160: return 'wall'     # (most of a storey: a sign or a banner is thin, but not so tall)
        if z <= 24 and min(x, y) >= 64: return 'floor'
    return 'other'


def steps_of(placings):
    """How a piece is laid in rows: the distances between neighbours in a row (pieces turned alike on one line, at one
    height, along the line the way they face across), commonest first."""
    rows = collections.defaultdict(list)
    for p in placings:
        along_y = 45 <= p['yaw'] % 180 < 135           # turned a quarter: its row runs along y
        along, across = (p['at'][1], p['at'][0]) if along_y else (p['at'][0], p['at'][1])
        rows[(along_y, round(across / 8), round(p['at'][2] / 8))].append(along)
    steps = []
    for values in rows.values():
        values.sort()
        steps += [round(b - a) for a, b in zip(values, values[1:]) if 0 < b - a <= 4 * TILE]
    return common(steps, 3)


def kit_rows(scene, words=None, building=None):
    """The pieces the map's building floors list, by mesh: what part it is, its size, how its pieces are laid, the
    heights they stand at over the bottom of the floor that lists them, and their turns. And each building's floors,
    their heights over the building's first floor."""
    by_id = {str(b.get('id')): b for b in scene.s.get('buildings') or []}
    if building:
        wanted = {k: b for k, b in by_id.items() if short(b.get('actor') or b.get('name')).lower() == building.lower()}
        if not wanted:
            names = sorted(short(b.get('actor') or b.get('name')) for b in by_id.values() if b.get('floors'))
            raise Stop(FAILED, '%s has no building called %s (its buildings: %s)' % (scene.map, building, ', '.join(names) or 'none'),
                       code='no-building', next='mapmaker scene buildings %s' % scene.map)
        by_id = wanted
    buildings = []
    for key, b in by_id.items():
        floors = [f for f in b.get('floors') or [] if f.get('boxes')]
        if not floors: continue
        base = floors[0].get('bottom', 0)
        buildings.append(dict(volume=short(b.get('actor') or b.get('name')), id=key, ufo=bool(b.get('isUfo')),
                              floors=[dict(bottom=round(f.get('bottom', 0) - base, 1), top=round(f.get('top', 0) - base, 1)) for f in floors],
                              storeys=common([round(f.get('top', 0) - f.get('bottom', 0)) for f in floors], 2)))
    groups = collections.defaultdict(list)
    for o in scene.objs:
        listed = [f for f in o.get('floors') or [] if str(f.get('building')) in by_id]
        if not listed or o.get('layer', 'base') != 'base': continue
        name = scene.mesh(o)
        if words and not matches(words, name): continue
        b = by_id[str(listed[0]['building'])]
        floors = b.get('floors') or []
        k = listed[0].get('floor') or 0
        bottom = (floors[k] if k < len(floors) else floors[0] if floors else {}).get('bottom', 0)
        groups[(name, o.get('actorClass'))].append(dict(at=o['location'], yaw=yaw_of(o), o=o, over=round(o['location'][2] - bottom),
                                                         building=short(b.get('actor') or b.get('name'))))
    rows = []
    for (name, cls), placings in groups.items():
        first = next((p['o'] for p in placings if unscaled(p['o'])), placings[0]['o'])
        size = size_of(scene, first)
        rows.append(dict(mesh=name, cls=cls, part=part_of(name, cls, size), count=len(placings), size=size,
                         steps=steps_of(placings), over=common([p['over'] for p in placings], 3),
                         turns=common([p['yaw'] for p in placings], 4), roles=roles_on(first),
                         buildings=sorted({p['building'] for p in placings})))
    rows.sort(key=lambda r: (PART_ORDER.index(r['part']), -r['count'], r['mesh']))
    return buildings, rows


def run_kit(args):
    ws = workspace.current(args)
    scene = game_scene.open_scene(ws, args.map)
    volumes = {short(b.get('actor') or b.get('name')).lower() for b in scene.s.get('buildings') or []}
    if not args.building and len(args.words) == 1 and args.words[0].lower() in volumes:
        args.building, args.words = args.words[0], []         # (`scene kit <map> <building>`)
    words = ' '.join(args.words)
    buildings, rows = kit_rows(scene, words, args.building)
    result = Result('scene kit', scene.map)
    result.data.update(map=scene.map, buildings=buildings, pieces=rows)
    if not buildings:
        result.summary = '%s has no building with floors; its pieces: mapmaker scene pieces %s.' % (args.building or scene.map, scene.map)
        return result
    if not rows:
        result.summary = 'No piece %sis listed on a floor of %s.' % ('holding "%s" ' % words if words else '',
                                                                     args.building or 'a building of %s' % scene.map)
        result.next = 'mapmaker scene kit %s (the whole kit)' % scene.map
        return result
    storeys = collections.Counter()
    for b in buildings:
        for height, n in b['storeys']: storeys[height] += n
    lines = ['%s: %d building(s), %d floor(s); storeys %s high. Heights are over the bottom of the floor that lists a piece.' % (
        args.building or scene.map, len(buildings), sum(len(b['floors']) for b in buildings), said(storeys.most_common(3))),
        '%-7s %-34s %4s  %-13s %-24s %-18s %-20s %s' % ('part', 'mesh', 'n', 'size', 'laid every', 'over its floor', 'turns', 'class')]
    for r in rows[:args.limit]:
        lines.append('%-7s %-34s %4d  %-13s %-24s %-18s %-20s %s%s' % (
            r['part'], r['mesh'][:34], r['count'], 'x'.join(str(v) for v in r['size']) if r['size'] else '?',
            said(r['steps'][:2]) or '-', said(r['over'][:2]), said(r['turns'][:3]), (r['cls'] or '')[:22],
            '  [%s]' % ' '.join(r['roles']) if r['roles'] else ''))
    if len(rows) > args.limit: lines.append('... and %d more (--limit, or --json)' % (len(rows) - args.limit))
    result.summary = '\n'.join(lines)
    return result


# ---- scene find ------------------------------------------------------------------------------------------------------

def prepared_maps(ws):
    """Each map prepared in the workspace's cache, as (map id, its export's scene.json)."""
    import catalogue
    try:
        maps = catalogue.load_catalogue(ws.cache, allow_empty=True)['maps']
    except (OSError, ValueError) as error:
        raise Stop(UNAVAILABLE, 'the workspace\'s cache can\'t be read (%s)' % error)
    prepared = []
    folders = game_scene.source_folders(ws)
    for name, entry in maps.items():
        try:
            digest, key = catalogue.local_source(ws.cache, name, **folders)
            current = catalogue.select(entry, digest, key=key)
        except OSError:
            continue
        if current.get('root'):
            prepared.append((name, current['root'] / 'scene.json'))
    return sorted(prepared)


def find_in_scene(scene, words):
    """The pieces, effects, sounds and flares of one map whose name holds every word: rows of {map, kind, name,
    count, classes, actors}, most placed first."""
    groups = collections.defaultdict(list)
    for t in things(scene, ('piece', 'effect', 'sound', 'flare')):
        if matches(words, t['name']):
            groups[(t['kind'], t['name'])].append(t)
    return [dict(map=scene.map, kind=k, name=n, count=len(ts), classes=sorted({t['cls'] or '' for t in ts}),
                 actors=[t['actor'] for t in ts]) for (k, n), ts in sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0]))]


def library_rows(index, words):
    """The library's entries whose name, mesh, system or cue holds every word, each with the maps that place it, most
    placed first."""
    donors = index.get('donors') or []
    rows = []
    for e in game_scene.search(index, words, placeable=False):
        placed = e.get('placed') or {}
        maps = [donors[k]['package'] for k in placed.get('in') or [] if 0 <= k < len(donors)]
        rows.append(dict(name=e['name'], kind=e.get('kind'), cls=e.get('actorClass'), placed=placed.get('count', 0), maps=maps,
                         placeable=bool(e.get('placeable')), source=e.get('source'), size=e.get('size')))
    rows.sort(key=lambda r: (-r['placed'], r['name']))
    return rows


def find_in_map(args, name, path):
    """`scene find <map> <words>`: each placing in one prepared map of a piece, effect, sound or flare whose name
    holds every word, with its tile, level, turn, class, size and the building floors that list it."""
    scene = game_scene.Scene(json.loads(path.read_text(encoding='utf-8')), path)
    words = ' '.join(args.words[1:])
    found = [t for t in things(scene, ('piece', 'effect', 'sound', 'flare')) if matches(words, t['name'])]
    found.sort(key=lambda t: (t['name'], tile_of(scene, t['at'])[1::-1]))
    result = Result('scene find', '%s in %s' % (words, name))
    result.data.update(map=name, words=words, placings=[dict(
        kind=t['kind'], name=t['name'], cls=t['cls'], actor=t['actor'], tile=tile_of(scene, t['at']), yaw=t['yaw'],
        size=size_of(scene, t['record']) if t['kind'] == 'piece' else None, floors=t['record'].get('floors') or [],
        **placing_flags(t)) for t in found])
    if not found:
        result.summary = '%s places nothing holding "%s".' % (name, words)
        result.next = 'mapmaker scene find %s (every prepared map and the library)' % words
        return result
    lines = ['%d placing(s) in %s holding "%s":' % (len(found), name, words)] + [each_line(scene, t) for t in found[:args.limit]]
    if len(found) > args.limit: lines.append('... and %d more (--limit, or --json)' % (len(found) - args.limit))
    result.summary = '\n'.join(lines)
    result.next = 'mapmaker scene near %s <actor> (what stands round one of them)' % name
    return result


def run_find(args):
    ws = workspace.current(args)
    prepared = prepared_maps(ws)
    named = {n.lower(): (n, p) for n, p in prepared}
    if len(args.words) > 1 and args.words[0].lower() in named:
        return find_in_map(args, *named[args.words[0].lower()])
    words = ' '.join(args.words)
    result = Result('scene find', words)
    found = []
    for _, path in prepared:
        found += find_in_scene(game_scene.Scene(json.loads(path.read_text(encoding='utf-8')), path), words)
    library = None
    if not args.prepared:
        import workspace_server
        with workspace_server.session(ws) as client:
            library = library_rows(game_scene.library_index(client), words)
    result.data.update(words=words, prepared=[n for n, _ in prepared], inPrepared=found, inLibrary=library)
    lines = ['In the %d prepared map(s) (%s):' % (len(prepared), ', '.join(n for n, _ in prepared) or 'none')]
    lines += ['  %-26s %-6s %-36s %4d  %s' % (r['map'], r['kind'], r['name'][:36], r['count'], ', '.join(r['classes']))
              for r in found[:args.limit]] or ['  none places anything holding "%s"' % words]
    if len(found) > args.limit: lines.append('  ... and %d more (--json)' % (len(found) - args.limit))
    if library is not None:
        lines.append('In the game\'s maps (the piece library):')
        lines += ['  %-16s %-34s %-22s placed %4d in %d map(s): %s%s%s' % (
            (r['kind'] or '')[:16], r['name'][:34], (r['cls'] or '')[:22], r['placed'], len(r['maps']), ', '.join(r['maps'][:6]),
            ' (+%d)' % (len(r['maps']) - 6) if len(r['maps']) > 6 else '', '' if r['placeable'] else '  (not placeable)')
            for r in library[:args.limit]] or ['  no piece of the library holds "%s"' % words]
        if len(library) > args.limit: lines.append('  ... and %d more (--json)' % (len(library) - args.limit))
        if library and not found:
            result.next = 'mapmaker prepare <one of the maps listed>, then mapmaker scene pieces <that map> %s' % words
    result.summary = '\n'.join(lines)
    return result


# ---- scene near ------------------------------------------------------------------------------------------------------

def targets_of(scene, every, what):
    """The things `what` names: one actor by its short name (any case), else every piece, effect or sound whose name
    holds all its words."""
    one = [t for t in every if t['actor'].lower() == what.lower()]
    return one or [t for t in every if t['kind'] in ('piece', 'effect', 'sound') and matches(what, t['name'])]


def reach(scene, t, x, y):
    """How far a thing stands from a point across: for a piece, from its box's nearest side (0 inside it); for the
    rest, from its place. None for a piece so large both ways that it is ground or a building's shell."""
    if t['kind'] == 'piece':
        b = scene.box(t['record'])
        if b:
            if b[1] - b[0] > LARGE and b[3] - b[2] > LARGE: return None
            return math.hypot(max(b[0] - x, 0, x - b[1]), max(b[2] - y, 0, y - b[3]))
    return math.hypot(t['at'][0] - x, t['at'][1] - y)


def neighbours(scene, target, every, radius):
    """What stands within `radius` of a thing across (and within a storey and a half up or down): each with its
    place in the target's own frame (x the way it faces, y to its left, z up) and its turn against the target's."""
    x, y, z = target['at']
    c, s = math.cos(math.radians(target['yaw'])), math.sin(math.radians(target['yaw']))
    out = []
    for t in every:
        if t is target or abs(t['at'][2] - z) > max(radius, 3 * LEVEL): continue
        d = reach(scene, t, x, y)
        if d is None or d > radius: continue
        dx, dy = t['at'][0] - x, t['at'][1] - y
        out.append(dict(kind=t['kind'], name=t['name'], cls=t['cls'], actor=t['actor'], distance=round(d),
                        offset=[round(dx * c + dy * s), round(-dx * s + dy * c), round(t['at'][2] - z)],
                        turn=(t['yaw'] - target['yaw']) % 360))
    return sorted(out, key=lambda n: (n['distance'], n['name']))


def around(scene, targets, every, radius):
    """For several targets, each kind of neighbour: near how many of them, how many in all, how far (the median) and
    turned how against them; those near the most first."""
    seen = collections.defaultdict(lambda: dict(targets=0, items=[]))
    for t in targets:
        found = neighbours(scene, t, every, radius)
        for n in found:
            seen[(n['kind'], n['name'])]['items'].append(n)
        for key in {(n['kind'], n['name']) for n in found}:
            seen[key]['targets'] += 1
    rows = [dict(kind=k, name=name, targets=v['targets'], of=len(targets), count=len(v['items']),
                 distance=round(statistics.median(n['distance'] for n in v['items'])), turns=common([n['turn'] for n in v['items']], 2),
                 classes=sorted({n['cls'] or '' for n in v['items']})) for (k, name), v in seen.items()]
    return sorted(rows, key=lambda r: (-r['targets'], -r['count'], r['name']))


def run_near(args):
    ws = workspace.current(args)
    scene = game_scene.open_scene(ws, args.map)
    what = ' '.join(args.what)
    every = things(scene)
    targets = targets_of(scene, every, what)
    if not targets:
        raise Stop(FAILED, '%s has no piece, effect or sound called, or holding, "%s"' % (scene.map, what), code='no-target',
                   next='mapmaker scene pieces %s <words> lists what it places' % scene.map)
    result = Result('scene near', '%s in %s' % (what, scene.map))

    def target(t):
        return dict(kind=t['kind'], name=t['name'], actor=t['actor'], tile=tile_of(scene, t['at']), yaw=t['yaw'])
    if len(targets) == 1:
        t = targets[0]
        found = neighbours(scene, t, every, args.radius)
        result.data.update(target=target(t), radius=args.radius, neighbours=found)
        head = '%s %s (%s) at tile (%g, %g), level %g, turned %d: %d thing(s) within %g. Offsets are in its own frame: x the way ' \
               'it faces, y to its left, z up.' % (t['kind'], t['name'], t['actor'], *tile_of(scene, t['at']), t['yaw'], len(found), args.radius)
        lines = ['  %-6s %-34s %-22s %4d away  at %-18s turned %3d  %s' % (
            n['kind'], n['name'][:34], (n['cls'] or '')[:22], n['distance'], '(%d, %d, %d)' % tuple(n['offset']), n['turn'], n['actor'])
            for n in found[:args.limit]]
        if len(found) > args.limit: lines.append('  ... and %d more (--limit, or --json)' % (len(found) - args.limit))
        result.summary = '\n'.join([head] + (lines or ['  nothing']))
        return result
    rows = around(scene, targets, every, args.radius)
    result.data.update(targets=[target(t) for t in targets], radius=args.radius, around=rows)
    names = collections.Counter(t['name'] for t in targets)
    head = '%d placing(s) of %s in %s; what stands within %g of them, by how many of them have it near:' % (
        len(targets), ', '.join('%s (%d)' % kv for kv in names.most_common(4)), scene.map, args.radius)
    lines = ['  %-6s %-34s near %3d of %-3d  %4d in all, %4d away (median), turned %s  %s' % (
        r['kind'], r['name'][:34], r['targets'], r['of'], r['count'], r['distance'], said(r['turns']), ', '.join(r['classes'])[:40])
        for r in rows[:args.limit]]
    if len(rows) > args.limit: lines.append('  ... and %d more (--limit, or --json)' % (len(rows) - args.limit))
    result.summary = '\n'.join([head] + (lines or ['  nothing']))
    return result


# ---- scene left ------------------------------------------------------------------------------------------------------

def cleared_parts(document):
    """The parts a project cleared, {part: whether that clear kept the scenery outside the play area}, as its
    `cleared` says (research/editor-contracts.md; schema 1 to 8's `true` is the first four parts)."""
    cleared = document.get('cleared')
    if cleared is True:
        keep = document.get('clearKeepsOutside') is True
        return {k: keep for k in LEGACY_PARTS if not (k == 'triggers' and document.get('clearKeepsTriggers') is True)}
    if isinstance(cleared, dict):
        return {k: (v or {}).get('keepOutside') is True for k, v in cleared.items() if k in CLEAR_PARTS and isinstance(v, dict)}
    return {}


class PlayArea:
    """The compiler's own rule for the play area a clear keeps the scenery outside of, and for the grid as a project
    has it (mission_edits.MissionEdits's outside_box and grid_box), on a map's export and the project's grid: the one
    rule the Build goes by, not a copy of it."""
    grid_box = MissionEdits.grid_box
    outside_box = MissionEdits.outside_box

    def __init__(self, scene_data, grid=None):
        self.c = types.SimpleNamespace(scene=scene_data)
        self.stage_grid = grid


def left_of(scene, document):
    """What a project still has of its base map: {parts, grid, playArea, pieces, effects, lights, decals, landing, sun,
    hidden, triggers, sound, patches}; each kept thing with where it stands: `grid` (on the project's grid), `area` (in
    the play area, off the grid) or `outside`, and how far outside the play area."""
    import native_copy
    parts = cleared_parts(document)
    grid = list((document.get('stage') or {}).get('grid') or [])[:3] or None
    if grid and len(grid) < 3: grid += scene.dimensions[len(grid):3]
    area = PlayArea(scene.s, grid)
    outside, g = area.outside_box(), area.grid_box()
    package = str((document.get('source') or {}).get('map') or scene.map).lower()
    overrides = [o for o in document.get('overrides') or [] if (o.get('target') or {}).get('level', 'base') == 'base'
                 and str((o.get('target') or {}).get('package', package)).lower() == package]
    deleted = {o['target']['actor'] for o in overrides if o.get('deleted')}
    moved = {o['target']['actor'] for o in overrides if not o.get('deleted') and 'location' in o}
    part_of_class = {c: k for k, classes in native_copy.CLEAR_PARTS.items() for c in classes}

    def off(at):
        return bool(outside) and (at[0] < outside[0] or at[0] > outside[2] or at[1] < outside[1] or at[1] > outside[3])

    def where(at):
        if g and g[0] <= at[0] <= g[3] and g[1] <= at[1] <= g[4]: return 'grid'
        return 'outside' if off(at) else 'area'

    def stays(t):
        """Whether the Build leaves a thing of the map's own (native_copy.clear_level's rule; the page's
        survivesClear for the effects): a piece unless deleted, else unless its part is cleared, or the clear kept
        the outside and it stands there."""
        r = t['record']
        if r.get('actor') in deleted: return False
        if t['kind'] == 'piece' or r.get('landingActor'): return True
        part = part_of_class.get(t['cls'])
        if part not in parts: return True
        if t['kind'] in ('effect', 'sound', 'flare') and r.get('actor') in moved: return True
        return parts[part] and t['cls'] in native_copy.KEEP_OUTSIDE and off(t['at'])

    landing = {a.get('path') for key in ('landings', 'skyrangers') for l in scene.s.get(key) or [] for a in l.get('actors') or []}
    out = dict(parts=parts, grid=g, playArea=outside, pieces=[], effects=[], lights=[], decals=[], landing=0, sun=0)
    for t in things(scene):
        if not stays(t): continue
        r = t['record']
        if t['kind'] == 'light' and (r.get('kind') in ('directional', 'sky') or r.get('role') in ('dominant', 'sky')):
            out['sun'] += 1
        elif r.get('actor') in landing or r.get('landingActor'):
            out['landing'] += 1
        else:
            beyond = round(max(outside[0] - t['at'][0], t['at'][0] - outside[2], outside[1] - t['at'][1], t['at'][1] - outside[3], 0)) if outside else 0
            row = dict(kind=t['kind'], name=t['name'], cls=t['cls'], actor=t['actor'], where=where(t['at']),
                       tile=tile_of(scene, t['at']), beyond=beyond)
            if t['kind'] == 'piece': row['role'] = r.get('sceneryRole')
            out[{'piece': 'pieces', 'light': 'lights', 'decal': 'decals'}.get(t['kind'], 'effects')].append(row)
    out['hidden'] = sum(1 for o in scene.s.get('objects') or [] if o.get('hidden') and o.get('layer', 'base') == 'base'
                        and o['actor'] not in deleted)
    out['triggers'] = dict(counts=scene.s.get('triggerCounts') or {}, cleared='triggers' in parts, keepOutside=parts.get('triggers', False))
    own, asked = scene.s.get('backgroundSound') or {}, document.get('backgroundSound')
    out['sound'] = dict(cue=asked.get('cue') if isinstance(asked, dict) else own.get('cue'), own=own.get('cue'), project=isinstance(asked, dict))
    streams = scene.s.get('streams') or {}
    lwr = sorted(k for k, v in streams.items() if (v or {}).get('kind') == 'lwr')
    every_off = 'pieces' in parts or 'patches' in parts
    switched = {k for k, v in (document.get('patches') or {}).items() if (v or {}).get('off')}
    out['patches'] = dict(dropped=lwr if every_off else sorted(switched & set(lwr)),
                          streamed={k: len(streams[k].get('objects') or []) for k in lwr if not every_off and k not in switched})
    return out


def bare_area_line(left):
    """A line saying how much of the cleared play area lies past the project's grid, where the clear took the ground
    pieces too and nothing is laid unless the project lays it; None when the grid covers the play area or the pieces
    are not cleared."""
    g, area = left.get('grid'), left.get('playArea')
    if not g or not area or 'pieces' not in left['parts']:
        return None
    past = [(g[3], area[2], 'x'), (g[4], area[3], 'y'), (area[0], g[0], 'x'), (area[1], g[1], 'y')]
    bits = ['%s %g to %g' % (axis, round(a), round(b)) for a, b, axis in past if b - a > 1]
    if not bits:
        return None
    return ('The play area cleared is %g by %g tiles, from (%g, %g) to (%g, %g); the grid is %g by %g: past it (%s) the clear '
            'took the ground pieces too, so it shows bare (or a void) until the project lays ground there.' % (
                round((area[2] - area[0]) / TILE), round((area[3] - area[1]) / TILE), round(area[0]), round(area[1]),
                round(area[2]), round(area[3]), round((g[3] - g[0]) / TILE), round((g[4] - g[1]) / TILE), '; '.join(bits)))


def left_lines(left, limit):
    lines = ['Cleared: %s.' % (', '.join('%s%s' % (k, ' (the scenery outside the play area kept)' if keep else '')
                                         for k, keep in left['parts'].items()) or 'nothing (the project keeps the whole map)')]
    bare = bare_area_line(left)
    if bare:
        lines.append(bare)
    for title, rows in (('Pieces', left['pieces']), ('Effects and sounds', left['effects']), ('Lights', left['lights']),
                        ('Decals', left['decals'])):
        by = collections.Counter(r['where'] for r in rows)
        lines.append('%s kept: %d on the grid, %d in the play area off the grid, %d outside it.' % (title, by['grid'], by['area'], by['outside']))
        for spot, words in (('grid', 'on grid'), ('area', 'off grid'), ('outside', 'outside')):
            group = collections.defaultdict(list)
            for r in rows:
                if r['where'] == spot: group[(r['kind'], r['name'])].append(r)
            items = sorted(group.items(), key=lambda kv: (-len(kv[1]), kv[0]))
            show = limit if spot != 'outside' else max(4, limit // 3)
            for (kind, name), rs in items[:show]:
                if spot == 'outside':
                    place = '%d to %d units outside' % (min(r['beyond'] for r in rs), max(r['beyond'] for r in rs))
                else:
                    place = ', '.join('(%g, %g)' % tuple(r['tile'][:2]) for r in rs[:3]) + (' ...' if len(rs) > 3 else '')
                lines.append('  %-8s %-6s %-36s x%-3d %s' % (words, kind, name[:36], len(rs), place))
            if len(items) > show:
                lines.append('  %-8s ... and %d more kinds (--json)' % (words, len(items) - show))
    if left['landing']: lines.append('The landing\'s own (its Skyranger, dust, lights, sound): %d, kept with it.' % left['landing'])
    if left['sun']: lines.append('The sun and sky lights: %d, kept.' % left['sun'])
    if left['hidden']: lines.append('Hidden pieces of the map (helpers the game does not draw): %d, kept.' % left['hidden'])
    t = left['triggers']
    counts = ', '.join('%d %s' % (v, k) for k, v in t['counts'].items() if v) or 'none'
    lines.append('Triggers of the map (%s): %s.' % (counts, ('taken out' + (', but those outside the play area' if t['keepOutside'] else ''))
                                                    if t['cleared'] else 'kept (the triggers part is not cleared)'))
    s = left['sound']
    lines.append('Background sound: %s (%s).' % (short(s['cue']) if s['cue'] else 'none', 'the project\'s own' if s['project'] else 'the map\'s own'))
    p = left['patches']
    if p['dropped']: lines.append('Long War\'s patch levels dropped: %s.' % ', '.join(p['dropped']))
    if p['streamed']: lines.append('Long War\'s patch levels streamed, with their pieces: %s.' % ', '.join('%s (%d)' % kv for kv in p['streamed'].items()))
    return lines


def run_left(args):
    import map_runs
    from projects import ProjectError, ProjectStore
    ws = workspace.current(args)
    record = map_runs.map_of(ws, args.key).record()
    try:
        document = ProjectStore(ws.projects).capture(record['id'])[0]
    except ProjectError as error:
        raise Stop(UNAVAILABLE, 'the workspace has no saved project %s for the map %s (%s)' % (record['id'], args.key, error.message),
                   next='mapmaker new <base map> "<name>" --key <another key>')
    scene = game_scene.scene_of(ws, document)
    left = left_of(scene, document)
    result = Result('scene left', args.key)
    result.revision = document.get('revision')
    result.data.update(left)
    on_grid = [r for r in left['pieces'] if r['where'] == 'grid']
    if on_grid:
        result.judge('base-pieces-on-grid', '%d piece(s) of %s stand on the grid (%s): keep them on purpose, or delete them' % (
            len(on_grid), scene.map, ', '.join(sorted({r['name'] for r in on_grid}))[:200]))
    kept = [r for r in left['effects'] if r['where'] != 'outside']
    if kept:
        result.judge('base-effects-in-play', '%d effect(s) or sound(s) of %s stay in the play area (%s): do they belong to the new map?' % (
            len(kept), scene.map, ', '.join(sorted({r['name'] for r in kept}))[:200]))
    play = play_points(scene, document)
    result.data.update(play)
    result.summary = '\n'.join(['What %s (revision %s) still has of %s:' % (document.get('name'), document.get('revision'), scene.map)]
                               + left_lines(left, args.limit) + play_lines(play))
    return result


LAYOUT_SPAWNS = ('pod', 'meld', 'dropIn', 'noSpawn')     # the spawn kinds the editor moves (spawns_view.js)


def play_points(scene, document):
    """What of the base map's play a layout must deal with, wherever the clear left it: its spawn points (the alien
    pods, the Meld canisters, the drop-in and no-spawn places; map_doc.base_spawns: each kept, moved or deleted by
    the project, where it stands now) and its landing places (its soldiers' start points, and the project's own
    landing zones when it sets them)."""
    import map_doc
    landing = []
    for zone in scene.s.get('landings') or []:
        for a in zone.get('actors') or []:
            if str(a.get('role') or '').startswith('soldier') and a.get('location'):
                at = a['location']
                landing.append(dict(actor=short(a.get('path')), at=[round(v, 1) for v in at], tile=[round(v, 2) for v in tile_of(scene, at)[:2]]))
    zones = document.get('landingZones')
    return dict(spawnPoints=map_doc.base_spawns(scene, document, scene.origin), landingPoints=landing,
                landingZones=None if zones is None else [dict(id=z.get('id'), kind=z.get('kind'), box=z.get('box') or z.get('tiles'))
                                                         for z in zones if isinstance(z, dict)])


def play_lines(play):
    """play_points in lines: each spawn point with its state and tile, the landing's soldier places as a tile box."""
    lines = []
    spawns = [r for r in play['spawnPoints'] if r['kind'] in LAYOUT_SPAWNS]
    others = collections.Counter(r['kind'] for r in play['spawnPoints'] if r['kind'] not in LAYOUT_SPAWNS)
    if spawns:
        states = collections.Counter(r['state'] for r in spawns)
        lines.append('The base\'s alien pods, Meld, drop-in and no-spawn places: %s (put them where the layout wants them: '
                     'd.move_base moves one):' % ', '.join('%d %s' % (states[s], s) for s in ('kept', 'moved', 'deleted') if states[s]))
        for r in spawns:
            lines.append('  %-8s %-36s %-7s tile (%g, %g)%s' % (r['kind'], r['actor'][:36], r['state'], r['tile'][0], r['tile'][1],
                                                              ', z %g' % r['now'][2] if r['now'] else ''))
    if others:
        lines.append('Other spawn points of the map: %s (--json lists them).' % ', '.join('%d %s' % (n, k) for k, n in sorted(others.items())))
    if play['landingPoints']:
        tiles = [r['tile'] for r in play['landingPoints']]
        lines.append('The base\'s landing: %d soldier start point(s) about tiles (%g, %g) to (%g, %g)%s.' % (
            len(tiles), min(t[0] for t in tiles), min(t[1] for t in tiles), max(t[0] for t in tiles), max(t[1] for t in tiles),
            '; the project sets its own landing zones (%d)' % len(play['landingZones']) if play['landingZones'] else
            ': the project sets no landing zones of its own, so the squad starts there'))
    return lines


# ---- commands ------------------------------------------------------------------------------------------------------

def add_commands(commands):
    p = commands.leaf('pieces', run_pieces, 'What a map places: each kind of piece, light, effect and sound, how many, where',
                      group='scene', description='List what a prepared map places, grouping by kind, name, actor class and '
                      'destroyed look. Each row gives the count, size at no turn (x by y by z), the turns and levels it stands '
                      'at, the tiles it spans and the roles it plays (cover, walking, sight, floor). --each lists every '
                      'placing instead, with its tile, level, turn, building floor and source flags. Check each actor '
                      'when flags vary. A placing with Gives cover on and collision off shows No cover '
                      '(coverWarning no-collision in JSON). For an imported build, run '
                      'mapmaker prepare <map> after updating. Removed actors still stored in the package are omitted '
                      'when the level actor list can be read.')
    p.add_argument('map', help='a prepared map')
    p.add_argument('words', nargs='*', help='only things whose name, actor or class holds every word (any case)')
    game_scene.add_actor_filters(p)
    p.add_argument('--kind', help='only things one of whose kind words holds this (any case, part of a word). Each thing\'s '
                   'words come from the map\'s export: its kind (piece, light, effect, sound, flare, decal), its class '
                   '(XComDestructibleActor, PointLight, ...), a piece\'s family and scenery role (backdrop, interior, ...), what '
                   'it does (walking, cover, sight, floor, breaks, collides) and landing for the landing\'s pieces. A word '
                   'that matches nothing answers with the words there are')
    p.add_argument('--box', nargs='+', type=float, metavar='N', help='only things in a tile box: i0 j0 i1 j1, and level0 level1')
    p.add_argument('--each', action='store_true', help='one line for each placing')
    p.add_argument('--limit', type=int, default=40, help='how many lines (default 40)')
    p = commands.leaf('plan', run_plan, 'A map\'s tile plan, level by level: floors, buildings, cover, spawns, landings',
                      group='scene', description='Draw a prepared map\'s tile grid as text, one character a tile, as the overhead '
                      'pictures show it (i to the right, j down): the game\'s own floor tiles, those in buildings, the pieces '
                      'that give low or high cover or block walking at a unit\'s height over a tile\'s middle, the alien '
                      'pods and spawn points, Meld, no-spawn volumes and the landing\'s soldier places.')
    p.add_argument('map', help='a prepared map')
    p.add_argument('--level', help='the level to draw, or all (default: the lowest with floor tiles)')
    p = commands.leaf('kit', run_kit, 'The pieces a map\'s buildings are made of, and how they are laid',
                      group='scene', description='List the pieces a prepared map\'s building floors list, by mesh: what part each '
                      'is (door, window, stair, ladder, railing, roof, floor, column, wall, other), its size, how far apart '
                      'its pieces stand in a row, the heights it stands at over its floor and its turns; and the buildings\' '
                      'storeys. So a building can be dressed the way the game builds its own.')
    p.add_argument('map', help='a prepared map')
    p.add_argument('words', nargs='*', help='only meshes holding every word; or one building volume\'s short name, as --building')
    p.add_argument('--building', help='one building, by its volume\'s short name (mapmaker scene buildings lists them)')
    p.add_argument('--limit', type=int, default=50, help='how many lines (default 50)')
    p = commands.leaf('find', run_find, 'Which maps place a piece, effect or sound: the prepared maps, and the library',
                      group='scene', description='Search the prepared maps of the workspace for pieces, effects and sounds whose '
                      'name holds every word, with how many each map places, and the piece library (every map of the '
                      'install) for the maps that place them. Prepare one of those maps to study how it places them.')
    p.add_argument('words', nargs='+', help='words the name must all hold (any case); a prepared map\'s name before them '
                   'searches that map alone and lists each placing')
    p.add_argument('--prepared', action='store_true', help='only the prepared maps (no server, no library)')
    p.add_argument('--limit', type=int, default=30, help='how many lines of each (default 30)')
    p = commands.leaf('near', run_near, 'What stands near a piece in a game map: what the game dresses it with',
                      group='scene', description='List what stands within a radius of one placed thing (named by its actor) or of '
                      'every placing of a mesh, effect or sound (named by words) in a prepared map: pieces, lights, effects, '
                      'sounds and decals. For one thing, each neighbour with its place in the thing\'s own frame and its turn '
                      'against it; for several, each kind of neighbour by how many of them have it near.')
    p.add_argument('map', help='a prepared map')
    p.add_argument('what', nargs='+', help='an actor\'s short name (XComLevelActor_158), or words a mesh, effect or sound name holds')
    p.add_argument('--radius', type=float, default=256, help='how far across, in game units (default 256: under three tiles)')
    p.add_argument('--limit', type=int, default=40, help='how many lines (default 40)')
    p = commands.leaf('left', run_left, 'What a cleared project still has of its base map, on the grid and outside it',
                      group='scene', description='List what the saved project of a map of the workspace keeps of its base map: '
                      'its pieces, effects and sounds, lights and decals, on the grid, in the play area off it and outside '
                      'it, the landing\'s own, the triggers, the background sound and Long War\'s patch levels; and what of '
                      'its play a layout must deal with: each spawn point (alien pod, Meld, drop-in, no-spawn) kept, moved or '
                      'deleted and the tile it stands on now, and where its landing puts the squad. So what stays is a choice, '
                      'not a surprise in the game.')
    p.add_argument('key', help='the map\'s key')
    p.add_argument('--limit', type=int, default=12, help='how many kinds of each (default 12)')
