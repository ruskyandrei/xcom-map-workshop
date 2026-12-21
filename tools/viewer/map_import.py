"""Import a map (the import map plan, 4.3): a package from anywhere on this computer copied into the library of
imported maps (map_sources.py), from then on listed, opened and built on like a map of the game.

  browse()                 the file dialog on this computer (as the game folder's Browse...): the .upk files picked
  read(file, ...)          what the import step shows, changing nothing: the package (its size, its licensee: 64 is
                           Enemy Within's, 59 Enemy Unknown's), its name and whether it is free, the records found beside
                           it, the levels they stream and the texture caches it names that the game lacks (each found
                           beside it or not), and notes (warnings, never refusals)
  import_map(file, ...)    the copy: into a scratch folder of the library first, then moved in as a whole (an import that
                           fails leaves nothing); the library's new entry
  remove(library, name)    the map's folder moved to <library>/.workshop/deleted/ (kept, not erased); its exports stay
  shared(library, name)    what a map maker's workspace may copy of a library map (its files by their SHA-256), and
  shared_file(...)         one of those files, by its hash: only the files its map.json names, nothing written
  Imports                  the server's side of the routes (viewer.py handle_imports)

Records are looked for beside the picked file, only lines naming its map: a build's manifest.json (the editor's own
build folder, <Name>/CookedPCConsole/<Name>.upk with the manifest one folder up), XComLWRMapPacks.ini (a map pack's
+Maps= and +LZArray= lines, as the game reads them: pack_lines.read_ini), DefaultMaps.ini (Maps= lines, and ;Maps=
ones where it has no live record), DefaultLZMutator.ini and DefaultMiniMods.ini (Long War's), and any other .ini or
.txt holding Maps= lines. The first source with records gives them; the landing zones and MiniMods lines come from it
too, else from the first that has some. A map with no record found has its records made from the game's own: one per
mission ticked, as an added mission kind's is made (missions.added_record), streaming the game's landing intro and no
other level but an added kind's own.

The kept lines are the found ones with the map's name set (its records' Name and the head of their display names, a
zone's MapName, a rule's Map); the rest (rotation, the display name's words) stays as found, but that a build's
records, which the Build writes out of rotation for plays, come in or out of rotation as installing the build for
campaigns puts them (installs.rotation_plan: as its base map's records are) where the install is known. The map's own
copies beside it (<stream>_<map>: a converted map's or a build's landing copy, a build's stream copies) take the new
name with it, as the records stream them: intro_copy.py gives a copy's cases and level actions the new names (a
landing's case for the map, a moved mission level's switches), and a copy with none is copied as it is. A stream the
records name that neither the game nor the folder has is taken out of them, with a note (Long War's patch levels on an
install without them among them). A texture cache the map names that the game lacks is moved inside the map where it lies
beside it (inline_lighting.py, the plain textures too; a build's <Name>_Lighting.tfc among them), and the map
compressed as a build's is; one not found is a note. A cache of a map of Enemy Unknown's format whose textures can't
be written inline (an unconverted map's textures keep empty mip entries) is kept beside it, with a note.

A name is refused where the game has a package of that name, the library holds it, or a project's output or a build
holds it (outputnames.Claims), and so are the names of the map's own copies under it: a build imported from the builds
folder takes another name, so the project that built it can build again. The import step suggests the first free one.
"""
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import sys
import threading
import time
import uuid

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))     # tools/paths.py (review finding 54)
import paths  # noqa: E402
import atomic_files
import maplist
import map_sources
import mapsini
import missions
from projects import ProjectError
import settings

INTROS = ('CIN_DropshipIntros', 'CIN_FastropeIntros', 'CIN_TP05A_EnteringAlienBase')   # outputnames.INTROS
NAME_LIMIT = 24             # a map name the import gives (outputnames.LIMIT)
BUILD_SCHEMA = 'xcom-map-workshop/variant-package'
LICENSEES = {64: 'Enemy Within', 59: "Enemy Unknown's format"}
TEXTURES = ('Texture2D', 'LightMapTexture2D', 'ShadowMapTexture2D', 'TextureFlipBook')
INLINED = ('Texture2D', 'LightMapTexture2D', 'ShadowMapTexture2D')     # laid out alike: moved inside from an own cache
UNUSED = 32                 # BULKDATA_Unused: a mip entry with no data
UNCONVERTED = 20            # textures with an empty top mip that make a map one of Enemy Unknown's not converted (about
                            # 300 to 450 in each of its maps: EU-5)
LOCK = threading.Lock()     # one import or removal at a time in the library


class ImportRefused(ProjectError):
    """Why a file can't be imported, a ProjectError the routes answer with its code."""


def refuse(status, message, code):
    raise ImportRefused(status, message, code=code)


# ------------------------------------------------------------------------------------------------- the file dialog
BROWSE = r'''
$dialog = New-Object System.Windows.Forms.OpenFileDialog
$dialog.Title = 'Import maps'
$dialog.Filter = 'Map packages (*.upk)|*.upk'
$dialog.CheckFileExists = $true
$dialog.Multiselect = $true
if ($env:WORKSHOP_START -and (Test-Path -LiteralPath $env:WORKSHOP_START)) { $dialog.InitialDirectory = $env:WORKSHOP_START }
if ($dialog.ShowDialog($owner) -eq [System.Windows.Forms.DialogResult]::OK) { [Console]::Out.Write(($dialog.FileNames -join "`n")) }
$owner.Close()
'''


def picked(found):
    """The files a pick gave, as a list: the dialog's text (a file a line), a list, one path or nothing."""
    if not found:
        return []
    lines = found.splitlines() if isinstance(found, str) else [str(f) for f in found]
    return [line.strip() for line in lines if line.strip()]


def browse(start=None):
    """A Windows file dialog on this computer for .upk files, one or several (gamesetup.windows_dialog, brought to
    the front by gamesetup.FRONT): the files chosen, [] for none."""
    import gamesetup
    return picked(gamesetup.windows_dialog(gamesetup.FRONT + BROWSE, start,
                                           'The file dialog is Windows only: type the file\'s path instead.'))


# ------------------------------------------------------------------------------------------------- the package
def package_facts(path):
    """What the import reads of the package itself: dict(size, licensee, compressed, caches: the texture caches its
    textures name, emptyTop: textures whose top mip has no data, floorsUnlisted: whether its buildings list no piece on
    their floors, actorListUnreadable: whether the editor would fall back to all actors). A package it can't import
    is refused with a sentence (ImportRefused 422)."""
    from package import FormatError, Package      # (it puts tools/upk on the path)
    from scene_metadata import level_list
    path = Path(path)
    try:
        with path.open('rb') as stream:
            head = stream.read(12)
    except OSError as error:
        refuse(404, f'{path.name} can\'t be read: {error.strerror or error}', 'import-file')
    if len(head) < 8 or struct.unpack_from('<I', head)[0] != 0x9E2A83C1:
        refuse(422, f'{path.name} is not an Unreal package.', 'import-format')
    version, licensee = struct.unpack_from('<HH', head, 4)
    if version != 845 or licensee not in LICENSEES:
        refuse(422, f'{path.name} is a package of another game or version (version {version}, licensee {licensee}): the '
                    'editor imports maps of Enemy Within (licensee 64) and of Enemy Unknown (59), version 845.',
               'import-format')
    try:
        snapshot = path.read_bytes()
        if snapshot[:12] != head:
            refuse(409, 'The package changed while being read. Choose it again.', 'import-changed')
        p = Package(path, snapshot=snapshot)
    except (OSError, ValueError, FormatError, struct.error, IndexError, KeyError) as error:
        refuse(422, f'{path.name} can\'t be read as a package: {error}', 'import-format')
    if 'TheWorld.PersistentLevel' not in p.by_name:
        refuse(422, f'{path.name} is not a map: it has no level (a content package\'s pieces are not imported).',
               'import-not-map')
    caches, empty = {}, []
    for k in range(1, len(p.exports) + 1):
        if p.cls(k) not in TEXTURES:
            continue
        try:
            name = p.effective(k, 'TextureFileCacheName')
        except (ValueError, struct.error, IndexError, KeyError):
            continue
        if name and str(name) != 'None':
            caches[str(name)] = caches.get(str(name), 0) + 1
        if licensee == 59:
            try:
                if _top_mip_empty(p, k):
                    empty.append(p.name(k))
            except (ValueError, struct.error, IndexError, KeyError):
                pass
    return dict(size=len(snapshot), licensee=licensee, compressed=bool(p.header.get('chunks')),
                sha256=hashlib.sha256(snapshot).hexdigest(), caches=caches, emptyTop=empty,
                floorsUnlisted=licensee == 59 and _floors_unlisted(p), actorListUnreadable=level_list(p) is None)


def _top_mip_empty(p, index):
    """Whether a texture's first mip entry has no data on a texture smaller than 2048 texels (Enemy Unknown's cook left
    the top mip of its textures out: EU-5; EW's own maps have such entries only on 2048 textures, which EW never shows
    at that size)."""
    import lighting_records
    r = p.native(index)
    lighting_records.bulk_meta(r)                   # the source art
    if r.count() == 0:
        return False
    flags = struct.unpack_from('<i', r.data, r.pos)[0]
    if not flags & UNUSED:
        return False
    width, height = struct.unpack_from('<2i', r.data, r.pos + 16)     # (an unused entry holds no bytes)
    return max(width, height) < 2048


def _floors_unlisted(p):
    """Whether the map's buildings have floor volumes and list no piece on any floor (Enemy Unknown keeps the lists
    on its floor volumes: EU-6), read cheaply; False where it can't tell."""
    volumes = listed = 0
    try:
        for k in range(1, len(p.exports) + 1):
            if p.cls(k) != 'XComBuildingVolume':
                continue
            for row in p.structs(p.effective(k, 'Floors')):
                volumes += len([r for r in p.refs(row.get(('FloorVolumes', 0), {}).get('value')) if r > 0])
                listed += len(p.structs(row.get(('m_aCachedActors', 0), {}).get('value')))
    except (ValueError, struct.error, IndexError, KeyError, TypeError, AttributeError):
        return False
    return volumes > 0 and listed == 0


# ------------------------------------------------------------------------------------------------- records beside it
def _named(line, name):
    return (mapsini.field(line, 'Name') or '').casefold() == name.casefold()


def _zone_names(line, name):
    return re.search(r'MapName\s*=\s*"%s"' % re.escape(name), line, re.IGNORECASE) is not None


def _rule_names(line, name):
    return re.search(r'(?<![A-Za-z])Map\s*=\s*"%s"\s*\)' % re.escape(name), line, re.IGNORECASE) is not None


def lines_in(text, name, commented=False):
    """(records, landing zones, MiniMods lines) naming the map `name` in a config file's text: lines as the game reads
    them, a map pack's leading + taken off; a line commented out with ; is none, but for records when `commented` (a
    DefaultMaps.ini whose own record of the map is switched off: taken when it has no live one)."""
    records, off, zones, rules = [], [], [], []
    for raw in text.splitlines():
        line = raw.strip()
        out = line.startswith(';')
        body = line.lstrip(';').strip()
        body = body[1:].lstrip() if body.startswith('+') else body
        if body.startswith('Maps=('):
            if _named(body, name):
                (off if out else records).append(body)
        elif out:
            continue
        elif body.startswith('LZArray=(') and _zone_names(body, name):
            zones.append(body)
        elif _rule_names(body, name) and '=' in body.split('(', 1)[0]:
            rules.append(body)
    return (records or (off if commented else [])), zones, rules


def _manifest(path, name):
    """A build's manifest naming the map `name` as its variant, beside the file or one folder up (the editor's build
    folder: <Name>/CookedPCConsole/<Name>.upk, its manifest.json in <Name>), or None."""
    for folder in (path.parent, path.parent.parent):
        try:
            m = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if isinstance(m, dict) and m.get('schema') == BUILD_SCHEMA and str(m.get('variant') or '').casefold() == name.casefold():
            return folder / 'manifest.json', m
    return None


def build_records(m, game):
    """A build's records (its manifest `m`'s config.maps) as installing it for campaigns beside its base writes them
    in `game` (installs.rotation_plan: each in or out of rotation as the base map's record it stands for is), or as the
    manifest has them where that can't be planned (no install, no record of the base)."""
    maps = [l for l in (m.get('config') or {}).get('maps') or [] if isinstance(l, str)]
    if game is None or not maps:
        return maps
    import installs
    try:
        plan = installs.rotation_plan(installs.pristine_lines(game), m, '', 'additional',
                                      lwr=settings.game_kind(game) == 'lwr')
    except (OSError, ValueError, KeyError, TypeError, installs.InstallError):
        return maps
    return [line.decode('latin-1') for line in plan['block'][1:]]


def records_beside(path, name, game=None):
    """The records, landing zones and MiniMods lines found beside the package `path` for its map `name` (see the
    module notes): dict(source, records, landingZones, zonesSource, miniMods, modsSource), each source a file name or
    None. `game`: the install, which puts a build's records in rotation as a campaign install would (build_records)."""
    path = Path(path)
    sources = []
    found = _manifest(path, name)
    if found:
        where, m = found
        config = m.get('config') or {}
        pick = lambda key: [l.strip() for l in config.get(key) or [] if isinstance(l, str)]  # noqa: E731
        sources.append((f'{where.parent.name}/manifest.json' if where.parent != path.parent else 'manifest.json',
                        ([l.strip() for l in build_records(m, game) if _named(l, name)],
                         [l for l in pick('landingZones') if _zone_names(l, name)],
                         [l for l in pick('miniMods') if _rule_names(l, name)])))
    try:
        files = sorted(p for p in path.parent.iterdir() if p.is_file() and p.suffix.lower() in ('.ini', '.txt'))
    except OSError:
        files = []
    first = {'xcomlwrmappacks.ini': 0, 'defaultmaps.ini': 1, 'defaultlzmutator.ini': 2, 'defaultminimods.ini': 3}
    for file in sorted(files, key=lambda p: (first.get(p.name.lower(), 9), p.name.lower())):
        try:
            if file.stat().st_size > 4 << 20:
                continue
            data = file.read_bytes()
        except OSError:
            continue
        if file.name.lower() == 'xcomlwrmappacks.ini':
            # a map pack's lines as the game reads them (pack_lines.read_ini: its section, each line's +)
            paths.use('upk')
            import pack_lines
            text = '\n'.join(pack_lines.read_ini(data)['lines'])
        else:
            text = data.decode('latin-1')
        lines = lines_in(text, name, commented=file.name.lower() == 'defaultmaps.ini')
        if any(lines):
            sources.append((file.name, lines))
    out = dict(source=None, records=[], landingZones=[], zonesSource=None, miniMods=[], modsSource=None)
    for source, (records, zones, rules) in sources:
        if records and not out['records']:
            out.update(source=source, records=records)
            if zones: out.update(landingZones=zones, zonesSource=source)
            if rules: out.update(miniMods=rules, modsSource=source)
    for source, (_, zones, rules) in sources:
        if zones and not out['landingZones']: out.update(landingZones=zones, zonesSource=source)
        if rules and not out['miniMods']: out.update(miniMods=rules, modsSource=source)
    # A matching build may explicitly own its family. A bare UPK, INI or pack gives no such authority.
    if found and out['records'] and out['source'] == sources[0][0]:
        import map_identity
        identity = m.get('mapIdentity')
        if isinstance(identity, dict) and identity.get('mode') == 'independent' and not map_identity.problem(identity):
            out['independent'] = True
    return out


# ------------------------------------------------------------------------------------------------- names
def label_of(name):
    """A readable name for a map from its package name: words at its underscores and capitals (EU_GasStation: EU Gas
    Station), as the import suggests it."""
    words = []
    for part in name.split('_'):
        words += re.findall(r'[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+|[A-Z]', part) or [part]
    return ' '.join(w for w in words if w) or name


def _occupied(game, imported):
    """Snapshot for one name search. The writer takes a fresh one under the import lock."""
    installed = set()
    for folder in settings.cooked_folders(game) if game is not None else ():
        try:
            installed.update(p.name.casefold() for p in folder.iterdir())
        except OSError:
            continue
    return installed, {n.casefold() for n in map_sources.library_names(imported)}


def name_taken(name, game, imported, taken=None, copies=(), *, occupied=None):
    """Why the map name `name` can't be the library's, or None: not a map name, too long, a package of the game's of
    that name (either cooked folder, any case), a name the library holds (a map, a stream it keeps), or what
    `taken(names)` says (outputnames.Claims: a project's output names, a build, a file of the install). `copies`: the
    heads of the map's own copies (CIN_DropshipIntros_ of CIN_DropshipIntros_<map>), whose names with `name` must be
    free too."""
    if not map_sources.NAME.fullmatch(name or ''):
        return 'a map name is letters, digits, _ and -, starting with a letter or _'
    if len(name) > NAME_LIMIT:
        return f'a map name has at most {NAME_LIMIT} characters'
    names = [name] + [head + name for head in copies]
    installed, held = occupied or _occupied(game, imported)
    hit = next((n for n in names if f'{n}.upk'.casefold() in installed), None)
    if hit:
        return 'the game has a package of that name' if hit == name else f'the game has a package {hit}'
    hit = next((n for n in names if n.casefold() in held), None)
    if hit:
        return 'your imported maps have a map of that name' if hit == name else f'your imported maps hold {hit}'
    return taken(names) if taken else None


def free_name(stem, game, imported, taken=None, copies=(), *, occupied=None):
    """The first free name from `stem` (cut to NAME_LIMIT, then numbered as a new project's map name is), or None."""
    stem = re.sub(r'[^A-Za-z0-9_-]', '_', stem) or 'Map'
    stem = stem if re.match(r'[A-Za-z_]', stem) else 'Map_' + stem
    occupied = occupied or _occupied(game, imported)
    for n in range(1, 1000):
        tail = '' if n == 1 else f'_{n}'
        candidate = stem[:NAME_LIMIT - len(tail)] + tail
        if name_taken(candidate, game, imported, taken, copies, occupied=occupied) is None:
            return candidate
    return None


def copy_heads(streams, name):
    """The heads of the map's own copies among the streams beside it (`streams`: names): CIN_DropshipIntros_ of
    CIN_DropshipIntros_<name>, URB_PoliceStation_CNH_ of a build's stream copy URB_PoliceStation_CNH_<name>."""
    tail = f'_{name}'.casefold()
    return [s[:-len(name)] for s in streams if s.casefold().endswith(tail) and len(s) > len(tail)]


# ------------------------------------------------------------------------------------------------- what is found
def own_intro(stream, name):
    """The landing intro a stream is when it is the map's own copy (<intro>_<map>: a converted map's, a build's), else
    None."""
    import outputnames
    if stream.casefold() == outputnames.copy_name(outputnames.ROPE_INTRO, name).casefold():
        return 'CIN_FastropeIntros'
    return next((i for i in INTROS if stream.casefold() == f'{i}_{name}'.casefold()), None)


def _intro_names(path, name):
    """Whether the intro package at `path` has a case for the map `name` (kismet_links.intro_anchors), None when it
    can't be read."""
    try:
        paths.use('upk')
        import kismet_links
        return any(k.casefold() == name.casefold() for k in kismet_links.intro_anchors(str(path)))
    except Exception:       # noqa: BLE001 (a landing that can't be read is a note, never a refusal)
        return None


def game_caches(game):
    """The texture caches the install has (its cooked folders' .tfc files, by name in any case)."""
    out = set()
    for folder in settings.cooked_folders(game) if game is not None else ():
        try:
            out |= {p.stem.casefold() for p in folder.glob('*.tfc')}
        except OSError:
            pass
    return out


def read(file, game, imported, taken=None):
    """What the import step shows for the package `file` (see the module notes); nothing is changed. Refused (an
    ImportRefused) only for a file that is not a map package of a game the editor reads."""
    return _inspect(file, game, imported, taken, suggest=True)[0]


def _stamp(files):
    out = []
    for path in sorted(files):
        stat = path.stat()
        out.append((str(path), stat.st_size, stat.st_mtime_ns))
    return out


def _config_stamp(path):
    """Only the map and possible record sources. Other packages beside them can number in the thousands."""
    files = [path] + [p for p in path.parent.iterdir() if p.suffix.casefold() in ('.ini', '.txt')]
    files.extend(folder / 'manifest.json' for folder in (path.parent, path.parent.parent)
                 if (folder / 'manifest.json').is_file())
    return _stamp(files)


def _inspect(file, game, imported, taken, *, suggest=False):
    path = Path(str(file or '')).expanduser()
    if not str(file or '').strip() or path.suffix.lower() != '.upk' or not path.is_file():
        refuse(404, 'Choose a map package (a .upk file).', 'import-file')
    stamp = _config_stamp(path)
    facts = package_facts(path)
    stem = path.stem
    found = records_beside(path, stem, game)
    kinds = [maplist.mission_of(r) for r in found['records']]
    streams, landing = [], None
    for stream in dict.fromkeys(s for r in found['records'] for s in mapsini.slot_streams(r)):
        in_game = game is not None and any((f / f'{stream}.upk').is_file() for f in settings.cooked_folders(game))
        beside = (path.parent / f'{stream}.upk').is_file()
        # (with no install known, a stream not beside it is left as it is: 'unknown')
        state = 'game' if in_game else 'beside' if beside else 'missing' if game is not None else 'unknown'
        row = dict(name=stream, state=state, patch=mapsini.is_patch(stream))
        intro = own_intro(stream, stem) or (stream if stream in INTROS else None)
        if intro and landing is None:
            where = path.parent / f'{stream}.upk' if state == 'beside' else (
                next((f / f'{stream}.upk' for f in settings.cooked_folders(game) if (f / f'{stream}.upk').is_file()), None)
                if state == 'game' else None)
            landing = dict(stream=stream, state=state, own=bool(own_intro(stream, stem)),
                           names=_intro_names(where, stem) if where else None)
            row['landing'] = True
        streams.append(row)
    heads = copy_heads([s['name'] for s in streams if s['state'] == 'beside'], stem)
    occupied = _occupied(game, imported) if suggest else None
    why = name_taken(stem, game, imported, taken, heads, occupied=occupied) if suggest else None
    have = game_caches(game)
    # (inside: whether the import can put a cache beside it inside the map: not where an unconverted Enemy Unknown
    # map's textures keep empty mip entries, which can't be written inline)
    caches = [dict(name=c, textures=n, state='beside' if (path.parent / f'{c}.tfc').is_file() else 'missing',
                   inside=not facts['emptyTop'])
              for c, n in sorted(facts['caches'].items()) if c.casefold() not in have]
    notes = []
    if facts['actorListUnreadable']:
        notes.append(map_sources.ACTOR_LIST_NOTE)
    for s in streams:
        if s['state'] == 'missing':
            notes.append(f"Its records stream {s['name']}, which " + (
                "is one of Long War's patch levels this install lacks" if s['patch'] else 'neither the game nor its folder has')
                + ': it is taken out of the records.')
    for c in caches:
        if c['state'] == 'missing':
            notes.append(f"{c['textures']} of its textures lie in {c['name']}.tfc, which is not beside it: the editor "
                         "draws them grey, and the game shows them only where that cache is in its own folder.")
    empty = facts['emptyTop']
    unconverted = len(empty) >= UNCONVERTED or bool(facts['floorsUnlisted'])
    if unconverted:
        notes.append(map_sources.UNCONVERTED_NOTE + " for Enemy Within ("
                     + ', '.join(([f'{len(empty)} textures keep their largest mip elsewhere'] if empty else [])
                                 + (['its buildings list no piece on their floors'] if facts['floorsUnlisted'] else []))
                     + "): it draws wrong in Enemy Within, black patches close up among it, and it lends no pieces "
                       "to other maps (the Add panel's All maps leaves it out).")
    elif empty:
        notes.append(f"{len(empty)} of its textures keep{'s' if len(empty) == 1 else ''} an empty largest mip, as Enemy "
                     "Unknown's cook left its own "
                     f"({', '.join(n.split('.')[-1] for n in empty[:3])}{', ...' if len(empty) > 3 else ''}): Enemy Within "
                     "may draw them black close up.")
    if found['records'] and (landing is None or landing['names'] is False):
        notes.append('No landing intro its records stream has a case for this map: its battles start without the '
                     'Skyranger\'s fly-in, and a build on it streams the intro as it is.')
    if not found['records']:
        notes.append('No record of it was found beside the file: tick the missions it serves, and its records are '
                     'made from the game\'s own (landing with the game\'s intro, which has no case for it: no fly-in).')
    sidecars = [path.parent / (row['name'] + suffix) for rows, suffix in ((streams, '.upk'), (caches, '.tfc'))
                for row in rows if row['state'] == 'beside']
    stamp += _stamp(sidecars)
    preview = hashlib.sha256(json.dumps([facts['sha256'], stamp, found, streams, caches], sort_keys=True).encode()).hexdigest()
    shown = dict(file=str(path), fileName=path.name, size=facts['size'], licensee=facts['licensee'], preview=preview,
                actorListUnreadable=facts['actorListUnreadable'],
                format='eu' if facts['licensee'] == 59 else 'ew', unconverted=unconverted,
                name=dict(value=stem, free=why is None, why=why,
                          suggestion=None if why is None else free_name(stem, game, imported, taken, heads, occupied=occupied)),
                label=label_of(stem),
                records=dict(source=found['source'], count=len(found['records']),
                             missions=[dict(group=g, type=t, label=l) for g, t, l in kinds],
                             landingZones=len(found['landingZones']), zonesSource=found['zonesSource'],
                             miniMods=len(found['miniMods'])),
                landing=landing, streams=streams, caches=caches, gameCaches=any(c.casefold() in have for c in facts['caches']),
                notes=notes, missionKinds=[dict(kind=k, label=missions.label(k), lwr=bool(v.get('lwr')),
                                                ship=bool(v.get('ufo')), needs=v.get('needs'))
                                           for k, v in missions.ADDED_KINDS.items()],
                library=str(imported) if imported else None)
    return shown, found, stamp, sidecars, facts['sha256']


# ------------------------------------------------------------------------------------------------- the import
def renamed(line, old, new, copies=None, *, independent=False):
    """A config line with the map's name `old` set to `new`: a record's Name (and the head of its display name, where
    it is the map's name: '<old> (Fast Food) |0'; the rest as it was), a zone's MapName, a rule's Map, and the streams of
    `copies` ({old name: new name}: the map's own copies) as named there."""
    if old == new:
        return line
    out = line
    if out.lstrip().startswith('Maps=('):
        out = mapsini.set_field(out, 'Name', new)
        if independent and (mapsini.field(out, 'MapFamily') or '').casefold() == old.casefold():
            out = mapsini.set_field(out, 'MapFamily', new)
        display = mapsini.field(out, 'DisplayName') or ''
        if display.casefold().startswith(f'{old} ('.casefold()):
            out = mapsini.set_field(out, 'DisplayName', new + display[len(old):])
    out = mapsini.renamed_maps(out, {old: new, **{k: v for k, v in (copies or {}).items() if k != v}})
    out = re.sub(r'((?<![A-Za-z])Map\s*=\s*")%s("\s*\))' % re.escape(old), lambda m: m.group(1) + new + m.group(2), out,
                 flags=re.IGNORECASE)
    return out


def made_records(game, name, picked):
    """Records for a map with none, one per mission kind in `picked` (missions.ADDED_KINDS keys), from the install's
    own: its first abduction record (else its first), named for the map, streaming the game's landing intro alone, each
    kind made from it as an added kind is (missions.added_record), its display name '<name> (<mission>)' with the
    install's ending (' |0' on LWR)."""
    import installs
    lines = maplist.records(installs.maps_text(game)) if game is not None else []
    if not lines:
        refuse(409, 'The game install has no map record to make this map\'s records from.', 'import-records')
    template = next((l for l in lines if maplist.record_kind(l) == ('Abduction', 'None')), lines[0])
    template, _ = mapsini.drop_streams(template, lambda s: s not in ('CIN_DropshipIntros',))
    tail = ' |0' if re.search(r'\|\d+$', mapsini.field(template, 'DisplayName') or '') else ''
    template = mapsini.set_field(mapsini.set_field(template, 'Name', name), 'MapFamily', name)
    out = []
    for kind in picked:
        spec = missions.ADDED_KINDS[kind]
        entry = dict(kind=kind, **({'ship': missions.UFO_TYPES[0]} if spec.get('ufo') else {}))
        line = missions.added_record(template, entry)
        line = mapsini.set_field(line, 'DisplayName', f'{name} ({missions.label(kind)}){tail}')
        if mapsini.unquoted(line, 'bInRotation') is not None:
            line = mapsini.set_field(line, 'bInRotation', 'True' if spec.get('rotation') else 'False', quoted=False)
        out.append(line.strip())
    return out


def _move_inside(src, dst, caches, folder, work, keep=False):
    """The package `src` with its own texture caches (`caches`: names, each <name>.tfc in `folder`) moved inside it
    (inline_lighting.inline, the plain textures too), then compressed as a build's packages are
    (package_edit.compress_package): written to `dst`. `keep`: a cache whose textures can't be written inline is left
    out (a map of Enemy Unknown's format), else that is an error. {moved: [{cache, textures, mips, bytes}], kept:
    [{cache, why}]}."""
    paths.use('bake')
    import inline_lighting
    import package_edit
    current, moved, kept = Path(src), [], []
    for k, cache in enumerate(caches):
        out = Path(work) / f'inside-{k}.upk'
        try:
            done = inline_lighting.inline(current, out, cache=cache, tfc=Path(folder) / f'{cache}.tfc', echo=lambda *_: None,
                                          classes=INLINED)
        except inline_lighting.NotNamed:
            continue
        except ValueError as error:          # (inline_lighting's refusals, the package reader's FormatError)
            if not keep:
                raise
            kept.append(dict(cache=cache, why=str(error)))
            continue
        moved.append({key: done[key] for key in ('cache', 'textures', 'mips', 'bytes')})
        current = out
    if current == Path(src):
        shutil.copyfile(src, dst)
    else:
        package_edit.compress_package(str(current), str(dst))
        if not Path(dst).is_file():
            shutil.copyfile(current, dst)
    return dict(moved=moved, kept=kept)


def import_map(file, request, game, imported, taken=None, *, refresh_taken=None):
    """The map `file` copied into the library `imported` (see the module notes). `request`: {name, label, missions}:
    the name (the package's, or another where it is taken), the label, and the mission kinds ticked where no record
    was found. The new entry (map_sources.read_entry), with `notes`."""
    if imported is None:
        refuse(409, 'This editor has no folder for imported maps.', 'import-library')
    request = request if isinstance(request, dict) else {}
    found, beside, stamp, sidecars, source_digest = _inspect(file, game, imported, taken)
    if 'preview' in request and request['preview'] != found['preview']:
        refuse(409, 'The map or its companion files changed. Choose it again to review them.', 'import-changed')
    path = Path(found['file'])
    old = path.stem
    name = request.get('name') or found['name']['value']
    if not isinstance(name, str):
        refuse(400, 'Send the map\'s name.', 'import-request')
    copies = [s for s in found['streams'] if s['state'] == 'beside']
    heads = copy_heads([s['name'] for s in copies], old)
    own = {s['name']: s['name'][:-len(old)] + name if copy_heads([s['name']], old) else s['name'] for s in copies}
    label = request.get('label') if isinstance(request.get('label'), str) and request['label'].strip() else found['label']
    label = re.sub(r'\s+', ' ', label).strip()[:80]
    notes = list(found['notes'])
    if beside['records']:
        records = [renamed(r, old, name, own, independent=beside.get('independent', False)) for r in beside['records']]
    else:
        picked = [k for k in request.get('missions') or [] if isinstance(k, str) and k in missions.ADDED_KINDS]
        records = made_records(game, name, list(dict.fromkeys(picked))) if picked else []
    gone = [s['name'] for s in found['streams'] if s['state'] == 'missing']
    if gone:
        kept = []
        for r in records:
            r, _ = mapsini.drop_streams(r, gone)
            kept.append(r)
        records = kept
    zones = [renamed(z, old, name) for z in beside['landingZones']]
    rules = [renamed(m, old, name) for m in beside['miniMods']]
    library = Path(imported)
    with LOCK:
        why = name_taken(name, game, imported, refresh_taken() if refresh_taken else taken, heads)
        if why:
            refuse(409, f'The name {name} can\'t be used: {why}.', 'import-name')
        library.mkdir(parents=True, exist_ok=True)
        scratch = library / f'.import-{uuid.uuid4().hex[:12]}'
        scratch.mkdir()
        try:
            work = scratch / '.work'
            work.mkdir()
            target = scratch / f'{name}.upk'
            inside = [c['name'] for c in found['caches'] if c['state'] == 'beside']
            done = _move_inside(path, target, inside, path.parent, work, keep=found['licensee'] == 59) if inside else {}
            moved = done.get('moved') or []
            for k in done.get('kept') or []:
                notes.append(f"{k['cache']}.tfc could not be put inside the map ({k['why']}): it is kept beside it for "
                             "the editor, and builds and plays on the map lack those textures in the game.")
            if not inside:
                shutil.copyfile(path, target)
            kept_caches = []
            for c in found['caches']:
                if c['state'] == 'beside' and c['name'] not in [m['cache'] for m in moved]:
                    shutil.copyfile(path.parent / f"{c['name']}.tfc", scratch / f"{c['name']}.tfc")
                    kept_caches.append(f"{c['name']}.tfc")
            streams = []
            for s in copies:
                src = path.parent / f"{s['name']}.upk"
                if own[s['name']] != s['name']:
                    streams.append(_renamed_copy(src, scratch / f"{own[s['name']]}.upk", old, name, notes,
                                                 landing=bool(own_intro(s['name'], old))))
                else:
                    shutil.copyfile(src, scratch / src.name)
                    streams.append(src.name)
            shutil.rmtree(work, ignore_errors=True)
            digest = _file_digest(target)
            if (not moved and digest != source_digest) or _config_stamp(path) + _stamp(sidecars) != stamp:
                refuse(409, 'The map or its companion files changed during import. Choose it again.', 'import-changed')
            doc = dict(schema=map_sources.SCHEMA, schemaVersion=map_sources.SCHEMA_VERSION, name=name, label=label,
                       records=records, landingZones=zones, miniMods=rules,
                       source=dict(file=path.name, size=found['size'], sha256=source_digest,
                                   importedAt=time.strftime('%Y-%m-%dT%H:%M:%S')),
                       licensee=found['licensee'], sha256=digest, notes=notes, streams=[s for s in streams if s],
                       caches=kept_caches, **({'inside': moved} if moved else {}),
                       **({'actorListUnreadable': True} if found['actorListUnreadable'] else {}),
                       **({'unconverted': True} if found.get('unconverted') else {}),
                       **({'recordsFrom': beside['source']} if beside['source'] else {}))
            (scratch / map_sources.MAP_FILE).write_text(json.dumps(doc, indent=1) + '\n', encoding='utf-8', newline='\n')
            atomic_files.replace(scratch, library / name)
        except BaseException:
            shutil.rmtree(scratch, ignore_errors=True)
            raise
    entry = map_sources.read_entry(library / name)
    if entry is None:
        refuse(500, f'{name} was copied but its folder does not read back.', 'import-readback')
    return entry


def _renamed_copy(src, dst, old, new, notes, landing=False):
    """One of the map's own copies (<stream>_<old>) written as `dst`, named for the map's new name `new`: its cases and
    level actions naming the old names given the new ones (intro_copy.make: a landing's case for the map and its own
    unload, a moved mission level's switches); one with none is copied as it is. A landing copy that can't be read
    for them is copied too, with a note (`landing`). Its file name."""
    paths.use('bake')
    import intro_copy
    dst = Path(dst)
    why = None
    try:
        intro_copy.make(src, dst, old, new)
    except Exception as error:      # noqa: BLE001 (a copy that can't be renamed inside is copied as it is)
        why = str(error) or type(error).__name__
    if not dst.is_file():
        shutil.copyfile(src, dst)
        if landing and why:
            notes.append(f'{src.name} could not be given the new name inside ({why}): it is copied as {dst.name}, and '
                         'the map\'s battles start without the Skyranger\'s fly-in.')
    return dst.name


# ------------------------------------------------------------------------------------------------- removal
def remove(imported, name):
    """The library map `name`'s folder moved to <library>/.workshop/deleted/<name> <time> (kept, not erased: the way a
    deleted prefab goes). {kept: the folder it went to}. Its exports stay in the cache."""
    entry = map_sources.library_entry(imported, name)
    if entry is None:
        refuse(404, f'No imported map is called {name}.', 'import-missing')
    if entry.get('generated'):
        refuse(409, 'This starting layout belongs to New map projects and cannot be removed as an import.', 'blank-source')
    kept = Path(imported).joinpath(*map_sources.REMOVED)
    with LOCK:
        kept.mkdir(parents=True, exist_ok=True)
        target = kept / f'{entry["name"]} {time.strftime("%Y-%m-%d %H%M%S")}'
        for n in range(2, 100):
            if not target.exists(): break
            target = kept / f'{entry["name"]} {time.strftime("%Y-%m-%d %H%M%S")} ({n})'
        atomic_files.replace(entry['folder'], target)
    return dict(name=entry['name'], kept=str(target))


# ------------------------------------------------------------------------------------------------- read by a workspace
# A map maker's workspace takes an imported map a project of the user's is made on, or takes pieces from, into its own
# library of imported maps (the map maker's fetch-map): the map's folder as the library keeps it, file by file, each
# asked for by its SHA-256 (viewer.py: GET /maps/<name>/imported.json and GET /maps/<name>/imported/<file>). Only the
# files its map.json names are served (its package, the streams and texture caches it keeps beside it, map.json itself),
# never another path, and nothing of the library is written.
DIGEST = re.compile(r'[0-9a-f]{64}')


def plain_file(name):
    """Whether `name` is a file name alone: no folder, no drive, no `..`."""
    return (isinstance(name, str) and name not in ('', '.', '..') and Path(name).name == name
            and not any(c in name for c in '/\\:'))


def shared_files(entry):
    """[(file name, role)] of a library map, as its map.json names them: its package, its streams, its texture caches
    kept beside it, and map.json."""
    return ([(f'{entry["name"]}.upk', 'package')] + [(s, 'stream') for s in entry['streams']]
            + [(c, 'cache') for c in entry['caches']] + [(map_sources.MAP_FILE, 'record')])


def _file_digest(path):
    with open(path, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def _asked_digest(value, required):
    if value is None and not required:
        return None
    if not isinstance(value, str) or not DIGEST.fullmatch(value):
        refuse(400, 'Name the file by its SHA-256 (sha256=<64 hex digits>).', 'import-request')
    return value


def shared(imported, name, digest=None):
    """What a workspace may copy of the library map `name`: dict(name, label, sha256 (its package's, read now),
    recorded (what map.json says it is), licensee, files [{file, role, size, sha256}], missing [{file, role}]: a file
    its map.json names that is not there, or is no file name). `digest`: the package's SHA-256 the caller expects; another
    is refused (409, `found`). 404 when the library has no such map."""
    entry = map_sources.library_entry(imported, name)
    if entry is None:
        refuse(404, f'Your imported maps have no {name}.', 'import-missing')
    if entry.get('generated'):
        refuse(409, 'Recreate this New map source locally from the project recipe.', 'blank-source')
    digest = _asked_digest(digest, False)
    files, missing = [], []
    for file, role in shared_files(entry):
        path = entry['folder'] / file if plain_file(file) else None
        if path is None or not path.is_file():
            missing.append(dict(file=file, role=role))
            continue
        files.append(dict(file=file, role=role, size=path.stat().st_size, sha256=_file_digest(path)))
    package = next((f['sha256'] for f in files if f['role'] == 'package'), None)
    if digest is not None and digest != package:
        raise ImportRefused(409, f'Your imported {entry["name"]} is another file ({(package or "none")[:12]}), not '
                                 f'{digest[:12]}.', code='import-changed', found=package)
    return dict(name=entry['name'], label=entry['label'], sha256=package, recorded=entry.get('sha256'),
                licensee=entry.get('licensee'), files=files, missing=missing)


def shared_file(imported, name, file, digest):
    """The path of one file of the library map `name` that a workspace copies: a file its map.json names (shared_files),
    whose bytes are `digest` now. 404 for any other name or a file not there, 409 (`found`) for other bytes."""
    entry = map_sources.library_entry(imported, name)
    if entry is None:
        refuse(404, f'Your imported maps have no {name}.', 'import-missing')
    if entry.get('generated'):
        refuse(409, 'Recreate this New map source locally from the project recipe.', 'blank-source')
    digest = _asked_digest(digest, True)
    named = {f.casefold(): f for f, _ in shared_files(entry) if plain_file(f)}
    found = named.get(file.casefold()) if isinstance(file, str) else None
    path = entry['folder'] / found if found else None
    if path is None or path.resolve().parent != entry['folder'].resolve() or not path.is_file():
        refuse(404, f'{file} is no file of the imported map {entry["name"]}.', 'import-file')
    now = _file_digest(path)
    if now != digest:
        raise ImportRefused(409, f'{found} of {entry["name"]} is another file now ({now[:12]}), not {digest[:12]}.',
                            code='import-changed', found=now)
    return path


# ------------------------------------------------------------------------------------------------- the server's side
def pieces_of(document, name):
    """How many records of a project or prefab `document` name a piece, effect, sound or flare of the map `name` (any
    case) as where they come from (`from`, a copy's `donor`): the records the Build leaves out while the map is not
    imported."""
    key, count = str(name).casefold(), 0

    def walk(value):
        nonlocal count
        if isinstance(value, dict):
            for field in ('from', 'donor'):
                ref = value.get(field)
                if isinstance(ref, dict) and str(ref.get('package') or '').casefold() == key:
                    count += 1
                    break
            for v in value.values():
                if isinstance(v, (dict, list)):
                    walk(v)
        elif isinstance(value, list):
            for v in value:
                walk(v)
    walk(document)
    return count


class Imports:
    """The routes' side (viewer.py handle_imports): the library `imported`, the server's live catalogue (`live`: its
    catalogue gains a map at once, and loses a removed one), the projects (the names a project or a build holds, and
    the projects on a removed map or placing its pieces), the prefab library (the prefabs holding a removed map's
    pieces) and how a file dialog is opened (`pick`; tests give their own)."""

    def __init__(self, live, imported, projects=None, pick=browse, prefabs=None):
        self.live, self.imported, self.projects, self.pick = live, Path(imported) if imported else None, projects, pick
        self.prefabs = prefabs
        self.removed = {}       # name (folded) -> the catalogue entry of a map taken out: its exports, for an import again

    def game(self):
        player = self.live.player
        try:
            game, _ = settings.game_install(player.settings) if player is not None else (None, None)
        except (OSError, ValueError):
            game = None
        return game

    def taken(self):
        """What a project or a build holds (outputnames.Claims through the projects' names service), or None."""
        service = getattr(self.projects, 'names', None) if self.projects is not None else None
        if service is None:
            return None
        try:
            claims, _ = service.claims()
        except ProjectError:
            return None
        return claims.taken

    def browse(self):
        """{files: every file picked, file: the first or None}."""
        files = picked(self.pick())
        return dict(file=files[0] if files else None, files=files)

    def read(self, request):
        file = request.get('file') if isinstance(request, dict) else None
        return read(file, self.game(), self.imported, self.taken())

    def start(self, request):
        """The import (import_map), then the map listed at once (with_install for the one map: its export of this
        file if the cache has one, else prepared on first open)."""
        if not isinstance(request, dict):
            raise ProjectError(400, 'Send {file, name, label, missions}.')
        game = self.game()
        entry = import_map(request.get('file'), request, game, self.imported, refresh_taken=self.taken)
        import catalogue
        from export import EXPORT_VERSION
        fresh = self.listed(entry)
        current = EXPORT_VERSION if self.live.exports else None
        shown = catalogue.public_catalogue(dict(defaultMap=None, maps={entry['name']: fresh}), current)['maps'][0]
        return dict(map=shown, notes=entry['notes'], folder=str(entry['folder']), library=self.lend(entry))

    def lend(self, entry):
        """The library of pieces told of a map just imported (library.LibraryRunner.merge: scanned alone and merged
        into its index in the background, so its pieces are listed): dict(merging) for the answer."""
        import library as pieces_library
        runner = getattr(self.live, 'library', None)
        if runner is None or not pieces_library.lends(entry):
            return dict(merging=False)
        job = runner.merge(entry['name'])
        return dict(merging=bool(job))

    def listed(self, entry, prepared=None):
        """The library's new map put into the live catalogue (catalogue.with_install, as the server lists a map of the
        library), in label order: its catalogue entry."""
        import catalogue
        info = map_sources.listing(entry, self.game())
        exports = self.live.exports
        digests = getattr(exports, 'digests', None)
        lock = self.live.player.lock if self.live.player is not None else LOCK

        def digest(_):
            # (the export of this file, where the cache has one: an import again of a map exported before)
            try:
                return digests.digest(entry['package'])
            except OSError:
                return None
        # A restart while this map was removed hides its cached generations from the
        # live list. Only reconsider a matching generation under this map's own name.
        if (prepared is None and info.get('importSource') and digests and getattr(exports, 'cache', None)
                and (Path(exports.cache) / entry['name']).is_dir() and entry['name'].casefold() not in self.removed):
            try:
                sha, _ = digests.digest(entry['package'])
                key = catalogue.import_key(info.get('importSource'), digests)
                cached = catalogue.matching_scene(exports.cache, entry['name'], sha, key)
                if cached:
                    prepared = cached[0]
            except (OSError, ValueError):
                pass  # leave it for first open
        with lock:
            maps = self.live.catalogue['maps']
            known = next((n for n in maps if n.casefold() == entry['name'].casefold()), None)
            was = maps[known] if known else self.removed.pop(entry['name'].casefold(), None)
            if prepared is not None:
                was = dict(prepared, candidates={prepared['sha256']: prepared})
            base = dict(defaultMap=None, maps={(known or was['id']): was} if was else {})
            fresh = catalogue.with_install(base, {entry['name']: info}, digest if digests is not None else None,
                                           files=digests)['maps'][entry['name']]
            if known and known != entry['name']:
                maps.pop(known)
            maps[entry['name']] = fresh
            ordered = sorted(maps.items(), key=lambda pair: pair[1]['label'].casefold())     # by label, as listed
            maps.clear()
            maps.update(ordered)
        return fresh

    def projects_on(self, name):
        if self.projects is None:
            return []
        try:
            return [dict(id=p['id'], name=p.get('name')) for p in self.projects.list()
                    if str(p.get('map') or '').casefold() == name.casefold()]
        except (OSError, ProjectError):
            return []

    def uses(self, name):
        """What uses the library's map `name` (Remove's question; the import map lending plan, 3.4): dict(projects: the
        projects on it, placing: the other projects that place pieces of it, prefabs: the prefabs that hold pieces of
        it), each [{id, name}] with `pieces` (pieces_of) for the last two."""
        if self.imported is None or map_sources.library_entry(self.imported, name) is None:
            raise ProjectError(404, f'Your imported maps have no {name}.')
        out = dict(projects=self.projects_on(name), placing=[], prefabs=[])
        on = {p['id'] for p in out['projects']}
        for store, field in ((self.projects, 'placing'), (self.prefabs, 'prefabs')):
            if store is None:
                continue
            try:
                listed = store.list()
            except (OSError, ProjectError):
                continue
            for p in listed:
                if p.get('id') in on:
                    continue
                try:
                    document = store.load(p['id'])
                except (OSError, ProjectError, KeyError):
                    continue
                count = pieces_of(document, name)
                if count:
                    out[field].append(dict(id=p['id'], name=p.get('name'), pieces=count))
        return out

    def shared(self, name, digest=None):
        """What a workspace may copy of the library's map `name` (shared): GET /maps/<name>/imported.json."""
        if self.imported is None:
            refuse(404, 'This editor has no imported maps.', 'import-missing')
        return shared(self.imported, name, digest)

    def shared_file(self, name, file, digest):
        """The path of a file of it a workspace copies (shared_file): GET /maps/<name>/imported/<file>."""
        if self.imported is None:
            refuse(404, 'This editor has no imported maps.', 'import-missing')
        return shared_file(self.imported, name, file, digest)

    def remove(self, name):
        if self.imported is None:
            raise ProjectError(404, 'This editor has no imported maps.')
        uses = self.uses(name) if map_sources.library_entry(self.imported, name) is not None else None
        done = remove(self.imported, name)
        lock = self.live.player.lock if self.live.player is not None else LOCK
        with lock:
            catalogue = self.live.catalogue
            gone = next((n for n in catalogue['maps'] if n.casefold() == done['name'].casefold()), None)
            if gone and catalogue['maps'][gone].get('imported'):
                self.removed[gone.casefold()] = catalogue['maps'].pop(gone)
                if catalogue.get('defaultMap') == gone:
                    catalogue['defaultMap'] = next((n for n, e in catalogue['maps'].items() if e.get('root')), None)
        # the library of pieces: the map's own entries out of its index at once (library.LibraryRunner.drop)
        runner = getattr(self.live, 'library', None)
        dropped = bool(runner.drop(done['name'])) if runner is not None else False
        return dict(done, projects=self.projects_on(done['name']), library=dict(dropped=dropped),
                    placing=(uses or {}).get('placing') or [], prefabs=(uses or {}).get('prefabs') or [])
