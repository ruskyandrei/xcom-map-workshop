"""Discovery, identity and package reuse shared by library scans and reads."""
import hashlib
import os
import re
import struct
import uuid
from pathlib import Path

from projects import ProjectError
from settings import game_cooked


LEVEL = 'TheWorld.PersistentLevel'
NAME = re.compile(r'[A-Za-z_][A-Za-z0-9_-]*')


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
    if entry.get('generated'):
        return False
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


_DIGESTS = {}
_DONORS = {}        # donors(): game folder -> (what the install looked like, the list)


def digest_of(path):
    """A map's SHA-256, worked out once for the file as it is (its size and time): every piece read asks for it."""
    stat = Path(path).stat()
    key = (str(path), stat.st_mtime_ns, stat.st_size)
    if key not in _DIGESTS:
        _DIGESTS[key] = sha256(path)
    return _DIGESTS[key]


def donor_path(game, package, shared, what='the effect comes'):
    """The file of the donor map `package`, the install's or the library of imported maps' (share(): `shared` given
    its donors first where the library counts), ProjectError 404 donor-missing when there is none, saying `what`
    comes from it."""
    share(game, None, shared)
    path = next((p for name, _, p in shared['donors'] if name.lower() == str(package).lower()), None)
    if path is None:
        raise _missing(package, what, shared)
    return path


def part_of(path):
    """A temporary file beside `path`, of its own name (two writers never share one)."""
    return path.with_name('%s.%s.part' % (path.name, uuid.uuid4().hex[:8]))
