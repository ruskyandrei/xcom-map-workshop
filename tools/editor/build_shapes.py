"""Prepare uncached shape geometry before compiling a large project.

The compiler still checks each record in order and owns all decisions about
accepting it, diagnostics, and the cuts it needs. A worker can only populate
the existing shape store. On a miss the regular reader does the work.
"""
import os

import made_edits
import made_shell
import made_store


def _prepare(request):
    if made_edits.shell_problem(request) is None:
        made_shell.cut_count(request['shell'])


def _missing(added):
    seen = set()
    for entry in added:
        request = entry.get('generated') if isinstance(entry, dict) else None
        if not isinstance(request, dict) or request.get('kind') != 'shell':
            continue
        shell = request.get('shell')
        if not isinstance(shell, dict) or 'cut' in shell:
            continue
        try:
            key = made_shell.canonical(shell)
        except (TypeError, ValueError, RecursionError):
            continue
        if key not in seen:
            seen.add(key)
            if made_store.read('facts', key) is None:
                yield request


def prepare(added):
    """Leave small jobs and previously prepared shapes on the ordinary path."""
    jobs = min(4, (os.cpu_count() or 1) // 4)
    if jobs < 2 or not made_store.folder() or not isinstance(added, list) or len(added) < 8:
        return
    missing = list(_missing(added))
    if len(missing) < 8:
        return
    from concurrent.futures import ProcessPoolExecutor
    from concurrent.futures.process import BrokenProcessPool
    import multiprocessing
    try:
        with ProcessPoolExecutor(jobs, mp_context=multiprocessing.get_context('spawn')) as pool:
            # Leave validation and errors to the compiler even if one task
            # fails. Pool shutdown waits for all the scheduled writes.
            for request in missing:
                pool.submit(_prepare, request)
    except (OSError, BrokenProcessPool):
        pass
