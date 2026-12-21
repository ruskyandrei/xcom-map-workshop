"""Stored floors and graph views shared by the preview and build checks."""
import collections

from play_checks import kind_of
from tile_build import VALID
from tile_links import FLOOR, full

TILE = 96.0


def walk(graph, starts):
    """{tile: (the tile it was reached from, the link's kind)} from `starts`, breadth first."""
    reached = {tuple(s): (None, None) for s in starts}
    queue = collections.deque(reached)
    while queue:
        t = queue.popleft()
        for n, k in graph.get(t, ()):
            if n not in reached:
                reached[n] = (t, k)
                queue.append(n)
    return reached


def nearest(reached, targets):
    """The first reached tile nearest any of `targets` (across, then up), and how many tiles from it."""
    # Rooms and storeys can have hundreds of targets. A few route endpoints cost less to scan directly.
    # Only pre-scan known repeatable containers. An iterator may be consumed by the first reached tile.
    bounded = type(targets) in (list, tuple, set, frozenset) and len(targets) >= 5
    if bounded:
        x0, y0, z0 = (min(g[k] for g in targets) for k in range(3))
        x1, y1, z1 = (max(g[k] for g in targets) for k in range(3))
    best = None
    for t in reached:
        if bounded:
            # Distance to the enclosing box is a lower bound even with holes. Ties keep the earlier tile.
            x, y, z = t[0], t[1], t[2]
            lower = max(x0 - x, x - x1, y0 - y, y - y1, 0) + max(z0 - z, z - z1, 0)
            if best is not None and lower >= best[1]:
                continue
        for g in targets:
            d = max(abs(t[0] - g[0]), abs(t[1] - g[1])) + abs(t[2] - g[2])
            if best is None or d < best[1]:
                best = (t, d)
            if bounded and d == lower:
                break
    return best


class BuildTiles:
    """A built map's tiles: `flags` {tile: static flags}, `floors` {tile: dict(loc, actor (the floor piece's export),
    links (the list the package stores))}, `rebuilt` {tile: [link dict(to, types, obj)]} (the game's link step and
    ladder step over the stored tiles: what the battle's rebuild makes), `dims`, `corner`."""

    def __init__(self, dims, corner, flags, floors, rebuilt):
        self.dims, self.corner = tuple(dims), tuple(corner)
        self.flags, self.floors, self.rebuilt = flags, floors, rebuilt
        # (the floor tiles a unit can stand on, and those of them it can end a move on)
        self.standing = {t for t in floors if self.flag(t) & FLOOR}
        self.stops = {t for t in self.standing if self.flag(t) & VALID and not full(self.flag(t))}

    def flag(self, t):
        return self.flags.get(tuple(t), 0)

    def z(self, t):
        return self.floors[tuple(t)]['loc'][2]

    def point(self, t):
        """A floor tile's middle at its floor, in the world."""
        return (self.corner[0] + TILE * t[0] + TILE / 2, self.corner[1] + TILE * t[1] + TILE / 2, self.z(t))

    def graph(self, links, kinds, both_ways=False):
        """{tile: [(next tile, kind)]} over `links` ({tile: [link]}) by links of `kinds` between standing tiles; with
        `both_ways`, only steps whose way back is a link of `kinds` too."""
        out = collections.defaultdict(list)
        pairs = set()
        for t, row in links.items():
            for link in row:
                k, n = kind_of(link), tuple(link['to'])
                if k in kinds and t in self.standing and n in self.standing:
                    pairs.add((t, n))
                    out[t].append((n, k))
        if both_ways:
            out = {t: [(n, k) for n, k in row if (n, t) in pairs] for t, row in out.items()}
        return out
