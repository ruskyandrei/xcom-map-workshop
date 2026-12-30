"""The play checks of a built map or prefab test (made-shells plan, stage S2, section 8.4: P1 to P7), on the built
map's tiles (the Build writes them offline: tile_links.Map) and the game's links for them (tile_links.Predictor,
typed links counted: a soldier climbs onto and over things, takes ladders, drops down and opens doors; an alien that
jumps also takes JumpUp and WallClimb links). Run from check.py, which reads the target.

- P1 floors: a floor where one is meant and nowhere else (a roof top that is a floor is must be none; the tops of
  pieces listed on the building's top floor are roofs unless --deck names them), and every floor tile of the building
  reached by a soldier from the ground round it, with the link that first reaches each top.
- P2 cover: the cover rule (tile_rule, as covermap.py has it) on every floor tile of the building and round it; the
  sides that read no cover beside a drawn piece standing at cover height, and cover beside nothing drawn.
- P3 sight and walking at the hull: each pair of floor tiles across the building's edge: closed where the drawn hull
  stands (no link, sight blocked), open at a door (a link) and through a gap.
- P4 collision against the drawn shape: across the hull at four heights, a drawn wall with no collision behind it
  (walked or shot through) and collision with nothing drawn; and how much of each piece's drawn face has collision.
- P5 floor lists: a roof on two floors' lists (it never hides with the upper one, F-276); any other piece on two;
  a piece standing in a floor's boxes on none.
- P6 weight: collision elements, triangles, lightmap texels; a tall sight-blocking piece standing alone (F-293).
- P7 four turns: the prefab built at four quarter turns on a test server, the counts and reports the same.
"""
import json
from pathlib import Path
import sys
import time
import urllib.error
import urllib.request
import uuid

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import paths  # noqa: E402
paths.use('shapes', 'bake', 'upk', 'viewer')
import geometry  # noqa: E402
from geometry import LEVEL, TILE  # noqa: E402

FLOOR, OCCUPIED = 0x2000, 0x8000
# link types (tile_links): plain is (), the others by their first type
CLIMB_OVER, CLIMB_ONTO, LADDER, DROP_DOWN, KICK_DOOR, WALL_CLIMB, JUMP_UP = 2, 3, 4, 5, 9, 10, 11
SOLDIER = (None, CLIMB_OVER, CLIMB_ONTO, LADDER, DROP_DOWN, KICK_DOOR)
JUMPER = SOLDIER + (WALL_CLIMB, JUMP_UP)
LINK_NAMES = {None: 'plain', CLIMB_OVER: 'ClimbOver', CLIMB_ONTO: 'ClimbOnto', LADDER: 'ClimbLadder',
              DROP_DOWN: 'DropDown', KICK_DOOR: 'KickDoor', WALL_CLIMB: 'WallClimb', JUMP_UP: 'JumpUp'}
COVER_UP = 52.0          # the cover rule's sweep height over the floor (tile_rule.UP)
DOOR_CLASSES = ('XComInteractiveLevelActor',)


def kind_of(link):
    """A link's kind: None for a plain link, else its first type."""
    return link['types'][0] if link['types'] else None


def walk(links, starts, kinds=SOLDIER):
    """The tiles reached from `starts` by links of `kinds`: {tile: (the tile it came from, the link's kind)} (a start
    comes from None). links: {tile: [link dict(to, types)]}. Breadth first, so each tile's way is a shortest one."""
    from collections import deque
    reached = {tuple(s): (None, None) for s in starts}
    queue = deque(reached)
    while queue:
        t = queue.popleft()
        for link in links.get(t, ()):
            k = kind_of(link)
            if k not in kinds:
                continue
            n = tuple(link['to'])
            if n not in reached:
                reached[n] = (t, k)
                queue.append(n)
    return reached


def way(reached, tile):
    """The kinds of link on the way to `tile`, from its start: [(from, to, kind)]."""
    out = []
    t = tuple(tile)
    while t in reached and reached[t][0] is not None:
        prev, k = reached[t]
        out.append((prev, t, k))
        t = prev
    return out[::-1]


def typed_on_way(reached, tile):
    """The first link on the way to `tile` that is not plain, or None."""
    return next(((a, b, k) for a, b, k in way(reached, tile) if k is not None), None)


class Tiles:
    """A target's tiles: its built map's floors and links in a window round the building (its region, three tiles
    more), which tiles stand in the building's boxes, its seeds and its rooms. A tile on a roof (its floor a piece of
    roof_actors: the building's top floor's, less `decks`; or with nothing over it, unless its floor is a piece `decks`
    names) is no room's and no seed."""

    def __init__(self, target, margin=3, decks=()):
        import tile_links
        self.target = target
        stacks = geometry.floor_stacks(target.floors)
        self.stack = {k: levels for levels in stacks for k in levels}
        self.roofs = {levels[0]: roof_actors(target, decks, levels) for levels in stacks}
        self.decks = deck_actors(target, decks)
        self.m = tile_links.Map(target.p)
        self.corner = self.m.corner
        lo, hi = target.region
        a = self.m.at(np.asarray(lo, float) - [margin * TILE, margin * TILE, 2 * LEVEL])
        b = self.m.at(np.asarray(hi, float) + [margin * TILE, margin * TILE, 2 * LEVEL])
        self.window = (a, b)
        self.floors = {}
        for t, rec in self.m.floor.items():
            if all(a[k] <= t[k] <= b[k] for k in range(3)) and self.m.flag(t) & FLOOR:
                self.floors[t] = np.array(rec['loc'], float)
        self._world = self._pred = self._links = None

    # ---- where things are
    def floor_box(self, point):
        """The index of the building floor whose boxes hold `point` (the lowest), or None."""
        best = None
        for k, f in enumerate(self.target.floors):
            for lo, hi in f['boxes']:
                if lo[0] <= point[0] <= hi[0] and lo[1] <= point[1] <= hi[1] and lo[2] - 24 <= point[2] <= hi[2]:
                    if best is None or k < best:
                        best = k
        return best

    def inside(self):
        """{tile: floor index} of the floor tiles whose floor stands in the building's boxes, a tile something fills
        whole (occupied, not partly) left out: no one stands there."""
        import tile_links
        out = {}
        for t, loc in self.floors.items():
            if tile_links.full(self.m.flag(t)):
                continue
            k = self.floor_box(loc)
            if k is not None:
                out[t] = k
        return out

    def on_roof(self, t):
        """Whether a floor tile is on a roof: its floor is a piece of the top floor's list, or nothing of the
        building stands over it and it is a level or more over the building's lowest floor."""
        actor = self.m.floor[t].get('actor')
        if actor in self.decks:
            return False            # (a top named as meant to be stood on: a deck, or a roof reached by a ladder)
        floor = self.floor_box(self.floors[t])
        if floor is not None and actor in self.roofs[self.stack[floor][0]]:
            return True
        return not self.ceiling(t) and self.floors[t][2] >= self.base(floor) + LEVEL

    def base(self, floor=None):
        floors = self.target.floors
        first = self.stack[floor][0] if floor is not None else 0
        if floors and floors[first]['boxes']:
            return min(lo[2] for lo, _ in floors[first]['boxes']) + 10.0
        return self.target.ground if self.target.ground is not None else float(self.target.region[0][2])

    def ceiling(self, t):
        """Whether a piece of the building stands over a floor tile's middle (a ray straight up meets one)."""
        if not hasattr(self, '_ceilings'):
            self._ceilings = {}
            self._own = self.target.scene.subset(self.target.own)
        return self.ceiling_z(t) is not None

    def ceiling_z(self, t):
        """The height of what of the building stands over a floor tile's middle, or None."""
        if not hasattr(self, '_ceilings'):
            self._ceilings = {}
            self._own = self.target.scene.subset(self.target.own)
        if t not in self._ceilings:
            top = float(self.target.region[1][2]) + 2 * LEVEL
            start = self.floors[t] + [0, 0, 8.0]
            got = self._own.rays().hit(start[None], [[0, 0, 1.0]], far=max(1.0, top - start[2]))
            self._ceilings[t] = float(start[2] + got['distance'][0]) if got['triangle'][0] >= 0 else None
        return self._ceilings[t]

    def rooms_tiles(self):
        """{tile: floor index} of the inside floor tiles that are not on a roof and have the building over them."""
        return {t: k for t, k in self.inside().items() if not self.on_roof(t) and self.ceiling(t)}

    def open_tiles(self):
        """The inside floor tiles that are neither a room's nor a roof's: in the building's boxes with nothing of it
        over them (outside the hull, or a room with no roof)."""
        return [t for t in self.inside() if not self.on_roof(t) and not self.ceiling(t)]

    def seeds(self, head):
        """(points (n, 3): each room tile's floor point raised by `head`, the tiles in that order)."""
        tiles = sorted(self.rooms_tiles())
        pts = np.array([self.floors[t] + [0, 0, head] for t in tiles], float).reshape(-1, 3)
        return pts, tiles

    def floor_points(self):
        return np.array([self.floors[t] for t in sorted(self.rooms_tiles())], float).reshape(-1, 3)

    # ---- the game's traces and links
    def world(self):
        if self._world is None:
            import tile_world
            self._world = tile_world.World(self.target.p)
        return self._world

    def links(self):
        """{tile: [link]} for every floor tile of the window, the ladders' links added."""
        if self._links is None:
            import tile_links
            self._pred = tile_links.Predictor(self.m, self.world(), self.target.p)
            links = {t: self._pred.tile(t) for t in self.floors}
            try:
                self._pred.ladders(links)
            except Exception as error:  # noqa: BLE001  a ladder that does not read leaves its links out, said
                self.target.notes.append('ladders not read for the links: %s' % error)
            # A ladder can add its other end outside the building's window.
            self._links = {t: links[t] for t in self.floors}
        return self._links

    def between(self, a, b):
        """The piece of the building (an index of its own scene) drawn between two tiles' middles at 60 or at 120
        over the higher floor, or -1 for none."""
        if not hasattr(self, '_own'):
            self.ceiling(a)
        pa, pb = self.floors[a], self.floors[b]
        base = max(pa[2], pb[2])
        o = np.array([[pa[0], pa[1], base + h] for h in (60.0, 120.0)])
        e = np.array([[pb[0], pb[1], base + h] for h in (60.0, 120.0)])
        got = self._own.rays().hit(o, e - o, far=float(np.linalg.norm(pb[:2] - pa[:2])))
        met = got['piece'][got['triangle'] >= 0]
        return int(met[0]) if len(met) else -1

    def joined(self, a, b):
        """Whether two room tiles side by side are one room: nothing of the building is drawn between their middles
        at 60 and at 120 over the higher floor (a door drawn shut parts them)."""
        return self.between(a, b) < 0

    def rooms(self):
        """The building's rooms: room tiles of one floor side by side with nothing drawn between them (joined).
        [dict(name, tiles, floor, z0, z1, floors, ceilings, partitions)]; partitions: {piece: how many pairs of the
        room's own tiles side by side it stands between} (a wall within the room, its two sides joined round it)."""
        inside = self.rooms_tiles()
        parted = {}
        seen, out = set(), []
        for start in sorted(inside):
            if start in seen:
                continue
            group, stack = [], [start]
            seen.add(start)
            while stack:
                t = stack.pop()
                group.append(t)
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    for dz in (0, 1, -1):
                        n = (t[0] + dx, t[1] + dy, t[2] + dz)
                        if inside.get(n) != inside[start]:
                            continue
                        key = (min(t, n), max(t, n))
                        if key not in parted:
                            parted[key] = self.between(t, n)
                        if n not in seen and parted[key] < 0:
                            seen.add(n)
                            stack.append(n)
            members = set(group)
            partitions = {}
            for (a, b), piece in parted.items():
                if piece >= 0 and a in members and b in members:
                    partitions[piece] = partitions.get(piece, 0) + 1
            k = inside[start]
            z0 = min(self.floors[t][2] for t in group)
            tops = [hi[2] for lo, hi in self.target.floors[k]['boxes']]
            z1 = max(tops) if tops else z0 + 3 * LEVEL
            if k + 1 in self.stack[k] and self.target.floors[k + 1]['boxes']:
                z1 = min(z1, min(lo[2] for lo, _ in self.target.floors[k + 1]['boxes']) + 2 * LEVEL)
            out.append(dict(name='room %d (floor %d, %d tiles)' % (len(out) + 1, k, len(group)), tiles=group, floor=k,
                            z0=float(z0), z1=float(z1), floors={t: float(self.floors[t][2]) for t in group},
                            partitions=partitions,
                            ceilings={t: self.ceiling_z(t) for t in group}))
        return out

    def room_of(self, seed_tiles, rooms, kept_seeds, all_seeds):
        """The room index of each seed the leak check kept (by its place among all seeds)."""
        where = {}
        for r, room in enumerate(rooms):
            for t in room['tiles']:
                where[t] = r
        index = {tuple(np.round(s, 3)): t for s, t in zip(all_seeds, seed_tiles)}
        return np.array([where.get(index.get(tuple(np.round(s, 3))), -1) for s in kept_seeds], np.int64)

    def centre(self, t):
        """A tile's middle at its floor."""
        loc = self.floors.get(t)
        return loc if loc is not None else self.m.position(t)


# ---------------------------------------------------------------- P1 floors

def roof_actors(target, decks=(), levels=None):
    """The actor exports whose tops are roofs: the pieces listed on the building's top floor (two floors or more),
    less those `decks` names."""
    stacks = geometry.floor_stacks(target.floors) if levels is None else [levels]
    top = set().union(*(target.floors[ks[-1]]['pieces'] for ks in stacks if len(ks) >= 2))
    names = set(decks)
    return {target.scene.pieces[k].actor for k in top
            if target.scene.pieces[k].name not in names and target.scene.pieces[k].label not in names}


def deck_actors(target, decks=()):
    """The actor exports `decks` names (by a piece's name or label): tops meant as floors, never roofs, though nothing
    of the building stands over them (a roof a ladder reaches, as the game's city roofs are)."""
    names = set(decks)
    return {pc.actor for pc in target.scene.pieces if pc.name in names or pc.label in names}


def ground_tiles(tiles, inside):
    """The tiles to walk from: floor tiles of the window outside the building at its ground (the lowest of them,
    within half a level)."""
    out = [t for t in tiles.floors if t not in inside]
    if not out:
        return []
    ground = tiles.target.ground
    zs = np.array([tiles.floors[t][2] for t in out])
    base = ground if ground is not None else float(zs.min())
    return [t for t, z in zip(out, zs) if z <= base + LEVEL / 2]


def groups(tile_list):
    """Tiles that touch (across a side or a corner, on one level or the next) gathered: [[tile]]."""
    tile_list = sorted(set(tile_list))
    have = set(tile_list)
    seen, out = set(), []
    for t in tile_list:
        if t in seen:
            continue
        g, stack = [], [t]
        seen.add(t)
        while stack:
            a = stack.pop()
            g.append(a)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for dz in (-1, 0, 1):
                        n = (a[0] + dx, a[1] + dy, a[2] + dz)
                        if n in have and n not in seen:
                            seen.add(n)
                            stack.append(n)
        out.append(g)
    return out


def p1_floors(tiles, links, inside, starts, scene_label):
    """P1: [Finding], numbers. `tiles`: its on_roof(tile), centre(tile) and m.floor (each tile's floor record, its
    'actor'); `inside` {tile: floor}; `starts` the ground tiles; scene_label(actor) a piece's label."""
    from check import Finding, MUST, JUDGE
    out = []
    soldier = walk(links, starts, SOLDIER)
    jumper = walk(links, starts, JUMPER)
    roof_tiles = [t for t in inside if tiles.on_roof(t)]
    for g in groups(roof_tiles):
        reached = [t for t in g if t in soldier]
        by_jump = [t for t in g if t in jumper and t not in soldier]
        actors = sorted({tiles.m.floor[t].get('actor') for t in g})
        how = ''
        if reached:
            first = typed_on_way(soldier, reached[0])
            how = '; a soldier reaches it by %s from %s to %s' % (
                LINK_NAMES[first[2]], first[0], first[1]) if first else '; a soldier walks onto it'
        elif by_jump:
            first = typed_on_way(jumper, by_jump[0])
            how = '; an alien that jumps reaches it by %s from %s to %s' % (
                LINK_NAMES[first[2]], first[0], first[1]) if first else ''
        else:
            how = '; nothing reaches it'
        pts = np.array([tiles.centre(t) for t in g])
        out.append(Finding('P1', MUST, 'a roof top is a floor: %d tiles on %s%s' % (
            len(g), ', '.join(scene_label(a) for a in actors[:3]), how), place=pts.mean(0),
            pieces=[scene_label(a) for a in actors], size=float(np.linalg.norm(pts.max(0) - pts.min(0))) + TILE,
            tiles=len(g), reached=len(reached), reachedByJump=len(by_jump),
            link=None if not (reached or by_jump) else [list(map(int, x)) for x in (first[:2] if first else [])]))
    meant = [t for t in inside if t not in roof_tiles]
    for g in groups(tiles.open_tiles() if hasattr(tiles, 'open_tiles') else []):
        pts = np.array([tiles.centre(t) for t in g])
        out.append(Finding('P1', JUDGE, '%d floor tiles stand in the building\'s boxes with nothing of it over them '
                           '(outside its hull, or a room with no roof)' % len(g), place=pts.mean(0),
                           size=float(np.linalg.norm(pts.max(0) - pts.min(0))) + TILE, tiles=len(g)))
    lost = [t for t in meant if t not in soldier]
    for g in groups(lost):
        pts = np.array([tiles.centre(t) for t in g])
        jumped = [t for t in g if t in jumper]
        out.append(Finding('P1', MUST, '%d floor tiles of the building no soldier reaches from the ground%s' % (
            len(g), (' (an alien that jumps reaches %d)' % len(jumped)) if jumped else ''), place=pts.mean(0),
            size=float(np.linalg.norm(pts.max(0) - pts.min(0))) + TILE, tiles=len(g),
            first=list(map(int, g[0]))))
    climbed = [t for t in meant if t in soldier and typed_on_way(soldier, t) is not None]
    for g in groups(climbed):
        first = typed_on_way(soldier, g[0])
        if first is None or first[2] == KICK_DOOR:
            continue
        pts = np.array([tiles.centre(t) for t in g])
        out.append(Finding('P1', JUDGE, '%d floor tiles of the building a soldier reaches only by a %s link (from %s '
                           'to %s)' % (len(g), LINK_NAMES[first[2]], first[0], first[1]), place=pts.mean(0),
                           size=float(np.linalg.norm(pts.max(0) - pts.min(0))) + TILE, tiles=len(g)))
    numbers = dict(floorTiles=len(inside), roofTiles=len(roof_tiles), reached=sum(t in soldier for t in meant),
                   notReached=len(lost), starts=len(starts),
                   linkKinds={LINK_NAMES[k]: n for k, n in _kind_counts(links, inside).items()})
    return out, numbers


def _kind_counts(links, inside):
    out = {}
    for t in inside:
        for link in links.get(t, ()):
            k = kind_of(link)
            out[k] = out.get(k, 0) + 1
    return out


# ---------------------------------------------------------------- P2 cover

def cover_plan(tiles, among):
    """The cover rule on each tile of `among`: {tile: {direction name: 'full' or 'low'}} and the rule's view."""
    import tile_rule
    view = tile_rule.Tiles(tiles.corner, tiles.m.dims, dict(tiles.m.static),
                           {t: dict(loc=r['loc'], normal=r['normal'], actor=r.get('actor')) for t, r in tiles.m.floor.items()})
    world = tiles.world()
    out = {}
    for t in among:
        if t not in view.floor:
            continue
        sides = {}
        for i in tile_rule.straight_directions(view, t):
            try:
                r = tile_rule.direction(world, view, t, i, False, [])
            except Exception:  # noqa: BLE001  a direction the rule can't work out reads as none
                r = None
            if r:
                sides[tile_rule.TABLE[i]['name']] = 'low' if r['low'] else 'full'
        out[t] = sides
    return out, view


def p2_cover(tiles, scene, among, plan):
    """P2: [Finding] (to judge): sides that read no cover beside a drawn piece at cover height, and cover beside
    nothing drawn; numbers."""
    import tile_rule
    from check import Finding, JUDGE
    rays = scene.rays()
    dirs = {e['name']: np.array(e['d'] + (0,), float) for e in tile_rule.TABLE}
    none_by, empty_by = {}, {}
    full = low = bare = 0
    for t in among:
        sides = plan.get(t, {})
        if sides:
            if 'full' in sides.values():
                full += 1
            else:
                low += 1
        else:
            bare += 1
        loc = tiles.floors.get(t)
        if loc is None:
            continue
        start = loc + [0, 0, COVER_UP]
        names = list(dirs)
        got = rays.hit(np.repeat(start[None], 4, 0), np.array([dirs[n] for n in names]), far=200.0)
        for k, name in enumerate(names):
            d = got['distance'][k]
            piece = int(got['piece'][k])
            if name not in sides and d <= 64.0 and piece >= 0:
                none_by.setdefault(piece, []).append((t, name))
            if name in sides and not d <= 124.0:
                empty_by.setdefault(t, []).append(name)
    out = []
    for piece, where in sorted(none_by.items(), key=lambda kv: -len(kv[1])):
        pts = np.array([tiles.centre(t) for t, _ in where])
        out.append(Finding('P2', JUDGE, '%d tile sides beside %s read no cover though it stands at cover height '
                           'within 64 of them' % (len(where), scene.pieces[piece].label), place=pts.mean(0),
                           pieces=[scene.pieces[piece].label], size=float(np.linalg.norm(pts.max(0) - pts.min(0))) + TILE,
                           sides=len(where), first=[list(map(int, where[0][0])), where[0][1]]))
    if empty_by:
        g = groups(list(empty_by))
        for grp in g:
            pts = np.array([tiles.centre(t) for t in grp])
            out.append(Finding('P2', JUDGE, '%d tiles read cover toward nothing drawn within a tile (an invisible '
                               'cover block, or collision with no drawn shape)' % len(grp), place=pts.mean(0),
                               size=float(np.linalg.norm(pts.max(0) - pts.min(0))) + TILE, tiles=len(grp)))
    return out, dict(tiles=len(among), fullCover=full, lowCover=low, noCover=bare)


# ---------------------------------------------------------------- P3, P4 the hull

def hull_pairs(tiles, inside):
    """Pairs (a inside, b outside) of floor tiles side by side across the building's edge (b on a's level or the
    next)."""
    out = []
    for a in inside:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for dz in (0, -1, 1):
                b = (a[0] + dx, a[1] + dy, a[2] + dz)
                if b in tiles.floors and b not in inside:
                    out.append((a, b))
                    break
    return out


def _doors(scene):
    return [k for k, pc in enumerate(scene.pieces) if pc.cls in DOOR_CLASSES or pc.kind == 'skeletal']


def p3_p4(tiles, scene, inside, links):
    """P3 and P4 across the building's edge: [Finding], numbers."""
    from check import Finding, MUST, JUDGE
    world = tiles.world()
    rays = scene.rays()
    doors = _doors(scene)
    see = {k for k in range(len(scene.pieces)) if len(scene.of(k)) and scene.see_through[scene.of(k)].mean() > 0.5}
    pairs = hull_pairs(tiles, inside)
    kinds = {}
    bad = {'walk': [], 'seen': [], 'game walk': [], 'game seen': [], 'door shut': [], 'gap shut': [],
           'gap unseen': [], 'no collision': [], 'bare collision': []}
    for a, b in pairs:
        pa, pb = tiles.centre(a), tiles.centre(b)
        base = max(pa[2], pb[2])
        mid = (pa + pb) / 2
        heights = (40.0, 120.0)
        o = np.array([[pa[0], pa[1], base + h] for h in heights])
        e = np.array([[pb[0], pb[1], base + h] for h in heights])
        got = rays.hit(o, e - o, far=float(np.linalg.norm(pb[:2] - pa[:2])) + 1)
        drawn = got['distance'] < np.linalg.norm(pb[:2] - pa[:2])
        hit_pieces = {int(x) for x in got['piece'] if x >= 0}
        # a door: one drawn between the two middles, or the edge between them in a door's box (16 to spare: the
        # tile beside a door's end is the wall's, not the door's)
        door = any(k in hit_pieces for k in doors) or any(
            scene.pieces[k].lo is not None and (scene.pieces[k].lo[:2] - 16 <= mid[:2]).all()
            and (mid[:2] <= scene.pieces[k].hi[:2] + 16).all() and scene.pieces[k].lo[2] <= base + 120
            and scene.pieces[k].hi[2] >= base + 40 for k in doors)
        # see-through by the faces the rays meet (a window's glass, though most of its piece is its frame), or by
        # pieces see-through as a whole
        hit_tris = [int(x) for x in got['triangle'] if x >= 0]
        through = (bool(hit_tris) and all(bool(scene.see_through[t]) for t in hit_tris)) or (
            bool(hit_pieces) and hit_pieces <= see)
        # a hull made only of the game's own pieces, as their maps have them (a window, a shop front): to judge
        game_only = bool(hit_pieces) and not any(scene.pieces[k].made for k in hit_pieces)
        kind = 'door' if door else 'see-through' if through else 'hull' if drawn.all() else 'gap' if not drawn.any() \
            else 'part'
        kinds[kind] = kinds.get(kind, 0) + 1
        walked = any(tuple(l['to']) == b and kind_of(l) in SOLDIER for l in links.get(a, ())) or any(
            tuple(l['to']) == a and kind_of(l) in SOLDIER for l in links.get(b, ()))
        eye = np.array([0, 0, 64.0])
        sight = world.trace(pa + eye, pb + eye, kind='sight')
        seen = sight is None
        if kind == 'hull' and walked:
            bad['game walk' if game_only else 'walk'].append((a, b))
        if kind == 'hull' and seen:
            bad['game seen' if game_only else 'seen'].append((a, b))
        if kind == 'door' and not walked:
            bad['door shut'].append((a, b))
        if kind == 'gap' and not walked:
            bad['gap shut'].append((a, b))
        if kind in ('gap', 'see-through') and not seen:
            bad['gap unseen'].append((a, b))
        # P4: the drawn wall against collision, at four heights (a door is opened, a see-through face passed: theirs
        # is no wall's collision to have)
        for h in (20.0, 52.0, 100.0, 150.0) if kind in ('hull', 'part', 'gap') else ():
            s = np.array([pa[0], pa[1], base + h])
            t = np.array([pb[0], pb[1], base + h])
            dh = rays.hit(s[None], (t - s)[None], far=float(np.linalg.norm(t - s)))
            d_drawn = float(dh['distance'][0])
            met = int(dh['piece'][0])
            col = world.trace(s, t, kind='engine')
            if np.isfinite(d_drawn) and col is None and met not in see and met not in doors:
                bad['no collision'].append((a, b, h))
            if col is not None and not np.isfinite(d_drawn):
                bad['bare collision'].append((a, b, h))
    words = {'walk': (MUST, 'P3', 'a soldier walks through the drawn hull'),
             'seen': (MUST, 'P3', 'sight passes through the drawn hull'),
             'game walk': (JUDGE, 'P3', 'a soldier walks through a game piece of the hull, as its map has it'),
             'game seen': (JUDGE, 'P3', 'sight passes through a game piece of the hull, as its map has it'),
             'door shut': (MUST, 'P3', 'a door no soldier walks through'),
             'gap shut': (JUDGE, 'P3', 'a gap in the drawn hull no soldier walks through'),
             'gap unseen': (JUDGE, 'P3', 'a gap or see-through face that sight does not pass'),
             'no collision': (MUST, 'P4', 'a drawn wall with no collision behind it (units and shots pass)'),
             'bare collision': (JUDGE, 'P4', 'collision with nothing drawn (an invisible wall)')}
    out = []
    for key, items in bad.items():
        if not items:
            continue
        lst, code, what = words[key]
        by = {}
        for item in items:
            by.setdefault((item[0], item[1]), []).append(item[2] if len(item) > 2 else None)
        for g in groups([a for a, b in by]):
            mine = [(a, b) for a, b in by if a in g]
            pts = np.array([(tiles.centre(a) + tiles.centre(b)) / 2 for a, b in mine])
            hs = sorted({h for ab in mine for h in by[ab] if h is not None})
            out.append(Finding(code, lst, '%s: %d tile sides%s' % (what, len(mine), (' at heights %s' % hs) if hs else ''),
                               place=pts.mean(0) + [0, 0, 60], size=float(np.linalg.norm(pts.max(0) - pts.min(0))) + TILE,
                               toward=tiles.centre(mine[0][0]) + [0, 0, 120], sides=len(mine),
                               first=[list(map(int, mine[0][0])), list(map(int, mine[0][1]))]))
    return out, dict(hullPairs=len(pairs), kinds=kinds)


def p4_faces(tiles, scene, rays_data, seeds, step=4, share=0.3, min_rays=20):
    """P4 from inside: the G1 rays near level (every `step`th seed): each piece's drawn hits with no collision
    within 24 behind them; [Finding] (to judge) a piece where more than `share` of `min_rays` or more have none."""
    from check import Finding, JUDGE
    if not rays_data:
        return []
    world = tiles.world()
    dirs = rays_data['directions']
    flat = np.abs(dirs[:, 2]) < 0.25
    hits, bare = {}, {}
    where = {}
    passed = set(_doors(scene)) | {k for k in range(len(scene.pieces))
                                   if len(scene.of(k)) and scene.see_through[scene.of(k)].mean() > 0.5}
    for s in range(0, len(seeds), step):
        for j in np.nonzero(flat)[0]:
            pc = int(rays_data['piece'][s, j])
            if pc < 0 or rays_data['leak'][s, j] or scene.pieces[pc].kind == 'extra' or pc in passed:
                continue
            d = float(rays_data['distance'][s, j])
            o = seeds[s]
            e = o + dirs[j] * (d + 24.0)
            col = world.trace(o, e, kind='engine')
            hits[pc] = hits.get(pc, 0) + 1
            if col is None:
                bare[pc] = bare.get(pc, 0) + 1
                where.setdefault(pc, []).append(rays_data['point'][s, j])
    out = []
    for pc, n in hits.items():
        b = bare.get(pc, 0)
        if n >= min_rays and b > share * n:
            pts = np.array(where[pc])
            out.append(Finding('P4', JUDGE, 'the drawn faces of %s have no collision behind them for %d of %d rays from '
                               'inside' % (scene.pieces[pc].label, b, n), place=pts.mean(0),
                               pieces=[scene.pieces[pc].label], size=float(np.linalg.norm(pts.max(0) - pts.min(0))),
                               rays=n, bare=b))
    return out


# ---------------------------------------------------------------- P5 floor lists

def p5_lists(scene, floors, pieces=None):
    """P5: [Finding] for `floors` ([dict(boxes, pieces: set of scene indices)], lowest first): a roof (a piece on
    the top floor's list standing in the top storey, two floors or more) on another floor's list too is must be none;
    any other piece on two is to judge; one of `pieces` standing in a floor's boxes and on no list is to judge."""
    from check import Finding, MUST, JUDGE
    out = []
    if not floors:
        return out
    on = {}
    for k, f in enumerate(floors):
        for pc in f['pieces']:
            on.setdefault(pc, []).append(k)
    stacks = geometry.floor_stacks(floors)
    for pc, ks in sorted(on.items()):
        if len(ks) < 2:
            continue
        p = scene.pieces[pc]
        place = (p.lo + p.hi) / 2 if p.lo is not None else None
        memberships = [[k for k in ks if k in levels] for levels in stacks]
        if sum(bool(group) for group in memberships) > 1:
            out.append(Finding('P5', JUDGE, '%s is listed by different buildings on floors %s. Check each cutaway.' %
                               (p.label, ks), place=place, pieces=[p.label], floors=ks))
        for levels, local in zip(stacks, memberships):
            if len(local) < 2:
                continue
            # A roof is listed on this building's top floor and stands in that storey.
            top = levels[-1]
            top_base = min((lo[2] for lo, _ in floors[top]['boxes']), default=None)
            roof = top in local and (top_base is None or place is None or place[2] >= top_base)
            out.append(Finding('P5', MUST if roof else JUDGE, '%s is on floors %s: it never hides with the upper one%s' % (
                p.label, local, ' (a roof that never cuts away)' if roof else ''), place=place, pieces=[p.label],
                floors=local))
    for pc in (range(len(scene.pieces)) if pieces is None else pieces):
        if pc in on:
            continue
        p = scene.pieces[pc]
        if p.lo is None or p.kind == 'extra':
            continue
        c = (p.lo + p.hi) / 2
        for k, f in enumerate(floors):
            if any((lo <= c).all() and (c <= hi).all() for lo, hi in f['boxes']):
                door = p.cls in DOOR_CLASSES
                out.append(Finding('P5', JUDGE, '%s stands in floor %d\'s boxes and is on no floor\'s list: it never '
                                   'hides%s' % (p.label, k, ' (a door: the game lists none)' if door else ''),
                                   place=c, pieces=[p.label], floor=k))
                break
    return out


# ---------------------------------------------------------------- P6 weight

def p6_weight(target, tiles, scene, tall=3 * LEVEL, alone=TILE):
    """P6: numbers (collision elements, triangles, lightmap texels) and [Finding] (to judge) for a tall
    sight-blocking piece standing alone."""
    from check import Finding, JUDGE
    import tile_world
    world = tiles.world()
    actors = {pc.actor: k for k, pc in enumerate(scene.pieces)}
    elements, per_triangle, by_piece = 0, 0, {}
    blocks = set()
    for wp in world.pieces:
        k = actors.get(wp.actor)
        if k is None:
            continue
        els = {id(e): e for e in wp.box_solids + wp.line_solids}
        n = sum(1 for e in els.values() if not isinstance(e, tile_world.Triangles))
        t = sum(1 for e in els.values() if isinstance(e, tile_world.Triangles))
        elements += n
        per_triangle += t
        by_piece[scene.pieces[k].label] = n + t
        if wp.flags.get('bBlockUnitVisibility', True) and wp.flags.get('bCollideActors'):
            blocks.add(k)
    texels = 0.0
    for pc in scene.pieces:
        for c in pc.components:
            try:
                size = geometry.lightmap_size(target.p, c)
            except Exception:  # noqa: BLE001
                size = None
            if size:
                texels += size[0] * size[1]
    tri_by = sorted(((int((scene.owner == k).sum()), pc.label) for k, pc in enumerate(scene.pieces)), reverse=True)
    out = []
    for k in blocks:
        p = scene.pieces[k]
        if p.lo is None or p.hi[2] - p.lo[2] < tall:
            continue
        others = [j for j in blocks if j != k and scene.pieces[j].lo is not None]
        near = [j for j in others if (np.maximum(np.maximum(scene.pieces[j].lo[:2] - p.hi[:2],
                                                            p.lo[:2] - scene.pieces[j].hi[:2]), 0) < alone).all()]
        if not near:
            out.append(Finding('P6', JUDGE, '%s is %.0f tall, blocks sight and stands alone (tall pieces across long '
                               'sight lines slow Long War\'s flank checks, F-293)' % (p.label, p.hi[2] - p.lo[2]),
                               place=(p.lo + p.hi) / 2, pieces=[p.label], size=float(p.hi[2] - p.lo[2])))
    numbers = dict(collisionElements=elements, perTriangleMeshes=per_triangle, triangles=int(len(scene.tris)),
                   mostTriangles=[dict(piece=lab, triangles=n) for n, lab in tri_by[:5]],
                   mostElements=sorted(({'piece': lab, 'elements': n} for lab, n in by_piece.items()),
                                       key=lambda r: -r['elements'])[:5], lightmapTexels=int(texels))
    return out, numbers


# ---------------------------------------------------------------- all of them

def run(target, tiles, scene, opts, wanted):
    """The P checks asked for: ([Finding], numbers)."""
    out, numbers = [], {}
    need = [c for c in ('P1', 'P2', 'P3', 'P4', 'P5', 'P6') if wanted(c)]
    if not need:
        return out, numbers
    remap = {old: new for new, old in enumerate(target.own)}
    floors = [dict(f, pieces={remap[k] for k in f['pieces'] if k in remap}) for f in target.floors]
    inside = tiles.inside()
    links = tiles.links() if any(c in need for c in ('P1', 'P3', 'P4')) else {}
    by_actor = {pc.actor: pc.label for pc in target.scene.pieces}

    def label(actor):
        return by_actor.get(actor, str(actor))
    if 'P1' in need:
        starts = ground_tiles(tiles, inside)
        got, numbers['P1'] = p1_floors(tiles, links, inside, starts, label)
        out += got
    if 'P2' in need:
        among = [t for t in tiles.floors if t in inside or _near_inside(t, inside)]
        plan, _ = cover_plan(tiles, among)
        got, numbers['P2'] = p2_cover(tiles, scene, among, plan)
        out += got
        tiles.cover = plan
    if 'P3' in need or 'P4' in need:
        got, numbers['P3'] = p3_p4(tiles, scene, inside, links)
        out += [f for f in got if f.code in need]
    if 'P5' in need:
        out += p5_lists(scene, floors, range(len(scene.pieces)))
    if 'P6' in need:
        got, numbers['P6'] = p6_weight(target, tiles, scene)
        out += got
    return out, numbers


def _near_inside(t, inside):
    return any((t[0] + dx, t[1] + dy, t[2]) in inside for dx in (-1, 0, 1) for dy in (-1, 0, 1))


# ---------------------------------------------------------------- P7 four turns

def turn_point(x, y, q, width, depth):
    """A prefab-space point turned q quarter turns (x toward y) about the prefab's floor, the floor's corner kept
    at the origin: width and depth are the floor's size in units before the turn."""
    for _ in range(q % 4):
        x, y = depth - y, x
        width, depth = depth, width
    return x, y


def turned_prefab(doc, q):
    """A prefab document turned q quarter turns: every piece's place and turn, each building's boxes, the cover
    blocks' corners and sizes, the floor's size."""
    import copy
    out = copy.deepcopy(doc)
    q %= 4
    if not q:
        return out
    w, d = (v * TILE for v in doc['floor']['tiles'])
    for p in out['pieces']:
        x, y = p['location'][0], p['location'][1]
        if (p.get('template') or {}).get('kind') == 'cover' and p.get('cover'):
            cover = p['cover']
            # (units as the handles size it, or an older record of whole tiles: width along x, length along y;
            # prefabs.check_piece takes both)
            units = 'size' in cover
            sx, sy = cover['size'] if units else (cover['width'] * TILE, cover['length'] * TILE)
            corners = [turn_point(x + a, y + b, q, w, d) for a in (0, sx) for b in (0, sy)]
            p['location'] = [min(c[0] for c in corners), min(c[1] for c in corners), p['location'][2]]
            if q % 2 and units:
                cover['size'] = [sy, sx]
            elif q % 2:
                cover['width'], cover['length'] = cover['length'], cover['width']
            continue
        nx, ny = turn_point(x, y, q, w, d)
        p['location'] = [round(nx, 4), round(ny, 4), p['location'][2]]
        # a point light has no way it faces: the Build writes it unturned and refuses an edit that turns it
        if p.get('rotation') is not None and (p.get('template') or {}).get('kind') != 'point':
            r = list(p['rotation'])
            r[1] = (r[1] + 16384 * q) % 65536
            p['rotation'] = r
    for b in out.get('buildings') or []:
        for f in b.get('floors') or []:
            boxes = []
            for box in f.get('boxes') or []:
                x0, y0, z0, x1, y1, z1 = box
                corners = [turn_point(a, c, q, w, d) for a in (x0, x1) for c in (y0, y1)]
                boxes.append([min(c[0] for c in corners), min(c[1] for c in corners), z0,
                              max(c[0] for c in corners), max(c[1] for c in corners), z1])
            f['boxes'] = boxes
    if q % 2:
        out['floor']['tiles'] = [doc['floor']['tiles'][1], doc['floor']['tiles'][0]]
    return out


def compare_turns(reports):
    """P7: [Finding] where the reports of the prefab at its turns differ: the count of each check's findings in each
    list, and the play numbers (floor tiles, reached, roof tiles, cover)."""
    from check import Finding, MUST
    out = []
    if len(reports) < 2:
        return out

    def counts(rep):
        c = {}
        for f in rep['mustBeNone'] + rep['toJudge']:
            c[(f['code'], f['list'])] = c.get((f['code'], f['list']), 0) + 1
        return c
    keys = set()
    cs = [counts(r) for r in reports]
    for c in cs:
        keys |= set(c)
    for key in sorted(keys):
        values = [c.get(key, 0) for c in cs]
        if len(set(values)) > 1:
            out.append(Finding('P7', MUST, '%s %s findings differ at the four turns: %s' % (key[0], key[1], values),
                               turns=values, check=key[0]))
    for section, fields in (('P1', ('floorTiles', 'reached', 'roofTiles', 'notReached')),
                            ('P2', ('fullCover', 'lowCover', 'noCover')), ('P3', ('hullPairs',))):
        for field in fields:
            values = [(r['numbers'].get(section) or {}).get(field) for r in reports]
            if len(set(map(str, values))) > 1:
                out.append(Finding('P7', MUST, '%s %s differs at the four turns: %s' % (section, field, values),
                                   turns=values, check=section))
    pieces = [r['numbers'].get('pieces') for r in reports]
    if len(set(pieces)) > 1:
        out.append(Finding('P7', MUST, 'the built pieces differ at the four turns: %s' % pieces, turns=pieces))
    return out


def _call(server, method, path, body=None):
    req = urllib.request.Request(server.rstrip('/') + path, method=method,
                                 data=None if body is None else json.dumps(body).encode(),
                                 headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return {'httpError': e.code, 'body': e.read().decode(errors='replace')[:2000]}


def build_turn(server, doc, builds, timeout=600):
    """A quick prefab test of `doc` on the test server: its folder under `builds` (the server's output folder)."""
    r = _call(server, 'POST', '/prefab-tests', {'snapshot': doc, 'requestId': str(uuid.uuid4()), 'quick': True,
                                                'unsaved': True})
    test = r.get('id')
    if not test:
        raise RuntimeError('the test server refused the test: %s' % r)
    start = time.time()
    while time.time() - start < timeout:
        time.sleep(2)
        s = _call(server, 'GET', '/prefab-tests/%s.json' % test)
        if s.get('phase') not in ('preparing', 'building'):
            break
    if s.get('phase') != 'ready':
        raise RuntimeError('the test of turn did not build: %s %s' % (s.get('phase'), s.get('issues')))
    return Path(builds) / '.prefab-tests' / test.replace('-', '')[:12]


def turns_main(argv):
    import argparse
    import check
    ap = argparse.ArgumentParser(description='P7: a prefab built at four turns, its reports set side by side.')
    ap.add_argument('prefab', help='the prefab document (prefab.json)')
    ap.add_argument('--server', required=True, help='a test server (http://127.0.0.1:<port>)')
    ap.add_argument('--builds', required=True, help='the test server\'s output folder (its builds)')
    ap.add_argument('--shots', required=True)
    ap.add_argument('--only', nargs='+', default=['G1', 'G2', 'G3', 'G5', 'G6', 'G8', 'P1', 'P2', 'P3', 'P5'])
    ap.add_argument('--directions', type=int, default=1000)
    args = ap.parse_args(argv)
    doc = json.loads(Path(args.prefab).read_text(encoding='utf-8'))
    shots = Path(args.shots)
    shots.mkdir(parents=True, exist_ok=True)
    reports = []
    for q in range(4):
        turned = turned_prefab(doc, q)
        folder = build_turn(args.server, turned, args.builds)
        target = geometry.load(folder)
        opts = dict(openings=[], directions=args.directions, only=args.only, deck=[])
        findings, numbers = check.run(target, opts)
        rep = check.report(target, findings, numbers, opts)
        rep['turn'] = q
        rep['folder'] = str(folder)
        (shots / ('turn%d.json' % q)).write_text(json.dumps(rep, indent=1), encoding='utf-8', newline='\n')
        reports.append(rep)
        print('turn %d: %d must be none, %d to judge (%s)' % (q, len(rep['mustBeNone']), len(rep['toJudge']), folder))
    diffs = compare_turns(reports)
    summary = dict(prefab=doc.get('name'), turns=[dict(turn=r['turn'], counts=r['counts'], numbers=r['numbers'])
                                                  for r in reports], differences=[f.to_dict() for f in diffs])
    (shots / 'turns.json').write_text(json.dumps(summary, indent=1), encoding='utf-8', newline='\n')
    print('%d differences between the turns; summary in %s' % (len(diffs), shots / 'turns.json'))
    for f in diffs:
        print('  ', f.what)
    return 0
