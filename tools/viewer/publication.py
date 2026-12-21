"""A variant package put in place so that a build killed at any moment leaves a valid package after reconciliation
(build queue plan, 9.3).

A build writes its new package beside the builds folder's (<output>/.work/<Variant>-<stamp>/package) and swaps it in
last. That swap is two directory renames: the old package aside, the new one in. Two renames are not one atomic
operation, so the swap keeps a journal:

  1. with the variant's guard held, <output>/.work/publish/<variant>.json is written (and flushed) before anything
     moves: which build is going in, the paths of the package, the old one's backup and the new one;
  2. the old package is renamed to its backup (<output>/.work/publish/<variant>-<id>.old);
  3. the new package is renamed into place;
  4. the journal says committed;
  5. the backup is deleted and the journal with it.

`recover` reads a journal left by a build that died (run once its processes have all ended: the server's builds are
contained, procs.py, and a command-line build holds the guard) and settles it: a new package wholly in place and
matching its manifest is kept (the backup goes), otherwise the old one comes back from its backup. A journal it can't
read, or whose paths are not where a journal puts them, blocks the variant's output with the reason: nothing is
deleted or retried on a guess.

`guard(output, variant)` is the variant's lock, held by the operating system on <output>/.work/locks/<variant>.lock
(a byte-range lock on Windows, flock elsewhere): it is released when its holder ends, however it ends, and never taken
from a live holder because time passed. Builds take it to put a package in place, readers (Install in the game, the map
pack, Play in game) to read or copy one, so no reader sees half a swap. `FileLock` is the same lock for other files
(the server's ownership of its build queue: buildqueue.py; the user's asset library: asset_store.py).

`swap_folder` and `recover_folder` do the same for a store whose documents are folders (an asset's record and its
files): a revision staged whole, swapped in under a journal, the one before it kept whole (the notes at their place).
"""
import contextlib
import json
import os
from pathlib import Path
import re
import shutil
import time
import uuid

import atomic_files

SCHEMA = 'xcom-map-workshop/publication'
SCHEMA_VERSION = 1
MOVE_TRIES = 61             # up to 15 seconds for a scanner or a copy to let go
PUBLISH_WAIT = 1800.0       # a build waits this long for readers copying the package it replaces
READ_WAIT = 120.0           # a reader waits this long for a build putting its package in place
LOCK_BYTES = 1              # the bytes a FileLock holds at its file's start (Windows: msvcrt.locking's count)
VARIANT = re.compile(r'[A-Za-z][A-Za-z0-9_]*')


class PublishError(Exception):
    pass


class Busy(PublishError):
    pass


class Blocked(PublishError):
    """A journal that can't be settled: the variant's output waits for a person."""


class FileLock:
    """An exclusive lock on a file, held by the operating system for this process until released or until it ends."""

    def __init__(self, path):
        self.path, self.fd = Path(path), None

    def acquire(self, wait=0.0, poll=0.1):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(str(self.path), os.O_RDWR | os.O_CREAT, 0o644)
        deadline = time.monotonic() + wait
        while True:
            try:
                if os.name == 'nt':
                    import msvcrt
                    os.lseek(fd, 0, os.SEEK_SET)
                    msvcrt.locking(fd, msvcrt.LK_NBLCK, LOCK_BYTES)
                else:
                    import fcntl
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                self.fd = fd
                return True
            except OSError:
                if time.monotonic() >= deadline:
                    os.close(fd)
                    return False
                time.sleep(poll)

    def release(self):
        fd, self.fd = self.fd, None
        if fd is None:
            return
        try:
            if os.name == 'nt':
                import msvcrt
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_UNLCK, LOCK_BYTES)
            else:
                import fcntl
                fcntl.flock(fd, fcntl.LOCK_UN)
        except OSError:
            pass
        finally:
            os.close(fd)

    @property
    def held(self):
        return self.fd is not None


def lock_path(output, variant):
    return Path(output) / '.work' / 'locks' / ('%s.lock' % variant.lower())


@contextlib.contextmanager
def guard(output, variant, wait=READ_WAIT):
    """The variant's lock (see the module notes); Busy when another holds it for longer than `wait` seconds."""
    if not VARIANT.fullmatch(str(variant)):
        raise PublishError('%r is not a variant name' % (variant,))
    lock = FileLock(lock_path(output, variant))
    if not lock.acquire(wait):
        raise Busy('another build or reader is using %s (%s); try again' % (variant, lock.path))
    try:
        yield
    finally:
        lock.release()


@contextlib.contextmanager
def guards(output, variants, wait=READ_WAIT):
    """Several variants' locks, taken in one stable order (so two readers of the same packages can't deadlock)."""
    with contextlib.ExitStack() as stack:
        for variant in sorted({v.lower(): v for v in variants}.values(), key=str.lower):
            stack.enter_context(guard(output, variant, wait))
        yield


def journals(output):
    return Path(output) / '.work' / 'publish'


def journal_path(output, variant):
    return journals(output) / ('%s.json' % variant.lower())


def _write(path, data):
    atomic_files.write_text(path, json.dumps(data, indent=1) + '\n', sync=True,
                            temp=path.with_name('%s.%s.tmp' % (path.name, uuid.uuid4().hex[:8])))


def _same(a, b):
    return os.path.normcase(os.path.abspath(str(a))) == os.path.normcase(os.path.abspath(str(b)))


def _within(path, root):
    path, root = os.path.normcase(os.path.abspath(str(path))), os.path.normcase(os.path.abspath(str(root)))
    return path.startswith(root.rstrip('\\/') + os.sep)


def _manifest(folder):
    try:
        m = json.loads((Path(folder) / 'manifest.json').read_text(encoding='utf-8'))
        return m if isinstance(m, dict) else None
    except (OSError, ValueError):
        return None


def verified(folder, identity):
    """Whether the package in `folder` is the build `identity` names ({buildId, attempt?, project?}) and its files
    match its manifest (installs.read_package)."""
    m = _manifest(folder)
    if not m or m.get('buildId') != identity.get('buildId'):
        return False
    if identity.get('attempt') and m.get('attempt') != identity['attempt']:
        return False
    if identity.get('project') and (m.get('project') or {}).get('id') != identity['project']:
        return False
    try:
        import installs
        installs.read_package(folder)
    except Exception:       # noqa: BLE001 - any reason the files don't verify is a package that doesn't verify
        return False
    return True


def _move(source, target):
    """Retry only a refusal to rename. Never replace a conflicting destination on Windows."""
    for attempt in range(MOVE_TRIES):
        try:
            return Path(source).rename(target)
        except PermissionError:
            if attempt + 1 == MOVE_TRIES:
                raise
            time.sleep(0.25)


def publish(output, variant, staging, existing, identity, boundary=None):
    """Put `staging` in place as <output>/<variant>, the variant's guard held by the caller. `existing`: the builds
    folder's package of the variant (its own folder, maybe in another case) or None; identity: {buildId, attempt,
    project} of the new package. boundary(name), when given, is called after each step (tests stop the process there).
    Returns a list of warnings (a backup that could not be deleted). A PublishError when the new package could not be
    put in place: the old one is then as it was."""
    output, staging = Path(output), Path(staging)
    boundary = boundary or (lambda name: None)
    settled = recover(output, variant)
    if settled and settled.get('state') == 'blocked':
        raise Blocked(settled['reason'])
    final = output / variant
    folder = journals(output)
    folder.mkdir(parents=True, exist_ok=True)
    backup = folder / ('%s-%s.old' % (variant.lower(), uuid.uuid4().hex[:12]))
    journal = journal_path(output, variant)
    previous = _manifest(existing) if existing is not None else None
    _write(journal, dict(schema=SCHEMA, schemaVersion=SCHEMA_VERSION, variant=variant, state='prepared',
                         final=str(final), existing=str(existing) if existing is not None else None, backup=str(backup),
                         staging=str(staging), build=dict(identity),
                         previous=(previous or {}).get('buildId'), at=time.time()))
    boundary('journal')
    aside = False
    try:
        if existing is not None:
            _move(existing, backup)
            aside = True
            boundary('old-aside')
        _move(staging, final)
    except OSError as error:
        # Keep the finished folder through work pruning. If rollback fails the journal must stay for recovery.
        with contextlib.suppress(OSError):
            (staging.parent / 'keep-package').touch()
        try:
            if aside:
                _move(backup, existing)
            journal.unlink(missing_ok=True)
        except OSError as rollback:
            raise Blocked('The swap needs recovery (%s). Close files in %s and restart the editor. '
                          'The finished package is at %s.' % (rollback, final, staging)) from error
        why = ('Close files in %s and pause any copy or sync.' % final if isinstance(error, PermissionError)
               else 'Check the builds folder.')
        raise PublishError('The new package for %s could not be put in place. %s The finished package is at %s. '
                           'The previous output is unchanged (%s).' % (variant, why, staging, error)) from error
    boundary('new-in-place')
    data = json.loads(journal.read_text(encoding='utf-8'))
    _write(journal, dict(data, state='committed'))
    boundary('committed')
    warnings = []
    if backup.exists():
        try:
            shutil.rmtree(backup)
        except OSError as error:
            warnings.append('the last package\'s copy %s could not be deleted (%s); the next build deletes it' % (backup, error))
            return warnings
    boundary('cleaned')
    journal.unlink(missing_ok=True)
    return warnings


def recover(output, variant):
    """Settle a journal left for the variant (see the module notes), the guard held by the caller and none of the
    build's processes left. None when there is none, else dict(state, reason): committed (the new package kept),
    restored (the old one put back), kept (nothing had moved), none (no package before, and the new one never went
    in), blocked (the journal can't be settled; nothing changed)."""
    output = Path(output)
    journal = journal_path(output, variant)
    if not journal.is_file():
        return None
    try:
        data = json.loads(journal.read_text(encoding='utf-8'))
        if not isinstance(data, dict) or data.get('schema') != SCHEMA or data.get('schemaVersion') != SCHEMA_VERSION:
            raise ValueError('not a publication journal of this editor')
        final, backup = Path(data['final']), Path(data['backup'])
        existing = Path(data['existing']) if data.get('existing') else None
        build = data.get('build') or {}
        if not (_same(final, output / variant) and _within(backup, journals(output))
                and (existing is None or _same(existing.parent, output)) and isinstance(build.get('buildId'), str)
                and data.get('state') in ('prepared', 'committed')):
            raise ValueError('its paths or its state are not a journal\'s')
    except (OSError, ValueError, KeyError, TypeError) as error:
        return dict(state='blocked', reason='%s can\'t be settled (%s): the builds of %s wait until it is looked at and '
                                            'moved away' % (journal, error, variant))
    home = existing if existing is not None else final
    if data['state'] == 'committed' or (final.is_dir() and _manifest(final) and _manifest(final).get('buildId') == build['buildId']):
        if data['state'] != 'committed' and not verified(final, build):
            # the new package is in place but does not match its manifest: set aside, the old one back
            rejected = journals(output) / ('%s-%s.rejected' % (variant.lower(), uuid.uuid4().hex[:12]))
            final.rename(rejected)
            if backup.is_dir():
                _move(backup, home)
                journal.unlink(missing_ok=True)
                return dict(state='restored', reason='the new package did not match its manifest (kept in %s)' % rejected)
            journal.unlink(missing_ok=True)
            return dict(state='none', reason='the new package did not match its manifest (kept in %s)' % rejected)
        if backup.exists():
            try:
                shutil.rmtree(backup)
            except OSError as error:
                return dict(state='committed', reason='the new package is in place; its old copy %s could not be deleted '
                                                      'yet (%s)' % (backup, error))
        journal.unlink(missing_ok=True)
        return dict(state='committed', reason='the new package %s is in place' % build['buildId'])
    if backup.is_dir():
        if final.exists() and not _same(final, home):
            return dict(state='blocked', reason='%s and the last package\'s copy %s are both there: the builds of %s wait '
                                                'until one is moved away' % (final, backup, variant))
        if home.exists():
            return dict(state='blocked', reason='%s and the last package\'s copy %s are both there: the builds of %s wait '
                                                'until one is moved away' % (home, backup, variant))
        _move(backup, home)
        journal.unlink(missing_ok=True)
        return dict(state='restored', reason='the last package (%s) is back in place' % data.get('previous'))
    if existing is not None and not existing.exists():
        return dict(state='blocked', reason='%s and its copy %s are both missing: the builds of %s wait until it is looked '
                                            'at' % (existing, backup, variant))
    journal.unlink(missing_ok=True)
    return dict(state='kept' if existing is not None else 'none',
                reason='nothing had moved: the last package is as it was' if existing is not None else 'no package was put in place')


def pending(output):
    """The variants with a journal in the builds folder: [variant name as the journal has it, or its file stem]."""
    folder = journals(output)
    found = []
    for path in sorted(folder.glob('*.json')) if folder.is_dir() else ():
        try:
            name = json.loads(path.read_text(encoding='utf-8')).get('variant')
        except (OSError, ValueError, AttributeError):
            name = None
        found.append(name if isinstance(name, str) and VARIANT.fullmatch(name) and name.lower() == path.stem else path.stem)
    return found


def recover_all(output, wait=0.0):
    """Every journal of the builds folder settled (recover), each under its guard: {variant: result}. A variant whose
    guard is held (a live command-line build) is left for later: {state: 'busy'}."""
    results = {}
    for variant in pending(output):
        if not VARIANT.fullmatch(variant):
            results[variant] = dict(state='blocked', reason='%s is not a journal of a variant' % journal_path(output, variant))
            continue
        try:
            with guard(output, variant, wait):
                results[variant] = recover(output, variant)
        except Busy:
            results[variant] = dict(state='busy', reason='a build is putting %s in place' % variant)
        except OSError as error:
            results[variant] = dict(state='blocked', reason='%s could not be settled: %s' % (variant, error))
    return results


# ---- a folder of several files swapped whole (the user's assets: asset_store.py)
#
# A store whose documents are folders (an asset's record and its files) saves a revision by writing it whole into a
# staging folder, then swapping it in, keeping the folder that was there whole as the previous revision. As for a
# package, the swap is renames under a journal, written before anything moves:
#
#   1. the journal (`journal`): the final folder, the staged one, where the folder that was there goes for now
#      (`aside`) and where the previous revision is kept (`previous`), and how the new folder is told (`check`: a file
#      of it and that file's SHA-256);
#   2. the folder that was there renamed aside; 3. the staged one renamed into place; 4. the journal says committed;
#   5. the older previous revision deleted and the one set aside kept as the previous; 6. the journal deleted.
#
# `recover_folder` settles a journal left by a writer that stopped: a new folder wholly in place (its check file's
# hash) is kept and the steps after it finished; otherwise the folder set aside comes back. A journal it can't read,
# or whose paths leave the store's root, blocks with the reason: nothing is moved on a guess. The store's writer
# holds its own lock (FileLock) around a save and a recovery.

FOLDER_SCHEMA = 'xcom-map-workshop/folder-swap'


def move_folder(source, target):
    """A folder (or a file) renamed, a refusal of the rename tried again for a while (a scanner holding a file): the
    one place a store of folders moves them."""
    return _move(source, target)


def _digest_of(path):
    import hashlib
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return None


def swap_folder(journal, final, staging, previous, check, root, boundary=None):
    """Put `staging` in place as `final`, the folder that was there kept whole as `previous` (an older one there
    deleted). `check`: (a file name of the new folder, its SHA-256). `root`: the store's folder, which every path must
    be inside. boundary(name), when given, is called after each step (tests stop there). Returns a list of warnings (an
    older revision that could not be deleted yet). A PublishError when the new folder could not be put in place: the
    old one is then as it was."""
    journal, final, staging, previous = Path(journal), Path(final), Path(staging), Path(previous)
    boundary = boundary or (lambda name: None)
    settled = recover_folder(journal, root)
    if settled and settled.get('state') == 'blocked':
        raise Blocked(settled['reason'])
    for path in (final, staging, previous, journal):
        if not _within(path, root):
            raise PublishError('%s is not inside %s' % (path, root))
    aside = previous.with_name('%s.%s.aside' % (previous.name, uuid.uuid4().hex[:12]))
    journal.parent.mkdir(parents=True, exist_ok=True)
    aside.parent.mkdir(parents=True, exist_ok=True)
    _write(journal, dict(schema=FOLDER_SCHEMA, schemaVersion=SCHEMA_VERSION, state='prepared', final=str(final),
                         staging=str(staging), aside=str(aside), previous=str(previous),
                         check=dict(file=check[0], sha256=check[1]), at=time.time()))
    boundary('journal')
    moved = False
    try:
        if final.exists():
            _move(final, aside)
            moved = True
            boundary('old-aside')
        _move(staging, final)
    except OSError as error:
        try:
            if moved:
                _move(aside, final)
            journal.unlink(missing_ok=True)
        except OSError as rollback:
            raise Blocked('The swap needs recovery (%s): close the files in %s and try again.' % (rollback, final)) from error
        raise PublishError('%s could not be put in place (%s); it is as it was.' % (final.name, error)) from error
    boundary('new-in-place')
    _write(journal, dict(json.loads(journal.read_text(encoding='utf-8')), state='committed'))
    boundary('committed')
    warnings = _keep_aside(aside, previous)
    boundary('kept')
    journal.unlink(missing_ok=True)
    return warnings


def _keep_aside(aside, previous):
    """The folder set aside made the previous revision: the older one there deleted first."""
    warnings = []
    if aside.exists():
        if previous.exists():
            try:
                shutil.rmtree(previous) if previous.is_dir() else previous.unlink()
            except OSError as error:
                warnings.append('the revision before the last, %s, could not be deleted yet (%s)' % (previous, error))
                return warnings
        _move(aside, previous)
    return warnings


def recover_folder(journal, root):
    """Settle a folder swap's journal (the notes above), the store's lock held by the caller. None when there is none,
    else dict(state, reason): committed (the new folder kept, the one before it kept as the previous revision),
    restored (the folder that was there put back), kept (nothing had moved), blocked (it can't be settled)."""
    journal = Path(journal)
    if not journal.is_file():
        return None
    try:
        data = json.loads(journal.read_text(encoding='utf-8'))
        if not isinstance(data, dict) or data.get('schema') != FOLDER_SCHEMA or data.get('schemaVersion') != SCHEMA_VERSION:
            raise ValueError('not a folder swap\'s journal of this editor')
        final, staging, aside, previous = (Path(data[k]) for k in ('final', 'staging', 'aside', 'previous'))
        check = data['check']
        if not all(_within(p, root) for p in (final, staging, aside, previous)) or data.get('state') not in ('prepared', 'committed') \
                or not isinstance(check, dict) or not isinstance(check.get('file'), str) or '/' in check['file'] \
                or '\\' in check['file'] or not isinstance(check.get('sha256'), str):
            raise ValueError('its paths or its state are not a journal\'s')
    except (OSError, ValueError, KeyError, TypeError) as error:
        return dict(state='blocked', reason='%s can\'t be settled (%s): writes there wait until it is looked at and moved '
                                            'away' % (journal, error))
    new_in_place = final.is_dir() and _digest_of(final / check['file']) == check['sha256']
    if data['state'] == 'committed' or new_in_place:
        warnings = _keep_aside(aside, previous)
        journal.unlink(missing_ok=True)
        return dict(state='committed', reason='the new revision of %s is in place%s' % (
            final.name, ('; ' + warnings[0]) if warnings else ''))
    if aside.exists():
        if final.exists():
            return dict(state='blocked', reason='%s and the copy set aside, %s, are both there: writes wait until one is '
                                                'moved away' % (final, aside))
        _move(aside, final)
        journal.unlink(missing_ok=True)
        return dict(state='restored', reason='the revision of %s before the save that stopped is back in place' % final.name)
    journal.unlink(missing_ok=True)
    return dict(state='kept', reason='nothing had moved: %s is as it was' % final.name)


# `swap_many` and `recover_many` put several folders or files in place together, all of them or none (a bundle of
# the user's assets imported: asset_store.AssetStore.commit_many). Each step is swap_folder's (the folder there set
# aside, the staged one put in, the one set aside kept as the previous revision once all are in), under one journal:
# prepared, then placed once every folder is in, then committed. `then()`, called once all are placed, is the last
# write of the change in another store (the prefab a bundle carries, saved by its own store): the journal records what
# it writes (`after`), so a recovery that finds the journal placed but not committed asks `landed(after)` whether it was
# written; the change is kept whole if it was, rolled back whole if it was not. A journal that was prepared but not
# placed is always rolled back: every step whose new folder is in goes back to its staging folder, every folder set
# aside comes back. A journal it can't read, or whose paths leave the stores' folders, blocks with the reason.

MANY_SCHEMA = 'xcom-map-workshop/many-swap'
MANY_WITH_FILES = 2   # check.file is null when the final path itself is the file to verify


def _within_any(path, roots):
    return any(_within(path, root) for root in roots)


def swap_many(journal, steps, roots, boundary=None, after=None, then=None):
    """Put every step's `staging` in place as its `final` (steps: [dict(final, staging, previous, check=(file name,
    SHA-256))], file name None for a single file), keeping each `previous` once all are in, `then()` called once they are all in
    place (the notes above). `roots`: the stores' folders every path must be inside. A failure part way (a refused
    rename, `then` raising) rolls every step back and raises again: the store is as it was. Returns the warnings."""
    journal = Path(journal)
    boundary = boundary or (lambda name: None)
    roots = [str(r) for r in roots]
    planned = []
    for step in steps:
        final, staging, previous = Path(step['final']), Path(step['staging']), Path(step['previous'])
        for path in (final, staging, previous):
            if not _within_any(path, roots):
                raise PublishError('%s is not inside %s' % (path, ', '.join(roots)))
        aside = previous.with_name('%s.%s.aside' % (previous.name, uuid.uuid4().hex[:12]))
        aside.parent.mkdir(parents=True, exist_ok=True)
        planned.append(dict(final=str(final), staging=str(staging), aside=str(aside), previous=str(previous),
                            check=dict(file=step['check'][0], sha256=step['check'][1])))
    if not _within_any(journal, roots):
        raise PublishError('%s is not inside %s' % (journal, ', '.join(roots)))
    journal.parent.mkdir(parents=True, exist_ok=True)
    version = MANY_WITH_FILES if any(s['check']['file'] is None for s in planned) else SCHEMA_VERSION
    record = dict(schema=MANY_SCHEMA, schemaVersion=version, state='prepared', roots=roots, steps=planned,
                  after=after, at=time.time())
    _write(journal, record)
    boundary('journal')
    try:
        for k, step in enumerate(planned):
            final, staging, aside = Path(step['final']), Path(step['staging']), Path(step['aside'])
            if final.exists():
                _move(final, aside)
                boundary('aside-%d' % k)
            _move(staging, final)
            boundary('in-%d' % k)
        _write(journal, dict(record, state='placed'))
        boundary('placed')
        if then is not None:
            then()
            boundary('then')
    except (OSError, PublishError, ValueError) as error:
        settled = _roll_back(planned)
        if settled:
            raise Blocked('The change needs recovery (%s): close the files in the asset library and try again.' % settled) from error
        journal.unlink(missing_ok=True)
        raise
    except Exception:
        # (any other refusal of `then`, a store's own: the change rolled back whole, then said)
        settled = _roll_back(planned)
        if not settled:
            journal.unlink(missing_ok=True)
        raise
    _write(journal, dict(record, state='committed'))
    boundary('committed')
    warnings = []
    for step in planned:
        warnings += _keep_aside(Path(step['aside']), Path(step['previous']))
    boundary('kept')
    journal.unlink(missing_ok=True)
    return warnings


def _roll_back(steps):
    """Every step put back as it was before the swap: its new folder (where it is in) back to its staging folder, the
    folder set aside back in its place. None, or words saying what could not be put back."""
    for step in reversed(steps):
        final, staging, aside = Path(step['final']), Path(step['staging']), Path(step['aside'])
        check = step['check']
        try:
            record = final if check['file'] is None else final / check['file']
            if not staging.exists() and _digest_of(record) == check['sha256']:
                _move(final, staging)
            if aside.exists():
                if final.exists():
                    return '%s and the copy set aside, %s, are both there' % (final, aside)
                _move(aside, final)
        except OSError as error:
            return '%s could not be put back (%s)' % (final, error)
    return None


def recover_many(journal, landed=None):
    """Settle a many-folder swap's journal (the notes above), the store's lock held by the caller. None when there is
    none, else dict(state, reason, steps): committed (every new folder kept), restored (every step as it was before),
    blocked (it can't be settled). `landed(after)`: whether the write `then` made was written."""
    journal = Path(journal)
    if not journal.is_file():
        return None
    try:
        data = json.loads(journal.read_text(encoding='utf-8'))
        if not isinstance(data, dict) or data.get('schema') != MANY_SCHEMA or data.get('schemaVersion') not in (
                SCHEMA_VERSION, MANY_WITH_FILES):
            raise ValueError('not a many-folder swap\'s journal of this editor')
        roots, steps = data['roots'], data['steps']
        if not isinstance(roots, list) or not roots or not isinstance(steps, list) \
                or data.get('state') not in ('prepared', 'placed', 'committed'):
            raise ValueError('its roots, steps or state are not a journal\'s')
        for step in steps:
            check = step['check']
            name = check['file']
            single = name is None and data['schemaVersion'] == MANY_WITH_FILES
            if not all(_within_any(step[k], roots) for k in ('final', 'staging', 'aside', 'previous')) \
                    or not isinstance(check.get('sha256'), str) \
                    or not (single or isinstance(name, str) and name not in ('', '.', '..') and '/' not in name and '\\' not in name):
                raise ValueError('its paths are not a journal\'s')
    except (OSError, ValueError, KeyError, TypeError) as error:
        return dict(state='blocked', reason='%s can\'t be settled (%s): writes there wait until it is looked at and moved '
                                            'away' % (journal, error), steps=0)
    made = data['state'] == 'committed'
    if not made and data['state'] == 'placed' and data.get('after') is not None and landed is not None:
        try:
            made = bool(landed(data['after']))
        except Exception:       # noqa: BLE001 (a write that can't be read back counts as not written)
            made = False
    if made:
        warnings = []
        for step in steps:
            warnings += _keep_aside(Path(step['aside']), Path(step['previous']))
        journal.unlink(missing_ok=True)
        return dict(state='committed', steps=len(steps), reason='the %d new revisions it put in are kept%s' % (
            len(steps), ('; ' + warnings[0]) if warnings else ''))
    settled = _roll_back(steps)
    if settled:
        return dict(state='blocked', steps=len(steps), reason='%s: writes wait until one is moved away' % settled)
    journal.unlink(missing_ok=True)
    return dict(state='restored', steps=len(steps), reason='the %d assets it was putting in are as they were before it'
                                                           % len(steps))
