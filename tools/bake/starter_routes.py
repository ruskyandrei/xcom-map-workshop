"""Recover isolated starter stops before spawn selection. Only the verified, unedited
New map package identifies holes. A missing link in an authored map is not evidence.
"""
import os
from pathlib import Path

import lighting_records
import native_copy
import package_grow
import start_tiles
import starter_surface
import tile_build
import tile_links
import tile_world
import world_grid


def flat(m, t):
    f = m.floor.get(t)
    flags = m.flag(t)
    return (f and flags & tile_links.FLOOR and flags & tile_build.VALID
            and not flags & (tile_links.OCCUPIED | tile_links.RAMP)
            and not f['ramp'] and all(abs(v - up) < 1e-6 for v, up in zip(f['normal'], (0, 0, 1))))


def originals(m, grid):
    """An empty, flat starter with exactly one plane per original block."""
    if tuple(grid) != m.dims or len(m.floor) != grid[0] * grid[1]:
        return set()
    p = m.p
    planes = {}
    owners = {f['actor'] for f in m.floor.values()}
    for a in owners.intersection(native_copy.level_actors(p)):
        if a <= 0 or p.cls(a) != 'XComLevelActor':
            continue
        ci = p.effective(a, 'StaticMeshComponent')
        if not ci or p.name(native_copy.static_mesh(p, ci)) != starter_surface.PLANE:
            return set()
        key = starter_surface.block_at(p.effective(a, 'Location'))
        if key in planes:
            return set()
        planes[key] = a
    for (x, y, z), f in m.floor.items():
        if z or f['actor'] != planes.get((x // starter_surface.SIDE, y // starter_surface.SIDE)):
            return set()
    incoming = {link['to'] for f in m.floor.values() for link in f['links']}
    return {t for t, f in m.floor.items() if not f['links'] and t not in incoming and flat(m, t)}


def surviving(source, final, excluded):
    """Keep original owners and heights, including private drawing meshes on those actors."""
    if not start_tiles._same(source.corner, final.corner):
        return set()
    p, q = source.p, final.p
    live = set(native_copy.level_actors(q))
    owners = {f['actor'] for f in source.floor.values()}
    kept = {a for a in owners & live if p.name(a) == q.name(a) and p.name(a) not in excluded
            and q.cls(a) == p.cls(a) and p.effective(a, 'StaticMeshComponent') == q.effective(a, 'StaticMeshComponent')
            and p.effective(a, 'Location') == q.effective(a, 'Location')}
    return {t for t, f in source.floor.items() if f['actor'] in kept and t in final.floor
            and final.floor[t]['actor'] == f['actor'] and start_tiles._same(f['loc'], final.floor[t]['loc'])}


def steps(m, predictor, holes, eligible, protected):
    """Append ordinary steps only at a proven hole. Keep the stored prefix even on its neighbours."""
    def usable(t):
        return t in eligible and t not in protected and flat(m, t)

    targets = {t for t in holes if usable(t)}
    ring = {(x + d[0], y + d[1], z) for x, y, z in targets for d, *_ in tile_links.DIRS}
    predicted = {t: {l['to']: l for l in predictor.tile(t) if not l['types']}
                 for t in targets | ring if usable(t)}
    planned = {}
    for t, links in predicted.items():
        f = m.floor[t]
        present = {l['to'] for l in f['links']}
        add = [link for n, link in links.items() if (t in targets or n in targets)
               and n not in present and t in predicted.get(n, {})
               and abs(f['loc'][2] - m.floor[n]['loc'][2]) < start_tiles.SAME]
        if add:
            planned[t] = dict(linksOnly=True, floor=dict(f, links=f['links'] + add))
    return planned


def repair(source, path, doc, marks, scripts):
    """The Build has verified the original package digest. Only replace the staged variant."""
    base = tile_links.Map(lighting_records.Package(source))
    holes = originals(base, doc['blankBase']['grid'])
    result = dict(candidates=len(holes), rows=0, linksAdded=0, skipped=len(holes))
    if not holes:
        return result
    p = lighting_records.Package(path)
    m = tile_links.Map(p)
    start_tiles.clear_phantom_floors(m)
    excluded = {r['target']['actor'] for r in doc.get('overrides') or []
                if (r.get('target') or {}).get('level') == 'base' and r['target'].get('actor')}
    eligible = surviving(base, m, excluded)
    protected = {tuple(mark['tile']) for mark in marks}
    if not (holes & eligible - protected):
        return result
    predictor = tile_links.Predictor(m, tile_world.World(p, scripts=scripts), p)
    planned = steps(m, predictor, holes, eligible, protected)
    if planned:
        index, blob = world_grid.container_of(p)
        model = world_grid.decode(blob)
        start_tiles._store(model, planned)
        grow = package_grow.Grower(str(path))
        grow.relocate(index, world_grid.encode(model))
        tmp = Path(str(path) + '.steps')
        grow.write(str(tmp))
        os.replace(tmp, path)
        result.update(rows=len(planned), skipped=len(holes - planned.keys()),
                      linksAdded=sum(len(r['floor']['links']) - len(m.floor[t]['links']) for t, r in planned.items()))
    return result
