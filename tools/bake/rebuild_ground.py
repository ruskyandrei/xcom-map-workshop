"""Trim the startup rebuild inside solid ground on cleared maps (F-400).

The saved world data stays intact, including the bits used by later rebuilds. Only
the startup volumes change. Keep ladder priority, diagonal exclusions and every
tile outside the interior. Read the result back before accepting it.
"""
import os
from pathlib import Path
import tempfile

import rebuild_fit
import tile_links
import tile_rule


def ground_plates(made):
    """Non-breaking, top-only ground plates built with solid land collision."""
    plates = set()
    for m in made:
        item = m.get('generated') or {}
        shape = item.get('shell') or {}
        parts = shape.get('parts') or []
        if (item.get('kind') == 'shell' and shape.get('role') == 'ground'
                and (shape.get('collision') or {}).get('mode') == 'land'
                and not any(m.get(k) for k in ('staged', 'breakGroup', 'wallGroup', 'assembly', 'state'))
                and parts and all(p.get('kind') == 'plate' and p.get('faces') == ['top'] for p in parts)):
            plates.add(m['info']['actor'])
    return plates


def interior(m, plates):
    """Continuous solid columns from the bottom of the grid. Keep one layer under
    the surface and a tile along exposed edges. Never skip a route or interaction."""
    linked = {tuple(link['to']) for f in m.floor.values() for link in f['links']}
    blocked = tile_rule.OCCUPIED | tile_rule.PARTLY | tile_rule.FLOOR | tile_rule.RAMP
    solid = {t for t, f in m.floor.items()
             if f['actor'] in plates and m.flag(t) & blocked == tile_rule.OCCUPIED
             and not f['links'] and t not in linked and not m.cover.get(t) and not m.interact.get(t)}
    nx, ny, nz = m.dims
    buried = set()
    for x in range(nx):
        for y in range(ny):
            neighbours = [(i, j) for i in range(max(0, x - 1), min(nx, x + 2))
                          for j in range(max(0, y - 1), min(ny, y + 2))]
            for z in range(nz - 1):
                if (x, y, z + 1) not in solid or not all((i, j, z) in solid for i, j in neighbours):
                    break
                buried.add((x, y, z))
    return buried


def _volumes(p, priority):
    import native_copy
    return [a for a in native_copy.level_actors(p) if a > 0 and a not in priority
            and p.cls(a) == 'XComRebuildWorldDataVolume']


def _write(p, src, dst, corner, volumes, cubes):
    """Reuse existing brush actors, leaving the remaining slots empty. No new
    exports, no reordering of the level's actors and no change to ladder tops."""
    import native_copy
    import package_grow
    g = package_grow.Grower(str(src))
    walker = native_copy.Walker(p, g)
    for v, cube in zip(volumes, cubes):
        centre, radius = rebuild_fit.pose(cube, corner)
        box = native_copy.reach_box(p, p.name(v)[len(native_copy.PL):], centre, radius)
        location, scale = native_copy.volume_pose(p, v, box)
        native_copy.set_pose(walker, g, p, v, location=location, relative=scale,
                             names=('Location', 'Rotation', 'DrawScale3D'))
    unused = set(volumes[len(cubes):])
    if unused:
        native_copy.empty_slots(g, p, unused)
    g.write(str(dst))


def trim(path, plates, priority):
    """Return the measured reduction, or leave an ineligible map unchanged."""
    import native_copy
    if not plates:
        return {}
    p = native_copy.lighting.Package(Path(path))
    live = set(native_copy.level_actors(p))
    plates = {a for a in plates if a in live and p.cls(a) == 'XComLevelActor'}
    if not plates:
        return {}
    m = tile_links.Map(p)
    buried = interior(m, plates)
    if not buried:
        return {}
    reach = set(native_copy.rebuild_order(p, queued=False))
    volumes = _volumes(p, priority)
    cubes = rebuild_fit.terraces(reach, buried, m.dims)
    if not cubes or len(cubes) > len(volumes) or len(set(volumes)) != len(volumes):
        return {}
    if any(p.own(v, 'Tag') != 'XComRebuildWorldDataVolume' or any(p.own(v, 'Rotation', (0, 0, 0)))
           for v in volumes):
        return {}
    # This pass runs after the ordinary Kismet cleanup. Leave any scripted
    # volume or movable terrain in place, including when a reference is unreadable.
    import scene_metadata
    named, _, _, unread = scene_metadata.kismet_walk(p)
    if unread or (plates | set(volumes)).intersection(a for row in named.values() for a, _ in row):
        return {}
    with tempfile.TemporaryDirectory(dir=Path(path).parent) as folder:
        tmp = Path(folder) / Path(path).name
        _write(p, path, tmp, m.corner, volumes, cubes)
        q = native_copy.lighting.Package(tmp)
        after = set(native_copy.rebuild_order(q, queued=False))
        if after - reach or reach - after - buried:
            raise ValueError('the ground rebuild changed coverage outside solid terrain')
        queued = {t for t in reach if m.flag(t) & 0xfff}
        saved = len(queued - after)
        if not saved:
            return {}
        os.replace(tmp, path)
    return dict(before=len(queued), after=len(queued) - saved, skipped=saved,
                volumesBefore=len(volumes), volumesAfter=len(cubes))
