"""The library of pieces across the game's maps (private/plans/done/cross-map-assets-implementation-plan.md, X5).

Every Firaxis-cooked base map and stream the install's DefaultMaps.ini names is a donor: a piece any of them has
placed can be placed in another map (tools/bake/transplant.py brings it and what it depends on). So is each map of the
library of imported maps (map_sources.py; the import map lending plan) that lends them (lends: one of Enemy
Within's format, or of Enemy Unknown's that was converted for it): its pieces are listed, and a project's Build brings
them, as a game map's are. A map of Enemy Unknown's format is read with the base game's script packages, and a piece of
it that saves what Enemy Within's classes lack is listed as one that can't be placed (transplant.undeclared). Every function that reads a donor's file finds it in the donors list (`donors`,
kept in `shared` by the readers of many: share()), with the install's cooked folder for the game's texture caches.

  scan(game, cache)            read every donor's placed pieces and write <cache>/library/index.json
  load_index(cache)            the index, or None
  piece(cache, game, source)   one piece as a template: its scene objects, meshes, materials and textures, exported
                               into <cache>/library/pieces/<donor>/<sha16>-p<PIECE_VERSION>/ on first request
                               (piece_folder; until 24 November 2026 the folder was named by the exporter's version)
  effect(cache, game, source)  one effect, ambient sound or lens flare as a template: its export 28 record, its
                               particle system or waves (the donor's described once, effects-v<n>.json in the same folder)
  materials(cache, game, package, names)
                               a map's materials by their paths, with their textures (a made shape's skins: drawn in
                               their own materials where no piece of their map is placed), kept in the same folder
  load_state(), save_state()   the user's favourites and recently used pieces: library.json beside settings.json
  LibraryRunner                the scan as the server runs it: one at a time, with its progress

  python tools/viewer/viewer.py library scan [--cache <cache>] [--game <install>] [--imported <library>] [--jobs 6]
                                             [--only MAP ... [--merge]]
  python tools/viewer/viewer.py library piece <donor map> <actor> [--cache <cache>] [--game <install>] [--imported <library>]

The index (version 1):

  { version, exporterVersion, scannedAt, seconds, floorKinds,
    donors:  [ {package, role: base | stream, sha256, size, mtime, pieces} ],
    entries: [ {key, name, family, kind, actorClass, mesh, recipe, size: [x, y, z], hidden,
                source: {kind: 'map', package, level: 'base', actor},
                placed: {maps, count, in: [donor numbers]}, floorMaps?: [donor numbers],
                placeable, reason, cuts: [classes], closure: {objects, bytes} | null} ] }

- An entry is one recipe: a placed actor's class, archetype, tint and, per mesh component, its mesh and the
  materials it overrides, all by object path, so the same piece in two maps is one entry. `key` is the recipe's hash.
- `source` is the exemplar to bring it from: of the maps that place it, the one whose copy brings the fewest bytes
  into a map that has none of it (`closure`), the map's and the actor's names breaking ties; but a game map always
  before an imported one, so a piece the game places never depends on an imported map. An entry whose source is an
  imported map says so (`source.imported`), and so does a donor (`imported`). What the entry says of the piece that
  can differ between copies (its size, whether it is hidden, an effect's fields) is its exemplar's.
- An imported map scanned after the index was made is merged into it alone (merge_donor), and one removed is taken
  out alone (drop_donor): each imported donor's scan is kept beside the index (library/imported/<map>.json), so its
  counts can be taken out and another imported map's copy made the source again without scanning anything.
- `placeable` is the first release's scope: plain scenery (the compiler's scenery family) that is drawn in its map,
  has no partner, and whose closure the transplanter can bring. Anything else is listed with the `reason`.
- An entry is one actor, or one assembly (the compiler's: a car's body, glass and parts; a door's leaf and frame; a
  van's parts): `assembly` {family, members: how many}, `source` its pivot (the body, the leaf), `family` the
  assembly's. Its parts are not entries of their own. A van's closure counts its building and floor volumes.
- The base maps' effects (Emitter actors) and ambient sounds are entries too (the effects and sounds plan, Part E,
  stage FX4): `family` effect or sound, `kind` the panel's (effects_library.kind_of: Fire, Engines, ...), `recipe`
  effects_library's (so an effect placed the same way in two maps is one entry), no mesh or size; `system`,
  `emitters` (its emitters' kinds), `lit`, `startsOn`, `scripted` for an effect, `waves`, `seconds`, `cue`,
  `sharedCue` for a sound. One the editor can't bring (a landing's actor, one that rides on another, one that plays
  nothing) is listed `blocked` 'unavailable' with the reason. A stream's are a mission's own and are not scanned.
- The base maps' lens flares (LensFlareSource actors) are entries the same way since stage FX6b (index 10): `family`
  flare, `kind` effects_library.FLARE_KIND, `flare` its template's path and `colour` its colour; no system, no waves.
"""
import contextlib
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import threading
import time
import uuid

HERE = Path(__file__).resolve().parent
for folder in (HERE.parent / 'upk', HERE.parent / 'bake', HERE.parent / 'editor'):
    if str(folder) not in sys.path:
        sys.path.append(str(folder))

import atomic_files  # noqa: E402
import editor_log  # noqa: E402
from export_math import multiply, transform  # noqa: E402
from projects import ProjectError  # noqa: E402
from settings import game_cooked, resolve_game, settings_path  # noqa: E402

INDEX_VERSION = 11      # 2: an entry says what blocks it (`blocked`), and the family gate is the compiler's;
                        # 3: scanned with the families EXP-39 switched on, and assemblies are one entry each;
                        # 4: with cars and framed doors switched on (EXP-40 run 1); 5: and ladders (run 2);
                        # 6: an entry says how it is brought when that waits for a check (`held`);
                        # 7: vans come with their buildings, and EXP-41's two ways are switched on;
                        # 8: vans switched on (EXP-42); 9: the base maps' effects and ambient sounds (FX4: the
                        # number itself stayed 8 until FX6b); 10: the base maps' lens flares (FX6b); 11: what an
                        # effect's particles play in the game (`sounds`, `soundKind`: the fires that crackle are
                        # listed under Sounds too)
PIECE_VERSION = 15      # 8: recipe identity for each member of a piece or assembly; 9: each member's own piece flags
                        # (export 27's pieceFlags) and its meshes' collision facts; 10: those flags really written (the
                        # exporter had left them out of every prefixed export, the library's too, 19 November 2026);
                        # 11: the diagonal cover marks the piece gives in its home map (`diagonal`: mark_walls.marks);
                        # 12: each of those marks' half-cover corners (`low`); 13: its materials' programs and their
                        # textures, its painted colours, its block-compressed textures as DDS (export 43); 14: a prop's
                        # looks in its damaged and destroyed states and their meshes (export 52, prop_looks.py);
                        # 15: tags on pieces and copies for EXALT cleanup (effects version 2 for emitters)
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
# the assemblies that are one entry (compiler.assemblies' families with more than one piece)
GROUPED = ('car', 'van', 'door')
STATE_SCHEMA = 'xcom-map-workshop/library-state'
STATE_VERSION = 1
RECENT = 30
STATE_WAIT = 10.0       # seconds a save of the favourites waits for another one to finish
LEVEL = 'TheWorld.PersistentLevel'
NAME = re.compile(r'[A-Za-z_][A-Za-z0-9_-]*')
KEY = re.compile(r'[0-9a-f]{16}')
KINDS = {'XComDestructibleActor': 'Destructible', 'XComLevelActor': 'Scenery', 'StaticMeshActor': 'Scenery',
         'XComOpacityFadeLevelActor': 'Scenery',
         'XComFracLevelActor': 'Fracturing', 'XComDecoFracLevelActor': 'Fracturing',
         'XComInteractiveLevelActor': 'Door', 'KAsset': 'Physics', 'XComLadder': 'Ladder',
         'XComCollectible': 'Collectible'}
# the families a foreign piece can be of in the first release (the compiler's table names them)
# a reference cut to one of these is a link to another piece (a car's glass, a swap partner): an assembly's part
LINKED = ('XComDestructibleActor', 'XComFracLevelActor', 'XComDecoFracLevelActor', 'XComInteractiveLevelActor',
          'XComCollectible', 'XComLevelActor', 'StaticMeshActor', 'KAsset')
# properties whose cut references to other pieces leave a piece whole: the list of what it takes down with it
LOOSE_LINKS = ('AffectedChildren',)
# classes that are a map's own fixtures, not pieces
LEFT_OUT = ('XComLevelVolume', 'XComBuildingVolume', 'XComFloorVolume')
# the entries that are effects, ambient sounds and lens flares (no mesh: effect(), not piece(), reads them)
EFFECT_FAMILIES = ('effect', 'sound', 'flare')
# what an effect, sound or flare entry says of itself beside the mesh entries' fields
EFFECT_FIELDS = ('system', 'emitters', 'lit', 'startsOn', 'scripted', 'waves', 'seconds', 'cue', 'sharedCue', 'flare',
                 'colour', 'sounds', 'soundKind')
EFFECTS_VERSION = 2     # a donor's effects record (effect_records)
THUMB_LIMIT = 512 << 10
PICTURE_LIMIT = 2 << 20     # a look picker's picture (the look picker plan, P0): a PNG of up to 512 by 384
PNG = b'\x89PNG\r\n\x1a\n'


def now():
    return datetime.datetime.now().isoformat(timespec='seconds')


def sha256(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


cooked_of = game_cooked


# ---------------------------------------------------------------------------------------------------- the donors
def donors(game, imported=None):
    """[(name, role, path)] of the install's donor maps: the base maps and streams the map records the editor lists
    name (maplist.records), less what
    the editor installed there, that Firaxis cooked (licensee 64: Long War's own packages are another format's); then
    each map of the library of imported maps `imported` that lends its pieces (lends), role 'base', after the
    install's (a name the install has stays the install's)."""
    import installs
    import maplist
    # kept for the install as it stands (the maps list's text and the cooked folder's listing): a prefab's pieces ask
    # one by one, and listing opens every map
    text = installs.maps_text(game)
    try:
        with os.scandir(cooked_of(game)) as found:
            listing = tuple(sorted((e.name, e.stat().st_size, e.stat().st_mtime_ns) for e in found
                                   if e.name.lower().endswith('.upk')))
    except OSError:
        listing = ()
    library_listing = _library_listing(imported)
    key = (str(game), hashlib.sha256(text.encode('utf-8', 'replace')).hexdigest(), hash(listing), hash(library_listing))
    kept = _DONORS.get((str(game), str(imported)))
    if kept and kept[0] == key:
        return list(kept[1])
    out = _list_donors(game, text)
    taken = {name.lower() for name, _, _ in out}
    out += [(name, 'base', path) for name, path, _ in imported_donors(imported) if name.lower() not in taken]
    _DONORS[(str(game), str(imported))] = (key, out)
    return list(out)


def _library_listing(imported):
    """What the library of imported maps looks like (its folders, each map's package and map.json by size and
    time): a change makes donors() list again."""
    if imported is None:
        return ()
    out = []
    try:
        for child in sorted(Path(imported).iterdir()):
            if child.is_dir() and not child.name.startswith('.'):
                for f in (child / (child.name + '.upk'), child / 'map.json'):
                    try:
                        stat = f.stat()
                        out.append((f.name, stat.st_size, stat.st_mtime_ns))
                    except OSError:
                        out.append((f.name, None, None))
    except OSError:
        return ()
    return tuple(out)


def lends(entry):
    """Whether a map of the library of imported maps lends its pieces: a map of Enemy Within's format (licensee 64),
    or of Enemy Unknown's (59) that was converted for Enemy Within. An unconverted one would draw wrong (textures with
    an empty top mip, materials with Enemy Unknown's shader Ids): the import's check says which (map.json's
    `unconverted`, and before that field its note, map_sources.UNCONVERTED_NOTE)."""
    import map_sources
    if entry.get('licensee') == 64:
        return True
    if entry.get('licensee') != 59:
        return False
    if 'unconverted' in entry:
        return not entry['unconverted']
    return not any(str(n).startswith(map_sources.UNCONVERTED_NOTE) for n in entry.get('notes') or [])


def imported_donors(imported):
    """[(name, path, licensee)] of the maps of the library of imported maps that lend their pieces (lends), by name."""
    import map_sources
    return [(name, Path(entry['package']), entry.get('licensee')) for name, entry in map_sources.library(imported).items()
            if lends(entry)]


def shared_for(imported=None):
    """A reader's `shared` (share()) before its first piece: the library of imported maps named, the donors listed
    when a piece is first read."""
    return {} if imported is None else dict(imported=imported)


def share(game, imported=None, shared=None):
    """`shared` (a reader's of many pieces: piece(), effect(), ...) given the donors of the install and of the library
    of imported maps (`imported`, else the one shared_for named), and the install's cooked folder, where a donor of
    the library finds the game's texture caches."""
    shared = {} if shared is None else shared
    if imported is not None:
        shared.setdefault('imported', imported)
    if 'donors' not in shared:
        shared['donors'] = donors(game, shared.get('imported'))
    shared.setdefault('caches', cooked_of(game))
    return shared


def _open(shared, path):
    """The donor package `path`, opened once for the reader (`shared`), finding the game's texture caches in the
    install's cooked folder where none is beside it (a map of the library of imported maps)."""
    from package import Package
    p = shared.setdefault('packages', {}).get(str(path))
    if p is None:
        p = shared['packages'][str(path)] = Package(path, caches=shared.get('caches'))
    return p


def _missing(package, what, shared):
    return ProjectError(404, 'The map %s, which %s from, is in neither the game install nor your imported maps.'
                        % (package, what) if shared.get('imported') else
                        'The map %s, which %s from, is not in the game install.' % (package, what), code='donor-missing')


def _list_donors(game, text):
    import maplist
    import mapsini
    base, streams = set(), set()
    # the records the editor works from: the live ones, and the tutorial map's, which the file comments out
    # (maplist.SWITCHED_OFF): a map that can be opened is a map whose pieces can be taken
    for line in maplist.records(text):
        name = mapsini.field(line, 'Name')
        if name:
            base.add(name)
        streams.update(mapsini.slot_streams(line))
    files = {p.stem.lower(): p for p in cooked_of(game).glob('*.upk')}
    out = []
    for name in sorted({n.lower() for n in base | streams}):
        path = files.get(name)
        if path is None or not NAME.fullmatch(path.stem):
            continue
        with path.open('rb') as f:
            head = f.read(8)
        if len(head) == 8 and struct.unpack_from('<HH', head, 4) == (845, 64):
            out.append((path.stem, 'base' if name in {n.lower() for n in base} else 'stream', path))
    return out


class _Nowhere:
    """A destination that has nothing: a closure against it is everything a piece needs."""
    assets = {}


def recipe_key(recipe):
    return hashlib.sha256(json.dumps(recipe, sort_keys=True, separators=(',', ':')).encode()).hexdigest()[:16]


_SCHEMAS = {}


def describe(p, actor, with_box=False):
    """What the scan records of the placed actor `actor` (an export of the package `p`'s level): dict(recipe, key,
    name, size, hidden, partner), with an optional world-space box. None for actors without a mesh or the sky."""
    parts, size, hidden = [], [0.0, 0.0, 0.0], bool(p.effective(actor, 'bHidden', False))
    scale = [v * p.effective(actor, 'DrawScale', 1) for v in p.effective(actor, 'DrawScale3D', [1, 1, 1])]
    box = None
    if with_box:
        actor_matrix = transform(p.effective(actor, 'Location', [0, 0, 0]),
                                 p.effective(actor, 'Rotation', [0, 0, 0]), scale)
    for c in p.children.get(actor, []):
        if 'MeshComponent' not in p.cls(c):
            continue
        mesh = p.effective(c, 'StaticMesh', 0) or p.effective(c, 'SkeletalMesh', 0)
        if mesh <= 0 or p.cls(mesh) not in ('StaticMesh', 'FracturedStaticMesh', 'SkeletalMesh'):
            continue
        overrides = [p.name(m) for m in p.refs(p.effective(c, 'Materials'))]
        parts.append(dict(mesh=p.name(mesh), materials=overrides))
        hidden = hidden or bool(p.effective(c, 'HiddenGame', False))
        bounds = p.native(mesh).unpack('7f')        # the mesh's bounds, read inside its export
        size = [max(a, abs(2 * e * s)) for a, e, s in zip(size, bounds[3:6], scale)]
        if with_box:
            component_scale = [v * p.effective(c, 'Scale', 1) for v in p.effective(c, 'Scale3D', [1, 1, 1])]
            component_matrix = transform(p.effective(c, 'Translation', [0, 0, 0]),
                                         p.effective(c, 'Rotation', [0, 0, 0]), component_scale)
            matrix = multiply(actor_matrix, component_matrix)[:3]
            centre = [row[3] + sum(v * b for v, b in zip(row, bounds[:3])) for row in matrix]
            half = [sum(abs(v * b) for v, b in zip(row, bounds[3:6])) for row in matrix]
            lo = [c - h for c, h in zip(centre, half)]
            hi = [c + h for c, h in zip(centre, half)]
            box = lo + hi if box is None else (
                [min(v, w) for v, w in zip(box[:3], lo)] + [max(v, w) for v, w in zip(box[3:], hi)])
    if not parts or parts[0]['mesh'].startswith('Skybox.'):
        return None
    parts.sort(key=lambda part: (part['mesh'], part['materials']))
    tint = p.effective(actor, 'TintColor', None)
    recipe = dict(actorClass=p.cls(actor), archetype=p.name(p.exports[actor - 1]['arch']), parts=parts,
                  tint=[round(float(v), 4) for v in tint] if tint else None)
    return dict(recipe=recipe, key=recipe_key(recipe), name=parts[0]['mesh'].rsplit('.', 1)[-1],
                size=[round(v, 1) for v in size], hidden=hidden, partner=p.effective(actor, 'HidingPartner', 0) > 0,
                **({'box': box} if with_box else {}))


def floor_piece_actors(p):
    """Use the same saved tile ownership and flat/decorative rules as the editor's floors.js."""
    from scene_metadata import saved_floor_tiles
    container = next((i for i in range(1, len(p.exports) + 1) if p.cls(i) == 'XComWorldDataContainer'), None)
    if container is None:
        return set()
    try:
        owners = {p.by_name.get(t['actor']) for t in saved_floor_tiles(p, container)}
    except (ValueError, IndexError, struct.error):
        return set()
    flat = {}
    for actor in sorted(owners - {None}):
        try:
            info = describe(p, actor, with_box=True)
        except (ValueError, IndexError, struct.error):
            continue
        if info and not info['hidden'] and info['box'][5] - info['box'][2] <= 48:
            flat[actor] = info
    floors = set()
    for actor, info in flat.items():
        x0, y0, z0, x1, y1, z1 = info['box']
        if len(info['recipe']['parts']) != 1 or info['partner']:
            continue
        x, y = (x0 + x1) / 2, (y0 + y1) / 2
        neighbours = (piece['box'] for other, piece in flat.items() if other != actor)
        decoration = z1 - z0 <= 8 and any(
            b[0] <= x <= b[3] and b[1] <= y <= b[4] and abs(b[5] - z0) <= 12 for b in neighbours)
        if not decoration:
            floors.add(actor)
    return floors


def level_assemblies(p):
    """The assemblies of a donor's level, as the compiler finds a map's (compiler.assemblies, from what an export says
    of each piece: its prefab, its partner, what its fragment columns break, its door frame, its building), read from
    the package without exporting it: {actor path: assembly}."""
    import compiler
    from scene_metadata import building_metadata, fragment_breaks, prefab_members
    level = p.by_name.get(LEVEL)
    drawn = []
    for actor in p.children.get(level, []) if level else []:
        for c in p.children.get(actor, []):
            if 'MeshComponent' not in p.cls(c):
                continue
            mesh = p.effective(c, 'StaticMesh', 0)
            if mesh <= 0:
                mesh = p.effective(c, 'SkeletalMesh', 0)
            if mesh > 0:
                drawn.append((actor, mesh))
                break
    prefabs = prefab_members(p)
    breaks = fragment_breaks(p, [a for a, _ in drawn])
    objects, meshes = [], {}
    for actor, mesh in drawn:
        partner = p.effective(actor, 'HidingPartner', 0)
        objects.append(dict(sourcePackage=p.path.stem, layer='base', actor=p.name(actor), actorClass=p.cls(actor),
                            location=p.effective(actor, 'Location', [0, 0, 0]), prefab=prefabs.get(actor),
                            partner=p.name(partner) if partner > 0 else None,
                            breaks=[p.name(v) for v in breaks.get(actor, [])], mesh=p.name(mesh)))
        meshes[p.name(mesh)] = dict(name=p.name(mesh))
    scene = dict(objects=objects, meshes=meshes)
    scene['buildings'] = building_metadata(p, objects)
    return compiler.assemblies(scene, p.path.stem)


def grouped(assembly):
    return bool(assembly) and assembly['family'] in GROUPED and len(assembly['members']) > 1


def describe_assembly(p, assembly):
    """describe() for an assembly: its pivot's, with the recipe of every part (so two cars with other parts are two
    entries), the size of the largest. None when a part draws nothing."""
    parts = {a: describe(p, p.by_name[a]) for a in assembly['members']}
    if any(v is None for v in parts.values()):
        return None
    head = parts[assembly['pivot']]
    recipe = dict(head['recipe'], assembly=assembly['family'],
                  members=sorted((parts[a]['recipe'] for a in assembly['members'] if a != assembly['pivot']),
                                 key=lambda r: json.dumps(r, sort_keys=True)))
    return dict(recipe=recipe, key=recipe_key(recipe), name=head['name'],
                size=[max(v['size'][k] for v in parts.values()) for k in range(3)],
                hidden=head['hidden'], partner=False)


def cut_links(p, plan):
    """The properties that hold a piece's cut references to other pieces (LINKED classes), by name: what reason_of
    judges a linked piece by. '?' for one that isn't found among the object's properties."""
    names = set()
    for by, ref in plan.cut:
        if p.cls(ref) not in LINKED or not by:
            continue
        found, raw = None, struct.pack('<i', ref)
        try:
            for (name, _), prop in p.properties(by)[0].items():
                value = prop.get('value')
                if value == ref or (isinstance(value, (bytes, bytearray)) and len(value) % 4 == 0
                                    and any(value[k:k + 4] == raw for k in range(4, len(value), 4))):
                    found = name
                    break
        except Exception:  # noqa: BLE001
            pass
        names.add(found or '?')
    return sorted(names)


def scan_donor(job):
    """One donor's placed pieces: dict(package, role, sha256, size, mtime, pieces [dict(actor, key, recipe, name,
    actorClass, size, hidden, partner, closure, refused, cuts)]) or dict(package, error). `job`: (name, role, path,
    the folder of the script packages it is read with (default: its own), the folder of Enemy Within's where it is of
    Enemy Unknown's cook (a closure that saves what those classes lack is refused: transplant.undeclared))."""
    name, role, path = job[:3]
    path = Path(path)
    try:
        import schema as schema_module
        import transplant

        def schema_of(folder):
            if folder not in _SCHEMAS:
                _SCHEMAS[folder] = schema_module.Schema(schema_module.build(Path(folder)))
            return _SCHEMAS[folder]
        # (the script packages the schema is read from: the donor's own folder, or for a map of the library of
        # imported maps the install's cooked folder, the base game's for one of Enemy Unknown's format)
        donor = transplant.Donor(path, schema_of(str(job[3]) if len(job) > 3 and job[3] else str(path.parent)))
        within = schema_of(str(job[4])) if len(job) > 4 and job[4] else None

        def close(roots, **options):
            plan = transplant.closure(donor, roots, _Nowhere, **options)
            lacking = transplant.undeclared(donor, plan.bring, within) if within is not None else []
            if lacking:
                raise transplant.Refused(transplant.UNDECLARED + ', '.join(lacking))
            return plan
        p = donor.p
        stat = path.stat()
        pieces, closures = [], {}
        floor_actors = floor_piece_actors(p)
        try:
            assemblies = level_assemblies(p)
        except Exception:  # noqa: BLE001 (a map whose links can't be read lists its pieces one by one)
            assemblies = {}
        for actor in p.children.get(donor.level, []) if donor.level else []:
            cls = p.cls(actor)
            if cls in LEFT_OUT:
                continue
            assembly = assemblies.get(p.name(actor))
            what = describe_assembly(p, assembly) if grouped(assembly) else None
            if what is not None:
                if p.name(actor) != assembly['pivot']:
                    continue                    # a part: its assembly is the entry
                roots = [p.by_name[a] for a in assembly['members']]
                what['assembly'] = dict(family=assembly['family'], members=len(roots))
                if assembly['family'] == 'van':     # with its building and floor volumes
                    roots = roots + transplant.van_volumes(p, roots)
            else:
                what, roots = describe(p, actor), [actor]
            if what is None:
                continue
            key = what['key']
            if key not in closures:
                try:
                    plan = close(roots)
                    closures[key] = dict(objects=len(plan.bring),
                                         bytes=sum(p.exports[i - 1]['size'] for i in plan.bring),
                                         cuts=sorted({p.cls(ref) for _, ref in plan.cut}), refused=None,
                                         links=cut_links(p, plan), shelled=False)
                    if plan.shelled:
                        # held for the check only where the whole Prefab could not come (a brush under it): the
                        # pieces that came with theirs before EXP-41 stay as they were for the user
                        try:
                            transplant.closure(donor, roots, _Nowhere, shells=False)
                        except (transplant.Refused, ValueError):
                            closures[key]['shelled'] = True
                except transplant.Refused as error:
                    closures[key] = dict(objects=None, bytes=None, cuts=[], refused=str(error))
                except ValueError as error:
                    closures[key] = dict(objects=None, bytes=None, cuts=[], refused='could not be read: %s' % error)
            closures[key].setdefault('links', [])
            closures[key].setdefault('shelled', False)
            found = closures[key]
            pieces.append(dict(what, actor=p.exports[actor - 1]['name'], actorClass=cls,
                               floor=actor in floor_actors and not what.get('assembly'),
                               closure=None if found['objects'] is None else dict(objects=found['objects'],
                                                                                 bytes=found['bytes']),
                               refused=found['refused'], cuts=found['cuts'], links=found['links'],
                               shelled=found['shelled']))
        # a stream's effects are a mission's own (plan Part E): the base maps' only
        effects = scan_effects(donor, close) if role == 'base' else []
        return dict(package=name, role=role, sha256=sha256(path), size=stat.st_size, mtime=int(stat.st_mtime),
                    pieces=pieces, effects=effects)
    except Exception as error:  # noqa: BLE001 (one unreadable donor must not stop the scan)
        return dict(package=name, role=role, error='%s: %s' % (type(error).__name__, error))


def scan_effects(donor, close=None):
    """A base donor's effects, ambient sounds and lens flares as library pieces (effects_library.py; the effects and
    sounds plan, Part E; flares since FX6b): [dict(kind, actor, key, recipe, name, actorClass, group, system, emitters,
    lit, startsOn, scripted, waves, seconds, cue, sharedCue, sounds, soundKind, flare, colour, closure, refused, cuts,
    reason)]. `sounds`, `soundKind`: what an effect's particles play in the game and the sound kind that lists it
    too (effects_library.effect_sounds, sound_kind). `reason`: why one can't be brought
    (effects_library.blocked), with no closure worked out for it; `closure` what one copy brings into a map that has
    none of it, worked out once per recipe (by `close`(roots), scan_donor's, else transplant.closure)."""
    import effects_library
    import effects_metadata
    import transplant
    close = close or (lambda roots: transplant.closure(donor, roots, _Nowhere))
    p = donor.p
    described = effects_metadata.describe(p)
    systems, waves = described['systems'], described['waves']
    out, closures = [], {}
    for record in described['effects'] + described['sounds'] + described['flares']:
        actor = p.by_name.get(record['actor'])
        if actor is None:
            continue
        key = effects_library.recipe_key(record)
        reason = effects_library.blocked(record)
        if reason is None and key not in closures:
            try:
                plan = close([actor])
                closures[key] = dict(closure=dict(objects=len(plan.bring),
                                                  bytes=sum(p.exports[i - 1]['size'] for i in plan.bring)),
                                     cuts=sorted({p.cls(ref) for _, ref in plan.cut}), refused=None)
            except transplant.Refused as error:
                closures[key] = dict(closure=None, cuts=[], refused=str(error))
            except ValueError as error:
                closures[key] = dict(closure=None, cuts=[], refused='could not be read: %s' % error)
        found = closures.get(key) if reason is None else None
        system = systems.get(record.get('system') or '') or {}
        heard = [waves[w] for w in record.get('waves') or [] if w in waves]
        cue = record.get('cue') or {}
        sounds = effects_library.effect_sounds(system) if record['kind'] == 'effect' else []
        out.append(dict(kind=record['kind'], actor=p.exports[actor - 1]['name'], key=key,
                        recipe=effects_library.recipe(record), name=effects_library.name_of(record),
                        actorClass=record['actorClass'],
                        group=effects_library.kind_of(record['kind'], effects_library.kind_path(record)),
                        system=record.get('template') if record['kind'] == 'effect' else None,
                        flare=record.get('template') if record['kind'] == 'flare' else None,
                        colour=record.get('colour') if record['kind'] == 'flare' else None,
                        emitters=sorted({e['kind'] for e in system.get('emitters') or [] if e.get('kind')}),
                        lit=bool(record.get('lit')), startsOn=record.get('startsOn'),
                        scripted=bool(record.get('referencedBy')), waves=[w['path'] for w in heard],
                        seconds=max((w['seconds'] or 0 for w in heard), default=None) if heard else None,
                        cue=cue.get('path'), sharedCue=bool(cue) and not cue.get('private'),
                        sounds=sounds, soundKind=effects_library.sound_kind(sounds),
                        **(found or dict(closure=None, cuts=[], refused=None)), reason=reason))
    return out


def effect_reason(piece, families, placeable=None):
    """reason_of for an effect, sound or lens flare: 'unavailable' (the editor can't bring it: its own map's data says why),
    'closure' (something it needs can't be brought, or it names something of its map that doesn't come with it) or
    'family' (the compiler's gate, FOREIGN_FAMILIES or `placeable`, which an experiment's build lifts)."""
    if placeable is None:
        import compiler
        placeable = compiler.FOREIGN_FAMILIES
    if piece.get('reason'):
        return 'unavailable', 'It can\'t be brought into another map: %s.' % piece['reason']
    if lacking(piece):
        return 'closure', lacking(piece)
    if piece.get('refused'):
        m = (re.search(r': an? ([A-Za-z0-9_]+) has \d+ bytes of native data', piece['refused'])
             or re.search(r'\(([A-Za-z0-9_]+)\)', piece['refused']))
        return 'closure', ('It needs %s, which can\'t be brought into another map yet.'
                           % ('an object of class ' + m.group(1) if m else 'an object'))
    if piece.get('cuts'):
        return 'closure', ('It names %s of its own map, which doesn\'t come with it.'
                           % ' and '.join(piece['cuts']))
    family = piece['kind']
    if family not in placeable or not families.get(family, {}).get('builds'):
        what = families.get(family, {}).get('what') or 'a kind with no build recipe'
        return 'family', 'It is %s: these come from other maps with a later step.' % what
    return None, None


def reason_of(piece, family, families, placeable=None):
    """Why a piece can't be placed in another map yet: (what blocks it, the sentence), or (None, None). What blocks
    it is 'assembly' (it is linked to other pieces), 'hidden', 'closure' (something it needs can't be brought), or
    'family': nothing but the compiler's gate (FOREIGN_FAMILIES, or FOREIGN_ASSEMBLIES for an assembly; `placeable`
    in its place), which an experiment's build can lift."""
    whole = piece.get('assembly')
    if placeable is None:
        import compiler
        placeable = compiler.FOREIGN_ASSEMBLIES if whole else compiler.FOREIGN_FAMILIES
    # (a fracturing piece's cut references are its columns' lists of the pieces beside it, which the Build drops and
    # rebuilds for where the copy stands: no assembly; a whole assembly's are its glass's lists of its neighbours)
    # (a prop's list of the pieces it takes down with it, AffectedChildren, is emptied: it stands and breaks alone)
    loose = bool(piece.get('links')) and set(piece['links']) <= set(LOOSE_LINKS)
    if not whole and (piece['partner'] or (family != 'fracturing' and not loose and set(piece['cuts']) & set(LINKED))):
        return 'assembly', ('It is linked to other pieces (a car\'s body and its glass, a prop and what it turns '
                            'into): assemblies from other maps come with a later step.')
    if piece['hidden']:
        return 'hidden', 'It is hidden in its own map (a helper, not something to see).'
    if lacking(piece):
        return 'closure', lacking(piece)
    if piece['refused']:
        m = (re.search(r': an? ([A-Za-z0-9_]+) has \d+ bytes of native data', piece['refused'])
             or re.search(r'\(([A-Za-z0-9_]+)\)', piece['refused']))
        return 'closure', ('It needs %s, which can\'t be brought into another map yet.'
                           % ('an object of class ' + m.group(1) if m else 'an object'))
    if family not in placeable or not families.get(family, {}).get('builds'):
        what = families.get(family, {}).get('what') or 'a piece of a kind with no build recipe'
        return 'family', 'It is %s: pieces of this kind from other maps come with a later step.' % what
    import compiler
    if set(held_by(piece, family)) & set(compiler.FOREIGN_UNCHECKED):
        return 'check', 'Brought as any other piece.'
    return None, None


def lacking(piece):
    """The reason for a piece of a map of Enemy Unknown's format that saves what Enemy Within's classes lack
    (scan_donor's refusal, transplant.undeclared), or None."""
    import transplant
    refused = piece.get('refused') or ''
    if not refused.startswith(transplant.UNDECLARED):
        return None
    return ('It saves what Enemy Within\'s classes lack (%s): it can\'t be brought into another map.'
            % refused[len(transplant.UNDECLARED):])


def held_by(piece, family='', whole=None):
    """The ways a piece is brought that the compiler may hold for a game check (compiler.FOREIGN_UNCHECKED): 'links'
    (its list of other pieces is emptied), 'prefab' (its Prefab comes as a shell)."""
    out = []
    if not piece.get('assembly') and family != 'fracturing' and set(piece['cuts']) & set(LINKED) and piece.get('links'):
        out.append('links')
    if piece.get('shelled'):
        out.append('prefab')
    return out


def build_index(results, seconds=None):
    """The index from scan_donor's results."""
    import compiler
    from export import EXPORT_VERSION
    listed, failed, entries = [], [], {}
    for r in sorted(results, key=lambda r: r['package'].lower()):
        if 'error' in r:
            failed.append(dict(package=r['package'], role=r['role'], error=r['error'],
                               **({'imported': True} if r.get('imported') else {})))
            continue
        number = len(listed)
        listed.append(_listed(r))
        # each piece, effect, sound and flare (scan_effects): one entry per recipe
        for piece, family, blocked, reason, is_effect in _rows(r):
            e = entries.setdefault(piece['key'], dict(count=0, donors=set(), floorMaps=set(), best=None))
            e['count'] += 1
            e['donors'].add(number)
            if piece.get('floor') and not is_effect:
                e['floorMaps'].add(number)
            # the exemplar (_rank): a game map's before an imported map's, then a placeable one before any other (then
            # one only the family gate holds back), then the fewest bytes brought, then by name
            rank = _rank(r, piece, blocked)
            if e['best'] is None or rank < e['best'][0]:
                e['best'] = (rank, r['package'], piece, family, reason, blocked, is_effect)
    out = []
    for e in entries.values():
        rank, package, piece, family, reason, blocked, is_effect = e['best']
        where, floor_maps = sorted(e['donors']), sorted(e['floorMaps'])
        out.append(dict(_described(piece, family, is_effect), placed={'maps': len(where), 'count': e['count'], 'in': where},
                        **({'floorMaps': floor_maps} if floor_maps else {}),
                        **_sourced(family, package, piece, reason, blocked, rank[0])))
    out.sort(key=lambda e: (e['name'].lower(), e['key']))
    return dict(version=INDEX_VERSION, exporterVersion=EXPORT_VERSION, scannedAt=now(), seconds=seconds, floorKinds=1,
                donors=listed, failed=failed, entries=out)


def _listed(r):
    """A scanned donor as the index lists it."""
    return dict(package=r['package'], role=r['role'], sha256=r['sha256'], size=r['size'], mtime=r['mtime'],
                pieces=len(r['pieces']), effects=len(r.get('effects') or []), **({'imported': True} if r.get('imported') else {}))


def _rank(r, piece, blocked):
    """A copy's rank as its entry's exemplar (the lowest wins): a game map's before an imported map's, a placeable
    one before any other (then one only the family gate holds back), the fewest bytes brought, then by name."""
    closure = piece['closure']
    return (bool(r.get('imported')), (None, 'family').index(blocked) if blocked in (None, 'family') else 2,
            closure['bytes'] if closure else 1 << 62, r['package'].lower(), piece['actor'])


def _described(piece, family, is_effect):
    """An entry's fields that describe its recipe, from its exemplar `piece` (its size and whether it is hidden, an
    effect's fields, are the exemplar copy's)."""
    if is_effect:
        return dict(key=piece['key'], name=piece['name'], family=piece['kind'], kind=piece['group'],
                    actorClass=piece['actorClass'], recipe=piece['recipe'], **{k: piece.get(k) for k in EFFECT_FIELDS})
    whole = piece.get('assembly')
    return dict(key=piece['key'], name=piece['name'], family=family,
                kind={'car': 'Car', 'van': 'Van', 'door': 'Door'}[family] if whole
                else KINDS.get(piece['actorClass'], 'Other'), **({'assembly': whole} if whole else {}),
                actorClass=piece['actorClass'], mesh=piece['recipe']['parts'][0]['mesh'], recipe=piece['recipe'],
                size=piece['size'], hidden=piece['hidden'])


def _sourced(family, package, piece, reason, blocked, imported):
    """An entry's fields that come from its exemplar `piece` of the map `package`."""
    held = held_by(piece, family)
    return dict(source=dict(kind='map', package=package, level='base', actor=piece['actor'],
                            **({'imported': True} if imported else {})),
                placeable=reason is None, reason=reason, blocked=blocked, cuts=piece['cuts'],
                **({'held': held} if held else {}), closure=piece['closure'])


def _entry_rank(entry):
    """The rank (_rank's) of an entry's present exemplar, from what the entry says of it."""
    source, blocked, closure = entry['source'], entry.get('blocked'), entry.get('closure')
    return (bool(source.get('imported')), (None, 'family').index(blocked) if blocked in (None, 'family') else 2,
            closure['bytes'] if closure else 1 << 62, source['package'].lower(), source['actor'])


def _rows(r):
    """A scanned donor's pieces and effects, each with its entry's family, blocked and reason, as build_index takes
    them: [(piece, family, blocked, reason, is an effect)]."""
    import compiler
    out = []
    for piece in r.get('pieces') or []:
        whole = piece.get('assembly')
        family = whole['family'] if whole else compiler.CLASS_FAMILY.get(piece['actorClass'], 'other')
        blocked, reason = reason_of(piece, family, compiler.FAMILIES)
        out.append((piece, family, blocked, reason, False))
    for piece in r.get('effects') or []:
        blocked, reason = effect_reason(piece, compiler.FAMILIES)
        out.append((piece, piece['kind'], blocked, reason, True))
    return out


def _renumbered(index, donors_after):
    """The index's donor numbers (placed.in, floorMaps) moved to the donor list `donors_after` (by package); a donor
    gone leaves its number out."""
    where = {d['package'].lower(): k for k, d in enumerate(donors_after)}
    move = {k: where.get(d['package'].lower()) for k, d in enumerate(index['donors'])}
    for e in index['entries']:
        e['placed']['in'] = sorted(move[k] for k in e['placed']['in'] if move.get(k) is not None)
        if e.get('floorMaps'):
            floors = sorted(move[k] for k in e['floorMaps'] if move.get(k) is not None)
            if floors:
                e['floorMaps'] = floors
            else:
                e.pop('floorMaps')
    index['donors'] = donors_after


def merge_donor(index, r):
    """The index with one imported map's scan `r` (scan_donor's) merged in, as build_index over every donor would make
    it: its placings counted, its new recipes added, and its copy the exemplar only where no game map places the piece
    and it ranks before the imported copy that was (_rank). A donor of that name in the index already is a ValueError
    (drop_donor it first). Returns the index (changed in place)."""
    package = r['package']
    if any(d['package'].lower() == package.lower() for d in index['donors']):
        raise ValueError('%s is in the index already: drop it first' % package)
    index['failed'] = [f for f in index.get('failed') or [] if f['package'].lower() != package.lower()]
    if 'error' in r:
        index['failed'].append(dict(package=package, role=r['role'], error=r['error'], imported=True))
        return index
    after = sorted(index['donors'] + [_listed(dict(r, imported=True))], key=lambda d: d['package'].lower())
    _renumbered(index, after)
    number = next(k for k, d in enumerate(after) if d['package'].lower() == package.lower())
    entries = {e['key']: e for e in index['entries']}
    r = dict(r, imported=True)
    for piece, family, blocked, reason, is_effect in _rows(r):
        e = entries.get(piece['key'])
        if e is None:
            e = dict(_described(piece, family, is_effect), placed={'maps': 0, 'count': 0, 'in': []},
                     **_sourced(family, package, piece, reason, blocked, True))
            entries[piece['key']] = e
            index['entries'].append(e)
        elif _rank(r, piece, blocked) < _entry_rank(e):
            _resourced(e, package, piece, family, reason, blocked, is_effect)
        placed = e['placed']
        placed['count'] += 1
        if number not in placed['in']:
            placed['in'] = sorted(placed['in'] + [number])
            placed['maps'] = len(placed['in'])
        if piece.get('floor') and not is_effect and number not in (e.get('floorMaps') or []):
            e['floorMaps'] = sorted((e.get('floorMaps') or []) + [number])
    index['entries'].sort(key=lambda e: (e['name'].lower(), e['key']))
    return index


def drop_donor(index, package, scans):
    """The index without the imported map `package`: its placings taken out of each entry's counts (by `scans`:
    {package folded: scan_donor's result} of the imported donors, its own among them), an entry it alone placed gone,
    and an entry whose exemplar it was given the best copy of the other imported maps that place it (no game map
    does, or it would be the exemplar). A ValueError when its scan, or another's that is needed, is not in `scans`
    (then the index needs a scan, and is left as it was). Returns the index (changed in place)."""
    key = package.lower()
    number = next((k for k, d in enumerate(index['donors']) if d['package'].lower() == key), None)
    if number is None:
        index['failed'] = [f for f in index.get('failed') or [] if f['package'].lower() != key]
        return index
    if not index['donors'][number].get('imported'):
        raise ValueError('%s is a game map: the index is scanned again for it' % package)
    own = scans.get(key)
    if own is None or own.get('sha256') != index['donors'][number]['sha256']:
        raise ValueError('the scan of %s is not kept: scan the library again' % package)
    counts = {}
    for piece, *_ in _rows(own):
        counts[piece['key']] = counts.get(piece['key'], 0) + 1
    # first what becomes of each entry it places (nothing changed yet: a scan that is needed and not kept leaves the
    # index as it was), then the changes
    plan = {}
    for e in index['entries']:
        left = [k for k in e['placed']['in'] if k != number]
        if len(left) == len(e['placed']['in']) or not left or e['source']['package'].lower() != key:
            continue
        best = None
        for k in left:
            d = index['donors'][k]
            scan = scans.get(d['package'].lower())
            if not d.get('imported') or scan is None or scan.get('sha256') != d['sha256']:
                raise ValueError('the scan of %s is not kept: scan the library again' % d['package'])
            for piece, family, blocked, reason, is_effect in _rows(dict(scan, imported=True)):
                if piece['key'] == e['key']:
                    rank = _rank(dict(scan, imported=True), piece, blocked)
                    if best is None or rank < best[0]:
                        best = (rank, d['package'], piece, family, reason, blocked, is_effect)
        if best is None:
            raise ValueError('no other map is known to place %s: scan the library again' % e['name'])
        plan[e['key']] = best[1:]
    out = []
    for e in index['entries']:
        if number in e['placed']['in']:
            if len(e['placed']['in']) == 1:
                continue                    # it alone placed it
            e['placed']['count'] -= counts.get(e['key'], 0)
            if e['key'] in plan:
                _resourced(e, *plan[e['key']])
        out.append(e)
    index['entries'] = out
    index['failed'] = [f for f in index.get('failed') or [] if f['package'].lower() != key]
    _renumbered(index, [d for k, d in enumerate(index['donors']) if k != number])
    for e in index['entries']:
        e['placed']['maps'] = len(e['placed']['in'])
    return index


def _resourced(e, package, piece, family, reason, blocked, is_effect):
    """The entry `e` given the imported map `package`'s copy `piece` as its exemplar (merge_donor, drop_donor): its
    source and its description, its placings kept."""
    placed, floors = e['placed'], e.get('floorMaps')
    e.clear()
    e.update(_described(piece, family, is_effect), placed=placed, **({'floorMaps': floors} if floors else {}),
             **_sourced(family, package, piece, reason, blocked, True))


def kept_scans_path(cache):
    """Where each imported donor's scan is kept beside the index (merge_donor, drop_donor)."""
    return Path(cache) / 'library' / 'imported'


def keep_scan(cache, r):
    """An imported donor's scan kept (kept_scans_path): <map>.json."""
    folder = kept_scans_path(cache)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / (r['package'] + '.json')
    atomic_files.write_text(path, json.dumps(r, separators=(',', ':')) + '\n', temp=part_of(path))


def kept_scans(cache):
    """{package folded: its kept scan} of the imported donors."""
    out = {}
    try:
        files = sorted(kept_scans_path(cache).glob('*.json'))
    except OSError:
        return out
    for f in files:
        try:
            r = json.loads(f.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if isinstance(r, dict) and isinstance(r.get('package'), str):
            out[r['package'].lower()] = r
    return out


def write_index(cache, index):
    path = index_path(cache)
    path.parent.mkdir(parents=True, exist_ok=True)
    # (a temporary file of its own: two scans, the server's and the cache job's, never share one)
    atomic_files.write_text(path, json.dumps(index, separators=(',', ':')) + '\n', temp=part_of(path))


def index_path(cache):
    return Path(cache) / 'library' / 'index.json'


def scan(game, cache, jobs=None, progress=None, only=None, imported=None, merge=False):
    """Scan the install's donors and the library of imported maps' (`imported`; `only`: these map names) and write
    the index. progress(done, total, name). `merge`: the maps of `only` (imported ones) scanned alone and merged into
    the index there is (merge_donor), the others' entries left as they were. Each imported donor's scan is kept
    beside the index (keep_scan). Returns the index."""
    import multiprocessing
    started = time.monotonic()
    wanted = donors(game, imported)
    if only:
        names = {n.lower() for n in only}
        wanted = [d for d in wanted if d[0].lower() in names]
    if not wanted:
        raise ValueError('no donor maps were found in %s' % game)
    lent = {name.lower(): licensee for name, _, licensee in imported_donors(imported)}
    if merge:
        index = load_index(cache)
        if index is None:
            raise ValueError('there is no index to merge into: scan the library first')
        if any(name.lower() not in lent for name, _, _ in wanted):
            raise ValueError('only maps of the library of imported maps are merged into the index alone')
    results = []
    if progress:
        progress(0, len(wanted), '')
    jobs = max(1, min(jobs or 6, os.cpu_count() or 1, len(wanted)))
    # (a map of the library reads the install's script packages, the base game's for one of Enemy Unknown's format,
    # whose pieces are checked against Enemy Within's)
    import settings as settings_module
    within, base = (str(f) for f in settings_module.cooked_folders(game))
    work = [(name, role, str(path)) + ((base, within) if lent.get(name.lower()) == 59 else (within, None) if name.lower() in lent
                                       else (None, None)) for name, role, path in wanted]
    if jobs == 1:
        stream = map(scan_donor, work)
        pool = None
    else:
        pool = multiprocessing.get_context('spawn').Pool(jobs)
        stream = pool.imap_unordered(scan_donor, work)
    try:
        for r in stream:
            results.append(r)
            if progress:
                progress(len(results), len(wanted), r['package'])
    finally:
        if pool:
            pool.terminate()
            pool.join()
    for r in results:
        if r['package'].lower() in lent:
            r['imported'] = True
    if merge:
        earlier = kept_scans(cache)         # (read before the new scans are kept over them)
        for r in sorted(results, key=lambda r: r['package'].lower()):
            if any(d['package'].lower() == r['package'].lower() for d in index['donors']):
                drop_donor(index, r['package'], earlier)
            merge_donor(index, r)
        index['scannedAt'] = now()
    else:
        index = build_index(results, round(time.monotonic() - started, 1))
    for r in results:
        if r.get('imported') and 'error' not in r:
            keep_scan(cache, r)
    write_index(cache, index)
    return index


def load_index(cache):
    path = index_path(cache)
    if not path.is_file():
        return None
    try:
        index = json.loads(path.read_text(encoding='utf-8'))
    except ValueError:
        return None
    if index.get('version') != INDEX_VERSION:
        return None
    # Closure and link checks in a cached scan still apply when a family is enabled.
    import compiler
    for entry in index['entries']:
        if entry.get('actorClass') == 'XComOpacityFadeLevelActor' and not entry.get('assembly'):
            entry.update(family='scenery', kind='Scenery')
        if entry.get('blocked') == 'family':
            family = entry['family']
            allowed = compiler.FOREIGN_ASSEMBLIES if entry.get('assembly') else compiler.FOREIGN_FAMILIES
            if family in allowed and compiler.FAMILIES[family]['builds']:
                entry.update(placeable=True, blocked=None, reason=None)
    return index


def summary(index):
    entries = index['entries']
    return dict(scannedAt=index['scannedAt'], seconds=index.get('seconds'), donors=len(index['donors']),
                failed=index.get('failed') or [], entries=len(entries),
                placeable=sum(1 for e in entries if e['placeable']),
                pieces=sum(d['pieces'] for d in index['donors']), exporterVersion=index['exporterVersion'])


def stale(index, game, imported=None):
    """The donors of the index that the install, or the library of imported maps (`imported`), no longer has as
    scanned (by size and time), and the donors the index lacks: (changed, missing)."""
    have = {name.lower(): path for name, _, path in donors(game, imported)}
    changed = []
    for d in index['donors']:
        path = have.pop(d['package'].lower(), None)
        if path is None:
            changed.append(d['package'])
            continue
        stat = path.stat()
        if (stat.st_size, int(stat.st_mtime)) != (d['size'], d['mtime']):
            changed.append(d['package'])
    return changed, sorted(p.stem for p in have.values())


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


_DIGESTS = {}
_DONORS = {}        # donors(): game folder -> (what the install looked like, the list)


def digest_of(path):
    """A map's SHA-256, worked out once for the file as it is (its size and time): every piece read asks for it."""
    stat = Path(path).stat()
    key = (str(path), stat.st_mtime_ns, stat.st_size)
    if key not in _DIGESTS:
        _DIGESTS[key] = sha256(path)
    return _DIGESTS[key]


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


def part_of(path):
    """A temporary file beside `path`, of its own name (two writers never share one)."""
    return path.with_name('%s.%s.part' % (path.name, uuid.uuid4().hex[:8]))


def programs(cache, shared):
    """The materials' programs a library piece's export makes (material_programs.Programs), one a process, the
    shader cache kept in the editor's cache folder (the library's cache is beside the maps' exports)."""
    import material_programs
    if 'programs' not in shared:
        shared['programs'] = material_programs.Programs(Path(cache))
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
def donor_path(game, package, shared, what='the effect comes'):
    """The file of the donor map `package`, the install's or the library of imported maps' (share(): `shared` given
    its donors first where the library counts), ProjectError 404 donor-missing when there is none, saying `what`
    comes from it."""
    share(game, None, shared)
    path = next((p for name, _, p in shared['donors'] if name.lower() == str(package).lower()), None)
    if path is None:
        raise _missing(package, what, shared)
    return path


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


# ---------------------------------------------------------------------------------------------------- every piece ahead
# The cache filled ahead of use (precache.py, the page's Settings menu): every piece the index lists, exported as
# piece() exports one on first use, a donor map to a worker.
_RECORD_HEAD = re.compile(rb'\{"version": (\d+)')
_QUEUE = None


def record_kept(record):
    """Whether a piece's record is in the cache as this version writes it (its first bytes say)."""
    try:
        with open(record, 'rb') as f:
            m = _RECORD_HEAD.match(f.read(40))
    except OSError:
        return False
    return bool(m) and int(m.group(1)) == PIECE_VERSION


def piece_plan(cache, game, index, imported=None):
    """What of the index's pieces the cache holds, by donor map as the install (and the library of imported maps,
    `imported`) has it now: [dict(package, path, folder, actors, missing)], `actors` the index's pieces of the map and
    `missing` those with no record in the map's current generation. A donor neither has is left out."""
    have = {name.lower(): path for name, _, path in donors(game, imported)}
    scanned = {d['package'].lower(): d for d in index['donors']}
    by = {}
    for entry in index['entries']:
        if entry.get('family') in EFFECT_FAMILIES:
            continue        # nothing to export ahead: effect() reads the donor's records on first use
        source = entry['source']
        by.setdefault(source['package'], []).append(source['actor'])
    plan = []
    for package, actors in sorted(by.items()):
        path = have.get(package.lower())
        if path is None:
            continue
        stat, known = path.stat(), scanned.get(package.lower())
        same = known and (stat.st_size, int(stat.st_mtime)) == (known['size'], known['mtime'])
        digest = known['sha256'] if same else digest_of(path)
        _, folder = piece_folder(cache, path, digest)
        actors = sorted(set(actors))
        plan.append(dict(package=path.stem, path=path, folder=folder, actors=actors,
                         missing=[a for a in actors if not record_kept(folder / (a + '.json'))]))
    return plan


def _precache_queue(queue):
    global _QUEUE
    _QUEUE = queue


def precache_donor(job):
    """A worker's: one donor's missing pieces written to the cache. (package, [(actor, why it failed)])."""
    cache, game, package, actors, stop = job[:5]
    shared, failed = shared_for(job[5] if len(job) > 5 else None), []
    for actor in actors:
        if stop and os.path.exists(stop):
            break       # asked to stop: between pieces, so no file of the cache is left half written
        try:
            piece(cache, game, dict(package=package, level='base', actor=actor), shared)
        except ProjectError as error:
            failed.append((actor, error.message))
        except Exception as error:  # noqa: BLE001 (one piece that can't be read doesn't stop the map's others)
            failed.append((actor, '%s: %s' % (type(error).__name__, error)))
        if _QUEUE is not None:
            _QUEUE.put(1)
    return package, failed


def precache(game, cache, jobs=None, progress=None, stop=None, imported=None):
    """Every piece of the index not in the cache yet, written to it; then each donor's older generations of the same
    file (an older piece version's, or a folder named by the exporter as they were before) deleted. progress(done, total). Returns dict(pieces, kept, made, failed
    [{package, actor, error}], pruned, seconds, stopped). The index must be there (scan()). `stop`: a file whose
    appearing stops the work after the pieces in hand (`stopped`: True; nothing is deleted then)."""
    import multiprocessing
    import queue as queues
    import shutil
    started = time.monotonic()
    index = load_index(cache)
    if index is None:
        raise ValueError('the library has not been scanned')
    plan = piece_plan(cache, game, index, imported)
    work = sorted(((str(cache), str(game), d['package'], d['missing'], str(stop) if stop else None,
                    str(imported) if imported else None)
                   for d in plan if d['missing']), key=lambda job: -len(job[3]))
    total, done, failed = sum(len(job[3]) for job in work), 0, []
    if progress:
        progress(0, total)
    jobs = max(1, min(jobs or 6, os.cpu_count() or 1, len(work) or 1))
    if work and jobs == 1:
        for job in work:
            failed += [dict(package=job[2], actor=a, error=why) for a, why in precache_donor(job)[1]]
            done += len(job[3])
            if progress:
                progress(done, total)
    elif work:
        context = multiprocessing.get_context('spawn')
        counted = context.Queue()
        pool = context.Pool(jobs, initializer=_precache_queue, initargs=(counted,))
        try:
            result = pool.map_async(precache_donor, work, chunksize=1)
            while True:
                try:
                    counted.get(timeout=0.5)
                    done += 1
                    while True:
                        counted.get_nowait()
                        done += 1
                except queues.Empty:
                    pass
                if progress:
                    progress(min(done, total), total)
                if result.ready():
                    break
            for package, missed in result.get():
                failed += [dict(package=package, actor=a, error=why) for a, why in missed]
            if progress and not (stop and os.path.exists(stop)):
                progress(total, total)
        finally:
            pool.terminate()
            pool.join()
    stopped = bool(stop and os.path.exists(stop))
    pruned = 0
    # each donor's older generations of the same file go (prune.py's rule); another file's, such as the other install's
    # copy of the map, stay as its own (review finding 18: switching installs exported them all again)
    from prune import piece_order
    for d in ([] if stopped else plan):
        current = piece_order(d['folder'].name)
        for old in (d['folder'].parent.iterdir() if d['folder'].parent.is_dir() else ()):
            m = piece_order(old.name)
            if old.is_dir() and old != d['folder'] and m and current and m[0] == current[0] and m[1] < current[1]:
                shutil.rmtree(old, ignore_errors=True)
                pruned += 1
    pieces = sum(len(d['actors']) for d in plan)
    made = (done if stopped else total) - len(failed)
    return dict(pieces=pieces, kept=pieces - total, made=max(made, 0), failed=failed, pruned=pruned, stopped=stopped,
                seconds=round(time.monotonic() - started, 1))


# ---------------------------------------------------------------------------------------------------- the user's state
def state_path():
    return settings_path().parent / 'library.json'


def empty_state():
    return dict(schema=STATE_SCHEMA, schemaVersion=STATE_VERSION, revision=0, favourites=[], recent=[])


def load_state(path=None):
    """The user's favourites and recently used pieces (plan 4.7). No file is the empty state; a file that can't be
    read is an error, and is left alone."""
    path = Path(path) if path else state_path()
    if not path.is_file():
        return empty_state()
    try:
        doc = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(doc, dict) or doc.get('schema') != STATE_SCHEMA or doc.get('schemaVersion') != STATE_VERSION:
            raise ValueError('not a library state of this version')
        _check_state(doc)
        if not isinstance(doc.get('revision'), int):
            raise ValueError('no revision')
        return doc
    except (OSError, ValueError) as error:
        raise ProjectError(500, 'The favourites file %s can\'t be read (%s). It is left as it is.' % (path, error))


def _items(doc, field, stamp):
    items = doc.get(field)
    if not isinstance(items, list):
        raise ValueError('%s must be a list' % field)
    out, seen = [], set()
    for item in items:
        if not isinstance(item, dict) or not isinstance(item.get('key'), str) or not KEY.fullmatch(item['key']):
            raise ValueError('an entry of %s has no key' % field)
        if item['key'] in seen:
            continue
        seen.add(item['key'])
        out.append({'key': item['key'], 'name': str(item.get('name') or '')[:120],
                    stamp: str(item.get(stamp) or now())[:40]})
    return out


def _check_state(doc):
    return dict(favourites=_items(doc, 'favourites', 'addedAt'), recent=_items(doc, 'recent', 'usedAt')[:RECENT])


def save_state(document, expected, path=None):
    """Write the state `document` ({favourites, recent}) when `expected` is the revision on disk (0 for no file);
    else 409 with the revision there. Returns the state as written."""
    path = Path(path) if path else state_path()
    if not isinstance(document, dict):
        raise ProjectError(400, 'Send {expectedRevision, document: {favourites, recent}}.')
    try:
        body = _check_state(document)
    except ValueError as error:
        raise ProjectError(400, 'Not a list of favourites: %s.' % error)
    # the revision checked and the file replaced as one step (review finding 21): two windows saving at once each get
    # their own revision or a 409, never both the same one with the first's change lost. The lock is the operating
    # system's on a file beside it, so it holds across threads and across servers.
    from publication import FileLock
    lock = FileLock(path.with_name(path.name + '.lock'))
    if not lock.acquire(STATE_WAIT):
        raise ProjectError(409, 'The favourites are being saved by another window; try again.', code='state-busy')
    try:
        current = load_state(path)
        if expected != current['revision']:
            raise ProjectError(409, 'The favourites were changed in another window.', revision=current['revision'])
        out = dict(schema=STATE_SCHEMA, schemaVersion=STATE_VERSION, revision=current['revision'] + 1, **body)
        path.parent.mkdir(parents=True, exist_ok=True)
        atomic_files.write_text(path, json.dumps(out, indent=1) + '\n', temp=part_of(path))
        return out
    finally:
        lock.release()


# ---------------------------------------------------------------------------------------------------- the server's side
class LibraryRunner:
    """The library as the server serves it: the index, one scan at a time (`viewer.py library scan` in the
    background), pieces exported on request, the page's thumbnails."""

    def __init__(self, cache, game, command=None, state=None, imported=None):
        """cache: the cache root; game: the game setting (a game folder or one holding it, or None); command(game)
        gives the scan's command line and state the favourites file (tests give both); imported: the library of
        imported maps' folder (map_sources.py), whose maps lend their pieces too, or None."""
        self.cache, self.game, self.state_file = Path(cache), game, state
        self.imported = Path(imported) if imported else None
        more = ['--imported', str(self.imported)] if self.imported else []
        self.command = command or (lambda game, *extra: [sys.executable, '-B', '-u', str(HERE / 'viewer.py'), 'library',
                                                         'scan', '--cache', str(self.cache), '--game', str(game)]
                                   + more + list(extra))
        self.lock = threading.Lock()
        self.piece_lock = threading.Lock()
        self.job = None
        self._index = None          # (mtime, index, its JSON bytes)

    def install(self):
        if self.game is None:
            raise ProjectError(409, 'The game install is not set: choose it in the editor.')
        game, note = resolve_game(self.game)
        if game is None:
            raise ProjectError(409, 'The game install was not found: %s' % note)
        return game

    def index(self):
        """(index, its JSON bytes) or (None, None), read again when the file changes."""
        path = index_path(self.cache)
        try:
            mtime = path.stat().st_mtime_ns
        except OSError:
            return None, None
        with self.lock:
            if self._index is None or self._index[0] != mtime:
                index = load_index(self.cache)
                self._index = (mtime, index, json.dumps(index, separators=(',', ':')).encode() if index else None)
            return self._index[1], self._index[2]

    def _job(self):
        job = self.job
        if not job:
            return dict(state='idle', seconds=None, progress=None, error=None, lines=[])
        seconds = round(time.monotonic() - job['started'], 1) if job['state'] == 'running' else job['seconds']
        # (`merge`: the map of the library of imported maps a merge lists, for the page's words)
        merge = job.get('merge') or []
        return dict(state=job['state'], seconds=seconds, progress=job['progress'], error=job['error'],
                    lines=job['lines'][-20:], startedAt=job['startedAt'],
                    merge=merge[merge.index('--only') + 1] if '--only' in merge else None)

    def status(self):
        """The scan's state and the index's summary: dict(scan, ready, summary, stale {changed, missing} | None,
        labels: the library of imported maps' labels by map name, which the page names an imported donor by)."""
        index, _ = self.index()
        out = dict(ready=index is not None, summary=summary(index) if index else None, stale=None, labels=self.labels())
        if index:
            try:
                changed, missing = stale(index, self.install(), self.imported)
                out['stale'] = dict(changed=changed, missing=missing) if changed or missing else None
            except (ProjectError, OSError, ValueError):
                pass
        with self.lock:
            out['scan'] = self._job()
        return out

    def start(self, *extra):
        """A scan started (`extra`: more of its command line: merge()'s), or the one running."""
        game = self.install()
        with self.lock:
            if self.job and self.job['state'] == 'running':
                return self._job()
            job = dict(state='running', startedAt=now(), started=time.monotonic(), seconds=0, lines=[], error=None,
                       progress=None, **({'merge': list(extra)} if extra else {}))
            # a contained process tree, as a build is (procs.py; review finding 48): the scan's workers end with it,
            # and it ends with the server
            import procs
            try:
                tree = procs.launch(self.command(game, *extra), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                    encoding='utf-8', errors='replace', creationflags=procs.CREATE_NO_WINDOW)
            except OSError as error:
                raise ProjectError(500, 'The scan of the game\'s maps did not start (%s).' % error)
            self.job = job
            editor_log.write('job', job='library scan', state='started')
            threading.Thread(target=self._follow, args=(job, tree), daemon=True).start()
            return self._job()

    def merge(self, name):
        """A map just imported into the library scanned alone and merged into the index in the background (scan's
        merge), with the scan's own progress; nothing where the library was never scanned (its first scan takes
        it). A scan running already is left to end: the map is then merged by the next (the index says it is
        missing). Returns the job, or None."""
        index, _ = self.index()
        if index is None or self.imported is None:
            return None
        if self.running():
            return None
        return self.start('--only', name, '--merge')

    def drop(self, name):
        """A map taken out of the library taken out of the index at once (drop_donor): its own entries gone, the rest
        as they were. Where that can't be done exactly (no kept scan of it), the index is left to say it is out of
        date (stale). Returns True when the index changed."""
        with self.lock:
            index = load_index(self.cache)
            if index is None or not any(d['package'].lower() == name.lower() for d in index['donors']):
                return False
            try:
                drop_donor(index, name, kept_scans(self.cache))
            except ValueError:
                return False
            write_index(self.cache, index)
            with contextlib.suppress(OSError):
                (kept_scans_path(self.cache) / (name + '.json')).unlink()
            return True

    def labels(self):
        """{name: label} of the maps of the library of imported maps."""
        if self.imported is None:
            return {}
        import map_sources
        try:
            return {name: entry['label'] for name, entry in map_sources.library(self.imported).items()}
        except OSError:
            return {}

    def shared(self):
        """A reader's `shared` (share()) for the install and the library of imported maps."""
        return shared_for(self.imported)

    def running(self):
        """Whether a scan runs."""
        with self.lock:
            return bool(self.job and self.job['state'] == 'running')

    def _follow(self, job, tree):
        from builds import PROGRESS
        proc = tree.proc
        lines = []
        for raw in proc.stdout:
            line = raw.rstrip()
            m = PROGRESS.match(line.strip())
            if m and m.group(2):
                done, total = int(m.group(2)), int(m.group(3))
                with self.lock:
                    job['progress'] = dict(what=m.group(1), done=done, total=total,
                                           fraction=round(done / max(total, 1), 3))
                continue
            lines.append(line)
            with self.lock:
                job['lines'] = (job['lines'] + [line])[-200:]
        proc.stdout.close()
        code = proc.wait()
        tree.drain(timeout=30, kill_after=5)
        tree.close()
        with self.lock:
            job['seconds'] = round(time.monotonic() - job['started'], 1)
            if code:
                job['error'] = next((l for l in reversed(lines) if l.strip()), 'the scan stopped (exit %d)' % code)
            job['state'] = 'failed' if code else 'ready'
        editor_log.write('job', job='library scan', state=job['state'], seconds=job['seconds'],
                         **({'error': job['error'], 'exitCode': code} if code else {}))

    def piece(self, source):
        with self.piece_lock:       # one export at a time: two requests for one donor would write the same files
            game = self.install()
            return with_core(piece(self.cache, game, source, self.shared()))

    def pieces(self, sources):
        with self.piece_lock:
            return pieces(self.cache, self.install(), sources, self.imported)

    def records(self, sources):
        """Many pieces' records in one answer (a prefab's opening): [{record} or {error}], in the order asked."""
        with self.piece_lock:
            return [dict(error=error.message) if error else dict(record=with_core(record))
                    for record, error in read_pieces(self.cache, self.install(), sources, self.imported)]

    def effect(self, source):
        with self.piece_lock:
            game = self.install()
            return effect(self.cache, game, source, self.shared())

    def model(self, name):
        """A model the game gives an actor from a content package (content_model(): a radar array's)."""
        with self.piece_lock:
            return content_model(self.cache, self.install(), name, self.shared())

    def effects(self, sources):
        """Many effects' and sounds' templates in one answer (a project's opening): [{record} or {error}]."""
        with self.piece_lock:
            return [dict(error=error.message) if error else dict(record=record)
                    for record, error in read_effects(self.cache, self.install(), sources, self.imported)]

    def materials(self, package, names):
        """A map's materials by their paths (materials())."""
        with self.piece_lock:
            game = self.install()
            return materials(self.cache, game, package, names, self.shared())

    def wave_scene(self, package):
        """(the donor's file, its records as an export's: what viewer.py's WaveCache reads a wave by) for the Wave
        preview of an effect or sound from the map `package`."""
        with self.piece_lock:
            game = self.install()
            shared = self.shared()
            records = effect_records(self.cache, game, package, shared)
            path = donor_path(game, package, shared)
        return path, dict(name=records['source']['package'], soundWaves=records.get('waves') or {}, streams={},
                          source=dict(file=str(path), sha256=records['source']['sha256']))

    def recover_prefab(self, document):
        from prefabs import recover_sources
        index, _ = self.index()
        with self.piece_lock:
            game = self.install()
            shared = self.shared()
            return recover_sources(document, index, lambda source: piece(self.cache, game, source, shared))

    def thumb(self, key, folder='thumbs'):
        if not KEY.fullmatch(key):
            raise ProjectError(400, 'Not a piece\'s key.')
        return self.cache / 'library' / folder / (key + '.png')

    def thumbs(self, folder='thumbs'):
        """The keys of the pieces whose thumbnail is kept (`folder` 'pictures': the look picker's pictures)."""
        folder = self.cache / 'library' / folder
        return sorted(p.stem for p in folder.glob('*.png')) if folder.is_dir() else []

    def save_thumb(self, key, data, folder='thumbs'):
        limit = PICTURE_LIMIT if folder == 'pictures' else THUMB_LIMIT
        if not data.startswith(PNG) or len(data) > limit:
            raise ProjectError(400, 'A picture is a PNG of at most %d KB.' % (limit >> 10))
        path = self.thumb(key, folder)
        path.parent.mkdir(parents=True, exist_ok=True)
        atomic_files.write_bytes(path, data, temp=part_of(path))
        return dict(ok=True)

    def load_state(self):
        return load_state(self.state_file)

    def save_state(self, document, expected):
        return save_state(document, expected, self.state_file)
