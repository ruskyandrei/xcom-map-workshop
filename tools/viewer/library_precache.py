"""Plan and execute cancellable batches of donor exports. The progress queue belongs to each worker."""
import os
import re
import time

from projects import ProjectError
from library_donors import digest_of, donors, shared_for
from library_index import EFFECT_FAMILIES
from library_scan import load_index
from library_assets import PIECE_VERSION, piece, piece_folder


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
