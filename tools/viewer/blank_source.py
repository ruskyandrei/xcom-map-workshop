"""Build the local New map source in scratch storage, using the normal Quick Build and its checks.

EXP-170. Equip the level before taking out the multiplayer markers the squad layout is based on.
This never installs game files. new_map.py owns project validation, naming and publication.
"""
from collections import Counter
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from uuid import uuid4

import export
from package import Package
import paths
import procs
import projects
import settings
import spawns

STOCK = 'CB2_MP_Blank'
DONOR = 'URB_Bar'
VARIANT = 'BlankLayout'
LEVEL = 'TheWorld.PersistentLevel'
OFF_GRID = LEVEL + '.XComLevelActor_10'
TEAMS = ('UNIT_TYPE_MPTeamOne', 'UNIT_TYPE_MPTeamTwo')
PREFABS = {'DGN_DropShipSoldierSpawn.Prefabs.PRE_SoldierSpawns_MPOne',
           'DGN_DropShipSoldierSpawn.Prefabs.PRE_SoldierSpawns_MPTwo',
           'VEH_PickupTruckB.Prefab.PRE_PickupBFull', 'VEH_CargoVans.Prefab.PRE_USCargoVan'}


def _require(test, detail):
    if not test:
        raise projects.ProjectError(409, f'The blank starting map failed its checks. {detail}', code='blank-check')


def _project(scene, grid):
    paths.use('editor')
    import prefab_stage
    _require(scene['tileGrid']['dimensions'] == prefab_stage.OWN_GRID, 'Unexpected stock grid.')
    edits = prefab_stage.stock_overrides(scene)
    _require(len(edits) == len(prefab_stage.STOCK_PROPS), 'Unexpected stock assemblies.')
    # The extra plane sits with the alien pod outside the original play area.
    plane = next((o for o in scene['objects'] if o['actor'] == OFF_GRID), None)
    _require(plane and plane['location'][0] < scene['tileGrid']['origin'][0] - 864, 'Unexpected spare plane.')
    edits.append(dict(target=dict(package=STOCK, level='base', actor=OFF_GRID), deleted=True))
    # The stock multiplayer map must retain its own actors until Quick Build has
    # placed the six soldier markers. Crop a smaller layout only after that step.
    if any(n < own for n, own in zip(grid, prefab_stage.OWN_GRID)):
        grid = prefab_stage.OWN_GRID
    return dict(schema=projects.SCHEMA, schemaVersion=projects.SCHEMA_VERSION, id=str(uuid4()),
                name=VARIANT, revision=1, savedAt=projects.now(), mode='edit', nextSerial=1,
                source=dict(map=STOCK, package=STOCK + '.upk', sha256=scene['source']['sha256'],
                            exporterVersion=scene['exporterVersion']),
                output=dict(shipAs=VARIANT, patch='patch_' + VARIANT.lower()), overrides=edits,
                added=[], groups=[], buildings=[], missions=[dict(kind='Abduction')], stage=dict(grid=grid, ground=True))


def _historical_build(project, game, compression):
    """Worker for pre-boundary starter packages only (EXP-276). No ordinary build option changes."""
    paths.use('editor')
    import build

    class EarlierStarter(build.Build):
        def playable_border(self, path):
            # The old source predates the perimeter repair. Playable variants built from it still get the repair.
            if self.map != STOCK or self.variant != VARIANT or self.doc.get('blankBase') or not self.quick:
                raise build.BuildError('Earlier package settings require a blank starter.')
            return {}

    _require(compression in ('compact', 'standard'), 'Unknown starter compression.')
    root = project.parent
    EarlierStarter(build.BuildInputs(project, root / 'cache', root / 'out', game, None,
                                     quick=True, compact=compression == 'compact')).run()


def _build(game, recipe, root, legacy=None):
    """Run under a temporary cache and output. No editor settings, installations or other project permissions."""
    stock = settings.game_cooked(game) / (STOCK + '.upk')
    cache, output = root / 'cache', root / 'out'
    _, scene = export.export_map(stock, cache, 'map')
    _require(scene['source']['sha256'] == recipe['inputs'][STOCK], 'The stock map changed during export.')
    document = _project(scene, recipe['grid'])
    project = root / (document['id'] + '.json')
    project.write_bytes(json.dumps(document).encode('utf-8'))
    if legacy is None:
        args = [sys.executable, '-B', str(paths.TOOLS / 'editor' / 'build.py'), str(project),
                '--pinned', '--game', str(game), '--cache', str(cache), '--output', str(output), '--quick']
    else:
        args = [sys.executable, '-B', str(Path(__file__).resolve()), str(project), str(game), legacy]
    tree = procs.launch(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                        encoding='utf-8', errors='replace', creationflags=procs.CREATE_NO_WINDOW)
    try:
        log, _ = tree.proc.communicate()
    finally:
        tree.close()
    _require(tree.proc.returncode == 0, 'Quick Build failed. ' + log[-600:].strip())
    folder = output / VARIANT
    manifest = json.loads((folder / 'manifest.json').read_bytes())
    _require(not manifest.get('leftOut'), 'Quick Build left out part of the starter.')
    built = folder / settings.COOKED / (VARIANT + '.upk')
    requested = recipe['grid']
    if requested == document['stage']['grid']:
        return built
    paths.use('bake')
    import shell
    resized = shell.equip(built, root / 'resized', cooked=settings.game_cooked(game),
                          grid=requested[:2], levels=requested[2], clear=True)
    return Path(resized['shelled'])


def _trim(src, target):
    """Unlist only the known residual actors. Preserve export indices, bulk data and staged templates."""
    paths.use('bake', 'upk')
    import kismet_cut
    import native_copy
    import package_edit
    import package_grow
    p = Package(src)
    live = set(native_copy.level_actors(p)) - {0}
    prefabs = {i for i in live if p.cls(i) == 'PrefabInstance'}
    templates = {p.name(p.effective(i, 'TemplatePrefab') or 0) for i in prefabs}
    _require(len(prefabs) == 4 and templates == PREFABS, 'Unexpected stock prefabs.')
    teams = {i: p.effective(i, 'UnitType') for i in live if p.cls(i) == 'XComSpawnPoint'}
    _require(Counter(teams.values()) == {TEAMS[0]: 6, TEAMS[1]: 6, None: 6}, 'Unexpected spawn groups.')
    gone = prefabs | {i for i, team in teams.items() if team}
    for cls, n in [('PointInSpace', 2), ('XComAlienPod', 1)]:
        markers = {i for i in live if p.cls(i) == cls}
        _require(len(markers) == n, f'Unexpected {cls} count.')
        gone.update(markers)
    # A resize keeps the scenery outside the playable bounds of an edited map.
    # This fresh stage has no edits to preserve. Keep only planes owning floor cells.
    paths.use('editor')
    import prefab_stage
    grid = native_copy.level_grid(p)
    if grid['nx'] < prefab_stage.OWN_GRID[0] or grid['ny'] < prefab_stage.OWN_GRID[1]:
        import starter_lighting
        import world_grid
        floors = world_grid.decode(world_grid.container_of(p)[1])['stores'][world_grid.FLOOR_STORE]
        owners = {world_grid.floor_actor(raw) for raw, present in floors.values() if present}
        for i in live - owners:
            if p.cls(i) == 'XComLevelActor':
                component = p.own(i, 'StaticMeshComponent')
                _require(component and p.name(native_copy.static_mesh(p, component)) == starter_lighting.PLANE,
                         'Unexpected scenery outside the starter grid.')
                gone.add(i)
    grow = package_grow.Grower(str(src))
    native_copy.empty_slots(grow, p, gone)
    cuts = kismet_cut.cut_removed(grow, p)
    raw = src.parent / 'stripped.upk'
    grow.write(str(raw))
    package_edit.compress_package(str(raw), str(target))
    if not target.is_file():
        shutil.copyfile(raw, target)
    kismet_cut.verify_removed(p, Package(target), cuts)


def _verify(package, grid):
    paths.use('bake', 'upk')
    import native_copy
    import shell
    import world_grid
    p = Package(package)
    live = shell.listed(p) - {0}
    planes = ((grid[0] + 8) // 9) * ((grid[1] + 8) // 9)
    storeys = max(1, round(grid[2] / 3))
    expected = dict(DirectionalLight=1, PlayerStart=1, WorldInfo=1, XComLevelVolume=1,
                    XComCursorVolume=storeys, XComLevelActor=planes, XComSpawnPoint=6)
    actors = Counter(p.cls(i) for i in live)
    _require(actors.pop('XComRebuildWorldDataVolume', 0) and actors == expected, 'Unexpected live actors.')
    _require(not shell.needs(p), 'Missing deployment markers or cursor volumes.')
    positions = {tuple(p.effective(i, 'Location')) for i in shell.soldier_points(p)}
    _require(len(positions) == 6, 'Expected six separate soldier starts.')
    model = world_grid.decode(world_grid.container_of(p)[1])
    _require(list(model['dims']) == grid, 'The requested grid did not survive the build.')
    floors = {tile: world_grid.floor_actor(raw) for tile, (raw, present) in
              model['stores'][world_grid.FLOOR_STORE].items() if present}
    owners = {i for i in live if p.cls(i) == 'XComLevelActor'}
    _require(len(floors) == grid[0] * grid[1] and set(floors.values()) == owners
             and all(z == 0 for x, y, z in floors), 'Incomplete or overlapping ground.')
    removed = set(p.children[p.by_name[LEVEL]]) - live
    _require(not any(world_grid.forget(model, removed).values()), 'Tiles still reference removed actors.')


def generate(game, recipe, target, *, legacy=None):
    """Create and independently check the UPK before the caller publishes it."""
    with tempfile.TemporaryDirectory(prefix='new-map-') as scratch:
        src = _build(game, recipe, Path(scratch), legacy)
        basic = target if recipe['version'] == 1 else Path(scratch) / 'basic.upk'
        _trim(src, basic)
        _verify(basic, recipe['grid'])
        if basic != target:
            equip(basic, target, settings.game_cooked(game))


def equip(source, target, cooked):
    """Version 2 adds a complete landing to the verified version 1 layout."""
    paths.use('bake')
    import starter_landing
    try:
        starter_landing.equip(source, target, cooked)
    except (OSError, ValueError, KeyError, RuntimeError) as error:
        raise projects.ProjectError(409, f'The starter landing could not be prepared. {error}',
                                    code='blank-landing') from error


def intro(game, scene):
    """Carry the donor's one cinematic with its frame, just as when a project moves a zone."""
    import scene_metadata
    donor = settings.game_cooked(game) / (DONOR + '.upk')
    flight = export.intro_places(donor)
    before = scene_metadata.landing_metadata(Package(donor))
    after = scene['landings']
    _require(flight and len(flight['places']) == len(before) == len(after) == 1,
             'Expected one landing and a Skyranger flight. Check the game files.')
    old, new = spawns.frame_of(before[0]), spawns.frame_of(after[0])
    _require(old and new, 'Missing landing frame.')
    place = flight['places'][0]
    place['location'], place['rotation'] = spawns.follow(dict(old=old, new=new), place['location'], place['rotation'])
    return flight


if __name__ == '__main__':
    _historical_build(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
