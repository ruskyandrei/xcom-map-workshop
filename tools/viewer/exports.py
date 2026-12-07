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
from catalogue import generation, select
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

    def package(self, map_id):
        game = self.game()
        path = map_sources.package_of(game, self.imported, map_id)
        if path is None:
            raise ProjectError(404, f'{map_id}.upk is not in {game}' + (' nor in the imported maps' if self.imported else '') + '.')
        return path

    def export_command(self, map_id):
        """The export's command line for the map: a map of the library of imported maps (map_sources.is_imported) is
        exported with its records and the install's cooked folders."""
        package = self.package(map_id)
        if self.imported is None:
            return self.command(package)
        game = self.game()
        if not map_sources.is_imported(game, self.imported, map_id):
            return self.command(package)
        entry = map_sources.library_entry(self.imported, map_id)
        return self.command(package, ['--records', str(entry['folder'] / map_sources.MAP_FILE), '--game', str(game)])

    def start(self, map_id, prepare=False, owner=None):
        """Export the map; `prepare`: again, though it is exported (a newer exporter's data). The entry keeps its
        current generation until the new one is published, so a failed export leaves it as it was."""
        entry = self.entry(map_id)
        with self.lock:
            running = self.job if self.job and self.job['state'] == 'running' else None
            if (entry.get('ready') and not prepare) or (running and running['map'] == map_id): return self._status(map_id)
            if running:
                raise ProjectError(409, f'{running["label"]} is being prepared. One map at a time.',
                                   exporting=running['map'])
            package, command = self.package(map_id), self.export_command(map_id)
            job = dict(map=map_id, label=entry.get('label') or map_id, package=str(package), state='running',
                       startedAt=now(), started=time.monotonic(), seconds=0, lines=[], error=None, folder=None,
                       progress=None, owner=owner)
            try:
                tree = procs.launch(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                    encoding='utf-8', errors='replace', creationflags=procs.CREATE_NO_WINDOW)
            except OSError as error:
                raise ProjectError(500, f'{job["label"]} could not be prepared: its export did not start ({error}).')
            job['pid'], job['tree'] = tree.pid, tree
            self.job = job
            editor_log.write('job', job='export', state='started', map=map_id, prepare=bool(prepare))
            threading.Thread(target=self._follow, args=(job, tree), daemon=True).start()
            return self._status(map_id)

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
            tree = job['tree']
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
        stamp = None
        if fresh and self.digests is not None:
            try:
                digest, stamp = self.digests.digest(job['package'])
                if digest != fresh['sha256']: stamp = None      # the file changed while it was read: rechecked later
            except OSError:
                stamp = None
        with self.lock:
            if job.get('cancelled'):
                fresh, error = None, 'Preparation cancelled.'
            if fresh:
                entry = self.catalogue['maps'][job['map']]
                candidates = dict(entry.get('candidates') or {})
                candidates[fresh['sha256']] = fresh
                # root before ready: a request that sees ready finds the root
                entry.update(root=fresh['root'], scope=fresh['scope'], priority=fresh['priority'], sha256=fresh['sha256'],
                             candidates=candidates, packageDigest=fresh['sha256'], packageStamp=stamp)
                entry['ready'] = True
                job['folder'] = str(fresh['root'])
            job['error'] = error
            job['exitCode'] = code
            job['seconds'] = round(time.monotonic() - job['started'], 1)
            job['state'] = 'ready' if fresh else 'failed'
        editor_log.write('job', job='export', state=job['state'], map=job['map'], seconds=job['seconds'],
                         **({'error': job['error'], 'exitCode': code} if job['error'] or code else {}))
        # the map now serves its new generation: its older ones go (prune.py)
        if fresh and self.prune:
            try:
                import prune
                job['pruned'] = prune.prune(self.cache, only=Path(fresh['root']).parent, keep=[fresh['root']])['removed']
            except OSError:
                pass

    def recheck(self):
        """Each exported map of the install served from the export of its file as the file is now (review finding 18):
        a package changed in place since its map was chosen is hashed again and the map takes its newest export of the
        new file, or is listed unprepared (catalogue.select). Cheap when nothing changed: a stat of each file."""
        if self.digests is None: return
        with self.lock:
            entries = [e for e in self.catalogue['maps'].values() if e.get('packageStamp')]
        changed = False
        for entry in entries:
            stamp = entry['packageStamp']
            try:
                if tuple(self.digests.stamp(stamp[0])) == tuple(stamp): continue
                digest, now = self.digests.digest(stamp[0])
            except OSError:
                continue
            with self.lock:
                if self.job and self.job['state'] == 'running' and self.job['map'] == entry['id']: continue
                fresh = select(entry, digest, now)
                if not fresh['ready']: entry['ready'] = False       # ready off before the root goes
                entry.update(fresh)
            changed = True
        if changed: self.digests.save()

    def _status(self, map_id):
        entry = self.catalogue['maps'].get(map_id) or {}
        job = self.job
        mine = job if job and job['map'] == map_id else None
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
