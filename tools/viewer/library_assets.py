"""Read and cache pieces, content models, materials and effects under the donor lock."""
import contextlib
import hashlib
import json
import re
import struct
import tempfile
from pathlib import Path

import atomic_files
from projects import ProjectError
from library_donors import LEVEL, NAME, _missing, _open, digest_of, donor_path, part_of, share, shared_for
from library_records import describe, describe_assembly, grouped, level_assemblies


PIECE_VERSION = 19      # 8: recipe identity for each member of a piece or assembly; 9: each member's own piece flags
                        # (export 27's pieceFlags) and its meshes' collision facts; 10: those flags really written (the
                        # exporter had left them out of every prefixed export, the library's too, 19 November 2026);
                        # 11: the diagonal cover marks the piece gives in its home map (`diagonal`: mark_walls.marks);
                        # 12: each of those marks' half-cover corners (`low`); 13: its materials' programs and their
                        # textures, its painted colours, its block-compressed textures as DDS (export 43); 14: a prop's
                        # looks in its damaged and destroyed states and their meshes (export 52, prop_looks.py);
                        # 15: tags on pieces and copies for EXALT cleanup (effects version 2 for emitters); 16: its
                        # materials' programs' normal the material's own (program version 2, export 64; F-632)
                        # 17: whole trees and translucent mesh programs, including scorch masks (export 66)
                        # 18: shader programs and their textures for pieces from imported maps
                        # 19: complete meshes on pieces that keep their fragments (export 67)
# A donor's pieces folder is named by PIECE_VERSION (piece_folder), not by the exporter's version (24 November
# 2026: most exporter changes are about maps, and each had every piece read again). So raise PIECE_VERSION for any
# change to what a piece carries: its record's fields, or the meshes, materials or textures the exporter writes for it
# (export.py's version notes say so too); tests/test_piece_version.py fails when a sample piece's export changes and it
# was not raised. A file written into that folder is kept as it is from then on (Exporter's shared_folder), so a
# change to the bytes written under a name there, an effect drawing's or a material's textures and meshes too, shows
# only in a new folder: raise PIECE_VERSION with it.
# The exporter whose folders (<sha16>-v<exporter>, the naming until then) hold a piece version's records and files as
# they are: such a folder is taken as that version's where its own is not there yet, rather than read again.
ADOPTED_EXPORT = {12: 42}


EFFECTS_VERSION = 2     # a donor's effects record (effect_records)


# ---------------------------------------------------------------------------------------------------- one piece
def pieces_root(cache):
    return Path(cache) / 'library' / 'pieces'


def piece_folder(cache, path, digest):
    """A donor map file's pieces folder, by the file's digest and PIECE_VERSION: (its name, the folder), its name
    <sha16>-p<PIECE_VERSION>. Where that is not there yet, the older folder named by the exporter that holds this piece
    version (ADOPTED_EXPORT) is taken as it is (no renaming: a page may be reading from it), so what was read before
    the naming changed is not read again. Its effect records, drawings and area lights are versioned by their own
    files' names inside it."""
    folder = pieces_root(cache) / Path(path).stem
    name = '%s-p%d' % (digest[:16], PIECE_VERSION)
    if not (folder / name).is_dir() and PIECE_VERSION in ADOPTED_EXPORT:
        old = '%s-v%d' % (digest[:16], ADOPTED_EXPORT[PIECE_VERSION])
        if (folder / old).is_dir():
            name = old
    return name, folder / name


def grid_origin(p):
    """The corner of a map's tile grid, [x, y, z] (its level volume's; tiles are 96 by 96 by 64 from there), or None.
    A piece that keeps the pose rule stands in another map as it stood on its own grid."""
    try:
        import native_copy
        g = native_copy.level_grid(p)
        return [round(float(g[k]), 4) for k in ('ox', 'oy', 'oz')]
    except Exception:  # noqa: BLE001 (a map without one level volume has no grid to go by)
        return None


def pieces(cache, game, sources, imported=None):
    """Many pieces exported at once (a prefab's first use): each as piece() does it, with the install's maps listed
    once and each map opened once. Gives, for each source, None or why it could not be had."""
    return [error.message if error else None for _, error in read_pieces(cache, game, sources, imported)]


def read_pieces(cache, game, sources, imported=None):
    """Yield (record, error) for each requested source, sharing the donor packages across the batch."""
    shared = shared_for(imported)
    for source in sources:
        try:
            yield piece(cache, game, source, shared), None
        except ProjectError as error:
            yield None, error
        except (OSError, ValueError, KeyError, struct.error) as error:
            yield None, ProjectError(422, 'it could not be read (%s)' % error, code='piece-unreadable')


def donor_area_lights(cache, folder, path, digest):
    """Index verified emitters and unresolved candidates once per donor package and matcher version."""
    from area_light_bindings import MATCHER_VERSION, export_records
    from compiler import ExportMissing, find_export

    index = folder / f'area-lights-v{MATCHER_VERSION}.json'
    if index.is_file():
        try:
            data = json.loads(index.read_text(encoding='utf-8'))
            if data.get('sha256') == digest:
                return data['owners']
        except (ValueError, KeyError):
            pass
    try:
        _, scene = find_export(cache, dict(source=dict(map=path.stem, sha256=digest)))
    except ExportMissing:
        scene = {}
    if (scene.get('lightMetadata') or {}).get('areaMatcher') != MATCHER_VERSION:
        with tempfile.TemporaryDirectory(prefix='area-lights-', dir=folder) as scratch:
            _, scene = export_records(path, scratch)
        if (scene.get('lightMetadata') or {}).get('areaMatcher') != MATCHER_VERSION:
            raise ValueError(f'{path.stem}: could not match generated area lights')
    owners = {}
    for light in scene.get('lights', []):
        if light.get('role') != 'area' or light.get('layer') != 'base':
            continue
        att = light.get('emitterAttachment') or {}
        if att.get('status') == 'verified':
            owner = att['owner']
            actor = owner['target']['actor']
            info = owners.setdefault(actor, dict(lights=[], unresolved=[]))
            fields = ('actor', 'actorClass', 'location', 'rotation', 'kind', 'role', 'radius', 'falloffExponent',
                      'innerConeAngle', 'outerConeAngle', 'color', 'brightness', 'enabled')
            info['lights'].append(dict({k: light[k] for k in fields if k in light}, component=owner['component']))
        elif att.get('status') in ('ambiguous', 'unmatched'):
            for actor in {c['actor'] for c in att.get('candidates', [])}:
                info = owners.setdefault(actor, dict(lights=[], unresolved=[]))
                info['unresolved'].append(light['actor'])
    atomic_files.write_text(index, json.dumps(dict(sha256=digest, owners=owners)), temp=part_of(index))
    return owners


def piece(cache, game, source, shared=None):
    """The piece `source` ({package, level, actor}) as a template (plan 4.3): dict(version, key, grid, source, base, objects,
    meshes, materials, textures, diagnostics). `grid` is its home map's tile grid origin (grid_origin). `key` is its recipe's, the index's entry key. `base` is the URL prefix of its folder; a mesh's and a texture's `url`
    are file names in it. Written on first request, read back after. `shared`: a dict a caller reading many pieces
    keeps between them (pieces()), for the install's map list and the packages opened."""
    package, actor = str(source.get('package') or ''), str(source.get('actor') or '')
    if not NAME.fullmatch(package) or not NAME.fullmatch(actor):
        raise ProjectError(400, 'A piece is named by its map and its actor.')
    if (source.get('level') or 'base') != 'base':
        raise ProjectError(400, 'Only pieces of a map\'s own level can be taken.')
    shared = share(game, None, shared)
    path = next((p for name, _, p in shared['donors'] if name.lower() == package.lower()), None)
    if path is None:
        raise _missing(package, 'the piece comes', shared)
    digest = digest_of(path)
    generation, folder = piece_folder(cache, path, digest)
    record = folder / (actor + '.json')
    kept = kept_piece(record)
    if kept is not None:
        return kept
    # written under the donor's lock (another process, the cache job, may be writing the same files): read again once
    # it is held, as it may have been written meanwhile
    with donor_lock(cache, path.stem):
        return kept_piece(record) or _make_piece(cache, actor, shared, path, digest, generation, folder, record)


def with_core(record):
    """A piece record as the page is given it: its assembly says its core (compiler.assembly_core: a car's body and its
    glass, a door's leaf), worked out from its parts' partners as it is served, not kept in the record (the broken
    props and car parts plan, S22): the page takes an assembly's other parts with its core only while Linked pieces is
    on. (The compiler works it out the same way where its library's record names none.)"""
    whole = record.get('assembly')
    if whole and not whole.get('core'):
        import compiler
        partners = {o['actor']: o.get('partner') for o in record.get('objects') or []}
        whole['core'] = compiler.assembly_core(whole, partners.get)
    return record


PIECE_WAIT = 120.0      # seconds a piece waits for another process writing the same donor's pieces


@contextlib.contextmanager
def donor_lock(cache, package, wait=PIECE_WAIT):
    """The lock on a donor map's piece folders (<cache>/library/locks/<map>.lock, the operating system's: it holds
    across the server and the cache job's processes; review finding 48). ProjectError 409 when another holds it for
    longer than `wait` seconds."""
    from publication import FileLock
    lock = FileLock(Path(cache) / 'library' / 'locks' / ('%s.lock' % str(package).lower()))
    if not lock.acquire(wait):
        raise ProjectError(409, 'The pieces of %s are being written by another process (Cache everything); try again '
                                'in a moment.' % package, code='piece-busy')
    try:
        yield
    finally:
        lock.release()


def kept_piece(record):
    """The piece record kept at `record` when it is of this version, else None."""
    if record.is_file():
        try:
            kept = json.loads(record.read_text(encoding='utf-8'))
            if kept.get('version') == PIECE_VERSION:
                return kept
        except ValueError:
            pass
    return None


def programs(cache, shared):
    """The materials' programs a library piece's export makes (material_programs.Programs), one a process, the
    shader cache kept in the editor's cache folder (the library's cache is beside the maps' exports)."""
    import material_programs
    if 'programs' not in shared:
        # Imported pieces borrow the installed shader cache just as a full map export does.
        shared['programs'] = material_programs.Programs(Path(cache), elsewhere=shared.get('caches'))
    return shared['programs']


def _make_piece(cache, actor, shared, path, digest, generation, folder, record):
    """piece()'s export of a piece not kept yet, with its donor's lock held."""
    from export import EXPORT_VERSION, Exporter
    p = _open(shared, path)
    index = p.by_name.get(LEVEL + '.' + actor)
    if index is None:
        raise ProjectError(404, '%s has no piece called %s.' % (path.stem, actor), code='piece-missing')
    folder.mkdir(parents=True, exist_ok=True)
    exporter = Exporter(p, folder, namespace='lib-' + path.stem, programs=programs(cache, shared), shared_folder=True)
    # an assembly's part gives the whole assembly: every part's components, with the links the page and the compiler
    # keep them together by (prefab, partner, what the glass's columns break)
    try:
        found = shared.setdefault('assemblies', {})
        if str(path) not in found:
            found[str(path)] = level_assemblies(p)
        assembly = found[str(path)].get(p.name(index))
    except Exception:  # noqa: BLE001
        assembly = None
    what = describe_assembly(p, assembly) if grouped(assembly) else None
    members = [p.by_name[a] for a in assembly['members']] if what else [index]
    if what:
        from scene_metadata import fragment_breaks, prefab_members
        exporter.prefabs = prefab_members(p)
        exporter.breaks = fragment_breaks(p, members)
    else:
        what = describe(p, index) or {}
    objects = []
    for member in members:
        for c in p.children.get(member, []):
            if 'MeshComponent' not in p.cls(c):
                continue
            try:
                obj = exporter.component(member, c)
            except (ValueError, OSError, struct.error) as error:
                exporter.warn(p.name(c), error)
                continue
            if obj:
                objects.append(obj)
    if not objects:
        raise ProjectError(422, '%s in %s has nothing to draw.' % (actor, path.stem))
    from area_light_bindings import component_settings
    area = {}
    if any(component_settings(p, p.by_name[o['component']]).get('bUseEmissiveForStaticLighting') for o in objects):
        known = shared.setdefault('area_lights', {})
        if path not in known:
            known[path] = donor_area_lights(cache, folder, path, digest)
        area = {p.name(member): known[path][p.name(member)] for member in members if p.name(member) in known[path]}
    from scene_metadata import building_metadata
    floor_metadata = shared.setdefault('floor_metadata', {})
    if path not in floor_metadata:
        source_buildings = []
        listings = {}
        for building in building_metadata(p, []):
            source_buildings.append(dict(id=building['id'], floors=[dict(boxes=f['boxes']) for f in building['floors']]))
            for floor in building['floors']:
                for member in floor['members']:
                    listings.setdefault(member['actor'], []).append(dict(building=building['id'], floor=floor['index'],
                                                                        cutdownFloor=member['cutdownFloor']))
        floor_metadata[path] = source_buildings, listings
    source_buildings, listings = floor_metadata[path]
    for obj in objects:
        obj['floors'] = listings.get(obj['actor'], [])
    # Builder ground readings need the same collision as a map's own pieces.
    from collision import line_collision
    collision = {}
    for key, mesh in exporter.meshes.items():
        if mesh.get('lod'): continue     # the display tree uses its original's collision
        index = p.by_name.get(mesh['name'])
        if index and p.cls(index) == 'StaticMesh':
            try: collision[key] = line_collision(p, index)
            except (ValueError, KeyError, struct.error): pass
    recipes = {}
    if what.get('key'):
        for member in members:
            recipe = dict(key=what['key'], name=what['name'][:200])
            if len(members) > 1:
                recipe['member'] = describe(p, member)['key']
            recipes[p.name(member)] = recipe
    # the diagonal cover marks the piece (an assembly: any of its members) takes in its home map: a copy placed here
    # brings them, as a copy of this map's own piece brings its marks (diagonal cover by hand, stage M5)
    diagonal = []
    try:
        known = shared.setdefault('diagonal_marks', {})
        if str(path) not in known:
            import mark_walls      # (tools/bake is on the path: the folders above)
            known[str(path)] = mark_walls.marks(p)
        names = {p.name(m) for m in members}
        diagonal = [m for m in known[str(path)] if m['wall'] in names]
    except Exception as error:  # noqa: BLE001 (a donor the tile world can't read: the piece brings no marks)
        exporter.warn(actor, 'diagonal cover marks unavailable: %s' % error)
    from export import chooser_fields
    chooser_fields(p, objects)  # v15: the original tag of a copy, for the EXALT preview
    out = dict(version=PIECE_VERSION, exporterVersion=EXPORT_VERSION, key=what.get('key'), recipes=recipes,
               grid=grid_origin(p),
               **({'assembly': dict(family=assembly['family'], members=assembly['members'], pivot=assembly['pivot'],
                                    leaves=assembly['leaves'])} if len(members) > 1 else {}),
               source=dict(kind='map', package=path.stem, level='base', actor=actor, sha256=digest),
               base='/cache-library/%s/%s/' % (path.stem, generation), objects=objects, meshes=exporter.meshes,
               materials=exporter.materials, textures={k: v for k, v in exporter.textures.items() if v},
               diagnostics=exporter.diagnostics, collision=collision, buildings=source_buildings, areaLights=area,
               **({'diagonal': diagonal} if diagonal else {}))
    atomic_files.write_text(record, json.dumps(out) + '\n', temp=part_of(record))
    return out


# ---------------------------------------------------------------------------------------------------- content models
MODEL_VERSION = 1       # a content model's record as content_model() keeps it
# The models the game gives an actor when a battle starts, from a content package of the install, saved in no map:
# name -> (package, mesh). A radar array's (XComRadarArrayActor.PostBeginPlay sets its collision component's mesh to
# ExaltTriArray from RadarArrayResources, with no offset of its own, F-342): the EXALT view draws arrays with it
# (exalt_models.js, 8 December 2026).
CONTENT_MODELS = {'radarArray': ('RadarArrayResources_SF', 'ExaltTriArray.Meshes.ExaltTriArray')}
IDENTITY = [1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0]


def content_model(cache, game, name, shared=None):
    """The model `name` of CONTENT_MODELS as a piece's template is kept (piece()): dict(version, name, source, base,
    objects (one: the mesh at the origin, unturned, with its own materials), meshes, materials, textures, diagnostics).
    Written on first request in the pieces folder of its package, read back after."""
    if name not in CONTENT_MODELS:
        raise ProjectError(404, 'There is no model called %s.' % str(name)[:80], code='model-missing')
    package, mesh = CONTENT_MODELS[name]
    shared = share(game, None, shared)
    path = Path(shared['caches']) / (package + '.upk')
    if not path.is_file():
        raise ProjectError(404, 'The game install has no %s, which the model comes from.' % path.name, code='donor-missing')
    digest = digest_of(path)
    generation, folder = piece_folder(cache, path, digest)
    record = folder / ('model-%s.json' % name)
    kept = _kept_model(record)
    if kept is not None:
        return kept
    with donor_lock(cache, path.stem):
        return _kept_model(record) or _make_model(cache, shared, path, digest, generation, folder, record, name, mesh)


def _kept_model(record):
    try:
        kept = json.loads(record.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    from export import EXPORT_VERSION
    return kept if kept.get('version') == MODEL_VERSION and kept.get('exporterVersion') == EXPORT_VERSION else None


def _make_model(cache, shared, path, digest, generation, folder, record, name, mesh):
    """content_model()'s export of a model not kept yet, with its package's lock held."""
    from export import EXPORT_VERSION, Exporter
    p = _open(shared, path)
    index = p.by_name.get(mesh)
    if not index or p.cls(index) != 'StaticMesh':
        raise ProjectError(422, '%s has no mesh called %s.' % (path.stem, mesh), code='model-unreadable')
    folder.mkdir(parents=True, exist_ok=True)
    exporter = Exporter(p, folder, namespace='lib-' + path.stem, programs=programs(cache, shared), shared_folder=True)
    key = exporter.static_mesh(index, 'Model')
    if key is None:
        raise ProjectError(422, 'The mesh %s of %s could not be read.' % (mesh, path.stem), code='model-unreadable')
    materials = [exporter.section_material(s['material'], index) for s in exporter.meshes[key]['sections'] if s['count']]
    obj = dict(id='model-%s' % name, actor=name, component=name, mesh=key, materials=materials, location=[0.0, 0.0, 0.0],
               rotation=[0, 0, 0], scale=[1, 1, 1], matrix=list(IDENTITY),
               componentTransform=[[1.0, 0.0, 0.0, 0], [0.0, 1.0, 0.0, 0], [0.0, 0.0, 1.0, 0], [0, 0, 0, 1]],
               tint=[1, 1, 1, 1], hidden=False, environment=False)
    out = dict(version=MODEL_VERSION, exporterVersion=EXPORT_VERSION, name=name,
               source=dict(kind='content', package=path.stem, mesh=mesh, sha256=digest),
               base='/cache-library/%s/%s/' % (path.stem, generation), objects=[obj], meshes=exporter.meshes,
               materials=exporter.materials, textures={k: v for k, v in exporter.textures.items() if v},
               diagnostics=exporter.diagnostics)
    text = json.dumps(out)
    atomic_files.write_text(record, text + '\n', temp=part_of(record))
    return json.loads(text)


# ---------------------------------------------------------------------------------------------------- materials
MATERIAL_VERSION = 1    # a material's record as materials() keeps it
MATERIALS_MOST = 64     # materials asked of a map at once (web/made_shells.js asks no more: tests/twin_constants.json)
# the longest material path asked: a made shape's texts are held to the same (made_edits.SHELL_TEXT, test_library)
MATERIAL_TEXT = 400
MATERIAL_PATH = re.compile(r'[A-Za-z0-9_]+(\.[A-Za-z0-9_-]+)+')


def materials(cache, game, package, names, shared=None):
    """The materials `names` of the map `package` by their paths, as a made shape's skins name them (tools/bake/
    made_shell.py), drawn by the page as a piece's are: dict(version, source {package, sha256}, base, materials {key:
    record}, textures {key: record}, found {path: its material's key}, missing [paths the map has no material of]).
    Each is exported on first request beside the map's pieces, its textures in the same folder under the keys a piece of
    the map gives them (lib-<map>-<number>: the page keeps one of each), and kept by its path (materials-m<version>/
    <digest>.json), read back after. A map draws a skin of another map's look in its own material whether or not a
    piece of that map is placed (a prefab made only of made shapes)."""
    package = str(package or '')
    if not NAME.fullmatch(package):
        raise ProjectError(400, 'Materials are asked of a map by its name.')
    if not (isinstance(names, list) and 0 < len(names) <= MATERIALS_MOST
            and all(isinstance(n, str) and len(n) <= MATERIAL_TEXT and MATERIAL_PATH.fullmatch(n) for n in names)):
        raise ProjectError(400, "Send the materials' paths (Package.Group.Name), 1 to %d of them." % MATERIALS_MOST)
    shared = {} if shared is None else shared
    path = donor_path(game, package, shared, 'the materials come')
    digest = digest_of(path)
    generation, folder = piece_folder(cache, path, digest)
    kept_in = folder / ('materials-m%d' % MATERIAL_VERSION)

    def record_of(name):
        return kept_in / (hashlib.sha256(name.lower().encode()).hexdigest()[:16] + '.json')
    wanted = list(dict.fromkeys(names))
    kept = {n: _kept_material(record_of(n)) for n in wanted}
    if any(v is None for v in kept.values()):
        # written under the donor's lock, as a piece is (its textures' files are the pieces' too)
        with donor_lock(cache, path.stem):
            for n in wanted:
                if kept[n] is None:
                    kept[n] = _kept_material(record_of(n)) or _make_material(cache, shared, path, folder, n, record_of(n))
    out = dict(version=MATERIAL_VERSION, source=dict(package=path.stem, sha256=digest),
               base='/cache-library/%s/%s/' % (path.stem, generation), materials={}, textures={}, found={}, missing=[])
    for n in wanted:
        if kept[n]['key'] is None:
            out['missing'].append(n)
            continue
        out['found'][n] = kept[n]['key']
        out['materials'].update(kept[n]['materials'])
        out['textures'].update(kept[n]['textures'])
    return out


def _kept_material(record):
    """A material's record kept at `record` when it is of this version, else None."""
    if record.is_file():
        try:
            kept = json.loads(record.read_text(encoding='utf-8'))
            if kept.get('version') == MATERIAL_VERSION:
                return kept
        except ValueError:
            pass
    return None


def _is_material(cls):
    return cls == 'DecalMaterial' or (cls.startswith('Material') and not cls.startswith(('MaterialExpression',
                                                                                         'MaterialFunction')))


def _make_material(cache, shared, path, folder, name, record):
    """materials()'s export of one material not kept yet, with its donor's lock held: its record (key None where the
    map has no material of that path: one it only imports is not in it to read)."""
    from export import EXPORT_VERSION, Exporter
    p = _open(shared, path)
    index = p.by_name.get(name)
    if index is None:
        lower = shared.setdefault('names_lower', {})
        if str(path) not in lower:
            lower[str(path)] = {k.lower(): v for k, v in p.by_name.items()}
        index = lower[str(path)].get(name.lower())
    out = dict(version=MATERIAL_VERSION, exporterVersion=EXPORT_VERSION, name=name, key=None, materials={}, textures={})
    if index and index > 0 and _is_material(p.cls(index)):
        folder.mkdir(parents=True, exist_ok=True)
        exporter = Exporter(p, folder, namespace='lib-' + path.stem, programs=programs(cache, shared), shared_folder=True)
        try:
            key = exporter.material(index)
        except (ValueError, OSError, KeyError, struct.error) as error:
            raise ProjectError(422, 'The material %s of %s could not be read (%s).' % (name, path.stem, error),
                               code='material-unreadable')
        out.update(key=key, materials=exporter.materials, textures={k: v for k, v in exporter.textures.items() if v},
                   diagnostics=exporter.diagnostics)
    record.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(out)
    atomic_files.write_text(record, text + '\n', temp=part_of(record))
    return json.loads(text)         # (as it is read back: the same answer first and after)


# ---------------------------------------------------------------------------------------------------- effects and sounds


def effect_records(cache, game, package, shared=None):
    """A donor map's effects, ambient sounds and lens flares as export 28 describes a map's (effects_metadata.describe), kept in
    its pieces folder (<cache>/library/pieces/<donor>/<generation>/effects-v<n>.json) once read: dict(version,
    metadata, source {kind 'map', package, level, sha256}, effects, sounds, flares, systems, waves). `shared` as
    piece()'s."""
    import effects_metadata
    from package import Package
    shared = {} if shared is None else shared
    path = donor_path(game, package, shared)
    digest = digest_of(path)
    _, folder = piece_folder(cache, path, digest)
    record = folder / ('effects-v%d.json' % EFFECTS_VERSION)
    known = shared.setdefault('effects', {})
    if str(record) in known:
        return known[str(record)]
    if record.is_file():
        try:
            kept = json.loads(record.read_text(encoding='utf-8'))
            if (kept.get('version') == EFFECTS_VERSION and kept.get('metadata') == effects_metadata.METADATA_VERSION
                    and kept['source']['sha256'] == digest):
                known[str(record)] = kept
                return kept
        except (ValueError, KeyError, TypeError):
            pass
    p = _open(shared, path)
    out = dict(version=EFFECTS_VERSION, metadata=effects_metadata.METADATA_VERSION,
               source=dict(kind='map', package=path.stem, level='base', sha256=digest), **effects_metadata.describe(p))
    from export import chooser_fields
    chooser_fields(p, out['effects'])  # v2: a vapour emitter may already be tagged FogPod
    with donor_lock(cache, path.stem):
        folder.mkdir(parents=True, exist_ok=True)
        atomic_files.write_text(record, json.dumps(out) + '\n', temp=part_of(record))
    known[str(record)] = out
    return out


def effect_draw(cache, game, package, system, shared=None):
    """What the page draws a donor map's particle system from (the effects and sounds plan, Part J1; export 29's
    effects_draw): its record with `draw` on each emitter, and the textures, meshes and materials the drawing names,
    written into the donor's pieces folder as a piece's are: dict(version, system, base, meshes, materials,
    textures). Kept beside them once read (draw-v<n>-<the system's fingerprint>.json). `system` is its record as
    effect_records gives it."""
    import copy
    import effects_draw
    import effects_metadata
    from export import Exporter, compiled_textures
    from package import Package
    shared = {} if shared is None else shared
    path = donor_path(game, package, shared)
    digest = digest_of(path)
    generation, folder = piece_folder(cache, path, digest)
    record = folder / ('draw-v%d-%s.json' % (effects_draw.DRAW_VERSION, system['fingerprint']))
    if record.is_file():
        try:
            kept = json.loads(record.read_text(encoding='utf-8'))
            if kept.get('version') == effects_draw.DRAW_VERSION:
                return kept
        except ValueError:
            pass
    p = _open(shared, path)
    defaults = shared.setdefault('effect_defaults', {}).get(str(path))
    if defaults is None:
        defaults = shared['effect_defaults'][str(path)] = effects_metadata.Defaults(p)
    with donor_lock(cache, path.stem):      # its textures and meshes go into the donor's piece folder
        folder.mkdir(parents=True, exist_ok=True)
        exporter = Exporter(p, folder, namespace='lib-' + path.stem, programs=programs(cache, shared), shared_folder=True)
        drawn = copy.deepcopy(system)
        effects_draw.attach(p, defaults, {'one': drawn}, exporter, compiled_textures, effects_draw.RULES, exporter.warn)
        out = dict(version=effects_draw.DRAW_VERSION, system=drawn, base='/cache-library/%s/%s/' % (path.stem, generation),
                   meshes=exporter.meshes, materials=exporter.materials,
                   textures={k: v for k, v in exporter.textures.items() if v})
        atomic_files.write_text(record, json.dumps(out) + '\n', temp=part_of(record))
    return out


def effect(cache, game, source, shared=None):
    """One effect, ambient sound or lens flare of a donor map, `source` ({package, level, actor}), as a template for the page
    and the compiler (the effects and sounds plan, Part E): dict(version, kind, key, source {kind 'map', package,
    level, actor, sha256}, record (export 28's, as effects_metadata gives it), systems {id: its particle system},
    waves {id: each wave it reaches}). `key` is its recipe's (effects_library.recipe_key), the index's entry key.
    An effect's system comes with its draw data (effect_draw), and `draw`: dict(base, meshes, materials, textures),
    what that drawing names. A lens flare's template has its record alone (no system, no waves, no drawing)."""
    import effects_library
    package, actor = str(source.get('package') or ''), str(source.get('actor') or '')
    if not NAME.fullmatch(package) or not NAME.fullmatch(actor):
        raise ProjectError(400, 'An effect is named by its map and its actor.')
    if (source.get('level') or 'base') != 'base':
        raise ProjectError(400, 'Only the effects, sounds and lens flares of a map\'s own level can be taken.')
    records = effect_records(cache, game, package, shared)
    want = LEVEL + '.' + actor
    record = next((r for r in records['effects'] + records['sounds'] + (records.get('flares') or [])
                   if r['actor'] == want), None)
    if record is None:
        raise ProjectError(404, '%s has no effect, ambient sound or lens flare called %s.' % (records['source']['package'], actor),
                           code='effect-missing')
    systems = records.get('systems') or {}
    waves = records.get('waves') or {}
    one, draw = {}, None
    if systems.get(record.get('system')):
        one = {record['system']: systems[record['system']]}
        try:
            drawn = effect_draw(cache, game, package, systems[record['system']], shared)
            one = {record['system']: drawn['system']}
            draw = {k: drawn[k] for k in ('base', 'meshes', 'materials', 'textures')}
        except (OSError, ValueError, KeyError, IndexError, struct.error):
            pass                # its marker and its values without a likeness
    return dict(version=EFFECTS_VERSION, kind=record['kind'], key=effects_library.recipe_key(record),
                source=dict(records['source'], actor=actor), record=record, systems=one, draw=draw,
                waves={w: waves[w] for w in record.get('waves') or [] if w in waves})


def read_effects(cache, game, sources, imported=None):
    """Yield (template, error) for each requested effect or sound, the donors read once for the batch."""
    shared = shared_for(imported)
    for source in sources:
        try:
            yield effect(cache, game, source, shared), None
        except ProjectError as error:
            yield None, error
        except (OSError, ValueError, KeyError, struct.error) as error:
            yield None, ProjectError(422, 'it could not be read (%s)' % error, code='effect-unreadable')
