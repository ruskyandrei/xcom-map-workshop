"""The game's materials by name: an index in the cache (the asset library plan, sections 4.1 and 4.3; stage M1), so a
made wall, floor or ground shape can later be given any material of the game by its path, with no donor map to
choose. Read from every donor map of the install and of the library of imported maps that lends pieces
(library_donors.donors, less what library_donors.lends leaves out). All of it stays in the cache folder.

  <cache>/materials/
    packages/<Package>-<sha16>-m<MATERIAL_INDEX_VERSION>.json   one package's record (material_scan.py)
    index.json                                                  the records merged, a material a path (material_rows)
    scan.json                                                   the last scan: how it ended, what it left to read
    textures/<digest>.dds (or .png), <digest>.swatch.png        a texture's export and its swatch, made on demand
    scan.lock, scan.stop                                        one scan at a time; a scan asked to stop

  scan(game, cache, jobs, progress, stop, imported)   read what is not read yet, merge, publish: dict (summary)
  load_index(cache)                                   the published index, or None
  stale(index, game, imported)                        what of the install changed since the index was made
  resolve(cache, game, paths, imported)               a few paths' entries now, on a cold cache too, without the
                                                      whole scan or any swatch: what a Build that needs them asks
  search(index, words, setting, tiles, on, limit)     entries by words, setting, tiling and support
  texture_file(cache, game, digest, swatch)           a texture's DDS (or PNG) or its swatch, made on first request
  MaterialIndexRunner                                 the scan as the server runs it, and its reads

  python -B tools/viewer/viewer.py materials scan|status|search [words] [--cache <cache>] [--game <install>]
                                   [--imported <library>] [--jobs 6] [--stop-file <file>] [--limit 40]

**What survives what (4.3).** A package's record is made from its bytes alone, so a record of the same bytes is
read once: a warm scan reads only the packages it has no record of (a new version of the format makes every one
new). The shader cache and the texture caches are inputs of the merge, not of the records: a changed shader cache
re-matches every entry's shaders and a changed texture cache gives its textures new digests (so new exports), and
neither reads a package again. The index records the versions it was made from (its `inputs`, each package's SHA-256);
`stale` compares them with the install. A scan publishes a finished index by an atomic replace and only then:
cancelled (the stop file) or failed, it leaves the last good index as it was, marks the scan's state, and the next
scan goes on from the packages it finished. A package that can't be read is listed with its error (`failed`), and a
holder the install no longer has drops out of every entry at the next merge.

**Kept apart.** A map of the library of imported maps is read and listed like the game's, marked `imported`. A game
map always ranks before it, and its record of a path never takes the place of a game map's (material_rows).
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))     # tools/, for paths
import paths  # noqa: E402
paths.use('viewer', 'upk', 'bake', 'shapes')

import atomic_files  # noqa: E402
from library_donors import digest_of, donors, imported_donors, part_of  # noqa: E402
from material_scan import MATERIAL_INDEX_VERSION, load_record, record_name  # noqa: E402
from projects import ProjectError  # noqa: E402

TEXTURE_VERSION = 1         # what a texture's export digest is made from (texture_digest)
LOCK_WAIT = 600.0           # seconds a scan waits for another (the server's, Cache everything's) to finish
SEARCH_MOST = 200           # the most entries a search answers
PATHS_MOST = 64             # the most paths one request resolves (library_assets.MATERIALS_MOST)
LOOKS = ('walls', 'slabs', 'ground', 'bands', 'paint')     # the catalogues under tools/bake/looks
MERGING = 'merging'         # progress's name once every package is read and the index is being merged


class Busy(ValueError):
    """Another scan of the same cache runs."""
    code = 'materials-busy'


# ---------------------------------------------------------------------------------------------------- the files
def folder(cache):
    return Path(cache) / 'materials'


def index_path(cache):
    return folder(cache) / 'index.json'


def packages_folder(cache):
    return folder(cache) / 'packages'


def textures_folder(cache):
    return folder(cache) / 'textures'


def state_path(cache):
    return folder(cache) / 'scan.json'


def stop_path(cache):
    return folder(cache) / 'scan.stop'


def load_index(cache):
    """The published index of this format, or None."""
    try:
        index = json.loads(index_path(cache).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return index if isinstance(index, dict) and index.get('version') == MATERIAL_INDEX_VERSION else None


def load_state(cache):
    try:
        state = json.loads(state_path(cache).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return state if isinstance(state, dict) else None


def _write_json(path, doc):
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_files.write_text(path, json.dumps(doc, separators=(',', ':')) + '\n', temp=part_of(path))


# ---------------------------------------------------------------------------------------------------- the inputs
def donor_list(game, imported=None):
    """[(name, role, path, imported)] of what the index reads: the install's donor maps, then the library of imported
    maps' that lend their pieces (library_donors.donors; lends)."""
    lent = {name.lower() for name, _, _ in imported_donors(imported)} if imported else set()
    return [(name, role, Path(path), name.lower() in lent) for name, role, path in donors(game, imported)]


def _identity(path):
    try:
        st = Path(path).stat()
    except OSError:
        return None
    return dict(size=st.st_size, mtime=st.st_mtime_ns)


def inputs_of(game):
    """The versions of what the merge reads besides the packages: dict(shaderCache {sha256, size, mtime} | None,
    caches {name: {size, mtime}}) of the install's cooked folder."""
    import settings
    import shader_cache
    cooked = settings.game_cooked(game)
    shader = cooked / shader_cache.FILE_NAME
    out = dict(shaderCache=None, caches={})
    if shader.is_file():
        identity = _identity(shader)
        key = (str(shader), identity['size'], identity['mtime'])
        if key not in _SHADER_HASHES:       # (hashed once a process while its file stays as it is)
            _SHADER_HASHES[key] = shader_cache.file_hash(shader)
        out['shaderCache'] = dict(identity, sha256=_SHADER_HASHES[key])
    try:
        for f in sorted(cooked.glob('*.tfc')):
            out['caches'][f.stem] = _identity(f)
    except OSError:
        pass
    return out


_SHADER_HASHES = {}


def texture_digest(sha256, path, cache_identity):
    """The digest a texture's export is kept under: of TEXTURE_VERSION, its holder's bytes, its path and the identity
    of the texture cache its larger mips are read from (None for one whole in its package)."""
    key = json.dumps([TEXTURE_VERSION, sha256, path, cache_identity], sort_keys=True)
    return hashlib.sha256(key.encode('utf-8')).hexdigest()[:16]


def _cache_identity(package, cache, cooked, inputs):
    """The identity of the texture cache `cache` a package at `package` reads (beside it, else the install's)."""
    if not cache or cache == 'None':
        return None
    from package import cache_file
    file = cache_file(Path(package).parent, cache, cooked)
    if Path(file).parent.resolve() == Path(cooked).resolve():
        return (inputs.get('caches') or {}).get(cache) or _identity(file)
    return _identity(file)


class Shaders:
    """The install's shader cache, opened once (kept decompressed in the editor's cache, as the export keeps it), and
    each material's shader facts from it (material_rows' `shaders`)."""

    def __init__(self, game, keep=None):
        import settings
        import shader_cache
        self.cache, self.factories = None, {}
        path = settings.game_cooked(game) / shader_cache.FILE_NAME
        try:
            self.cache = shader_cache.open_cache(path, keep=keep) if path.is_file() else None
        except (OSError, ValueError) as error:
            self.error = str(error)
            self.cache = None

    def __call__(self, materials, path):
        import material_facts as facts
        if self.cache is None:
            return None
        try:
            how, index = facts.matched_map(self.cache, materials, path)
        except (ValueError, KeyError, IndexError):
            return None
        if index is None:
            return dict(match=how or 'none', map=None, factories={})
        if index not in self.factories:
            refs = self.cache.shader_refs(self.cache.maps[index])
            self.factories[index] = {f: len(s) for f, s in sorted(refs.items()) if f not in ('', 'None')}
        return dict(match=how, map=index, factories=self.factories[index])


def catalogue():
    """The looks catalogues' facts by material (material_rows.catalogue_facts), read once a process."""
    global _CATALOGUE
    if _CATALOGUE is None:
        import material_rows
        docs = {}
        for name in LOOKS:
            try:
                docs[name] = json.loads((HERE.parent / 'bake' / 'looks' / ('%s.json' % name)).read_text(encoding='utf-8'))
            except (OSError, ValueError):
                docs[name] = None
        _CATALOGUE = material_rows.catalogue_facts(**docs)
    return _CATALOGUE


_CATALOGUE = None


def install_of(game):
    import settings
    kind = settings.game_kind(game)
    return dict(kind=kind, label=settings.KINDS.get(kind, kind))


# ---------------------------------------------------------------------------------------------------- the scan
def _known(index):
    """{package name folded: its row} of an index's packages (their size, time and SHA-256)."""
    return {p['package'].lower(): p for p in (index or {}).get('packages') or []}


def plan(cache, game, imported=None, index=None):
    """What a scan would do now: [dict(name, role, path, imported, sha256, kept (a record of its bytes is there),
    schema (the folder of the script packages a closure reads: the package's own, the install's for an imported map,
    the base game's for one of Enemy Unknown's format))]. A donor's SHA-256 is the index's where its file is as the
    index read it (size and time, as the library's scan judges), else worked out (library_donors.digest_of)."""
    import settings
    index = load_index(cache) if index is None else index
    known = _known(index)
    within, base = (str(f) for f in settings.cooked_folders(game))
    licensee = {name.lower(): lic for name, _, lic in imported_donors(imported)} if imported else {}
    out = []
    for name, role, path, lent in donor_list(game, imported):
        try:
            st = path.stat()
            row = known.get(name.lower())
            same = row and (row['size'], row['mtime']) == (st.st_size, int(st.st_mtime))
            sha = row['sha256'] if same else digest_of(path)
        except OSError:
            continue
        kept = (packages_folder(cache) / record_name(name, sha)).is_file()
        schema = (base if licensee.get(name.lower()) == 59 else within) if lent else str(path.parent)
        out.append(dict(name=name, role=role, path=path, imported=lent, sha256=sha, kept=kept, schema=schema))
    return out


def scan(game, cache, jobs=None, progress=None, stop=None, imported=None, wait=LOCK_WAIT, pool=True):
    """Read every donor package the cache has no record of (material_scan.read_package, `jobs` at once), merge the
    records into the index and publish it; progress(done, total, name). `stop`: a file whose appearing stops the
    scan between packages (the last good index is left, the records read so far kept). Busy when another scan of
    the cache runs past `wait` seconds. Returns dict(state (done | cancelled), read, kept, failed, total, seconds,
    summary (the index's, when published))."""
    from publication import FileLock
    started, at = time.monotonic(), _now()
    stop = str(stop) if stop else None
    lock = FileLock(folder(cache) / 'scan.lock')
    while not lock.acquire(min(1.0, wait)):
        if stop and os.path.exists(stop):
            return dict(state='cancelled', startedAt=at, seconds=round(time.monotonic() - started, 1), total=0, read=0,
                        kept=0, failed=[], pending=[], summary=None)
        if time.monotonic() - started >= wait:
            raise Busy('another scan of the material index runs in this cache')
    try:
        work = plan(cache, game, imported)
        total = len(work)
        if not total:
            raise ValueError('no donor maps were found in %s' % game)
        _write_json(state_path(cache), dict(state='running', startedAt=at, total=total,
                                            pending=[w['name'] for w in work if not w['kept']]))
        results, done = {}, 0
        if progress:
            progress(0, total, '')
        todo = [_job(cache, w, stop) for w in work]
        for result in _run(todo, jobs, pool):
            results[result['package'].lower()] = result
            done += 1
            if progress:
                progress(done, total, result['package'])
            if stop and os.path.exists(stop):
                break
        stopped = bool(stop and os.path.exists(stop)) or any(r.get('skipped') for r in results.values()) \
            or len(results) < total
        read = sum(1 for r in results.values() if r.get('kept') is False)
        kept = sum(1 for r in results.values() if r.get('kept'))
        failed = [dict(package=r['package'], error=r['error']) for r in results.values() if r.get('error')]
        if stopped:
            pending = [w['name'] for w in work if not results.get(w['name'].lower(), {}).get('file')]
            state = dict(state='cancelled', startedAt=at, endedAt=_now(), seconds=round(time.monotonic() - started, 1),
                         total=total, read=read, kept=kept, failed=failed, pending=pending)
            _write_json(state_path(cache), state)
            return dict(state, summary=None)
        if progress:
            progress(total, total, MERGING)
        index = merge(cache, game, imported, work, results, round(time.monotonic() - started, 1))
        _write_json(index_path(cache), index)
        prune(cache, index)
        state = dict(state='done', startedAt=at, endedAt=_now(), seconds=round(time.monotonic() - started, 1),
                     total=total, read=read, kept=kept, failed=failed, pending=[])
        _write_json(state_path(cache), state)
        return dict(state, summary=summary(index))
    except BaseException as error:
        if not isinstance(error, Busy):
            state = load_state(cache) or {}
            if state.get('state') == 'running':
                _write_json(state_path(cache), dict(state, state='failed', endedAt=_now(),
                                                    error='%s: %s' % (type(error).__name__, error)))
        raise
    finally:
        lock.release()
        if stop:
            Path(stop).unlink(missing_ok=True)


# what a package adds to a scan and to the cache, going by a cold scan of the install (156 packages in 34 s with ten
# workers, about 57 s with the six Cache everything runs, their records 38 MB): Cache everything's estimate
PACKAGE_SECONDS, PACKAGE_BYTES = 0.4, 260_000


def precache_scan(game, cache, jobs=None, stop=None, imported=None):
    """The scan as Cache everything runs it, after the pieces (viewer.py library precache): its result in brief
    (dict(state, read, kept, failed, total, seconds) or dict(state 'failed', error)), with progress lines."""
    try:
        result = scan(game, cache, jobs, stop=stop, imported=imported,
                      progress=lambda done, total, name: print('progress: %s %d/%d' % (
                          'merging the index of the game\'s materials' if name == MERGING else 'reading the game\'s materials',
                          done, total), flush=True))
    except (Busy, ValueError, OSError) as error:
        return dict(state='failed', error=str(error))
    return {k: (len(v) if k == 'failed' else v) for k, v in result.items() if k in ('state', 'read', 'kept', 'failed',
                                                                                   'total', 'seconds')}


def plan_summary(cache, game, imported=None):
    """What the index lacks, without reading or hashing a package (Cache everything's plan): dict(ready, stale,
    packages, missing (donors not read as they are now))."""
    index = load_index(cache)
    known = _known(index)
    listed = donor_list(game, imported)
    missing = 0
    for name, _, path, _ in listed:
        row = known.get(name.lower())
        try:
            st = path.stat()
        except OSError:
            continue
        if not row or (row['size'], row['mtime']) != (st.st_size, int(st.st_mtime)):
            missing += 1
    return dict(ready=index is not None, stale=bool(index and stale(index, game, imported)), packages=len(listed),
                missing=missing)


def _job(cache, w, stop=None):
    """A worker's job (material_scan.read_package, locate) for the donor `w` (plan's)."""
    return dict(name=w['name'], role=w['role'], path=str(w['path']), imported=w['imported'],
                out=str(packages_folder(cache)), schema=w['schema'], stop=stop, sha256=w['sha256'])


def _map(work, todo, jobs, pool=True):
    """work(job) of each job, in their order: in up to `jobs` spawned processes, or here one after another."""
    if not todo:
        return []
    jobs = max(1, min(jobs or 6, os.cpu_count() or 1, len(todo)))
    if jobs == 1 or not pool:
        return [work(t) for t in todo]
    import multiprocessing
    workers = multiprocessing.get_context('spawn').Pool(jobs)
    try:
        return workers.map(work, todo)
    finally:
        workers.terminate()
        workers.join()


def _run(todo, jobs, pool):
    """Each job's result as it ends: in `jobs` spawned processes, or here one after another."""
    import material_scan
    jobs = max(1, min(jobs or 6, os.cpu_count() or 1, len(todo)))
    there = [(Path(t['out']) / record_name(t['name'], t['sha256'])).is_file() for t in todo]
    fresh = [t for t, kept in zip(todo, there) if not kept]
    for t, kept in zip(todo, there):
        if kept:
            yield material_scan.read_package(t)         # (a record there: read back, no package opened)
    if not fresh:
        return
    if jobs == 1 or not pool or len(fresh) == 1:
        for t in fresh:
            yield material_scan.read_package(t)
        return
    import multiprocessing
    workers = multiprocessing.get_context('spawn').Pool(jobs)
    try:
        # (largest first: the long ones start early)
        fresh.sort(key=lambda t: -Path(t['path']).stat().st_size)
        yield from workers.imap_unordered(material_scan.read_package, fresh)
    finally:
        workers.terminate()
        workers.join()


def merge(cache, game, imported, work, results, seconds=None):
    """The index of the records `results` ({name folded: read_package's result}) of the donors `work`."""
    import material_rows
    records, paths_of = [], {}
    for w in work:
        r = results.get(w['name'].lower())
        if not r or not r.get('file'):
            continue
        rec = load_record(r['file'], r.get('sha256'))
        if rec is None:
            continue
        records.append(rec)
        paths_of[rec['package'].lower()] = w['path']
    index = material_rows.build(records, Shaders(game, keep=Path(cache)), inputs_of(game), catalogue(), install_of(game),
                                _digester(game, paths_of))
    index['scannedAt'], index['seconds'] = _now(), seconds
    return index


def _digester(game, paths_of):
    """digest(package record, texture path) of a texture of the donors `paths_of` ({name folded: file}): material_rows'
    `digest`, texture_digest of the texture cache it reads as it is now."""
    import settings
    cooked, inputs = settings.game_cooked(game), inputs_of(game)

    def digest(record, path):
        t = (record.get('textures') or {}).get(path) or {}
        where = paths_of.get(record['package'].lower())
        return texture_digest(record['sha256'], path, _cache_identity(where, t.get('cache'), cooked, inputs)
                              if where is not None else None)
    return digest


def prune(cache, index):
    """Package records of another format version, and texture exports no entry of the index names, deleted. The
    records of another file of a donor (another install's copy read into the same cache) are kept."""
    version = '-m%d.json' % MATERIAL_INDEX_VERSION
    for f in packages_folder(cache).glob('*.json'):
        if not f.name.endswith(version):
            f.unlink(missing_ok=True)
    for f in packages_folder(cache).glob('*.part'):
        f.unlink(missing_ok=True)
    wanted = set(index.get('textures') or {})
    for f in textures_folder(cache).glob('*') if textures_folder(cache).is_dir() else ():
        if f.name.split('.', 1)[0] not in wanted:
            try:
                f.unlink()
            except OSError:
                pass        # (a page reading it: gone at the next scan)


def _now():
    import datetime
    return datetime.datetime.now().isoformat(timespec='seconds')


# ---------------------------------------------------------------------------------------------------- what it says
def summary(index):
    return dict(scannedAt=index.get('scannedAt'), seconds=index.get('seconds'), packages=len(index['packages']),
                failed=len(index.get('failed') or []), install=index.get('install'), **index['counts'])


def stale(index, game, imported=None):
    """What changed since the index was made: dict(changed [packages whose file is another now], missing [donors it
    lacks], gone [packages the install no longer has], inputs [the shader cache, texture caches changed]), or None
    when nothing did."""
    have = {name.lower(): (name, path) for name, _, path, _ in donor_list(game, imported)}
    changed, gone = [], []
    for row in index['packages']:
        found = have.pop(row['package'].lower(), None)
        if found is None:
            gone.append(row['package'])
            continue
        st = found[1].stat()
        if (st.st_size, int(st.st_mtime)) != (row['size'], row['mtime']):
            changed.append(row['package'])
    now, then = inputs_of(game), index.get('inputs') or {}
    inputs = []
    if {k: v for k, v in (now.get('shaderCache') or {}).items() if k != 'mtime'} != \
            {k: v for k, v in (then.get('shaderCache') or {}).items() if k != 'mtime'}:
        inputs.append('shader cache')
    for name in sorted(set(now['caches']) | set(then.get('caches') or {})):
        if now['caches'].get(name) != (then.get('caches') or {}).get(name):
            inputs.append('%s.tfc' % name)
    out = dict(changed=changed, missing=sorted(n for n, _ in have.values()), gone=gone, inputs=inputs)
    return out if any(out.values()) else None


def compact(e):
    """An entry as a search answers it."""
    return dict(path=e['path'], name=e['name'], cls=e['cls'], root=e['root'], permutation=e['permutation'],
                blend=e['blend'], tags=e['tags'], tiling=e['tiling'], repeat=e['repeat'],
                support={k: v['status'] for k, v in e['support'].items()},
                uses=dict(plain=e['uses']['plain'] + e['uses']['debris'], fracturing=e['uses']['fracturing']),
                holders=len(e['holders']), source=e['holders'][0]['package'] if e['holders'] else None,
                bytes=e['holders'][0].get('bytes') if e['holders'] else None, paint=(e.get('paint') or {}).get('colour'),
                twin=e.get('twin'), swatch=e.get('swatch'), **({'imported': True} if e.get('imported') else {}),
                **({'restrictions': [r['code'] for r in e['restrictions']]} if e['restrictions'] else {}))


ON = ('played', 'measured')     # what --on keeps: a game run played it, or the game's own maps draw it so


# what a made piece's zones take (`on`: the fitness rule's use for that kind of piece, material_fit.py)
ON_USE = {'wall': 'fracturing', 'floor': 'fracturing', 'ground': 'ground'}


def search(index, words='', setting=None, tiles=False, on=None, imported=None, limit=40, install=None):
    """dict(total, entries [compact]) of the index's entries holding every word of `words` (its path, root, tags,
    tiling: material_rows.entry_words), of a tag holding `setting`, tiling only (`tiles`), usable on `on` (plain |
    fracturing: played or measured there; wall | floor | ground: offered on a made piece of that kind by the fitness
    rule, material_fit.py, on an install of the kind `install`, each answer with its `fitness`), held by imported maps
    only (`imported` True) or by the game (False); the most used first. A map's own instance under its level
    (restriction `level`) is never an answer."""
    import material_fit
    import material_rows
    use = ON_USE.get(on)
    fits = {}
    want = str(words or '').lower().split()
    found = []
    for e in index['materials']:
        if e['path'].startswith(material_rows.LEVEL_OWN):
            continue            # (a map's own instance for one piece: no material to copy)
        text = material_rows.entry_words(e)
        if not all(w in text for w in want):
            continue
        if setting and not any(all(w in t.lower() for w in str(setting).lower().split()) for t in e['tags']):
            continue
        if tiles and e['tiling']['kind'] != 'tiles':
            continue
        if use:
            fit = material_fit.fitness(e, use, install)
            if fit['status'] != 'offered':
                continue
            fits[e['path']] = dict(use=use, status=fit['status'], evidence=fit['evidence'], tiling=fit['tiling'],
                                   repeat=fit['repeat'], destroyed=fit['destroyed'])
        elif on and e['support'][on]['status'] not in ON:
            continue
        if imported is not None and bool(e.get('imported')) != bool(imported):
            continue
        found.append(e)
    found.sort(key=lambda e: (-(e['uses']['plain'] + e['uses']['debris'] + e['uses']['fracturing']), e['path'].lower()))
    limit = max(1, min(int(limit or 40), SEARCH_MOST))
    return dict(total=len(found), entries=[dict(compact(e), **({'fitness': fits[e['path']]} if e['path'] in fits else {}))
                                           for e in found[:limit]])


# ---------------------------------------------------------------------------------------------------- a few paths now
def resolve(cache, game, paths_, imported=None, jobs=None, index=None, pool=True):
    """{path: its entry or None} for `paths_`, now, without waiting for a scan or making a swatch: from the published
    index where it is current for the install, else from the maps that hold them alone. Which maps hold a path is read
    from each map's tables (material_scan.locate, kept for the process) or its kept record; each holder not read yet
    is read whole (read_package: its record kept, so the scan reads it no more). An entry made so is the index's,
    but for `importers`, which counts only the maps read."""
    import material_rows
    import material_scan
    paths_ = list(dict.fromkeys(paths_))
    wanted = set(paths_)
    index = load_index(cache) if index is None else index
    if index is not None and stale(index, game, imported) is None:
        by = {e['path']: e for e in index['materials']}
        return {p: by.get(p) for p in paths_}
    work = plan(cache, game, imported, index)
    look = [w for w in work if (w['name'].lower(), w['sha256']) not in _HOLDS]
    for w in look:
        if w['kept']:
            rec = load_record(packages_folder(cache) / record_name(w['name'], w['sha256']), w['sha256'])
            if rec is not None:
                _HOLDS[(w['name'].lower(), w['sha256'])] = frozenset(rec.get('materials') or ())
    look = [w for w in look if (w['name'].lower(), w['sha256']) not in _HOLDS]
    for w, found in zip(look, _map(material_scan.locate, [_job(cache, w) for w in look], jobs, pool)):
        if not found.get('error'):
            _HOLDS[(w['name'].lower(), w['sha256'])] = frozenset(found['materials'])
    # (a map whose tables could not be read is read whole: its record says what is wrong with it)
    holders = [w for w in work if wanted & _HOLDS.get((w['name'].lower(), w['sha256']), wanted)]
    records = []
    for result in _map(material_scan.read_package, [_job(cache, w) for w in holders], jobs, pool):
        rec = load_record(result['file'], result['sha256']) if result.get('file') else None
        if rec is not None:
            records.append(rec)
    built = material_rows.build(records, Shaders(game, keep=Path(cache)), inputs_of(game), catalogue(), install_of(game),
                                _digester(game, {w['name'].lower(): w['path'] for w in holders}))
    by = {e['path']: e for e in built['materials']}
    return {p: by.get(p) for p in paths_}


_HOLDS = {}         # (package folded, SHA-256) -> the material paths its tables name: what resolve has read this process


# ---------------------------------------------------------------------------------------------------- textures
def texture_file(cache, game, digest, swatch=False, index=None, imported=None):
    """The file of the texture `digest` names (a DDS of every live mip, or a PNG for a format the page takes no
    blocks of), or with `swatch` its swatch (texture.swatch_png): made from its holder on first request, kept in
    <cache>/materials/textures. ProjectError 404 for a digest the index does not name."""
    import texture
    from package import Package
    if not (isinstance(digest, str) and len(digest) == 16 and all(c in '0123456789abcdef' for c in digest)):
        raise ProjectError(400, 'A texture is named by its digest (16 hex digits).')
    index = load_index(cache) if index is None else index
    where = ((index or {}).get('textures') or {}).get(digest)
    if where is None:
        raise ProjectError(404, 'The material index names no texture %s.' % digest, code='texture-missing')
    out = textures_folder(cache)
    made = next((f for f in (out / (digest + '.dds'), out / (digest + '.png')) if f.is_file()), None)
    if made is None:
        import settings
        path = next((p for name, _, p, _ in donor_list(game, imported) if name.lower() == where['package'].lower()), None)
        if path is None or digest_of(path) != where['sha256']:
            raise ProjectError(409, 'The map %s, which the texture comes from, has changed or gone: scan the material '
                                    'index again.' % where['package'], code='materials-stale')
        p = Package(path, caches=settings.game_cooked(game))
        i = p.by_name.get(where['path'])
        if i is None:
            raise ProjectError(404, 'The map %s holds no texture %s.' % (where['package'], where['path']))
        out.mkdir(parents=True, exist_ok=True)
        record = texture.export_texture(p, i, out / digest, container='auto', keep=True)
        made = out / record['output']
    if not swatch:
        return made
    picture = out / (digest + '.swatch.png')
    if not picture.is_file():
        atomic_files.write_once(picture, lambda: texture.swatch_png(made))
    return picture


# ---------------------------------------------------------------------------------------------------- the server's side
class MaterialIndexRunner:
    """The index as the server serves it: its scan (`viewer.py materials scan`, one at a time, in the background, with
    its progress), its reads, and the textures made on request. Made by the library's runner (library.LibraryRunner),
    which the server already makes again when the game install changes."""

    def __init__(self, cache, game, imported=None, command=None, resolve_game=None):
        self.cache, self.game = Path(cache), game
        self.imported = Path(imported) if imported else None
        self.resolve_game = resolve_game
        more = ['--imported', str(self.imported)] if self.imported else []
        self.command = command or (lambda game: [sys.executable, '-B', '-u', str(HERE / 'viewer.py'), 'materials', 'scan',
                                                 '--cache', str(self.cache), '--game', str(game),
                                                 '--stop-file', str(stop_path(self.cache))] + more)
        self.lock = threading.Lock()
        self.job = None
        self._index = None          # (mtime, index)
        self._offers = {}           # (the index's mtime, on, install kind) -> what offer answers: the picker's list, kept

    def install(self):
        if self.resolve_game is not None:
            return self.resolve_game()
        from settings import resolve_game
        if self.game is None:
            raise ProjectError(409, 'The game install is not set: choose it in the editor.')
        game, note = resolve_game(self.game)
        if game is None:
            raise ProjectError(409, 'The game install was not found: %s' % note)
        return game

    def index(self):
        """The published index, read again when its file changes, or None."""
        try:
            mtime = index_path(self.cache).stat().st_mtime_ns
        except OSError:
            return None
        with self.lock:
            if self._index is None or self._index[0] != mtime:
                self._index = (mtime, load_index(self.cache))
            return self._index[1]

    def _job(self):
        job = self.job
        if not job:
            return dict(state='idle', seconds=None, progress=None, error=None, result=None)
        seconds = round(time.monotonic() - job['started'], 1) if job['state'] == 'running' else job['seconds']
        return dict(state=job['state'], seconds=seconds, progress=job['progress'], error=job['error'],
                    startedAt=job['startedAt'], result=job.get('result'))

    def status(self):
        """dict(ready, summary, stale, scan (the job), last (scan.json: how the last scan ended))."""
        index = self.index()
        out = dict(ready=index is not None, summary=summary(index) if index else None, stale=None,
                   last=load_state(self.cache))
        if index:
            try:
                out['stale'] = stale(index, self.install(), self.imported)
            except (ProjectError, OSError, ValueError):
                pass
        with self.lock:
            out['scan'] = self._job()
        return out

    def plan(self):
        """What the index lacks (plan_summary), for Cache everything's plan."""
        return plan_summary(self.cache, self.install(), self.imported)

    def running(self):
        with self.lock:
            return bool(self.job and self.job['state'] == 'running')

    def start(self):
        """The scan started, or the one running."""
        game = self.install()
        import procs
        with self.lock:
            if self.job and self.job['state'] == 'running':
                return self._job()
            stop_path(self.cache).unlink(missing_ok=True)
            job = dict(state='running', startedAt=_now(), started=time.monotonic(), seconds=0, progress=None, error=None)
            try:
                tree = procs.launch(self.command(game), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                    encoding='utf-8', errors='replace', creationflags=procs.CREATE_NO_WINDOW)
            except OSError as error:
                raise ProjectError(500, 'The scan of the game\'s materials did not start (%s).' % error)
            self.job = job
            import editor_log
            editor_log.write('job', job='material index', state='started')
            threading.Thread(target=self._follow, args=(job, tree), daemon=True).start()
            return self._job()

    def cancel(self):
        """The scan asked to stop between packages (what it read is kept, the last good index left as it was)."""
        with self.lock:
            running = bool(self.job and self.job['state'] == 'running')
        if running:
            path = stop_path(self.cache)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('stop\n', encoding='utf-8')
        return self.status()

    def _follow(self, job, tree):
        from builds import PROGRESS
        proc, lines, result = tree.proc, [], None
        for raw in proc.stdout:
            line = raw.strip()
            m = PROGRESS.match(line)
            if m and m.group(2):
                done, total = int(m.group(2)), int(m.group(3))
                with self.lock:
                    job['progress'] = dict(what=m.group(1), done=done, total=total,
                                           fraction=round(done / max(total, 1), 3))
            elif line.startswith('result: '):
                try:
                    result = json.loads(line[len('result: '):])
                except ValueError:
                    pass
            elif line:
                lines.append(line)
        proc.stdout.close()
        code = proc.wait()
        tree.drain(timeout=30, kill_after=5)
        tree.close()
        with self.lock:
            job['seconds'] = round(time.monotonic() - job['started'], 1)
            job['result'] = result
            if code or result is None:
                job['error'] = next((x for x in reversed(lines) if x), 'the scan stopped (exit %d)' % code)
                job['state'] = 'failed'
            else:
                job['state'] = 'cancelled' if result.get('state') == 'cancelled' else 'ready'
        import editor_log
        editor_log.write('job', job='material index', state=job['state'], seconds=job['seconds'],
                         **({'error': job['error']} if job['error'] else {}))

    # ---- reads -----------------------------------------------------------------------------------------------------
    def _ready(self):
        index = self.index()
        if index is None:
            raise ProjectError(409, 'The material index has not been built: start its scan (POST /materials/scan, or '
                                    'Cache everything).', code='materials-not-scanned')
        return index

    def search(self, query):
        query = query if isinstance(query, dict) else {}
        on = query.get('on')
        if on not in (None, 'plain', 'fracturing', *ON_USE):
            raise ProjectError(400, 'on is plain, fracturing, wall, floor or ground.')
        index = self._ready()
        install = None
        if on in ON_USE:
            import settings
            try:
                install = settings.game_kind(self.install())
            except (ProjectError, OSError, ValueError):
                install = (index.get('install') or {}).get('kind')
        found = search(index, query.get('words') or '', query.get('setting'), bool(query.get('tiles')), on,
                       query.get('imported'), query.get('limit') or 40, install)
        try:
            found['stale'] = stale(index, self.install(), self.imported)
        except (ProjectError, OSError, ValueError):
            found['stale'] = None
        found['summary'] = summary(index)
        return found

    def offer(self, query, store=None):
        """What the material picker lists for a kind of made piece (POST /materials/offer.json {on, paths?}:
        material_offer.py): every material judged by the fitness rule (made once for each index and kind, then kept),
        or with `paths` those few alone (the eyedropper's section); with the index's staleness and summary. With the
        assets folder's store, `mine`: the user's materials made from pictures judged for that kind (read each time:
        the store is the user's to change)."""
        import material_offer
        query = query if isinstance(query, dict) else {}
        on = query.get('on')
        if on == 'slot':
            # (a model's slot, the asset view's Choose…: the user's materials made from pictures alone, since the Build
            # makes a slot from the file's own material or one of them, never a game material: model_slots.slot_notes;
            # no index is read; stage L4b)
            mine = material_offer.mine(store, 'slot', self.cache) if store is not None else []
            return dict(on='slot', use='slot', total=0, offered=0, refused=0, levelOwn=0, kinds=[], rows=[], mine=mine,
                        scanned=None, stale=None, summary=None)
        uses = dict(ON_USE, paint='paint')
        if on not in uses:
            raise ProjectError(400, 'on is the made piece\'s kind: %s, or slot.' % ', '.join(ON_USE))
        if self.index() is None and store is not None and query.get('paths') is None:
            # (no game index yet: the user's own materials offered all the same, the game's said not indexed)
            return dict(on=on, use=uses[on], total=0, offered=0, refused=0, levelOwn=0, kinds=[], rows=[], scanned=False,
                        stale=None, summary=None, mine=material_offer.mine(store, on, self.cache))
        index = self._ready()
        mine = material_offer.mine(store, on, self.cache) if store is not None and query.get('paths') is None else None
        import settings
        try:
            install = settings.game_kind(self.install())
        except (ProjectError, OSError, ValueError):
            install = (index.get('install') or {}).get('kind')
        if query.get('paths') is not None:
            found = dict(on=on, use=uses[on], rows=material_offer.judged(index, on, _paths(query['paths']), install))
        else:
            with self.lock:
                key = (self._index[0] if self._index else None, on, install)
                found = self._offers.get(key)
            if found is None:
                found = material_offer.offer(index, on, install)
                with self.lock:
                    self._offers = {k: v for k, v in self._offers.items() if k[0] == key[0]}
                    self._offers[key] = found
        try:
            stale_now = stale(index, self.install(), self.imported)
        except (ProjectError, OSError, ValueError):
            stale_now = None
        return dict(found, stale=stale_now, summary=summary(index), **({'mine': mine} if mine is not None else {}))

    def entries(self, paths_):
        """{entries {path: entry or None}} of a few paths, resolved now (resolve)."""
        paths_ = _paths(paths_)
        return dict(entries=resolve(self.cache, self.install(), paths_, self.imported, index=self.index()))

    def records(self, paths_, shared=None):
        """The page's records of a few indexed materials, in the shapes POST /library/materials.json gives a map's
        (library_assets.materials), one answer a holder map: dict(version, answers [that answer], found {path:
        {package, key}}, missing [paths no holder could give], entries {path: compact entry})."""
        import library_assets
        from library_donors import shared_for
        paths_ = _paths(paths_)
        game = self.install()
        resolved = resolve(self.cache, game, paths_, self.imported, index=self.index())
        by = {}
        for p, e in resolved.items():
            if e and e['holders']:
                by.setdefault(e['holders'][0]['package'], []).append(p)
        shared = shared if shared is not None else shared_for(self.imported)
        answers, found = [], {}
        for package, names in sorted(by.items()):
            answer = library_assets.materials(self.cache, game, package, names, shared)
            answers.append(answer)
            for p, key in answer['found'].items():
                found[p] = dict(package=answer['source']['package'], key=key)
        return dict(version=library_assets.MATERIAL_VERSION, answers=answers, found=found,
                    missing=[p for p in paths_ if p not in found],
                    entries={p: compact(e) if e else None for p, e in resolved.items()})

    def zones(self, generated, custom=None):
        """What the page draws a made piece's named zones from (POST /materials/zones.json {generated}): the request
        lowered as the Build lowers it (tools/editor/zone_edits.py page_answer, on a capture of its materials from the
        index: material_source.capture; `custom` a material from pictures' capture by id, material_page.Live),
        dict(kind, slotMapping?, surfaces?, slots [{slot, path} or {slot, asset, revision, digest}], rows)."""
        import made_materials
        import material_source
        paths.use('editor')
        import zone_edits
        if not isinstance(generated, dict) or made_materials.problem(generated):
            raise ProjectError(400, "Send {generated}: a made wall, floor, roof or ground shape of the free form whose "
                                    "materials the editor reads%s" % (
                                        ': %s' % made_materials.problem(generated)[1] if isinstance(generated, dict)
                                        and made_materials.problem(generated) else ''))
        wanted = [made_materials.path_of(e) for _, e in made_materials.named(generated) if made_materials.path_of(e)]
        table = lambda: material_source.capture(self.cache, self.install(), wanted, self.imported, index=self.index())  # noqa: E731
        try:
            return zone_edits.page_answer(generated, table, custom)
        except ValueError as error:
            raise ProjectError(400, str(error))

    def texture(self, digest, swatch=False):
        return texture_file(self.cache, self.install(), digest, swatch, self.index(), self.imported)


def _paths(paths_):
    import library_assets
    if not (isinstance(paths_, list) and 0 < len(paths_) <= PATHS_MOST and all(
            isinstance(p, str) and len(p) <= library_assets.MATERIAL_TEXT and library_assets.MATERIAL_PATH.fullmatch(p)
            for p in paths_)):
        raise ProjectError(400, "Send the materials' paths (Package.Group.Name), 1 to %d of them." % PATHS_MOST)
    return paths_


# ---------------------------------------------------------------------------------------------------- the command line
def command(args, error):
    """`viewer.py materials <action>`: scan (progress lines, then `result: <json>`), status, search."""
    from settings import load_settings, resolve_game
    try:
        settings = load_settings() if args.cache is None or args.game is None or args.imported is None else {}
        cache = args.cache or settings['cache']
        given = args.game or settings.get('game')
        game, note = resolve_game(given) if given else (None, 'the game install is not set')
        imported = args.imported or settings.get('imported')
    except (OSError, ValueError) as problem:
        error(f'Settings: {problem}')
    if game is None:
        error(note)
    if cache is None:
        error('the cache folder is not set')
    if args.action == 'scan':
        try:
            result = scan(game, cache, args.jobs, stop=args.stop_file, imported=imported,
                          progress=lambda done, total, name: print('progress: %s %d/%d' % (
                              'merging the index' if name == MERGING else 'reading the materials', done, total), flush=True))
        except (Busy, ValueError) as problem:
            error(str(problem))
        print('result: ' + json.dumps(result), flush=True)
        return 0
    index = load_index(cache)
    if index is None:
        print('The material index has not been built in %s: python -B tools/viewer/viewer.py materials scan' % cache)
        return 1
    if args.action == 'status':
        print(json.dumps(dict(summary=summary(index), stale=stale(index, game, imported), last=load_state(cache)),
                         indent=1))
        return 0
    found = search(index, ' '.join(args.words), limit=args.limit)
    print(json.dumps(found, indent=1))
    return 0
