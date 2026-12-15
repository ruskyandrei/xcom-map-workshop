"""Explicit area queries. Each sight tile is a reduction of the same directed pair result."""
from tile_pair import pair
from tactical_routes import facing, graph, paths, budgets


def cuts(edges, root):
    """Iterative articulation search over reciprocal links only. Long corridors need no recursion."""
    order = {root: 0}
    low = dict(order)
    parent, children, found = {}, {}, set()
    stack = [(root, iter(edges.get(root, ())))]
    while stack:
        t, neighbours = stack[-1]
        n = next(neighbours, None)
        if n is None:
            stack.pop()
            if t != root:
                p = parent[t]
                low[p] = min(low[p], low[t])
                if p != root and low[t] >= order[p]:
                    found.add(p)
            continue
        if n not in order:
            children[t] = children.get(t, 0) + 1
            parent[n] = t
            low[n] = order[n] = len(order)
            stack.append((n, iter(edges.get(n, ()))))
        elif parent.get(t) != n:
            low[t] = min(low[t], order[n])
    if children.get(root, 0) > 1:
        found.add(root)
    return found


def reachable(edges, root, blocked):
    seen, stack = {root}, [root]
    while stack:
        for n in edges.get(stack.pop(), ()):
            if n != blocked and n not in seen:
                stack.append(n)
                seen.add(n)
    return seen


def bottlenecks(grid, start, links, level, occupied, cancelled):
    edges = {t: {l['to'] for l in row if l['to'] not in occupied} for t, row in links.items() if t not in occupied}
    both = {t: {n for n in row if t in edges.get(n, ())} for t, row in edges.items()}
    reached = reachable(edges, start, None)
    stops = grid.stops & reached
    candidates = cuts(both, start)
    # Disconnected reciprocal islands may be joined by a drop or other one-way connection.
    candidates.update(t for t in reached if edges.get(t) != both.get(t))
    candidates.update(n for t in reached for n in edges.get(t, ()) if t not in both.get(n, ()))
    rows = []
    for t in sorted(candidates - {start}):
        if level is not None and t[2] != level:
            continue
        if cancelled():
            raise ValueError('Scan cancelled.')
        lost = stops - {t} - reachable(edges, start, t)
        if lost:
            rows.append(dict(tile=t, lost=len(lost), band='cut', examples=sorted(lost)[:5]))
    return dict(tiles=rows, denominator=len(stops), exhaustive=False,
                scope='Reciprocal articulation and one-way endpoints, verified on directed links.')


def scan(grid, fixed, into, kind, level, options, basis, limits, cancelled):
    occupied, metres, profile = options
    if fixed not in grid.stops or fixed in occupied:
        raise ValueError('Pick a free destination for the scan.')
    if level is not None and (type(level) is not int or not 0 <= level < grid.dims[2]):
        raise ValueError('Invalid grid level.')
    if kind not in ('visible', 'flanks', 'exposure', 'bottlenecks') or into and kind in ('exposure','bottlenecks'):
        raise ValueError('Choose a valid scan and direction.')
    result = dict(start=fixed, direction='into' if into else 'from', only=kind, level=level, basis=basis)
    if kind == 'bottlenecks':
        return dict(result, **bottlenecks(grid, fixed, graph(grid, basis), level, occupied, cancelled))
    candidates = grid.stops - {fixed} - set(occupied)
    if limits:
        reach, _ = paths(graph(grid, basis), fixed, occupied, budgets(limits)[1])
        candidates &= reach.keys()
    rows, open_tiles = [], set()
    for t in sorted(candidates):
        if level is not None and t[2] != level:
            continue
        if cancelled():
            raise ValueError('Scan cancelled.')
        a, b = (t, fixed) if into else (fixed, t)
        shot = pair(grid, a, b, occupied, metres, profile)
        clear = shot['los'] == 'clear'
        band = ('unknown' if shot['effectiveCover'] == 'unknown' else 'unseen' if not clear else
                'open' if shot['coverReason'] == 'open' else 'flanked' if shot['flank'] == 'yes' else 'protected')
        row = dict(tile=t, band=band, matches=clear if kind == 'visible' else band == 'flanked',
                   leanOnly=clear and not shot['standingVisible'], los=shot['los'], flank=shot['flank'],
                   effectiveCover=shot['effectiveCover'], firingTile=shot['firingTile'])
        if kind == 'exposure':
            covered = bool(shot['targetFaces'])
            if not covered:
                open_tiles.add(t)
            row.update(band='open' if not covered else 'protected' if facing(grid,t,fixed) else 'away',
                       seen=clear if shot['los'] != 'unknown' else None, matches=not covered or not facing(grid,t,fixed))
        rows.append(row)
    if kind == 'exposure':
        result['openPatches'] = [t for t in sorted(open_tiles)
                                 if all((t[0]+i,t[1]+j,t[2]) in open_tiles for i in range(-2,3) for j in range(-2,3))]
    return dict(result, denominator=len(rows), tiles=rows)
