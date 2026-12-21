"""Export on first open: the viewer's server exports a map of the LWR install the first time the page asks for it.

The catalogue lists every map the install plays (catalogue.with_install); one not exported yet has no root. Opening it
in the page's map browser asks the server to export it: `viewer.py export <package> --scope map` runs in the
background into the cache root (18-32 s for the maps tried), one export at a time, and when it is done the map's entry
takes the new generation, so the page can open it at once, with no restart.

  POST /maps/<id>/export        export the map (202; 409 while another map exports; an exported map answers ready);
                                {"prepare": true} exports an exported map again, for a newer export's data (the editor
                                lights plan's export 18: the page's Prepare; and a map /maps.json marks outdated, older
                                than EXPORT_VERSION, which the page prepares again when it opens), keeping the older
                                generation
  GET  /maps/<id>/export.json   its state: idle, running, ready or failed, the seconds so far, its progress (from the
                                export's `progress: <what> <done>/<total>` lines: the map's pieces are 90% of the
                                bar, its streamed packages' the rest), the error, the log's last lines, and whether
                                another map is exporting (busy)

The package is found when the export starts (map_sources.package_of in the install settings.resolve_game finds then,
or the library of imported maps), since switch_install renames the install's folder while the server runs. A map of
the library is exported with its own records and the install's cooked folders (`viewer.py export --records <its
map.json> --game <install>`).

An export is a contained process tree, as a build is (procs.launch; review finding 48): Cancel ends it by its job,
never by a process id that may have been reused, and a server that dies, however it dies, takes it with it, so no
export goes on writing into the cache with no one following it.
"""
import datetime
import json
from pathlib import Path
import subprocess
import sys
import threading
import time

from builds import PROGRESS
from catalogue import generation, import_key, select
import editor_log
import map_sources
import procs
from projects import ProjectError
from settings import resolve_game

VIEWER = Path(__file__).resolve().parent / 'viewer.py'
KEEP = 200


def now():
    return datetime.datetime.now().isoformat(timespec='seconds')


def result_of(lines):
    """The export command's JSON result (its last output: {"folder": ..., "counts": ..., "diagnostics": ...})."""
    for start in range(len(lines) - 1, -1, -1):
        if lines[start] == '{':
            try: return json.loads('\n'.join(lines[start:]))
            except ValueError: return None
    return None


class ExportRunner:
    def __init__(self, catalogue, cache, lwr, command=None, prune=False, digests=None, imported=None):
        """catalogue: the server's (its entries are updated in place); cache: the cache root exports go to; lwr: the
        game setting (a game folder or a folder holding it, or None). command(package[, more]) gives the export's
        command line, `more` the arguments a map of the library of imported maps adds (tests stub it). prune: once a
        map has its new generation, its older ones are deleted (prune.py; the main server's runner). digests: the
        install's packages' SHA-256 (catalogue.PackageDigests), by which recheck sees a package changed in place.
        imported: the library of imported maps' folder (map_sources.py), or None."""
        self.catalogue, self.cache, self.lwr, self.prune = catalogue, Path(cache), lwr, prune
        self.digests = digests
        self.imported = Path(imported) if imported else None
        self.command = command or (lambda package, more=(): [sys.executable, '-B', '-u', str(VIEWER), 'export', str(package),
                                                             '--scope', 'map', '--cache', str(self.cache)] + list(more))
        self.lock = threading.Lock()
        self.job = None

    def entry(self, map_id):
        entry = self.catalogue['maps'].get(map_id)
        if entry is None: raise ProjectError(404, f'No map called {map_id} is listed.')
        return entry

    def game(self):
        if self.lwr is None: raise ProjectError(409, 'The game install is not set: choose it in the editor (viewer.py settings --game ...).')
        game, note = resolve_game(self.lwr)
        if game is None: raise ProjectError(409, f'The game install was not found: {note}')
        return game

    def _resolve(self, map_id):
        game = self.game()
        path, imported = map_sources.package_source(game, self.imported, map_id)
        if path is None:
            raise ProjectError(404, f'{map_id}.upk is not in {game}' + (' nor in the imported maps' if self.imported else '') + '.')
        return path, imported, game

    def package(self, map_id):
        return self._resolve(map_id)[0]

    def _source(self, map_id):
        """Resolve the command and the records it depends on from one lookup."""
        if self.imported is None:
            return self.package(map_id), None, None
        package, imported, game = self._resolve(map_id)
        if imported is None:
            return package, None, None
        return package, tuple(imported['records']), game

    def _command(self, package, records, game):
        if records is None:
            return self.command(package)
        return self.command(package, ['--records', str(package.parent / map_sources.MAP_FILE), '--game', str(game)])

    def export_command(self, map_id):
        """The command line, including an imported map's records and the install's cooked folders."""
        return self._command(*self._source(map_id))

    def start(self, map_id, prepare=False, owner=None):
        """Keep the current generation during preparation. Reserve the slot before the first slow source read,
        so cancellation and the guard against switching installs cover that read too."""
        with self.lock:
            entry = self.entry(map_id)
            running = self.job if self.job and self.job['state'] == 'running' else None
            if (entry.get('ready') and not prepare) or (running and running['map'] == map_id): return self._status(map_id)
            if running:
                raise ProjectError(409, f'{running["label"]} is being prepared. One map at a time.',
                                   exporting=running['map'])
            job = self.job = dict(map=map_id, label=entry.get('label') or map_id, entry=entry, state='running',
                                  startedAt=now(), started=time.monotonic(), seconds=0, lines=[], error=None,
                                  folder=None, progress=None, owner=owner)
        try:
            source = self._source(map_id)
            try:
                digest = self.digests.digest(source[0])[0] if self.digests is not None else None
            except OSError as error:
                raise ProjectError(409, f'{map_id} could not be read. Try preparing it again ({error}).') from None
            command = self._command(*source)
            with self.lock:
                if job.get('cancelled'):
                    job.update(state='failed', error='Preparation cancelled.')
                    return self._status(map_id)
                if self.entry(map_id) is not entry:
                    raise ProjectError(409, f'{map_id} changed. Prepare the map again.')
                try:
                    tree = procs.launch(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                        encoding='utf-8', errors='replace', creationflags=procs.CREATE_NO_WINDOW)
                except OSError as error:
                    raise ProjectError(500, f'{job["label"]} could not be prepared: its export did not start ({error}).')
                job.update(pid=tree.pid, tree=tree, source=source, digest=digest)
                editor_log.write('job', job='export', state='started', map=map_id, prepare=bool(prepare))
                threading.Thread(target=self._follow, args=(job, tree), daemon=True).start()
                return self._status(map_id)
        except Exception as error:
            with self.lock:
                job.update(state='failed', error=str(error))
            raise

    def running(self):
        """The label of the map being exported, or None."""
        with self.lock:
            return self.job['label'] if self.job and self.job['state'] == 'running' else None

    def cancel_owned(self, owner):
        with self.lock:
            job = self.job
            if not job or job['state'] != 'running' or job['owner'] != owner:
                return
            job['cancelled'] = True
            tree = job.get('tree')
        if tree is not None:
            tree.terminate()

    def _follow(self, job, tree):
        proc = tree.proc
        lines = []
        for raw in proc.stdout:
            line = raw.rstrip()
            m = PROGRESS.match(line.strip())
            if m and m.group(2):
                # the map's pieces, then each streamed package's: the map is most of the work
                done, total = int(m.group(2)), int(m.group(3))
                what = m.group(1)
                share = done / max(total, 1)
                with self.lock:
                    job['progress'] = dict(what=what, done=done, total=total,
                                           fraction=round(0.9 * share if what == 'reading the map' else 0.9 + 0.1 * share, 3))
                continue
            lines.append(line)
            with self.lock: job['lines'] = (job['lines'] + [line])[-KEEP:]
        proc.stdout.close()
        code = proc.wait()
        tree.drain(timeout=30, kill_after=5)        # anything it left running ends before the map takes its result
        tree.close()
        error, fresh = None, None
        if code:
            error = next((l for l in reversed(lines) if l.strip()), f'the export stopped (exit {code})')
        else:
            result = result_of(lines)
            try:
                if not result or not result.get('folder'): raise ValueError('the export printed no result')
                fresh = generation(result['folder'])
                if fresh['id'].casefold() != job['map'].casefold() or fresh['scope'] != 'map':
                    raise ValueError(f'the export made {fresh["id"]} ({fresh["scope"]}), not {job["map"]}')
            except (ValueError, OSError) as problem:
                error, fresh = str(problem), None
        # Resolve and hash outside the lock. Even a failed export can have lost its source.
        check = (job['source'], job['digest'], fresh)
        current = self._current(job['map']) if self.digests is not None else None
        published = False
        with self.lock:
            if self.job is not job:
                return
            entry = self.catalogue['maps'].get(job['map'])
            if job.get('cancelled'):
                error = 'Preparation cancelled.'
            elif entry is not job['entry']:
                error = 'The map was removed or replaced during preparation. Prepare the map again.'
            elif self.digests is not None:
                problem = self._choose(entry, check, current)
                if current is None and fresh is not None:
                    job['pendingCheck'] = check
                error = error or problem
                published = fresh is not None and not error and entry['root'] == fresh['root']
            elif fresh:
                candidates = dict(entry.get('candidates') or {})
                candidates[fresh['sha256']] = fresh
                entry.update(root=fresh['root'], scope=fresh['scope'], priority=fresh['priority'], sha256=fresh['sha256'],
                             candidates=candidates, packageDigest=fresh['sha256'], packageStamp=None)
                entry['ready'] = published = True
            if not error:
                job['folder'] = str(entry['root'])
            job['error'] = error
            job['exitCode'] = code
            job['seconds'] = round(time.monotonic() - job['started'], 1)
            job['state'] = 'failed' if error else 'ready'
        editor_log.write('job', job='export', state=job['state'], map=job['map'], seconds=job['seconds'],
                         **({'error': job['error'], 'exitCode': code} if job['error'] or code else {}))
        # the map now serves its new generation: its older ones go (prune.py)
        if published and self.prune:
            try:
                import prune
                job['pruned'] = prune.prune(self.cache, only=Path(fresh['root']).parent, keep=[fresh['root']])['removed']
            except OSError:
                pass

    def _current(self, map_id):
        """The source as it is now. A missing or locked file can become readable at the next listing."""
        try:
            source = self._source(map_id)
            return source, *self.digests.digest(source[0]), import_key(source, self.digests)
        except (OSError, ProjectError):
            return None

    @staticmethod
    def _choose(entry, check, current):
        """Publish under the runner lock. A generation for A stays a candidate for A if the package is now B."""
        source, expected, fresh = check
        if current is None:
            entry['ready'] = False
            entry.update(root=None, priority=None, sha256=None, packageDigest=None, packageStamp=None, pendingCheck=check)
            return 'The map source could not be checked. Refresh the map list to try again.'
        entry.pop('pendingCheck', None)
        actual, digest, stamp, key = current
        if actual[1] is not None and not entry.get('blankBase'):
            entry['missions'], entry['groups'] = map_sources.mission_rows(actual[1])
        candidates = dict(entry.get('candidates') or {})
        variants = dict(entry.get('variants') or {})
        if source != actual:
            # The same package can give a different scene under a new set of mission records.
            candidates.clear()
            variants.clear()
        elif fresh and fresh['sha256'] == expected and fresh.get('importKey') == key:
            candidates[expected] = fresh
            variants[expected,key] = fresh
        selected = select(dict(entry, root=None, candidates=candidates, variants=variants), digest, stamp, key)
        if not selected['ready']:
            entry['ready'] = False
        entry.update(selected)
        if not selected['ready'] or (fresh and (fresh['sha256'] != expected or fresh.get('importKey') != key)):
            return 'The map source changed during preparation. Prepare the map again.'

    def recheck(self):
        """Each exported map of the install served from the export of its file as the file is now (review finding 18):
        a package changed in place since its map was chosen is hashed again and the map takes its newest export of the
        new file, or is listed unprepared (catalogue.select). Cheap when nothing changed: a stat of each file."""
        if self.digests is None: return
        with self.lock:
            entries = [(e, e.get('packageStamp'), e.get('pendingCheck')) for e in self.catalogue['maps'].values()
                       if e.get('packageStamp') or e.get('pendingCheck')]
        changed = False
        for entry, stamp, pending in entries:
            key = None
            records = None
            if pending:
                current = self._current(entry['id'])
                if current is None: continue
            elif entry.get('imported') and not entry.get('blankBase'):
                current = self._current(entry['id'])
                if current is None:
                    digest, now, key = None, stamp, ''
                else:
                    source, digest, now, key = current
                    records = source[1]
                if now == stamp and key == entry.get('importKey'): continue
            else:
                try:
                    if tuple(self.digests.stamp(stamp[0])) == tuple(stamp): continue
                    digest, now = self.digests.digest(stamp[0])
                except OSError:
                    continue
            with self.lock:
                if (self.catalogue['maps'].get(entry['id']) is not entry or entry.get('packageStamp') != stamp
                        or entry.get('pendingCheck') is not pending): continue
                if self.job and self.job['state'] == 'running' and self.job['map'] == entry['id']: continue
                if pending:
                    problem = self._choose(entry, pending, current)
                    if self.job and self.job.get('pendingCheck') is pending:
                        self.job.pop('pendingCheck')
                        if problem:
                            self.job.update(error=problem)
                        else:
                            self.job.update(state='ready', error=None, folder=str(entry['root']))
                else:
                    fresh = select(entry, digest, now, key)
                    if records is not None:
                        fresh['missions'], fresh['groups'] = map_sources.mission_rows(records)
                    if not fresh['ready']: entry['ready'] = False       # ready off before the root goes
                    if ((digest, key) != (entry.get('packageDigest'), entry.get('importKey'))
                            and self.job and self.job['entry'] is entry):
                        self.job = None  # the last job's status describes a different package
                    entry.update(fresh)
            changed = True
        if changed: self.digests.save()

    def _status(self, map_id):
        entry = self.catalogue['maps'].get(map_id) or {}
        job = self.job
        mine = job if job and job['map'] == map_id else None
        if mine and mine['state'] == 'ready' and mine.get('entry') is not entry:
            mine = None   # a completed job for the copy removed before a reimport
        out = dict(map=map_id, ready=bool(entry.get('ready')), busy=bool(job and job['state'] == 'running' and not mine),
                   exporting=job['map'] if job and job['state'] == 'running' else None)
        if mine:
            seconds = round(time.monotonic() - mine['started'], 1) if mine['state'] == 'running' else mine['seconds']
            out.update(state=mine['state'], seconds=seconds, error=mine['error'], progress=mine['progress'],
                       lines=mine['lines'][-20:], startedAt=mine['startedAt'])
        else:
            out.update(state='ready' if entry.get('ready') else 'idle', seconds=None, error=None, progress=None, lines=[])
        return out

    def status(self, map_id):
        self.entry(map_id)
        with self.lock: return self._status(map_id)
