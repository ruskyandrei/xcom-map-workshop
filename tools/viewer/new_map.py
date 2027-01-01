"""Create a New map project or restore its reproducible local source (EXP-170).

An ordinary project, including one on the game's own blank stage, never takes this path.
The portable part is the versioned recipe. The generated package stays on this computer.
"""
import hashlib
import json
import math
from pathlib import Path
import tempfile
import time
from uuid import uuid4

import atomic_files
import blank_source
import catalogue
import export
import map_sources
import mapsini
import missions
import new_map_ground
import paths
import projects as documents
from projects import ProjectError
import publication
import settings
import spawns

INPUTS = (blank_source.STOCK, blank_source.DONOR)
NOTE = ('The starter has flat ground, one landing zone, six soldier starts and one Abduction mission. '
        'Choose Skyranger or Rope in Landing zones.')
# Keep the exact historical text for each recipe when checking ownership of a missing package.
OLD_NOTES = {
    1: ('Experimental. The starter has flat ground, six soldier starts and one Abduction mission. '
        'It has no landing intro. Deployment, enemies, campaign selection and saves are unverified.'),
    2: ('Experimental. The starter has flat ground, one landing zone, six soldier starts and one Abduction mission. '
        'Choose a Skyranger flight in Landing zones. Campaign selection and saves are unverified.'),
}
RECEIPT = '.blank-landing.sha256'


def _digest(value):
    return isinstance(value, str) and documents.SHA256.fullmatch(value)


def source_name(blankBase):
    key = json.dumps(blankBase, sort_keys=True, separators=(',', ':')).encode('ascii')
    return 'NMap_' + hashlib.sha256(key).hexdigest()[:20]


def problem(blankBase, source=None):
    """Return a user-facing problem with a project recipe or its source binding. No I/O."""
    r = blankBase
    if not isinstance(r, dict) or set(r) != {'version', 'game', 'grid', 'ground', 'mission', 'inputs'}:
        return 'New map needs the complete starting layout recipe.'
    if type(r['version']) is not int or r['version'] not in (1, 2):
        return 'This editor does not support this New map recipe version.'
    if r['game'] not in ('lwr', 'ew'):
        return 'New map needs Enemy Within or Long War Rebalance.'
    grid = r['grid']
    if not isinstance(grid, list) or len(grid) != 3 or not all(type(n) is int for n in grid):
        return 'Choose whole numbers of tiles across and deep and whole levels high.'
    paths.use('editor')
    from mission_edits import STAGE_GRID_MAX, STAGE_LEVELS_MAX
    x, y, z = grid
    if min(x, y) < 5 or max(x, y) < 8 or max(x, y) > STAGE_GRID_MAX:
        return (f'Choose 5 to {STAGE_GRID_MAX} tiles on each side. One side needs at least 8 tiles '
                'to fit the evacuation area and six soldier starts.')
    if not 3 <= z <= STAGE_LEVELS_MAX:
        return f'Choose 3 to {STAGE_LEVELS_MAX} levels. The evacuation area is 3 levels high.'
    if r['ground'] != 'flat' or r['mission'] != 'Abduction':
        return 'Start with flat ground and Abduction. Change missions after creation.'
    if (not isinstance(r['inputs'], dict) or set(r['inputs']) != set(INPUTS)
            or not all(_digest(v) for v in r['inputs'].values())):
        return 'New map needs both original package fingerprints.'
    if source is not None:
        name = source_name(r)
        if (not isinstance(source, dict) or source.get('map') != name or source.get('package') != name + '.upk'
                or not _digest(source.get('sha256'))):
            return 'This starting layout does not match the project source. Keep the original recipe and source together.'
    return None


def _check(recipe, source=None):
    why = problem(recipe, source)
    if why:
        raise ProjectError(422, why, code='blank-recipe')


def _inputs(game):
    if game is None or settings.game_kind(game) not in ('lwr', 'ew'):
        raise ProjectError(409, 'Choose an Enemy Within or Long War Rebalance install for New map.', code='blank-game')
    out = {}
    for name in INPUTS:
        try:
            out[name] = export.sha256(settings.game_cooked(game) / (name + '.upk'))
        except OSError as error:
            raise ProjectError(409, f'New map needs {name}.upk in this install. {error.strerror}',
                               code='blank-input', package=name) from error
    return out


def record(game, blankBase, *, original=False):
    """The single local source record, also available before preparing the package."""
    _check(blankBase)
    name = source_name(blankBase)
    lines = map_sources.install_records(game, blank_source.STOCK)
    if (len(lines) != 1 or mapsini.unquoted(lines[0], 'MissionType') != 'eMission_MPDeathmatch'
            or mapsini.slot_streams(lines[0])):
        raise ProjectError(409, 'The blank map needs its original multiplayer record in DefaultMaps.ini.',
                           code='blank-record')
    try:
        line = missions.added_record(lines[0], dict(kind='Abduction'))
        title = name + ' (Abduction)' + (' |0' if blankBase['game'] == 'lwr' else '')
        for key, value in [('Name', name), ('MapFamily', name), ('DisplayName', title)]:
            line = mapsini.set_field(line, key, value)
        line = mapsini.set_field(line, 'bInRotation', 'True', quoted=False).strip()
        if original and blankBase['version'] == 1:
            return line
        # Travel stops at the first empty slot. LWR's MP template includes an empty
        # StreamingMaps[0], so reuse it instead of appending the intro in slot 1.
        if mapsini.stream_slots(line) == [0] and mapsini.field(line, 'MapName') == '':
            return mapsini.set_field(line, 'MapName', export.INTRO)
        return mapsini.add_stream(line, export.INTRO)[0]
    except ValueError as error:
        raise ProjectError(409, f'The blank map record cannot be used. {error}', code='blank-record') from error


def _metadata(game, recipe, digest):
    x, y, z = recipe['grid']
    return dict(schema=map_sources.SCHEMA, schemaVersion=map_sources.SCHEMA_VERSION,
                name=source_name(recipe), label=f'Flat ground {x} × {y} × {z}', blankBase=recipe,
                licensee=64, sha256=digest, records=[record(game, recipe, original=True)],
                streams=[], landingZones=[], miniMods=[], notes=[NOTE], caches=[])


def _missing_package(folder, game, recipe, source):
    """Only restore a single missing UPK if both the saved project and intact local sidecar agree."""
    if not source:
        return False
    package = folder / source['package']
    sidecar = folder / map_sources.MAP_FILE
    if package.exists() or package.is_symlink() or sidecar.is_symlink() or folder.is_symlink():
        return False
    try:
        saved = json.loads(sidecar.read_bytes())
        expected = _metadata(game, recipe, source['sha256'])
        return saved == expected or saved == dict(expected, notes=[OLD_NOTES[recipe['version']]])
    except (OSError, ValueError):
        return False


def _entry(game, imported, recipe, source):
    """Validate provenance and the actual package. Never replace an existing but incompatible source."""
    name = source_name(recipe)
    if imported is None:
        raise ProjectError(409, 'New map needs a local folder for generated sources.', code='blank-storage')
    folder = map_sources.generated_folder(imported) / name
    parent_existed = folder.parent.is_dir()
    inside = folder.resolve().is_relative_to(Path(imported).resolve())
    # Another writer creating the lock directory mid-resolution can leave a Windows extended
    # path prefix on only one side. Check both paths again if the parent just appeared.
    if not inside and not parent_existed and folder.parent.is_dir():
        inside = folder.resolve().is_relative_to(Path(imported).resolve())
    if (not inside or folder.is_symlink()
            or (folder / map_sources.MAP_FILE).is_symlink() or (Path(imported) / name).exists()
            or (map_sources.package_of(game, None, name) or map_sources.install_records(game, name))):
        raise ProjectError(409, f'The source name {name} conflicts with another location. The existing files were kept.',
                           code='blank-conflict')
    entry = map_sources.library_entry(imported, name)
    if entry is None and (not folder.exists() or _missing_package(folder, game, recipe, source)):
        return None
    if (not entry or not entry.get('generated') or entry['folder'] != folder or entry.get('blankBase') != recipe
            or entry['records'] != [record(game, recipe, original=True)] or entry['streams'] or entry['landingZones']
            or entry['miniMods'] or entry['caches'] or entry['package'].resolve().parent != folder.resolve()
            or export.sha256(entry['package']) != entry.get('sha256')
            or (source is not None and source.get('sha256') != entry['sha256'])):
        raise ProjectError(409, f'{name} differs from the expected New map source. The existing files were kept. '
                           'Restore the matching source or move the damaged folder aside and prepare again.',
                           code='blank-conflict')
    return dict(entry, records=[record(game, recipe)]) if recipe['version'] == 1 else entry


def _fingerprint(folder):
    """Check the small export as a whole so even a missing mesh or texture triggers preparation."""
    h = hashlib.sha256()
    for path in sorted(folder.rglob('*')):
        if path.is_file() and path.name != RECEIPT:
            h.update(path.relative_to(folder).as_posix().encode('utf-8'))
            h.update(bytes.fromhex(export.sha256(path)))
    return h.hexdigest()


def prepared(cache, entry):
    """Return the verified generation for this starter. Skip older exports without a landing."""
    if not entry:
        return None
    folder = Path(cache) / entry['name']
    if not folder.resolve().is_relative_to(Path(cache).resolve()):
        raise ProjectError(409, 'The New map export is outside the cache.', code='blank-storage')
    prefix = entry['sha256'][:16] + f'-v{export.EXPORT_VERSION}-map'
    candidates = []
    for path in folder.glob(prefix + '*'):
        try:
            if (not path.is_dir() or not catalogue.GENERATION.fullmatch(path.name)
                    or path.resolve().parent != folder.resolve()):
                continue
            item = catalogue.generation(path)
            if item['id'] == entry['name'] and item['sha256'] == entry['sha256']:
                candidates.append(item)
        except (OSError, ValueError):
            continue
    if candidates:
        path = max(candidates, key=lambda c: c['priority'])['root']
        try:
            if (path / RECEIPT).read_text(encoding='ascii') == _fingerprint(path):
                return path
        except (OSError, ValueError):
            pass
    return None


def _matching(game, recipe):
    current = _inputs(game)
    if recipe['game'] != settings.game_kind(game):
        raise ProjectError(409, 'This starting layout needs the original game edition.', code='blank-game')
    for package in INPUTS:
        if current[package] != recipe['inputs'][package]:
            raise ProjectError(409, f'This project needs the original {package}.upk. The installed file changed.',
                               code='blank-input', package=package)


def requirements(game, imported, cache, blankBase, source=None):
    """Read-only dependency check, shared by creation preview and workspace transfer."""
    _check(blankBase, source)
    _matching(game, blankBase)
    try:
        record(game, blankBase)
        entry = _entry(game, imported, blankBase, source)
        ready = prepared(cache, entry) is not None
    except OSError as error:
        raise ProjectError(409, f'The New map dependencies cannot be read. {error}', code='blank-storage') from error
    return dict(ready=ready, package=bool(entry), exported=ready, map=source_name(blankBase),
                inputs=blankBase['inputs'], game=blankBase['game'], sha256=entry['sha256'] if entry else None)


def _publish(game, imported, recipe, source):
    """Try earlier internal build settings only for a saved source that differs (KB-224)."""
    name = source_name(recipe)
    parent = map_sources.generated_folder(imported)
    for attempt, legacy in enumerate((None, 'compact', 'standard'), 1):
        with tempfile.TemporaryDirectory(prefix='.new-', dir=parent) as scratch:
            stage = Path(scratch) / name
            stage.mkdir()
            package = stage / (name + '.upk')
            blank_source.generate(game, recipe, package, legacy=legacy)
            _matching(game, recipe)
            digest = export.sha256(package)
            if legacy is None:
                current_digest = digest
            if source is not None and source['sha256'] != digest:
                continue
            if _missing_package(parent / name, game, recipe, source):
                atomic_files.move_new(package, parent / name / package.name)
            else:
                meta = _metadata(game, recipe, digest)
                atomic_files.write_text(stage / map_sources.MAP_FILE, json.dumps(meta, indent=1) + '\n')
                atomic_files.move_new(stage, parent / name)
            break
    else:
        raise ProjectError(409, 'Rebuilding the starting layout gave a different package with current and earlier '
                           'settings. Restore the original package and its matching map.json from this installation.',
                           code='blank-digest', found=current_digest)
    entry = _entry(game, imported, recipe, source)
    if not entry:
        raise ProjectError(409, 'The starting layout disappeared during preparation.', code='blank-prepare')
    return dict(entry, starterBuild=dict(method='legacy-' + legacy if legacy else 'current', attempts=attempt))


def ensure(game, imported, cache, blankBase, source=None):
    """Return an imported-map compatible entry and exportPath. Regenerate missing data under a per-source lock."""
    _check(blankBase, source)
    try:
        _matching(game, blankBase)
        record(game, blankBase)
        entry = _entry(game, imported, blankBase, source)
        path = prepared(cache, entry)
        if path:
            return dict(entry, exportPath=path)
        with publication.guard(map_sources.generated_folder(imported), source_name(blankBase), wait=180):
            entry = _entry(game, imported, blankBase, source)
            if not entry:
                entry = _publish(game, imported, blankBase, source)
            path = prepared(cache, entry)
            if not path:
                with tempfile.TemporaryDirectory(prefix='new-landing-') as scratch:
                    starter = entry['package']
                    if blankBase['version'] == 1:
                        starter = Path(scratch) / starter.name
                        blank_source.equip(entry['package'], starter, settings.game_cooked(game))
                    path, scene = export.export_map(entry['package'], cache, 'map', game=game,
                                                    records=entry['records'], starter=starter)
                if (scene['source']['sha256'] != entry['sha256'] or scene['tileGrid']['dimensions'] != blankBase['grid']
                        or [m['kind'] for m in scene['missions']] != ['Abduction'] or not scene.get('intro')
                        or len(spawns.own_landings(scene)) != 1):
                    raise ProjectError(409, 'The prepared map did not match its starting layout.', code='blank-export')
                atomic_files.write_text(path / RECEIPT, _fingerprint(path))
            return dict(entry, exportPath=path)
    except (OSError, ValueError, KeyError, publication.PublishError) as error:
        raise ProjectError(409, f'The starting layout could not be prepared. {error}', code='blank-prepare') from error


def _source(name, sha):
    return dict(map=name, package=name + '.upk', sha256=sha, exporterVersion=export.EXPORT_VERSION)


def _warnings(recipe):
    """Map grid's advisories at the actual starter landing, before any files are prepared."""
    paths.use('bake', 'editor')
    from mission_edits import POD_DISTANCE, TILE, startup_advice
    advice = startup_advice(recipe['grid'])
    warnings = [advice[1]] if advice else []
    if recipe['game'] == 'lwr':
        import starter_landing
        nx, ny = recipe['grid'][:2]
        zone = starter_landing.starting_zone(dict(ox=0, oy=0, oz=0, nx=nx, ny=ny))
        soldiers = spawns.place(zone)['soldiers']
        mx, my = (sum(p[k] for p, _ in soldiers) / len(soldiers) for k in (0, 1))
        if math.hypot(max(mx, nx * TILE - mx), max(my, ny * TILE - my)) < POD_DISTANCE * TILE:
            warnings.append(f'No part of the grid is {POD_DISTANCE} tiles from the starting squad. '
                            'LWR cannot place enemy pods or Meld here. Enlarge the grid or move the landing zone.')
    return warnings


def preview(game, imported, cache, projects, request):
    """Validate the authoring choices without exporting, creating folders, saving or reserving names."""
    import map_identity
    fields = {'id', 'name', 'title', 'grid', 'ground', 'mission', 'preview', 'expectedOutput'}
    if not isinstance(request, dict) or set(request) - fields:
        raise ProjectError(400, 'Send the project name and grid using the New map options.', code='blank-request')
    if 'id' in request:
        project_id = projects.check_id(request['id'])
        try:
            projects.load(project_id)
        except ProjectError as error:
            if error.status != 404:
                raise
        else:
            raise ProjectError(409, 'A project already has this ID. Open the saved project.', code='blank-id')
    name = request.get('name')
    if not isinstance(name, str) or not name.strip() or len(name) > 120:
        raise ProjectError(422, 'A project needs a name of 1 to 120 characters.', code='blank-name')
    inputs = _inputs(game)
    recipe = dict(version=2, grid=request.get('grid', [54, 54, 12]), game=settings.game_kind(game),
                  ground=request.get('ground', 'flat'), mission=request.get('mission', 'Abduction'), inputs=inputs)
    _check(recipe)
    identity = dict(mode='independent')
    # Older clients and interrupted creations can still supply an existing mission title.
    if request.get('title') not in (None, ''):
        identity['title'] = request['title']
    if why := map_identity.problem(identity, blank=True):
        raise ProjectError(422, why, code='blank-identity')
    needs = requirements(game, imported, cache, recipe)
    base = needs['map']
    if projects.names is None:
        raise ProjectError(409, 'This editor cannot allocate map names.', code='blank-output')
    names = projects.names.preview(name, base)
    output = names['output']
    if 'expectedOutput' in request and request['expectedOutput'] != output['shipAs']:
        raise ProjectError(409, 'The output name changed. Preview New map again before creating the project.',
                           code='blank-output', proposal=output)
    if not needs['package']:
        claims, _ = projects.names.claims()
        if why := claims.taken([base]):
            raise ProjectError(409, f'The New map source name {base} is taken. {why}', code='blank-conflict')
    check = map_identity.preview([record(game, recipe)], output['shipAs'], identity, [dict(record=0)],
                                 lwr=recipe['game'] == 'lwr', blank=True, game=game)
    if not check['ok']:
        raise ProjectError(422, ' '.join(check['errors']) or 'Invalid New map identity.',
                           code='blank-identity', identityPreview=check)
    return dict(name=name, map=base, source=_source(base, needs['sha256']), output=output, grid=recipe['grid'],
                blankBase=recipe, mapIdentity=identity, requirements=needs, note=NOTE, identityPreview=check,
                reason=names.get('reason'), warnings=_warnings(recipe), preview=True)


def _register(imports, entry):
    """Publish the prepared generation in the same catalogue as a normal import, without adding it to All maps."""
    imports.listed(entry, prepared=catalogue.generation(entry['exportPath']))


def _restore(imports, game, cache, request):
    if set(request) == {'restore'}:
        doc = imports.projects.load(imports.projects.check_id(request['restore']))
        if 'blankBase' not in doc:
            # A previously imported package can have a similar name. Never infer a recipe from the name.
            return dict(map=doc['source']['map'], restored=False)
        recipe, source = doc['blankBase'], doc['source']
    else:
        if not (set(request) in ({'preview', 'blankBase', 'source'}, {'prepare', 'blankBase', 'source'})
                and (request.get('prepare') is True or request.get('preview') is True)):
            raise ProjectError(400, 'Request a preview or preparation of the original source.', code='blank-request')
        recipe, source = request['blankBase'], request['source']
    if not isinstance(source, dict):
        raise ProjectError(400, 'Supply the source of the New map project.', code='blank-source')
    _check(recipe, source)
    readonly = request.get('preview') is True
    details = {}
    if not readonly:
        started = time.monotonic()
        entry = ensure(game, imports.imported, cache, recipe, source)
        if imports.game() != game:
            raise ProjectError(409, 'The game folder changed. Prepare the project again.', code='blank-game')
        _register(imports, entry)
        details['starterBuild'] = dict(entry.get('starterBuild', dict(method='existing', attempts=0)),
                                       seconds=round(time.monotonic() - started, 3))
    needs = requirements(game, imports.imported, cache, recipe, source)
    return dict(map=needs['map'], source=source, blankBase=recipe, requirements=needs, preview=readonly, note=NOTE, **details)


def handle(imports, request):
    """POST /projects/new-map. The client must explicitly request a write."""
    if imports is None or imports.live.exports is None or imports.projects is None:
        raise ProjectError(409, 'New map needs a configured game and project library.', code='blank-unavailable')
    if not isinstance(request, dict):
        raise ProjectError(400, 'Send the New map options.', code='blank-request')
    game, cache = imports.game(), imports.live.exports.cache
    if set(request) & {'prepare', 'restore', 'blankBase', 'source'}:
        return _restore(imports, game, cache, request)
    if type(request.get('preview')) is not bool:
        raise ProjectError(400, 'Choose preview or creation explicitly.', code='blank-request')
    store = imports.projects
    plan = preview(game, imports.imported, cache, store, request)
    if request['preview']:
        return plan
    entry = ensure(game, imports.imported, cache, plan['blankBase'])
    if imports.game() != game:
        raise ProjectError(409, 'The game folder changed. Preview the New map settings again.', code='blank-game')
    _register(imports, entry)
    source = _source(plan['map'], entry['sha256'])
    project_id = request.get('id') or str(uuid4())
    _, scene = catalogue.read_scene(entry['exportPath'])
    zone = spawns.own_landings(scene)[0]['zone']
    # Use the Bar and Pier's unexplored colour in place of the multiplayer stage's black.
    # Keep this editable on creation. Restoring the shared source must leave old projects alone.
    unseen = [round(v / 255, 6) for v in (14, 18, 31, 255)]
    doc = dict(schema=documents.SCHEMA, schemaVersion=documents.SCHEMA_VERSION, id=project_id, name=plan['name'],
               mode='edit', nextSerial=1, source=source, output=plan['output'], overrides=[], added=[], groups=[],
               buildings=[], missions=[dict(record=0)], blankBase=plan['blankBase'], mapIdentity=plan['mapIdentity'],
               atmosphere=dict(postProcess=dict(XComFogOfWarColor=unseen)),
               landingZones=[dict(zone, id='start', ew=True)])
    try:
        new_map_ground.initialize(doc, scene)
    except ValueError as error:
        raise ProjectError(409, f'Cannot replace the original ground. {error}', code='blank-ground') from error
    store.save(project_id, doc, 0)
    ready = dict(plan['requirements'], package=True, exported=True, ready=True, sha256=entry['sha256'])
    return dict(plan, id=project_id, project=store.load(project_id), preview=False, source=source, requirements=ready)
