"""Equip a flat starter with a landing assembly.

The generated stage already has Bar's six soldier points. Reuse them in Bar's prefab map, bring
its evacuation volume, frame, player start and point, then place the complete group as one zone.
Only the derived package changes. Generation and the upgrade of an older build use the same path.
"""
from pathlib import Path
import shutil
import tempfile

import native_copy
import package_edit
import package_grow
from package import Package
import scene_metadata
import schema
import shell
import spawns
import transplant


class _LandingDonor(transplant.Donor):
    """Allow only the verified ten-member cooked landing prefab, never arbitrary prefab data."""

    def native_fields(self, index, start):
        if index != self.prefab:
            return super().native_fields(index, start)
        pairs = scene_metadata.prefab_pairs(self.p, index)
        # ArchetypeToInstanceMap followed by an empty second map. Both entries of every pair are
        # object references. Reject other layouts before letting the transplant renumber them.
        if (len(pairs) != 10 or len(self.data(index)) != start + 88
                or {actor for _, actor in pairs} != self.members
                or any(not arch or self.p.exports[actor - 1]['arch'] != arch for arch, actor in pairs)):
            raise ValueError('Unexpected landing prefab layout in the donor.')
        return [(start + 4 + 4 * n, transplant.OBJECT) for n in range(20)]


def starting_zone(grid):
    """Centre the landing across the near side. Keep the frame on a tile centre,
    two full tiles ahead of the back edge and five tiles behind the furthest soldier.
    On a shallow grid, face along +X instead of +Y."""
    nx, ny = grid['nx'], grid['ny']
    if ny < 8:
        x, y, yaw = min(6.5, nx - 5.5), ny // 2 + .5, -spawns.QUARTER
    else:
        x, y, yaw = nx // 2 + .5, min(6.5, ny - 5.5), 0
    return spawns.zone_of_frame([round(grid['ox']) + x * 96, round(grid['oy']) + y * 96,
                                 round(grid['oz'])], yaw)


def _sky(p):
    # Keep both halves of the donor's backdrop. A real dome and ambient light also let the
    # author change the sky in Map settings. The intro camera often looks above the horizon.
    live = shell.listed(p)
    light, = live.intersection(shell.actors(p, 'SkyLight'))
    domes = []
    for i in sorted(live.intersection(shell.actors(p, 'XComLevelActor'))):
        component = p.own(i, 'StaticMeshComponent')
        if component and p.name(p.effective(component, 'StaticMesh') or 0) == 'Skybox.Meshes.SkyDome':
            domes.append(i)
    if len(domes) != 2:
        raise ValueError('Expected both halves of the landing backdrop.')
    return [light, *domes]


def _stage(source, cooked, staged):
    p = Package(source)
    live = shell.listed(p)
    old, = live.intersection(shell.actors(p, 'PlayerStart'))
    points = {p.name(p.exports[i - 1]['arch']): i for i in shell.soldier_points(p)}
    if len(points) != 6 or scene_metadata.landing_metadata(p):
        raise ValueError('Expected a flat starter with six soldier starts and no landing.')
    donor = _LandingDonor(transplant.donor_file(cooked, shell.DONOR), schema.Schema(schema.build(cooked)))
    dp = donor.p
    landing, = scene_metadata.landing_metadata(dp)
    donor.prefab = dp.by_name[shell.LEVEL + '.' + landing['prefab']]
    shared, roots = {}, [donor.prefab]
    donor.members = set()
    for actor in landing['actors']:
        index = dp.by_name[actor['path']]
        donor.members.add(index)
        if actor['role'].startswith('soldier'):
            shared[index] = points[actor['archetype']]
        else:
            roots.append(index)
    if len(shared) != 6 or len(roots) != 5:
        raise ValueError('Incomplete landing in the starter donor.')
    roots.extend(_sky(dp))
    dest = transplant.Destination(source)
    result = transplant.bring(dest.g, dest, donor, roots, shared)
    native_copy.empty_slots(dest.g, p, {old})
    native_copy.add_to_level(dest.g, p, [result['mapping'][i] for i in roots])
    dest.g.write(str(staged))
    return starting_zone(native_copy.level_grid(p))


def _verify(package, zone):
    p = Package(package)
    _sky(p)
    landing, = scene_metadata.landing_metadata(p)
    actors = {a['role']: a for a in landing['actors']}
    expected = spawns.place(zone)
    spots = expected.pop('soldiers')
    expected.update({f'soldier{i + 1}': v for i, v in enumerate(spots)})
    if (set(actors) != set(expected) or len(shell.soldier_points(p)) != 6
            or len(shell.listed(p).intersection(shell.actors(p, 'PlayerStart'))) != 1):
        raise ValueError('The starter has an incomplete or duplicated deployment group.')
    for role, (location, _) in expected.items():
        if any(abs(x - y) > .1 for x, y in zip(actors[role]['location'], location)):
            raise ValueError(f'The starter landing misplaced its {role}.')


def equip(source, target, cooked):
    """Read a verified original starter and write a separate, compressed package with one landing."""
    target = Path(target)
    if target.exists():
        raise ValueError('The starter landing output already exists.')
    with tempfile.TemporaryDirectory(dir=target.parent) as folder:
        staged, raw = Path(folder) / 'assembled.upk', Path(folder) / 'placed.upk'
        zone = _stage(source, cooked, staged)
        p = Package(staged)
        group, = scene_metadata.landing_metadata(p)
        move = spawns.landing_move(group, zone)
        g = package_grow.Grower(str(staged))
        walker = native_copy.Walker(p, g)
        for actor in move['actors']:
            loc, turn = actor['new']
            native_copy.set_pose(walker, g, p, p.by_name[actor['path']], loc, turn)
        point = spawns.place(zone)['point'][0]
        native_copy.set_pose(walker, g, p, p.by_name[shell.LEVEL + '.' + group['prefab']], point)
        g.write(str(raw))
        package_edit.compress_package(str(raw), str(target))
        if not target.is_file():
            shutil.copyfile(raw, target)
        _verify(target, zone)
    return zone
