"""Where a game material named by its path comes from, for the map being built (the asset library plan, 11.2): one rule
for every material the Build brings into a map by its path.

In order of preference, for each path:

1. **here**: the destination holds it (its export, or its import of a package the game always loads), or an earlier
   bring of this Build brought it: nothing is brought. A destination's own version that differs from the index's is
   still the one drawn (a map holds one object of a path); the source names what differs.
2. **startup**: a package the game always loads before any map (ALWAYS_LOADED; T-32: a map's imports are found only in
   those) holds it as an export, read from that package's tables: the destination imports it.
3. **holder**: of its holders in the material index, the map whose copy adds the fewest bytes to the destination
   (transplant.closure against it: what the destination holds is not brought again), then the fewest objects, then the
   index's order (game maps first, then the bytes a copy brings into an empty map), then the package's name: the same
   answer for the same install whatever order the maps are read in. A holder whose copy is not the index's is rejected
   with what differs: the maps the index found holding another version (its `differing`), and any whose file, opened,
   holds the path with another parent, static switches as it draws, scalar or vector value down its chain, texture a
   parameter binds, physical material, or bound texture of another format or size (T-31 found such exceptions to
   identical content). At most `limit` holders of different weights are opened.

A **pinned** source (a skin's map, a face look's donor map: what the catalogue placed) is the map named, as it is.

  lookup(cache, game, wanted, imported, index)  ({path: index entry or None}, notes) for the paths and their chains'
                                                materials: read cold from the holders where the cache has no index,
                                                which the notes say, naming what makes it
  always_loaded(game)                           {path: (package, class)} of the materials the always-loaded packages hold
  choose(dest, wanted, entries, opener, ...)    {path: source} by the rule above
  bring(dest, sources, opener)                  the sources' materials brought into the map `dest` grows, each holder's
                                                in one closure, each dependency once; startup imports added
  named_sources(copies), stage_named(dest, copies, opener)   the sources a native edit's copies name over their slots
                                                (`materialSlots`, stage M2's trial hook), and those brought
  changed(sources)                              the paths whose chosen map's file is no longer the one chosen
  missing(dest, donor, refs, wanted)            a pinned donor's materials the destination lacks (preference 1 alone)
  bring_roots(dest, donor, roots)               those brought (wall_faces.stage's two lookups)
  find(p, path)                                 a material's export or import in the package `p` by its path, or 0
  describe(p, path), reference(entry, entries), differs(a, b)   what the comparison reads

A source is dict(path, how (here | startup | holder | pinned | unavailable), package, file, sha256, cls, bytes and
objects (what it adds to the destination), differs, notes [{code, words}], rejected [{package, why, differs}]); an
unavailable one adds code and words: `not-indexed` (no map read holds it), `not-held` (a pinned map lacks it), `level`
(a map's own instance under its level), `refused` (no holder's copy can be brought), `no-compatible` (every holder's
copy is another version).
"""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import paths  # noqa: E402
paths.use('bake', 'viewer', 'upk')
from material_control import ALWAYS_LOADED  # noqa: E402  (the packages the game loads before any map, T-32)

MATERIAL_CLASSES = ('Material', 'MaterialInstanceConstant', 'MaterialInstanceTimeVarying')
LIMIT = 4           # holders of different weights opened at most for one path
SCAN = 'mapmaker looks material --scan'
COMPARED = ('cls', 'parent', 'switches', 'textures', 'phys')


class Unavailable(ValueError):
    """A material by name that can't be had for the map: `code` (the module's), `path`."""

    def __init__(self, code, path, words):
        super().__init__(words)
        self.code, self.path = code, path


def find(p, path):
    """A material's export or import in `p` by its path (package.group.name, any case), or 0: the material of that
    path (an object of that path of another class is none); else, the path's first part being the map's own name, the
    map's own material of the rest of it (a map saves its own objects without its name); else the one material whose
    path ends in it (a path given without its package; where two packages hold one, none, as nothing says which). A
    path with a package never finds another package's material of the same name."""
    want = path.lower()
    hit = p.by_name.get(path)
    if hit and p.cls(hit) in MATERIAL_CLASSES:
        return hit
    named = list(p.by_name.items()) + [(p.name(-i), -i) for i in range(1, len(p.imports) + 1)]
    materials = [(name.lower(), index) for name, index in named if p.cls(index) in MATERIAL_CLASSES]
    found = next((index for name, index in materials if name == want), 0)
    if found:
        return found
    head, _, rest = want.partition('.')
    if rest and head == Path(p.path).stem.lower():
        found = next((index for name, index in materials if name == rest), 0)
        if found:
            return found
    under = [index for name, index in materials if name.endswith('.' + want)]
    return under[0] if len(under) == 1 else 0


def held(p, path):
    """`p`'s own export or import of exactly `path` (any case) of a material class, or 0: what preference 1 reads
    (find's looser matches are for a skin's spelling, not for a path the index names)."""
    hit = p.by_name.get(path)
    if hit and p.cls(hit) in MATERIAL_CLASSES:
        return hit
    want = path.lower()
    for i in range(1, len(p.exports) + 1):
        if p.paths[i - 1].lower() == want and p.cls(i) in MATERIAL_CLASSES:
            return i
    for i in range(1, len(p.imports) + 1):
        if p.cls(-i) in MATERIAL_CLASSES and p.name(-i).lower() == want:
            return -i
    return 0


def brought(dest, path):
    """The destination's export of `path` an earlier bring of this Build added (transplant.Destination.assets), or 0."""
    return next((dest.assets[(cls, path)] for cls in MATERIAL_CLASSES if dest.assets.get((cls, path))), 0)


# ---------------------------------------------------------------------------------------------------- what is compared
def describe(p, path):
    """What the package `p` holds of the material `path`, in the form the comparison reads: dict(cls, parent, switches
    (as it draws: its root's defaults under its nearest permutation's), textures (the texture each parameter draws
    with, down its chain), phys, links {link: dict(scalars, vectors)} (each instance of its chain `p` holds), formats
    {texture: [format, size]} (those `p` holds), rootHeld), or None where `p` holds no export of it."""
    import material_facts
    import material_rows
    i = p.by_name.get(path)
    if not i or p.cls(i) not in MATERIAL_CLASSES:
        return None
    records, link = {}, path
    while link and link not in records:
        j = p.by_name.get(link)
        if not j or p.cls(j) not in MATERIAL_CLASSES:
            break
        records[link] = material_facts.material_record(p, j)
        link = records[link].get('parent')
    links = material_facts.chain(records, path)
    rec = records[path]
    textures = material_rows.effective_textures(records, links)
    formats = {}
    for t in sorted({t for t in textures.values() if t}):
        k = p.by_name.get(t)
        if k and p.cls(k) in material_facts.TEXTURE_CLASSES:
            tr = material_facts.texture_record(p, k)
            formats[t] = [tr.get('format'), tr.get('size')]
    return dict(cls=rec['cls'], parent=rec.get('parent'), switches=material_rows.switches(records, links),
                textures=textures, phys=rec.get('phys'), formats=formats,
                links={x: dict(scalars=dict(records[x].get('scalars') or {}), vectors=dict(records[x].get('vectors') or {}))
                       for x in links if records.get(x, {}).get('cls') not in (None, 'Material')},
                rootHeld=(records.get(links[-1]) or {}).get('cls') == 'Material')


def reference(entry, entries=None):
    """An index entry (material_rows.entry) in describe's form: what a compatible holder's copy must be. `entries`
    {path: entry} gives its chain's instances' values (those missing are not compared)."""
    chain = entry.get('chain') or [entry['path']]
    params = entry.get('parameters') or {}
    links = {}
    for link in chain[:-1] if entry.get('rootHeld') else chain:
        e = entry if link == entry['path'] else (entries or {}).get(link)
        if e and e.get('cls') != 'Material':
            p = e.get('parameters') or {}
            links[link] = dict(scalars=dict(p.get('scalars') or {}), vectors=dict(p.get('vectors') or {}))
    return dict(cls=entry['cls'], parent=chain[1] if len(chain) > 1 else None, switches=dict(entry.get('switches') or {}),
                textures=dict(params.get('textures') or {}), phys=entry.get('phys'), links=links,
                formats={r['path']: [r.get('format'), r.get('size')] for r in entry.get('textures') or []
                         if r.get('path') and r.get('format') is not None},
                rootHeld=bool(entry.get('rootHeld')))


def differs(a, b):
    """What differs between two materials in describe's form: of COMPARED, the switches and textures only where both
    hold the root (the defaults are its), each chain link's values and each texture's format and size where both know
    them."""
    def text(v):
        return json.dumps(v, sort_keys=True, default=str)
    both = a.get('rootHeld') and b.get('rootHeld')
    out = [k for k in COMPARED if (both or k not in ('switches', 'textures')) and text(a.get(k)) != text(b.get(k))]
    la, lb = a.get('links') or {}, b.get('links') or {}
    if any(text(la[k]) != text(lb[k]) for k in set(la) & set(lb)):
        out.append('values')
    fa, fb = a.get('formats') or {}, b.get('formats') or {}
    if any(text(fa[t]) != text(fb[t]) for t in set(fa) & set(fb)):
        out.append('formats')
    return out


# ---------------------------------------------------------------------------------------------------- the entries
def lookup(cache, game, wanted, imported=None, index=None):
    """({path: its index entry or None}, notes) of the paths `wanted` and the instances of their chains, now
    (material_index.resolve). With no index in the cache every map that holds one is read whole (a cold resolve: about
    24 s for a path 17 maps hold), and a note says so and what makes the index once; a stale one is read from the maps
    that changed, and a note says that."""
    import material_index
    index = material_index.load_index(cache) if index is None else index
    notes = []
    if index is None:
        notes.append(dict(code='materials-not-scanned', words="The game's materials are not indexed in this cache, so "
                          'every map that holds these was read now, which takes a while. Cache everything (the Project '
                          'menu), or `%s`, makes the index once.' % SCAN))
    elif material_index.stale(index, game, imported):
        notes.append(dict(code='materials-stale', words="The index of the game's materials is older than the install: "
                          'these were read from the maps themselves. Cache everything brings it up to date.'))
    wanted = list(dict.fromkeys(wanted))
    entries = material_index.resolve(cache, game, wanted, imported, index=index)
    links = [x for e in entries.values() if e for x in (e.get('chain') or [])[1:] if x not in entries]
    if links:
        entries.update(material_index.resolve(cache, game, list(dict.fromkeys(links)), imported, index=index))
    return entries, notes


CAPTURE_VERSION = 1


def capture(cache, game, wanted, imported=None, index=None):
    """The game materials a project or prefab names on its made pieces' zones, captured once for a compile or a Build
    (the asset library plan, 4.4: every later step reads this table, never the index again): dict(version, indexed,
    stale, install (the index's install kind), notes [{code, words}], entries {path: index entry or None, with their
    chains' instances and their twins'}, twins {path: its destroyed twin}). With no index in the cache nothing is
    read (`indexed` false, a note naming what makes it: the Build does not guess a material it has not indexed, and
    reading every holder cold takes about 24 s a path, F-460's measure)."""
    import material_index
    out = dict(version=CAPTURE_VERSION, indexed=False, stale=False, install=None, notes=[], entries={}, twins={})
    wanted = list(dict.fromkeys(wanted))
    if not wanted:
        return out
    index = material_index.load_index(cache) if index is None else index
    if index is None:
        out['notes'].append(dict(code='materials-not-scanned', words="the game's materials are not indexed in this "
                                 "cache: Cache everything (the Project menu), or `%s`, makes the index; until then a "
                                 "made piece keeps its look's own material on every zone that names one" % SCAN))
        return out
    entries, notes = lookup(cache, game, wanted, imported, index)
    twins = {p: entries[p]['twin'] for p in wanted if entries.get(p) and entries[p].get('twin')}
    missing = sorted(set(twins.values()) - set(entries))
    if missing:
        more, _ = lookup(cache, game, missing, imported, index)
        entries.update(more)
    out.update(indexed=True, stale=any(n['code'] == 'materials-stale' for n in notes),
               install=(index.get('install') or {}).get('kind'), notes=notes, entries=entries, twins=twins)
    return out


_LOADED = {}


def always_loaded(game):
    """{path: (package, class)} of every material the packages the game always loads hold as exports (their tables
    alone: material_scan.exports_of), kept for the files as they are."""
    import material_scan
    import settings
    files = []
    for name in ALWAYS_LOADED:
        for folder in settings.cooked_folders(game):
            file = Path(folder) / (name + '.upk')
            if file.is_file():
                st = file.stat()
                files.append((str(file), st.st_size, st.st_mtime_ns))
                break
    key = tuple(files)
    if key not in _LOADED:
        out = {}
        for file, _, _ in key:
            try:
                exports = material_scan.exports_of(file)
            except (OSError, ValueError):
                continue
            for path, cls in exports.items():
                if cls in MATERIAL_CLASSES:
                    out.setdefault(path, (Path(file).stem, cls))
        _LOADED[key] = out
    return _LOADED[key]


# ---------------------------------------------------------------------------------------------------- the rule
def choose(dest, wanted, entries, opener, startup=None, pins=None, limit=LIMIT):
    """{path: source} of the paths `wanted` for the destination `dest` (transplant.Destination: the map being grown
    and what it holds), by the module's rule. `entries`: lookup's; `opener(package)`: that map as a transplant.Donor,
    each opened once (its `path` the file); `startup`: always_loaded's (None: nothing is always loaded); `pins`
    {path: package} of pinned sources."""
    return {path: _choose_one(dest, path, (entries or {}).get(path), entries or {}, opener, startup or {},
                              (pins or {}).get(path), limit)
            for path in dict.fromkeys(wanted)}


def choose_named(dest, wanted, table, opener, startup=None):
    """{path: source} of the materials `wanted` a project names and of their destroyed twins (capture's `table`), by
    choose's rule; a twin taken from the map its intact material comes from where that map holds it (a map's copies
    together: one closure, its shared textures once)."""
    entries = table.get('entries') or {}
    wanted = list(dict.fromkeys(wanted))
    sources = choose(dest, wanted, entries, opener, startup=startup)
    twins = {p: table['twins'][p] for p in wanted if p in (table.get('twins') or {})}
    pins = {}
    for p, t in twins.items():
        holder = sources[p].get('package')
        if sources[p]['how'] == 'holder' and entries.get(t) and any(h['package'] == holder for h in entries[t]['holders']):
            pins[t] = holder
    rest = [t for t in dict.fromkeys(twins.values()) if t not in sources]
    sources.update(choose(dest, rest, entries, opener, startup=startup, pins=pins))
    return sources


def _source(path, entry):
    return dict(path=path, how=None, package=None, file=None, sha256=None, cls=entry['cls'] if entry else None,
                bytes=0, objects=0, differs=[], notes=[], rejected=[])


def _unavailable(src, code, words):
    return dict(src, how='unavailable', code=code, words=words)


def _choose_one(dest, path, entry, entries, opener, startup, pin, limit):
    src = _source(path, entry)
    here = held(dest.p, path) or brought(dest, path)
    if here:
        src.update(how='here', package=Path(dest.path).stem, cls=dest.p.cls(here) if held(dest.p, path) else src['cls'])
        if held(dest.p, path) > 0 and entry:
            src['differs'] = differs(describe(dest.p, path), reference(entry, entries))
            if src['differs']:
                src['notes'].append(dict(code='here-differs', words='the map holds another version of %s (its %s '
                                         'not the index\'s): a map holds one object of a path, so its own is drawn'
                                         % (path, ', '.join(src['differs']))))
        return src
    if path in startup:
        src.update(how='startup', package=startup[path][0], cls=startup[path][1])
        return src
    if pin:
        return _pinned(src, dest, path, entry, entries, opener, pin)
    if entry is None:
        return _unavailable(src, 'not-indexed', 'no map of the install holds %s' % path)
    if any(r.get('code') == 'level' for r in entry.get('restrictions') or []):
        return _unavailable(src, 'level', '%s is a map\'s own instance, made for one placed piece in its level: not a '
                            'material to copy' % path)
    candidates = [h for h in entry.get('holders') or [] if not h.get('refused')]
    if not candidates:
        return _unavailable(src, 'refused', '%s can\'t be brought: %s' % (
            path, ((entry.get('holders') or [{}])[0]).get('refused') or 'no map holds it'))
    src['rejected'] = [dict(package=package, why='another version', differs=d['differs'])
                       for d in entry.get('differing') or [] for package in d['packages']]
    return _holder(src, dest, path, entry, entries, candidates, opener, limit)


def _pinned(src, dest, path, entry, entries, opener, pin):
    from library_donors import digest_of
    donor = opener(pin)
    i = find(donor.p, path)
    if not i:
        return _unavailable(src, 'not-held', 'the map %s, which it is taken from, holds no %s' % (pin, path))
    if i < 0:           # (the map imports it: a package loaded before any map holds it, which the destination imports)
        return dict(src, how='startup', package=None, cls=donor.p.cls(i),
                    path=donor.p.name(i))
    added, objects = _closure(donor, i, dest)
    src.update(how='pinned', package=Path(donor.path).stem, file=str(donor.path), sha256=digest_of(donor.path),
               cls=donor.p.cls(i), bytes=added, objects=objects)
    if entry:
        src['differs'] = differs(describe(donor.p, path), reference(entry, entries))
    return src


def _holder(src, dest, path, entry, entries, candidates, opener, limit):
    """Preference 3: the lightest compatible holder of `candidates` (the index's order)."""
    from library_donors import digest_of
    want = reference(entry, entries)
    weights, best = [], None
    for rank, h in enumerate(sorted(candidates, key=_order)):
        weight = (h.get('bytes'), h.get('objects'))
        if weight in weights:
            continue            # (one of the same weight was weighed: the first of them by the index's order)
        if len(weights) >= limit:
            break
        donor = opener(h['package'])
        i = donor.p.by_name.get(path)
        if not i or donor.p.cls(i) not in MATERIAL_CLASSES:
            src['rejected'].append(dict(package=h['package'], why='not in its file', differs=[]))
            continue
        found = differs(describe(donor.p, path), want)
        if found:
            src['rejected'].append(dict(package=h['package'], why='another version', differs=found))
            continue
        weights.append(weight)
        added, objects = _closure(donor, i, dest)
        key = (added, objects, rank, h['package'].lower())
        if best is None or key < best[0]:
            best = (key, h, donor, i)
    if best is None:
        return _unavailable(src, 'no-compatible', 'every map read that holds %s holds another version of it (%s)' % (
            path, ', '.join(sorted({d for r in src['rejected'] for d in r['differs']})) or 'not in their files'))
    (added, objects, _, _), h, donor, i = best
    src.update(how='holder', package=h['package'], file=str(donor.path), sha256=digest_of(donor.path),
               cls=donor.p.cls(i), bytes=added, objects=objects)
    return src


def _order(h):
    """The index's order of holders (material_rows._rank's), made here so that the answer does not hang on the order
    the entry lists them in: game maps first, then the fewest bytes and objects a copy brings into an empty map, then
    the name."""
    big = 1 << 62
    return (bool(h.get('imported')), h['bytes'] if h.get('bytes') is not None else big,
            h['objects'] if h.get('objects') is not None else big, h['package'].lower())


def _closure(donor, index, dest):
    """(bytes, objects) the material `index` of `donor` brings into `dest` (what `dest` holds is reused)."""
    import transplant
    plan = transplant.closure(donor, [index], dest, assets=True)
    return sum(donor.p.exports[i - 1]['size'] for i in plan.bring), len(plan.bring)


# ---------------------------------------------------------------------------------------------------- bringing
def changed(sources):
    """The paths of `sources` (choose's) whose map's file is not the one chosen: the install changed since (an update,
    a mod); choose them again."""
    from library_donors import digest_of
    out = []
    for path, s in sources.items():
        if s.get('how') in ('holder', 'pinned') and s.get('file'):
            try:
                same = digest_of(s['file']) == s['sha256']
            except OSError:
                same = False
            if not same:
                out.append(path)
    return out


def bring(dest, sources, opener):
    """The materials of `sources` (choose's) brought into the map `dest` grows (transplant.Destination): each map's in
    one closure (transplant.bring with assets: what the destination holds, or an earlier map brought, is reused), the
    maps in the order of their names; each startup material imported. Unavailable for a source that is unavailable or
    whose map's file changed since it was chosen (`source-changed`: choose again). Returns dict(rows [dict(package,
    sha256, paths, objectsBrought, objectsReused, bytes, brought, already (its paths the map held by then: an earlier
    map's copy brought them with its own))], imported [path], here [path])."""
    from library_donors import digest_of
    rows, imported, here, by_map = [], [], [], {}
    for path, s in sources.items():
        if s['how'] == 'unavailable':
            raise Unavailable(s['code'], path, s['words'])
        if s['how'] == 'here':
            if not (held(dest.p, path) or brought(dest, path)):
                raise Unavailable('source-changed', path, 'the map no longer holds %s, which was chosen as its own: '
                                  'choose its source again' % path)
            here.append(path)
        elif s['how'] == 'startup':
            import_material(dest, s.get('path') or path, s['cls'])
            imported.append(path)
        else:
            by_map.setdefault(s['package'].lower(), []).append((path, s))
    for key in sorted(by_map):
        group = by_map[key]
        donor = opener(group[0][1]['package'])
        sha = digest_of(donor.path)
        for path, s in group:
            if s.get('sha256') and s['sha256'] != sha:
                raise Unavailable('source-changed', path, 'the map %s, which %s is taken from, is not the file it was '
                                  'chosen from (the install changed): choose its source again' % (s['package'], path))
        roots = missing(dest, donor, [donor.p.by_name[path] for path, _ in group])
        row = dict(package=Path(donor.path).stem, sha256=sha, paths=[p for p, _ in group], objectsBrought=0,
                   objectsReused=0, bytes=0, brought=[],
                   already=[p for p, _ in group if donor.p.by_name[p] not in roots])
        if roots:
            r = bring_roots(dest, donor, roots)
            row.update(objectsBrought=len(r['brought']), objectsReused=r['reused'], bytes=r['bytes'], brought=r['brought'])
        rows.append(row)
    return dict(rows=rows, imported=imported, here=here)


def named_sources(copies):
    """{path: source} of every material a copy of the native edit names by its path over its slots (`materialSlots`
    [{slot, material: {path, source}, destroyed?: {path, source} | None}], choose's sources as the Build chose them),
    each path once; ValueError for a path named with two sources."""
    out = {}
    for c in copies or []:
        for row in c.get('materialSlots') or []:
            for named in (row.get('material'), row.get('destroyed')):
                if not named or 'path' not in named:
                    continue        # (a material from pictures names its asset: the Build writes it, custom_materials.py)
                source = dict(named.get('source') or {}, path=named['path'])
                if 'how' not in source:
                    raise ValueError('%s is named with no source' % named['path'])
                if named['path'] in out and out[named['path']] != source:
                    raise ValueError('%s is named with two sources' % named['path'])
                out[named['path']] = source
    return out


def stage_named(dest, copies, opener):
    """The materials the copies name by their paths (named_sources) brought into the map `dest` grows (bring): its
    report, or None where none is named."""
    sources = named_sources(copies)
    return bring(dest, sources, opener) if sources else None


def import_material(dest, path, cls):
    """The destination's import of the always-loaded material `path` (of class `cls`), its packages' imports first,
    added where it has none: its (negative) index."""
    g = dest.g
    parts = path.split('.')
    outer = 0
    for name in parts[:-1]:
        found = g.find_import('Package', name, outer)
        outer = found if found is not None else g.add_import('Core', 'Package', outer, name)
    return g.add_import('Engine', cls, outer, parts[-1])


def missing(dest, donor, refs, wanted=None):
    """The materials `refs` (references of the donor `donor`) the destination `dest` lacks, in order, each once, added
    to `wanted` (a list, made when not given): preference 1 for a pinned source (what the map holds by class and path,
    or a bring of this Build brought, is not brought). An import (of a package loaded before any map) is never wanted:
    the objects brought carry their imports."""
    wanted = [] if wanted is None else wanted
    for ref in refs:
        if ref > 0 and ref not in wanted and dest.assets.get(donor.key(ref)) is None:
            wanted.append(ref)
    return wanted


def bring_roots(dest, donor, roots):
    """The donor's materials `roots` brought into the map `dest` grows, as assets with what they refer to
    (transplant.bring): its report."""
    import transplant
    return transplant.bring(dest.g, dest, donor, roots, assets=True)
