"""One source of maps (the import map plan, 4.2): what the editor asks of a map, answered for a map of the game install
as before and for a map of the library of imported maps from its folder there.

The library (the `imported` setting, Imported maps beside the projects folder) holds one folder a map,
<Imported maps>/<Name>/:
  <Name>.upk     the map as the editor uses it; its SHA-256 is its identity, as a game map's file's is
  <stream>.upk   the levels its records stream that the game lacks (its own landing copy among them)
  <cache>.tfc    a texture cache of its own that could not be put inside it, for the editor's own reading
  map.json       {schema, schemaVersion, name, label, records, landingZones, miniMods, source, licensee, sha256,
                  notes, streams, caches, unconverted, actorListUnreadable}: its records kept as the lines the game reads (DefaultMaps.ini's `Maps=(`
                  lines, DefaultLZMutator.ini's `LZArray=(` lines, DefaultMiniMods.ini's lines), naming the map by its
                  library name; tools/viewer/map_import.py writes it. `unconverted`: a map of Enemy Unknown that
                  the import found was not converted for Enemy Within (it lends no pieces: library.lends).
                  `actorListUnreadable` is present and true when the map's live placements could not be verified.

No tfc-folder.txt is written there (it would name a folder of one computer inside a folder the user may pass on): a
reader gets the install's cooked folder as the place of the game's own texture caches (caches_elsewhere).

`imported` is the library's folder, a Path or None; with None every function answers as for the install alone, so a
caller that knows no library keeps working. `game` is the game folder (settings.resolve_game's), or None. The game's
maps come first on a shared name (the import refuses a name the game has, so nothing of the game's changes meaning).
Names are compared ignoring case, as Windows compares file names and the game its records' names."""
import json
from pathlib import Path
import re

import maplist
import mapsini
import settings

SCHEMA = 'xcom-map-workshop/imported-map'
SCHEMA_VERSION = 1
MAP_FILE = 'map.json'
NAME = re.compile(r'[A-Za-z_][A-Za-z0-9_-]*')
GENERATED = ('.workshop', 'new-maps')
GENERATED_NAME = re.compile(r'NMap_[0-9a-f]{20}', re.IGNORECASE)
# how the import's note on an unconverted map of Enemy Unknown begins (an import made before map.json's `unconverted`)
UNCONVERTED_NOTE = 'It looks like a map of Enemy Unknown that was not converted'
ACTOR_LIST_NOTE = ("The editor could not read this map's list of active objects. Removed pieces or lights may "
                   "appear again. Check the layout against the original project before using it as a base.")


def generated_folder(imported):
    return Path(imported).joinpath(*GENERATED)


def generated_entry(folder):
    """A locally built starting layout. Only entries in the managed folder can mark a source as generated."""
    if not GENERATED_NAME.fullmatch(folder.name):
        return None
    entry = read_entry(folder)
    if entry and isinstance(entry.get('blankBase'), dict):
        return dict(entry, generated=True)
    return None


def _key(name):
    return str(name).casefold()


def read_entry(folder):
    """The library entry of one map's folder: map.json's record with `folder` and `package` (its .upk) added, or None
    when the folder holds no usable map (no map.json of the schema, a name that is not the folder's or not a map name,
    no package)."""
    folder = Path(folder)
    try:
        data = json.loads((folder / MAP_FILE).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get('schema') != SCHEMA or not isinstance(data.get('name'), str):
        return None
    name = data['name']
    if not NAME.fullmatch(name) or _key(name) != _key(folder.name):
        return None
    package = folder / f'{name}.upk'
    if not package.is_file():
        return None
    entry = dict(data, folder=folder, package=package)
    entry.pop('generated', None)
    for key in ('records', 'landingZones', 'miniMods', 'notes', 'streams', 'caches'):
        value = entry.get(key)
        entry[key] = [v for v in value if isinstance(v, str)] if isinstance(value, list) else []
    if not isinstance(entry.get('label'), str) or not entry['label'].strip():
        entry['label'] = maplist.label_of(name, [mapsini.field(r, 'DisplayName') or '' for r in entry['records']])
    return entry


def library(imported):
    """{name: entry} of every map in the library folder `imported` (read_entry), in name order; {} with none."""
    if imported is None:
        return {}
    folder = Path(imported)
    try:
        children = sorted(c for c in folder.iterdir() if c.is_dir() and not c.name.startswith('.'))
    except OSError:
        return {}
    out = {}
    for child in children:
        entry = read_entry(child)
        if entry is not None:
            out[entry['name']] = entry
    try:
        sources = sorted(generated_folder(imported).iterdir())
    except OSError:
        sources = []
    keys = {_key(name) for name in out}
    for folder in sources:
        if _key(folder.name) not in keys and (entry := generated_entry(folder)):
            out[entry['name']] = entry
    return out


REMOVED = ('.workshop', 'deleted')     # where map_import.remove keeps a map taken out: <Name> <date> <time>[ (n)]


def removed_names(imported):
    """The names of the maps taken out of the library (their folders kept under .workshop/deleted), each once."""
    if imported is None:
        return []
    try:
        folders = sorted(c.name for c in Path(imported).joinpath(*REMOVED).iterdir() if c.is_dir())
    except OSError:
        return []
    kept = [re.fullmatch(r'(\S+) \d{4}-\d\d-\d\d \d{6}(?: \(\d+\))?', f) for f in folders]
    return list(dict.fromkeys(m.group(1) for m in kept if m and NAME.fullmatch(m.group(1))))


def library_entry(imported, name):
    """The library's entry for the map `name` (any case), or None."""
    if imported is None or not isinstance(name, str) or not NAME.fullmatch(name):
        return None
    direct = Path(imported) / name
    if direct.is_dir():
        return read_entry(direct)
    try:
        folder = next((c for c in Path(imported).iterdir() if c.is_dir() and _key(c.name) == _key(name)), None)
    except OSError:
        return None
    if folder is not None:
        return read_entry(folder)
    if GENERATED_NAME.fullmatch(name):
        return generated_entry(generated_folder(imported) / ('NMap_' + name[5:].lower()))
    return None


def mission_rows(records):
    """Fields shown in the map list, including while a changed import waits for preparation."""
    missions, groups = [], []
    for line in records:
        group, mission, label = maplist.mission_of(line)
        if mission in maplist.LEFT_OUT:
            continue
        missions.append(dict(type=mission, label=label, display=mapsini.field(line, 'DisplayName') or ''))
        if group not in groups:
            groups.append(group)
    groups.sort(key=[g for g, _ in maplist.GROUPS].index)
    return missions, groups


def listing(entry, game=None):
    """A library entry as maplist.lwr_maps gives an install's map: name, family, label, groups, missions, package, and
    `imported` True. A map with no record has no missions and no groups (the map list shows it under Other)."""
    missions, groups = mission_rows(entry['records'])
    family = next((mapsini.field(r, 'MapFamily') for r in entry['records'] if mapsini.field(r, 'MapFamily')), None)
    return dict(name=entry['name'], family=family or entry['name'], label=entry['label'], groups=groups,
                missions=missions, package=entry['package'], imported=True,
                **({'blankBase': True} if entry.get('generated') else
                   {'importSource': (entry['package'], tuple(entry['records']), game)}))


def maps(game, imported):
    """{map name: entry} for every map the editor can open: the install's (maplist.lwr_maps) and the library's
    (listing), the game's first on a shared name. Labels the two would share are told apart as the install's are
    (maplist.distinct)."""
    found = maplist.lwr_maps(game) if game is not None else {}
    taken = {_key(n) for n in found}
    extra = {name: listing(entry, game) for name, entry in library(imported).items() if _key(name) not in taken}
    if extra:
        found = dict(found, **extra)
        maplist.distinct(found)
    return found


def package_source(game, imported, name):
    """The map's package and its library entry, if imported. The install takes precedence."""
    found = maplist.package_of(game, name) if game is not None else None
    if found is not None:
        return found, None
    entry = library_entry(imported, name)
    return (entry['package'] if entry else None), entry


def package_of(game, imported, name):
    """The map's package in the install or library. None where neither has it."""
    return package_source(game, imported, name)[0]


def is_imported(game, imported, name):
    """Whether the map `name` is the library's: the library has it and the install does not."""
    return package_source(game, imported, name)[1] is not None


def stream_file(game, imported, base, name):
    """A package the map `base`'s records stream: the install's cooked folders (its EW packages, then the base
    game's), then `base`'s library folder. None where none has it."""
    if game is not None:
        for folder in settings.cooked_folders(game):
            path = folder / f'{name}.upk'
            if path.is_file():
                return path
    entry = library_entry(imported, base)
    if entry is not None:
        path = entry['folder'] / f'{name}.upk'
        if path.is_file():
            return path
    return None


def install_records(game, name):
    """The install's records of the map `name` (maplist.records of its DefaultMaps.ini as the install has it, the
    editor's lines taken out), in file order; [] without an install or a record."""
    if game is None:
        return []
    import installs
    try:
        text = installs.maps_text(game)
    except (OSError, ValueError):
        return []
    return [l for l in maplist.records(text) if _key(mapsini.field(l, 'Name') or '') == _key(name)]


def records_of(game, imported, name):
    """The DefaultMaps.ini records (lines of text) of the map `name`: the install's, else its library entry's."""
    found = install_records(game, name)
    if found:
        return found
    entry = library_entry(imported, name)
    if entry and entry.get('generated') and entry['blankBase'].get('version') == 1:
        # Original sidecars are immutable. For preview and compile, expose the same
        # landing stream as the verified source that Build prepares in scratch.
        import new_map
        if not new_map.problem(entry['blankBase']) and new_map.source_name(entry['blankBase']) == entry['name']:
            return [new_map.record(game, entry['blankBase'])]
    return list(entry['records']) if entry else []


def _install_lines(game, file_name, pattern):
    if game is None:
        return None
    path = settings.game_config(game) / file_name
    if not path.is_file():
        return None
    return [l for l in path.read_text(encoding='latin-1').splitlines() if pattern.search(l) and not l.lstrip().startswith(';')]


def landing_zones_of(game, imported, name):
    """The landing-zone lines (DefaultLZMutator.ini's `LZArray=(` lines, Long War's) for the map `name`: the
    install's, else its library entry's. [] for none."""
    tag = re.compile(r'MapName="%s"' % re.escape(name), re.IGNORECASE)
    found = _install_lines(game, 'DefaultLZMutator.ini', tag) or []
    if found:
        return found
    entry = library_entry(imported, name)
    return [l for l in entry['landingZones'] if tag.search(l)] if entry else []


def mini_mods_of(game, imported, name):
    """The DefaultMiniMods.ini lines (Long War's) for the map `name`: the install's, else its library entry's."""
    rule = re.compile(r'(?<![A-Za-z])' + re.escape('Map="%s")' % name), re.IGNORECASE)
    found = _install_lines(game, 'DefaultMiniMods.ini', rule) or []
    if found:
        return found
    entry = library_entry(imported, name)
    return [l for l in entry['miniMods'] if rule.search(l)] if entry else []


def caches_elsewhere(game):
    """Where a library map's reader finds the game's own texture caches (package.Package's `caches`, cache_file's
    `elsewhere`) and the game's script packages and shader cache: the install's EW cooked folder. None without an
    install."""
    return settings.game_cooked(game) if game is not None else None


def records_file(path):
    """The DefaultMaps.ini records a file holds (the exporter's --records): a map.json's `records`, else the file's
    live `Maps=(` lines (a map pack's leading + and blanks taken off; a line commented out with ; is none). Raises
    ValueError for a map.json of another schema."""
    path = Path(path)
    if path.suffix.lower() == '.json':
        data = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(data, dict) or data.get('schema') != SCHEMA:
            raise ValueError(f'{path} is not the map.json of an imported map')
        return [r for r in data.get('records') or [] if isinstance(r, str)]
    out = []
    for line in path.read_text(encoding='latin-1').splitlines():
        stripped = line.strip()
        stripped = stripped[1:].lstrip() if stripped.startswith('+') else stripped
        if stripped.startswith('Maps=('):
            out.append(stripped)
    return out


def library_names(imported):
    """Every name the library holds (its maps and the streams their folders keep), for the names a build may not
    write (outputnames.Claims)."""
    out = []
    for name, entry in library(imported).items():
        out.append(name)
        out += [Path(s).stem for s in entry['streams']]
    return list(dict.fromkeys(out))
