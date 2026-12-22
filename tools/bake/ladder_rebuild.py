"""Check the real rebuild order after the writer has finished all tile and volume edits.

Broad volumes can reach original ladders well beyond a change. The foot relinks the climb.
Processing the top later erases only the descent. Never widen the queue to reach a foot.
"""
import os
from pathlib import Path
import struct

import lighting_records
import native_copy
import package_grow
import tile_links
import tile_world
import world_grid


def actors(p):
    return {a for a in native_copy.level_actors(p) if a > 0 and p.cls(a) == 'XComLadder'}


def read(p, live):
    """Only climbs with both floors. An intentionally removed landing must stay removed."""
    m = tile_links.Map(p)
    predictor = tile_links.Predictor(m, tile_world.World(p, include=live.__contains__), p)

    def has(a, t, dest):
        return any(l['types'] and l['types'][0] == tile_links.LADDER and l['obj'] == a and l['to'] == dest
                   for l in m.floor[t]['links'])

    climbs = {}
    for a in sorted(live):
        matrix, height = predictor.ladder_frame(a)
        if height is None:
            continue
        _, _, top, foot = predictor.ladder_ends(matrix, height)
        if top is None or foot is None:
            continue
        top, foot = m.wrapped(top), m.wrapped(foot)
        if top in m.floor and foot in m.floor:
            climbs[a] = dict(foot=foot, top=top, stored=(has(a, foot, top), has(a, top, foot)))
    return climbs


def after(row, order):
    foot, top = row['foot'], row['top']
    if foot in order:
        return True, top not in order or order[top] < order[foot]
    up, down = row['stored']
    return up, down and top not in order


def priorities(climbs, order, original):
    """Close over stacked climbs. Advancing a shared foot can otherwise break a higher descent."""
    tops = {row['top'] for a, row in climbs.items() if a in original and row['foot'] in order
            and row['top'] in order and not after(row, order)[1]}
    while True:
        more = {r['top'] for r in climbs.values() if r['foot'] in tops and r['top'] in order} - tops
        if not more:
            return sorted(tops, key=lambda t: (-t[2], t))
        tops.update(more)


def trial(path, p, climbs, order, tops, existing):
    """Reuse a single-tile priority if already made. Accept only the exact planned permutation."""
    grow = package_grow.Grower(str(path))
    volumes = [existing[t] if t in existing else native_copy.tile_volume(grow, p, t)['export'] for t in tops]
    added = [v for v in volumes if v not in existing.values()]
    native_copy.add_to_level(grow, p, [], before_rebuild=volumes, reordering=set(volumes) - set(added))
    tmp = Path(str(path) + '.order')
    try:
        grow.write(str(tmp))
        q = lighting_records.Package(tmp)
        current = native_copy.rebuild_order(q)
        promoted = set(tops)
        rest = [t for t in order if t not in promoted]
        if (list(current) != tops + rest or world_grid.container_of(q)[1] != world_grid.container_of(p)[1]
                or len(native_copy.level_actors(q)) != len(native_copy.level_actors(p)) + len(added)
                or actors(q) != actors(p) or read(q, actors(q)) != climbs):
            return None
        for r in climbs.values():
            if any(was and not now for was, now in zip(after(r, order), after(r, current))):
                return None
            if r['top'] in tops and r['foot'] in order and not after(r, current)[1]:
                return None
        os.replace(tmp, path)
        return current, added
    finally:
        tmp.unlink(missing_ok=True)


def protect(source, path, ladders):
    """Compare by live actor identity. Leave new ladders and edits to their normal writer."""
    original = actors(source)
    if not original:
        return {}
    p = lighting_records.Package(path)
    live = actors(p)
    common = {a for a in original & live if source.name(a) == p.name(a)}
    if not common:
        return {}
    order = native_copy.rebuild_order(p)
    if not order:
        return {}
    before = native_copy.rebuild_order(source)
    working = {a for a, r in read(source, common).items() if all(after(r, before))}
    climbs = read(p, live)
    lost = {a for a in working & climbs.keys() if not after(climbs[a], order)[1]}
    if not lost:
        return {}
    tops = priorities(climbs, order, lost)
    added = []
    reason = 'priority check failed'
    if tops:
        existing = {tuple(l['top']): l['topVolume']['export'] for l in ladders}
        try:
            result = trial(path, p, climbs, order, tops, existing)
        except (ValueError, KeyError, IndexError, struct.error) as error:
            result = None
            reason = 'priority volume unavailable (%s)' % error
        if result:
            order, added = result
    rows = []
    for a, r in climbs.items():
        foot, top = r['foot'], r['top']
        up, down = after(r, order)
        row = dict(actor=p.name(a), foot=foot, top=top, footPlace=order.get(foot), topPlace=order.get(top),
                   stored=dict(zip(('up', 'down'), r['stored'])), after=dict(up=up, down=down))
        if a in lost and not down:
            row['unresolved'] = reason if foot in order else 'foot not queued'
            print('ladder %s: %s to %s, descent unresolved (%s)' % (p.name(a), top, foot, row['unresolved']))
        rows.append(row)
    return dict(added=added, queued=len(order), climbs=rows)
