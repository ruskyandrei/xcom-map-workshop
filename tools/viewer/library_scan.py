"""Donor scan workers and the on-disk library index. Workers must remain importable by spawn."""
import json
import os
import struct
import time
from pathlib import Path

import atomic_files
from library_donors import donors, imported_donors, part_of, sha256
from library_records import LINKED, describe, describe_assembly, floor_piece_actors, grouped, level_assemblies
from library_index import INDEX_VERSION, build_index, drop_donor, merge_donor, now


# classes that are a map's own fixtures, not pieces
LEFT_OUT = ('XComLevelVolume', 'XComBuildingVolume', 'XComFloorVolume')


class _Nowhere:
    """A destination that has nothing: a closure against it is everything a piece needs."""
    assets = {}


_SCHEMAS = {}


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
    actorClass, size, hidden, partner, destroyedLook?, closure, refused, cuts)]) or dict(package, error).
    `job`: (name, role, path, the folder of the script packages it is read with (default: its own), the folder of
    Enemy Within's where it is of Enemy Unknown's cook (a closure that saves what those classes lack is refused:
    transplant.undeclared))."""
    name, role, path = job[:3]
    path = Path(path)
    try:
        import prop_looks
        import schema as schema_module
        import transplant
        from export import UNREADABLE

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
            # Each actor can override its archetype's events. Keep the result with this copy, outside the
            # recipe and its shared closure, so an assembly describes its pivot and a favourite keeps its key.
            if cls in prop_looks.STATE_CLASSES:
                try:
                    what['destroyedLook'] = prop_looks.destroyed_look(prop_looks.states(p, actor))
                except UNREADABLE:
                    what['destroyedLook'] = 'unknown'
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
        earlier = None
        for r in sorted(results, key=lambda r: r['package'].lower()):
            if any(d['package'].lower() == r['package'].lower() for d in index['donors']):
                if earlier is None:
                    earlier = kept_scans(cache)  # a pure addition needs none of the other maps' scans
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
