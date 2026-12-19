"""Read-only checks for unexpected loss of sight along walkable slopes."""
from functools import cache

import tile_links
from tactical_routes import graph
from tile_pair import pair


MAX_STEPS = 6
MAX_SEAM_DROP = 10


def lanes(grid, ramps, links):
    """Straight runs through a ramp, allowing flat approaches and transit-only steps.

    Grow both halves from each marked floor, keeping stacked destinations distinct.
    A plain step must work both ways. A climb, drop or detour cannot join a lane.
    """
    @cache
    def neighbours(t):
        # Some industrial and wooden flights have fully occupied ramp tiles with
        # reciprocal walk links. Only the endpoints need to be destinations.
        return {edge['to'] for edge in links.get(t, ()) if edge['action'] == 'plain'}

    def ends(path, dx, dy, sign):
        t = path[-1]
        if t in grid.stops:
            yield path
        if len(path) > MAX_STEPS:
            return
        for n in sorted(neighbours(t)):
            if n[:2] != (t[0] + dx, t[1] + dy) or t not in neighbours(n):
                continue
            # Allow small seams on a landing. Use actual floor heights, not level numbers.
            if sign * (grid.z(n) - grid.z(t)) >= -MAX_SEAM_DROP:
                yield from ends(path + (n,), dx, dy, sign)

    seen = set()
    for ramp in sorted(ramps):
        for (dx, dy), *_ in tile_links.DIRS:
            lower = list(ends((ramp,), -dx, -dy, -1))
            for up in ends((ramp,), dx, dy, 1):
                for down in lower:
                    if len(up) + len(down) - 2 > MAX_STEPS:
                        continue
                    a, b = down[-1], up[-1]
                    if (a, b) in seen or grid.z(b) - grid.z(a) < 12:
                        continue
                    seen.add((a, b))
                    yield down[::-1] + up[1:]


def scan_ramps(grid, basis='stored'):
    """Use the ordinary pair verdict, including available leans, independently in each direction."""
    ramps = {t for t in grid.standing if grid.flag(t) & tile_links.RAMP}
    sampled = set()
    candidates = []
    counts = dict(clear=0, oneWay=0, blockedBoth=0, unknown=0)
    for path in lanes(grid, ramps, graph(grid, basis)):
        sampled.update(ramps.intersection(path))
        a, b = path[0], path[-1]
        up, down = pair(grid, a, b), pair(grid, b, a)
        sight = {up['los'], down['los']}
        if sight == {'clear'}:
            counts['clear'] += 1
            continue
        kind = ('oneWay' if sight == {'blocked', 'clear'} else
                'blockedBoth' if sight == {'blocked'} else 'unknown')
        counts[kind] += 1
        row = {'from': a, 'to': b, 'tiles': path, 'steps': len(path) - 1, 'kind': kind,
               'uphill': up['los'], 'downhill': down['los']}
        for direction, shot in (('uphill', up), ('downhill', down)):
            if shot['los'] == 'blocked':
                row[direction + 'Blocker'] = shot['blocker']
            elif shot['los'] != 'clear':
                row[direction + 'Reason'] = shot['coverReason']
        candidates.append(row)
    candidates.sort(key=lambda r: (r['kind'] == 'unknown', r['steps'], r['kind'] != 'oneWay', r['from'], r['to']))
    return dict(basis=basis, maxSteps=MAX_STEPS, rampTiles=len(ramps), sampledRampTiles=len(sampled),
                checkedPairs=sum(counts.values()), counts=counts, candidates=candidates,
                unsampled=dict(count=len(ramps - sampled), examples=sorted(ramps - sampled)[:10]))
