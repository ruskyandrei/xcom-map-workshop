"""Directed weighted soldier movement over an explicit choice of link records."""
from heapq import heappush, heappop
from math import inf, isfinite

from tile_flank import dot


def mobility_from_tiles(tiles):
    """Invert LWR's one-decimal Mobility display without losing the fractional part of reach."""
    if type(tiles) in (int, float) and 0 < tiles <= 66.6:
        mobility = round(tiles * 1.5)
        if mobility * 20 // 3 / 10 == tiles:
            return mobility
    raise ValueError('Use Mobility as displayed in LWR, for example 8.0, 8.6 or 9.3.')


def mobility_limits(mobility):
    """LWR first move and full dash. SetDashing truncates in metres before conversion to link costs."""
    if type(mobility) is not int or not 1 <= mobility <= 100:
        raise ValueError('Soldier mobility must be a whole number from 1 to 100.')
    dash = mobility * 12 // 5
    return [mobility * 64 / 96, dash * 64 / 96]


def budgets(values):
    if (not isinstance(values, (tuple, list)) or len(values) != 2 or
            not all(type(n) in (float, int) and 0 <= n <= 100000 and isfinite(n) for n in values)
            or values[0] > values[1]):
        raise ValueError('Give two increasing non-negative movement budgets.')
    return values


def graph(grid, basis='stored'):
    if basis == 'predicted':
        return grid.predicted()
    if basis == 'stored':
        return grid.links
    if basis == 'walking':
        pairs = {(t,l['to']) for t, row in grid.links.items() for l in row if l['action'] != 'DropDown'}
        return {t: [l for l in row if l['action'] != 'DropDown' and (l['to'],t) in pairs]
                for t, row in grid.links.items()}
    raise ValueError('Unknown graph basis.')


def paths(links, start, occupied=(), limit=inf, end=None):
    if start in occupied:
        return {}, {}
    dist, prev, todo = {start: 0.0}, {}, [(0.0, start)]
    while todo:
        cost, t = heappop(todo)
        if cost != dist[t]:
            continue
        if t == end:
            break
        for link in links.get(t, ()):
            n, total = link['to'], cost + link['cost']
            if n in occupied or total > limit or total >= dist.get(n, inf):
                continue
            prev[n] = (t, link)
            dist[n] = total
            heappush(todo, (total, n))
    return dist, prev


def leg(prev, end):
    steps = []
    while end in prev:
        t, link = prev[end]
        steps.append(dict(link, start=t))
        end = t
    steps.reverse()
    return dict(start=end, cost=sum(s['cost'] for s in steps), steps=steps)


def facing(grid, t, towards):
    delta = (towards[0] - t[0], towards[1] - t[1])
    return any(dot(f['direction'], delta) > 0 for f in grid.row(t)['faces'])


def exposure_run(grid, tiles, towards):
    longest = current = 0
    for t in tiles:
        current = 0 if t in grid.stops and facing(grid, t, towards) else current + 1
        longest = max(longest, current)
    return longest


def suggested(grid, links, start, end, dist, prev, limits, occupied):
    backwards = {}
    for t, row in links.items():
        for link in row:
            backwards.setdefault(link['to'], []).append(dict(to=t, cost=link['cost']))
    remaining, tail = paths(backwards, end, occupied, limits[1])
    choices = []
    for t in grid.stops & dist.keys() & remaining.keys():
        total = dist[t] + remaining[t]
        if t in (start, end) or dist[t] > limits[0] or total > limits[1] or not facing(grid, t, end):
            continue
        route = [start] + [s['to'] for s in leg(prev, t)['steps']]
        n = t
        while n in tail:
            n = tail[n][0]
            route.append(n)
        choices.append((total, exposure_run(grid, route, end), t))
    return min(choices)[2] if choices else None


def movement(grid, start, end=None, via=None, auto=False, basis='stored', limits=(6,14), occupied=()):
    limits = budgets(limits)
    if via is not None and auto:
        raise ValueError('Use an explicit stop or a suggested stop.')
    reply = dict(start=start, end=end, via=via, basis=basis, budgets=limits, status='ok', occupied=list(occupied))
    for name, t in [('start', start), ('destination', end), ('stop', via)]:
        if t is not None and (t not in grid.stops or t in occupied):
            return dict(reply, status='invalid-' + name, at=t, reason='occupied' if t in occupied else grid.status(t))
    links = graph(grid, basis)
    dist, prev = paths(links, start, occupied, inf if end else limits[1], None if auto else via or end)
    if end is None:
        return dict(reply, tiles=[dict(tile=t, cost=d, band=1 if d <= limits[0] else 2)
                                  for t, d in sorted(dist.items()) if t in grid.stops])
    if auto:
        via = suggested(grid, links, start, end, dist, prev, limits, occupied)
        reply.update(via=via, suggested=bool(via))
        if not via:
            reply['note'] = 'No covered stop faces the destination within both budgets. Showing the direct route.'
    legs = []
    for dest in ([via, end] if via else [end]):
        origin = via if legs else start
        if legs:
            dist, prev = paths(links, origin, occupied, end=dest)
        if dest not in dist:
            return dict(reply, status='unreachable', failedLeg=[origin, dest], exits=links.get(origin, []),
                        reason='No directed soldier path on the chosen links. Check exits and occupied tiles.')
        legs.append(leg(prev, dest))
    tiles = [start] + [s['to'] for part in legs for s in part['steps']]
    cost = sum(part['cost'] for part in legs)
    return dict(reply, legs=legs, tiles=tiles, cost=cost, withinBudget=cost <= limits[1] and
                (not via or legs[0]['cost'] <= limits[0]), longestExposed=exposure_run(grid, tiles, end))
