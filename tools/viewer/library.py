"""The library of pieces across the game's maps (private/plans/done/cross-map-assets-implementation-plan.md, X5).

Every Firaxis-cooked base map and stream the install's DefaultMaps.ini names is a donor: a piece any of them has
placed can be placed in another map (tools/bake/transplant.py brings it and what it depends on). So is each map of the
library of imported maps (map_sources.py; the import map lending plan) that lends them (lends: one of Enemy
Within's format, or of Enemy Unknown's that was converted for it): its pieces are listed, and a project's Build brings
them, as a game map's are. A map of Enemy Unknown's format is read with the base game's script packages, and a piece of
it that saves what Enemy Within's classes lack is listed as one that can't be placed (transplant.undeclared). Every function that reads a donor's file finds it in the donors list (`donors`,
kept in `shared` by the readers of many: share()), with the install's cooked folder for the game's texture caches.

  scan(game, cache)            read every donor's placed pieces and write <cache>/library/index.json
  load_index(cache)            the index, or None
  piece(cache, game, source)   one piece as a template: its scene objects, meshes, materials and textures, exported
                               into <cache>/library/pieces/<donor>/<sha16>-p<PIECE_VERSION>/ on first request
                               (piece_folder; until 24 November 2026 the folder was named by the exporter's version)
  effect(cache, game, source)  one effect, ambient sound or lens flare as a template: its export 28 record, its
                               particle system or waves (the donor's described once, effects-v<n>.json in the same folder)
  materials(cache, game, package, names)
                               a map's materials by their paths, with their textures (a made shape's skins: drawn in
                               their own materials where no piece of their map is placed), kept in the same folder
  load_state(), save_state()   the user's favourites and recently used pieces: library.json beside settings.json
  LibraryRunner                the scan as the server runs it: one at a time, with its progress; its `material_index`,
                               the index of the game's materials by name (material_index.MaterialIndexRunner)

  python tools/viewer/viewer.py library scan [--cache <cache>] [--game <install>] [--imported <library>] [--jobs 6]
                                             [--only MAP ... [--merge]]
  python tools/viewer/viewer.py library piece <donor map> <actor> [--cache <cache>] [--game <install>] [--imported <library>]

The library index:

  { version, exporterVersion, scannedAt, seconds, floorKinds, destroyedLooks,
    donors:  [ {package, role: base | stream, sha256, size, mtime, pieces} ],
    entries: [ {key, name, family, kind, actorClass, destroyedLook?, mesh, recipe, size: [x, y, z], hidden,
                source: {kind: 'map', package, level: 'base', actor},
                placed: {maps, count, in: [donor numbers]}, floorMaps?: [donor numbers],
                placeable, reason, cuts: [classes], closure: {objects, bytes} | null} ] }

- An entry is one recipe: a placed actor's class, archetype, tint and, per mesh component, its mesh and the
  materials it overrides, all by object path, so the same piece in two maps is one entry. `key` is the recipe's hash.
- `source` is the exemplar to bring it from: of the maps that place it, the one whose copy brings the fewest bytes
  into a map that has none of it (`closure`), the map's and the actor's names breaking ties; but a game map always
  before an imported one, so a piece the game places never depends on an imported map. An entry whose source is an
  imported map says so (`source.imported`), and so does a donor (`imported`). What the entry says of the piece that
  can differ between copies (its size, whether it is hidden, an effect's fields) is its exemplar's.
- With `destroyedLooks` the index gives the main XComDestructibleActor's `destroyedLook` from that source.
  A replacement mesh is `mesh`, disappearance is `gone` and an unresolved look is `unknown`. Older indexes
  can lack this detail until refreshed. It does not affect recipe keys.
- An imported map scanned after the index was made is merged into it alone (merge_donor), and one removed is taken
  out alone (drop_donor): each imported donor's scan is kept beside the index (library/imported/<map>.json), so its
  counts can be taken out and another imported map's copy made the source again without scanning anything.
- `placeable` is the first release's scope: plain scenery (the compiler's scenery family) that is drawn in its map,
  has no partner, and whose closure the transplanter can bring. Anything else is listed with the `reason`.
- An entry is one actor, or one assembly (the compiler's: a car's body, glass and parts; a door's leaf and frame; a
  van's parts): `assembly` {family, members: how many}, `source` its pivot (the body, the leaf), `family` the
  assembly's. Its parts are not entries of their own. A van's closure counts its building and floor volumes.
- The base maps' effects (Emitter actors) and ambient sounds are entries too (the effects and sounds plan, Part E,
  stage FX4): `family` effect or sound, `kind` the panel's (effects_library.kind_of: Fire, Engines, ...), `recipe`
  effects_library's (so an effect placed the same way in two maps is one entry), no mesh or size; `system`,
  `emitters` (its emitters' kinds), `lit`, `startsOn`, `scripted` for an effect, `waves`, `seconds`, `cue`,
  `sharedCue` for a sound. One the editor can't bring (a landing's actor, one that rides on another, one that plays
  nothing) is listed `blocked` 'unavailable' with the reason. A stream's are a mission's own and are not scanned.
- The base maps' lens flares (LensFlareSource actors) are entries the same way since stage FX6b (index 10): `family`
  flare, `kind` effects_library.FLARE_KIND, `flare` its template's path and `colour` its colour; no system, no waves.
"""
import contextlib
import json
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
for folder in (HERE.parent / 'upk', HERE.parent / 'bake', HERE.parent / 'editor'):
    if str(folder) not in sys.path:
        sys.path.append(str(folder))

import atomic_files
import editor_log
from projects import ProjectError
from settings import resolve_game, settings_path

# Public entry points and version constants remain available to the server, compiler and tools.
from library_donors import (
    LEVEL, NAME, cooked_of, digest_of, donor_path, donors, imported_donors, lends, part_of, sha256, share, shared_for,
)
from library_records import (
    GROUPED, LINKED, describe, describe_assembly, floor_piece_actors, grouped, level_assemblies, recipe_key,
)
from library_index import (
    EFFECT_FAMILIES, EFFECT_FIELDS, INDEX_VERSION, KINDS, LOOSE_LINKS, build_index, drop_donor, effect_reason,
    held_by, lacking, merge_donor, now, reason_of,
)
from library_scan import (
    LEFT_OUT, cut_links, index_path, keep_scan, kept_scans, kept_scans_path, load_index, scan, scan_donor,
    scan_effects, stale, summary, write_index,
)
from library_assets import (
    ADOPTED_EXPORT, CONTENT_MODELS, EFFECTS_VERSION, IDENTITY, MATERIALS_MOST, MATERIAL_PATH, MATERIAL_TEXT,
    MATERIAL_VERSION, MODEL_VERSION, PIECE_VERSION, PIECE_WAIT, content_model, donor_area_lights, donor_lock, effect,
    effect_draw, effect_records, grid_origin, kept_piece, materials, piece, piece_folder, pieces, pieces_root,
    programs, read_effects, read_pieces, with_core,
)
from library_precache import piece_plan, precache, precache_donor, record_kept


STATE_SCHEMA = 'xcom-map-workshop/library-state'
STATE_VERSION = 1
RECENT = 30
STATE_WAIT = 10.0       # seconds a save of the favourites waits for another one to finish


KEY = re.compile(r'[0-9a-f]{16}')


THUMB_LIMIT = 512 << 10
PICTURE_LIMIT = 2 << 20     # a look picker's picture (the look picker plan, P0): a PNG of up to 512 by 384
PNG = b'\x89PNG\r\n\x1a\n'


# ---------------------------------------------------------------------------------------------------- the user's state
def state_path():
    return settings_path().parent / 'library.json'


def empty_state():
    return dict(schema=STATE_SCHEMA, schemaVersion=STATE_VERSION, revision=0, favourites=[], recent=[])


def load_state(path=None):
    """The user's favourites and recently used pieces (plan 4.7). No file is the empty state; a file that can't be
    read is an error, and is left alone."""
    path = Path(path) if path else state_path()
    if not path.is_file():
        return empty_state()
    try:
        doc = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(doc, dict) or doc.get('schema') != STATE_SCHEMA or doc.get('schemaVersion') != STATE_VERSION:
            raise ValueError('not a library state of this version')
        _check_state(doc)
        if not isinstance(doc.get('revision'), int):
            raise ValueError('no revision')
        return doc
    except (OSError, ValueError) as error:
        raise ProjectError(500, 'The favourites file %s can\'t be read (%s). It is left as it is.' % (path, error))


def _items(doc, field, stamp):
    items = doc.get(field)
    if not isinstance(items, list):
        raise ValueError('%s must be a list' % field)
    out, seen = [], set()
    for item in items:
        if not isinstance(item, dict) or not isinstance(item.get('key'), str) or not KEY.fullmatch(item['key']):
            raise ValueError('an entry of %s has no key' % field)
        if item['key'] in seen:
            continue
        seen.add(item['key'])
        out.append({'key': item['key'], 'name': str(item.get('name') or '')[:120],
                    stamp: str(item.get(stamp) or now())[:40]})
    return out


def _check_state(doc):
    return dict(favourites=_items(doc, 'favourites', 'addedAt'), recent=_items(doc, 'recent', 'usedAt')[:RECENT])


def save_state(document, expected, path=None):
    """Write the state `document` ({favourites, recent}) when `expected` is the revision on disk (0 for no file);
    else 409 with the revision there. Returns the state as written."""
    path = Path(path) if path else state_path()
    if not isinstance(document, dict):
        raise ProjectError(400, 'Send {expectedRevision, document: {favourites, recent}}.')
    try:
        body = _check_state(document)
    except ValueError as error:
        raise ProjectError(400, 'Not a list of favourites: %s.' % error)
    # the revision checked and the file replaced as one step (review finding 21): two windows saving at once each get
    # their own revision or a 409, never both the same one with the first's change lost. The lock is the operating
    # system's on a file beside it, so it holds across threads and across servers.
    from publication import FileLock
    lock = FileLock(path.with_name(path.name + '.lock'))
    if not lock.acquire(STATE_WAIT):
        raise ProjectError(409, 'The favourites are being saved by another window; try again.', code='state-busy')
    try:
        current = load_state(path)
        if expected != current['revision']:
            raise ProjectError(409, 'The favourites were changed in another window.', revision=current['revision'])
        out = dict(schema=STATE_SCHEMA, schemaVersion=STATE_VERSION, revision=current['revision'] + 1, **body)
        path.parent.mkdir(parents=True, exist_ok=True)
        atomic_files.write_text(path, json.dumps(out, indent=1) + '\n', temp=part_of(path))
        return out
    finally:
        lock.release()


# ---------------------------------------------------------------------------------------------------- the server's side
class LibraryRunner:
    """The library as the server serves it: the index, one scan at a time (`viewer.py library scan` in the
    background), pieces exported on request, the page's thumbnails."""

    def __init__(self, cache, game, command=None, state=None, imported=None):
        """cache: the cache root; game: the game setting (a game folder or one holding it, or None); command(game)
        gives the scan's command line and state the favourites file (tests give both); imported: the library of
        imported maps' folder (map_sources.py), whose maps lend their pieces too, or None."""
        self.cache, self.game, self.state_file = Path(cache), game, state
        self.imported = Path(imported) if imported else None
        more = ['--imported', str(self.imported)] if self.imported else []
        self.command = command or (lambda game, *extra: [sys.executable, '-B', '-u', str(HERE / 'viewer.py'), 'library',
                                                         'scan', '--cache', str(self.cache), '--game', str(game)]
                                   + more + list(extra))
        self.lock = threading.RLock()   # keep a handoff to start() atomic with the previous scan's completion
        self.piece_lock = threading.Lock()
        self.job = None
        self._index = None          # (mtime, index, its JSON bytes)
        # the game's materials by name (material_index.py): made again with this runner when the install changes
        from material_index import MaterialIndexRunner
        self.material_index = MaterialIndexRunner(self.cache, game, self.imported, resolve_game=self.install)
        self.pending = set()
        self.pending_path = index_path(self.cache).with_name('pending-imports.json')
        if self.imported and self.game and self.pending_path.is_file():
            try:
                names = json.loads(self.pending_path.read_text(encoding='utf-8'))
                if isinstance(names, list):
                    self.pending.update(n.lower() for n in names if isinstance(n, str) and NAME.fullmatch(n))
                with self.lock:
                    self._drain()
            except (OSError, ValueError, ProjectError):
                pass   # the index still reports missing donors, and the next scan can retry

    def install(self):
        if self.game is None:
            raise ProjectError(409, 'The game install is not set: choose it in the editor.')
        game, note = resolve_game(self.game)
        if game is None:
            raise ProjectError(409, 'The game install was not found: %s' % note)
        return game

    def index(self):
        """(index, its JSON bytes) or (None, None), read again when the file changes."""
        path = index_path(self.cache)
        try:
            mtime = path.stat().st_mtime_ns
        except OSError:
            return None, None
        with self.lock:
            if self._index is None or self._index[0] != mtime:
                index = load_index(self.cache)
                self._index = (mtime, index, json.dumps(index, separators=(',', ':')).encode() if index else None)
            return self._index[1], self._index[2]

    def _job(self):
        job = self.job
        if not job:
            return dict(state='idle', seconds=None, progress=None, error=None, lines=[])
        seconds = round(time.monotonic() - job['started'], 1) if job['state'] == 'running' else job['seconds']
        # (`merge`: the map of the library of imported maps a merge lists, for the page's words)
        merge = job.get('merge') or []
        return dict(state=job['state'], seconds=seconds, progress=job['progress'], error=job['error'],
                    lines=job['lines'][-20:], startedAt=job['startedAt'],
                    merge=merge[merge.index('--only') + 1] if '--only' in merge else None)

    def status(self):
        """The scan's state and the index's summary: dict(scan, ready, summary, stale {changed, missing} | None,
        labels: the library of imported maps' labels by map name, which the page names an imported donor by)."""
        index, _ = self.index()
        out = dict(ready=index is not None, summary=summary(index) if index else None, stale=None, labels=self.labels())
        if index:
            try:
                changed, missing = stale(index, self.install(), self.imported)
                out['stale'] = dict(changed=changed, missing=missing) if changed or missing else None
            except (ProjectError, OSError, ValueError):
                pass
        with self.lock:
            out['scan'] = self._job()
        return out

    def start(self, *extra):
        """A scan started (`extra`: more of its command line: merge()'s), or the one running."""
        game = self.install()
        with self.lock:
            if self.job and self.job['state'] == 'running':
                return self._job()
            job = dict(state='running', startedAt=now(), started=time.monotonic(), seconds=0, lines=[], error=None,
                       progress=None, **({'merge': list(extra)} if extra else {}))
            # a contained process tree, as a build is (procs.py; review finding 48): the scan's workers end with it,
            # and it ends with the server
            import procs
            try:
                tree = procs.launch(self.command(game, *extra), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                    encoding='utf-8', errors='replace', creationflags=procs.CREATE_NO_WINDOW)
            except OSError as error:
                raise ProjectError(500, 'The scan of the game\'s maps did not start (%s).' % error)
            self.job = job
            editor_log.write('job', job='library scan', state='started')
            threading.Thread(target=self._follow, args=(job, tree), daemon=True).start()
            return self._job()

    def merge(self, name):
        """A map just imported into the library scanned alone and merged into the index in the background (scan's
        merge), with the scan's own progress; nothing where the library was never scanned (its first scan takes
        it). A running scan takes the queued names together when it ends. Returns the job started now, or None."""
        if self.imported is None:
            return None
        with self.lock:
            if self.running():
                self.pending.add(name.lower())
                self._remember()
                return None
            if self.index()[0] is None:
                return None
            self._remember([name])
            return self.start('--only', name, '--merge')

    def _remember(self, starting=()):
        """An interrupted scan needs only names. Resolve them against the current library on restart."""
        active = (self.job.get('merge') or [])[1:-1] if self.running() else []
        names = self.pending.union(n.lower() for n in list(starting) + active)
        with contextlib.suppress(OSError):
            if names:
                self.pending_path.parent.mkdir(parents=True, exist_ok=True)
                atomic_files.write_text(self.pending_path, json.dumps(sorted(names)))
            else:
                self.pending_path.unlink(missing_ok=True)

    def _drain(self):
        """After a scan, reconcile only names imported or removed while its donor list was frozen."""
        if not self.pending:
            self._remember()
            return
        index, _ = self.index()
        if index is None:
            return   # no successful first scan yet
        current = {n.lower(): (n, path) for n, path, _ in imported_donors(self.imported)}
        scanned = {d['package'].lower(): d for d in index['donors'] if d.get('imported')}
        batch = []
        for key in sorted(self.pending):
            if key not in current:
                if key in scanned:
                    self.drop(scanned[key]['package'])
                continue
            name, path = current[key]
            if key not in scanned or scanned[key]['sha256'] != sha256(path):
                batch.append(name)
        if batch:
            self.start('--only', *batch, '--merge')
        self.pending.clear()
        self._remember()

    def drop(self, name):
        """A map taken out of the library taken out of the index at once (drop_donor): its own entries gone, the rest
        as they were. Where that can't be done exactly (no kept scan of it), the index is left to say it is out of
        date (stale). Returns True when the index changed."""
        with self.lock:
            if self.running():
                # Its child may still publish an older index, even after this immediate removal.
                self.pending.add(name.lower())
                self._remember()
            index = load_index(self.cache)
            if index is None or not any(d['package'].lower() == name.lower() for d in index['donors']):
                return False
            try:
                drop_donor(index, name, kept_scans(self.cache))
            except ValueError:
                return False
            write_index(self.cache, index)
            if not self.running():
                with contextlib.suppress(OSError):
                    (kept_scans_path(self.cache) / (name + '.json')).unlink()
            return True

    def labels(self):
        """{name: label} of the maps of the library of imported maps."""
        if self.imported is None:
            return {}
        import map_sources
        try:
            return {name: entry['label'] for name, entry in map_sources.library(self.imported).items()}
        except OSError:
            return {}

    def shared(self):
        """A reader's `shared` (share()) for the install and the library of imported maps."""
        return shared_for(self.imported)

    def running(self):
        """Whether a scan runs."""
        with self.lock:
            return bool(self.job and self.job['state'] == 'running')

    def _follow(self, job, tree):
        from builds import PROGRESS
        proc = tree.proc
        lines = []
        for raw in proc.stdout:
            line = raw.rstrip()
            m = PROGRESS.match(line.strip())
            if m and m.group(2):
                done, total = int(m.group(2)), int(m.group(3))
                with self.lock:
                    job['progress'] = dict(what=m.group(1), done=done, total=total,
                                           fraction=round(done / max(total, 1), 3))
                continue
            lines.append(line)
            with self.lock:
                job['lines'] = (job['lines'] + [line])[-200:]
        proc.stdout.close()
        code = proc.wait()
        tree.drain(timeout=30, kill_after=5)
        tree.close()
        with self.lock:
            job['seconds'] = round(time.monotonic() - job['started'], 1)
            if code:
                job['error'] = next((l for l in reversed(lines) if l.strip()), 'the scan stopped (exit %d)' % code)
            job['state'] = 'failed' if code else 'ready'
            if self.job is job and not code:
                self._index = None
                try:
                    self._drain()
                except (OSError, ValueError, ProjectError) as error:
                    job.update(state='failed', error=str(error))
        editor_log.write('job', job='library scan', state=job['state'], seconds=job['seconds'],
                         **({'error': job['error'], 'exitCode': code} if code else {}))

    def piece(self, source):
        with self.piece_lock:       # one export at a time: two requests for one donor would write the same files
            game = self.install()
            return with_core(piece(self.cache, game, source, self.shared()))

    def pieces(self, sources):
        with self.piece_lock:
            return pieces(self.cache, self.install(), sources, self.imported)

    def records(self, sources):
        """Many pieces' records in one answer (a prefab's opening): [{record} or {error}], in the order asked."""
        with self.piece_lock:
            return [dict(error=error.message) if error else dict(record=with_core(record))
                    for record, error in read_pieces(self.cache, self.install(), sources, self.imported)]

    def effect(self, source):
        with self.piece_lock:
            game = self.install()
            return effect(self.cache, game, source, self.shared())

    def model(self, name):
        """A model the game gives an actor from a content package (content_model(): a radar array's)."""
        with self.piece_lock:
            return content_model(self.cache, self.install(), name, self.shared())

    def effects(self, sources):
        """Many effects' and sounds' templates in one answer (a project's opening): [{record} or {error}]."""
        with self.piece_lock:
            return [dict(error=error.message) if error else dict(record=record)
                    for record, error in read_effects(self.cache, self.install(), sources, self.imported)]

    def materials(self, package, names):
        """A map's materials by their paths (materials())."""
        with self.piece_lock:
            game = self.install()
            return materials(self.cache, game, package, names, self.shared())

    def wave_scene(self, package):
        """(the donor's file, its records as an export's: what viewer.py's WaveCache reads a wave by) for the Wave
        preview of an effect or sound from the map `package`."""
        with self.piece_lock:
            game = self.install()
            shared = self.shared()
            records = effect_records(self.cache, game, package, shared)
            path = donor_path(game, package, shared)
        return path, dict(name=records['source']['package'], soundWaves=records.get('waves') or {}, streams={},
                          source=dict(file=str(path), sha256=records['source']['sha256']))

    def recover_prefab(self, document):
        from prefabs import recover_sources
        index, _ = self.index()
        with self.piece_lock:
            game = self.install()
            shared = self.shared()
            return recover_sources(document, index, lambda source: piece(self.cache, game, source, shared))

    def thumb(self, key, folder='thumbs'):
        if not KEY.fullmatch(key):
            raise ProjectError(400, 'Not a piece\'s key.')
        return self.cache / 'library' / folder / (key + '.png')

    def thumbs(self, folder='thumbs'):
        """The keys of the pieces whose thumbnail is kept (`folder` 'pictures': the look picker's pictures)."""
        folder = self.cache / 'library' / folder
        return sorted(p.stem for p in folder.glob('*.png')) if folder.is_dir() else []

    def save_thumb(self, key, data, folder='thumbs'):
        limit = PICTURE_LIMIT if folder == 'pictures' else THUMB_LIMIT
        if not data.startswith(PNG) or len(data) > limit:
            raise ProjectError(400, 'A picture is a PNG of at most %d KB.' % (limit >> 10))
        path = self.thumb(key, folder)
        path.parent.mkdir(parents=True, exist_ok=True)
        atomic_files.write_bytes(path, data, temp=part_of(path))
        return dict(ok=True)

    def load_state(self):
        return load_state(self.state_file)

    def save_state(self, document, expected):
        return save_state(document, expected, self.state_file)
