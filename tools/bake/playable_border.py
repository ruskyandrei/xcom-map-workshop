"""Bake the playable border on the final grid (F-1058).

The battle clears the four edge flags on every tile it queues. Save the
gameplay records for the affected edge tiles and refit the startup volumes
to the same interior. Leave special interactions and ladder endpoints to
the game. Later scripted rebuilds are outside the base package's control.
"""
import os
import struct
import tempfile
from pathlib import Path

import border_volumes
import diagonal_keep
import ladder_rebuild
import native_copy
import package_grow
import start_tiles
import tile_links
import tile_world
import world_grid


MASK = 0x07800000


def directions(t, dims):
    x, y, _ = t
    nx, ny, _ = dims
    return ((0x00800000 if x == nx - 1 else 0) | (0x01000000 if x == 0 else 0)
            | (0x02000000 if y == ny - 1 else 0) | (0x04000000 if y == 0 else 0))


def coverage(dims, flags, order):
    """Count correct perimeters after the base level's predicted startup queue."""
    nx, ny, nz = dims
    rim = {(x, y) for x in range(nx) for y in (0, ny - 1)}
    rim.update((x, y) for x in (0, nx - 1) for y in range(ny))
    queued = sum(t[:2] in rim for t in order)
    stale = sum(1 for t, word in flags.items() if word & MASK and t[:2] not in rim and t not in order)
    layers = [sum(t not in order and flags.get(t, 0) & MASK == directions(t, dims)
                  for t in ((x, y, z) for x, y in rim)) for z in range(nz)]
    return dict(perLayer=len(rim), keptByLayer=layers, queued=queued, interior=stale)


def normalize(model):
    """Resizing retains non-bare tiles, including their old outward bits."""
    store = model['stores'][0]
    changed = 0
    for t, (raw, present) in store.items():
        if not present:
            continue
        word, = struct.unpack('<I', raw)
        target = (word & ~MASK) | directions(t, model['dims'])
        if target != word:
            store[t] = (struct.pack('<I', target), present)
            changed += 1
    return changed


def _plan(ld, edge, queue):
    """Use the startup passes for both sides of every step. Only store the edge."""
    columns = {t[:2] for t in edge}
    ring = {(x + dx, y + dy) for x, y in columns for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
    near = {t for t in queue if t[:2] in ring}
    m = start_tiles.link_map(ld, start_tiles.plan(ld, near))
    predictor = tile_links.Predictor(m, ld.world, ld.p)
    out = {}
    for t in sorted(edge):
        word = m.flag(t) & ~start_tiles.LINK_BITS
        floor = m.floor.get(t)
        if word & tile_links.FLOOR:
            floor = dict(floor, links=[link for link in predictor.tile(t)
                                       if m.flag(link['to']) & tile_links.FLOOR])
            if predictor.stand2x2(t):
                word |= tile_links.STAND2X2
            if t in predictor.drop_bits:
                word |= tile_links.DROP2
        elif floor:
            floor = dict(floor, links=[])
        out[t] = dict(static=word, floor=floor, cover=m.cov(t), location=m.coverloc.get(t))
    return out


def _runtime_columns(ld, native):
    """The offline tile passes lack streamed collision and door interaction points."""
    yield from (t[:2] for t, points in ld.interact.items() if points)
    yield from (t[:2] for t, f in ld.floors.items() if f['record']['volume'])
    for row in native.get('streamTiles', []):
        for box in (row.get('old'), row.get('new')):
            if box:
                for x in range(box[0], box[1] + 1):
                    for y in range(box[2], box[3] + 1):
                        yield x, y
    # A new door has no points in the stored data yet. Include the game's
    # 135.76-unit search around its mesh (research/native/ladder-links.md).
    import rebuild_fit
    for a in native_copy.level_actors(ld.p):
        if a <= 0 or ld.p.cls(a) != 'XComInteractiveLevelActor':
            continue
        location, rotation = native_copy.placed_pose(ld.p, a)
        if native_copy.has_mesh(ld.p, a):
            box = native_copy.piece_box(ld.p, a, location, rotation)
        else:
            box = [v for v in location for _ in range(2)]
        bounds = [v + (136 if i % 2 else -136) for i, v in enumerate(box)]
        span = rebuild_fit.centred(bounds, ld.corner, ld.dims)
        if span:
            for x in range(span[0], span[1] + 1):
                for y in range(span[2], span[3] + 1):
                    yield x, y


def _verify(path, p, protected, edge, encoded, order, climbs, native):
    q = native_copy.lighting.Package(path)
    after = native_copy.rebuild_order(q)
    # A working original ladder might have relied on the incidental order
    # of two volumes. Promote its top before checking the final reach.
    lost = {a for a, row in climbs.items() if ladder_rebuild.after(row, order)[1]
            and not ladder_rebuild.after(row, after)[1]}
    if lost:
        existing = {tuple(l['top']): l['topVolume']['export'] for l in native.get('ladders', [])}
        tops = ladder_rebuild.priorities(climbs, after, lost)
        if not tops or not ladder_rebuild.trial(path, q, climbs, after, tops, existing):
            return False
        q = native_copy.lighting.Package(path)
        after = native_copy.rebuild_order(q)
    expected = {t for t in native_copy.rebuild_order(p, queued=False) if t[:2] not in protected}
    if set(native_copy.rebuild_order(q, queued=False)) != expected or set(after) != set(order) - edge:
        raise ValueError('The boundary changed startup coverage beyond its protected columns.')
    if world_grid.container_of(q)[1] != encoded:
        raise ValueError('The boundary tile records did not read back.')
    native_copy.ladder_order(q, native.get('ladders', []))
    return True


def preserve(path, scripts, native, *, resized):
    """Apply after the last tile seed. Check the written package before replacing it."""
    path = Path(path)
    p = native_copy.lighting.Package(path)
    if not any(p.cls(i) == 'XComWorldDataContainer' for i in range(1, len(p.exports) + 1)):
        return {}
    order = native_copy.rebuild_order(p)
    _, _, dims, _ = native_copy.static_flags(p)
    rim = {t for t in order if directions(t, dims)}
    if not rim and not resized:
        return {}
    priority = {l['topVolume']['export'] for l in native.get('ladders', [])}
    priority.update((native.get('originalLadders') or {}).get('added', []))
    locked = border_volumes.fixed(p, priority)
    protected = {t[:2] for t in rim} - border_volumes.columns(p, locked)
    actors = ladder_rebuild.actors(p)
    climbs = ladder_rebuild.read(p, actors) if actors else {}
    for row in list(climbs.values()) + list(native.get('ladders', [])):
        protected.difference_update(tuple(row[k][:2]) for k in ('top', 'foot'))
    index, blob = world_grid.container_of(p)
    if protected:
        ld = diagonal_keep.Loaded(p, world=tile_world.World(p, scripts=scripts))
        protected.difference_update(_runtime_columns(ld, native))
        model = ld.model
        edge = {t for t in rim if t[:2] in protected}
        if edge:
            start_tiles._store(model, _plan(ld, edge, order))
    else:
        model, edge = world_grid.decode(blob), set()
    changed = normalize(model) if resized else 0
    report = dict(protected=len(edge), stillQueued=len(rim - edge), corrected=changed)
    if not edge and not changed:
        return report
    grow = package_grow.Grower(str(path))
    report.update(border_volumes.clip(p, grow, protected, priority))
    encoded = world_grid.encode(model)
    grow.relocate(index, encoded)
    with tempfile.TemporaryDirectory(dir=path.parent) as folder:
        tmp = Path(folder) / path.name
        grow.write(str(tmp))
        if not _verify(tmp, p, protected, edge, encoded, order, climbs, native):
            return dict(protected=0, stillQueued=len(rim), corrected=0, skipped='ladder order')
        os.replace(tmp, path)
    return report
