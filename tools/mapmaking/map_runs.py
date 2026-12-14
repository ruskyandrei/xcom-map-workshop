"""A map's folder in a workspace and the runs kept in it (the agent map making plan, sections 3 and 5.3).

    maps/<key>/
      map.json          {key, id, name, map, sha256, created}: the project's id and the base map it edits
      brief.md          what was asked for, the mission, the routes and landmarks (the agent's)
      generator.py      the script that lays the map out (the agent's)
      base.json         the cleared base as the page saved it: what every generation starts from
      sources.json      the pieces resolved and measured for it (piece_sources.py)
      runs/<run>/       one attempt each: run.json and what it wrote (snapshots, reports, pictures)
      published/        the user's editor's copy as last fetched or written: baseline.json (the document with its
                        revision), picture.png, record.json (project_patch.py)

A run records exactly what it looked at, so a later command can tell evidence from a guess:

    run.json  {run, key, started,
               project:  {id, revision, sha256 (of the saved file's bytes), file (the snapshot kept in the run)},
               compile:  {report, errors, warnings},
               build:    {mode (quick | baked), attempt, buildId, variant, revision, sha256 (the captured project
                          file's), sourceDigest, files {name: sha256}, folder (the package in the builds folder)},
               checks:   {name: {status, report, at}}}

A check of a build reads the package through `package_of`, which reads it again under the variant's guard and
refuses a package that is no longer the run's: evidence about a replaced build is stale, never quietly reused.
"""
import datetime
import hashlib
import json
from pathlib import Path

import paths
paths.use('viewer')
import atomic_files  # noqa: E402

from command_results import CONFLICT, UNAVAILABLE, Stop
from workspace import check_key


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_files.write_text(path, json.dumps(value, indent=1, ensure_ascii=False) + '\n')
    return path


# ---- a map's folder ------------------------------------------------------------------------------------------------

class MapFolder:
    def __init__(self, ws, key):
        self.ws, self.key = ws, check_key(key)
        self.folder = ws.maps / key
        self.record_file = self.folder / 'map.json'
        self.base_file = self.folder / 'base.json'
        self.generator = self.folder / 'generator.py'
        self.sources_file = self.folder / 'sources.json'
        self.runs = self.folder / 'runs'
        self.published = self.folder / 'published'

    def exists(self):
        return self.record_file.is_file()

    def record(self):
        """map.json; Stop when the workspace has no such map."""
        if not self.exists():
            known = sorted(p.parent.name for p in self.ws.maps.glob('*/map.json'))
            raise Stop(UNAVAILABLE, 'this workspace has no map %r (it has: %s)' % (self.key, ', '.join(known) or 'none yet'),
                       next='mapmaker new <base map> "<name>" --key %s, or mapmaker fetch <project> --editor --key %s' % (self.key, self.key))
        return read_json(self.record_file)

    def write_record(self, **fields):
        record = dict(read_json(self.record_file) if self.exists() else dict(key=self.key, created=now()), **fields)
        write_json(self.record_file, record)
        return record

    def base(self):
        if not self.base_file.is_file():
            raise Stop(UNAVAILABLE, 'the map %r has no cleared base (maps/%s/base.json): it was not made by mapmaker new'
                       % (self.key, self.key), next='mapmaker new <base map> "<name>" --key <another key>')
        return read_json(self.base_file)

    # ---- runs -----------------------------------------------------------------------------------------------------
    def new_run(self):
        """A new run folder, named for the moment it started (and numbered where two start in one second)."""
        stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
        for n in range(1, 100):
            name = stamp if n == 1 else '%s-%d' % (stamp, n)
            folder = self.runs / name
            try:
                folder.mkdir(parents=True)
            except FileExistsError:
                continue
            run = Run(self, name)
            run.record = dict(run=name, key=self.key, started=now())
            run.save()
            return run
        raise Stop(CONFLICT, 'too many runs started at once in %s' % self.runs)

    def run(self, name=None, having=None):
        """The run `name`, or the newest (the newest that has the part `having`, such as 'build'). Stop when none."""
        if name:
            run = Run(self, name)
            if not run.file.is_file():
                raise Stop(UNAVAILABLE, 'the map %r has no run %r' % (self.key, name), next='mapmaker runs %s' % self.key)
            return run.load()
        for folder in sorted((p for p in self.runs.glob('*') if (p / 'run.json').is_file()), key=lambda p: p.name, reverse=True):
            run = Run(self, folder.name).load()
            if having is None or run.record.get(having): return run
        raise Stop(UNAVAILABLE, 'the map %r has no run%s yet' % (self.key, ' with a %s' % having if having else ''),
                   next={'build': 'mapmaker build %s --quick' % self.key, 'compile': 'mapmaker compile %s' % self.key}.get(
                       having, 'mapmaker generate %s' % self.key))


def map_of(ws, key):
    """The map folder `key` names, which must exist."""
    folder = MapFolder(ws, key)
    folder.record()
    return folder


# ---- a run ---------------------------------------------------------------------------------------------------------

class Run:
    def __init__(self, map_folder, name):
        self.map, self.name = map_folder, name
        self.folder = map_folder.runs / name
        self.file = self.folder / 'run.json'
        self.record = {}

    def load(self):
        self.record = read_json(self.file)
        return self

    def save(self):
        write_json(self.file, self.record)
        return self

    def path(self, name):
        return self.folder / name

    def keep_json(self, name, value):
        return write_json(self.folder / name, value)

    def keep_project(self, document, file_bytes=None):
        """The saved project this run is about: the document kept in the run, with its revision and the hash of the
        file's bytes as the server keeps them (a document read back and written again can differ from the file)."""
        path = self.keep_json('project.json', document)
        self.record['project'] = dict(id=document.get('id'), revision=document.get('revision'), file=path.name,
                                      sha256=sha256(file_bytes) if file_bytes is not None else None)
        return self.save()

    def project(self):
        part = self.record.get('project')
        if not part:
            raise Stop(UNAVAILABLE, 'the run %s holds no saved project' % self.name, next='mapmaker generate %s' % self.map.key)
        return read_json(self.folder / part['file'])

    def note_check(self, name, result, report=None):
        """A check's outcome noted on the run: its status, its counts and where its report is."""
        self.record.setdefault('checks', {})[name] = dict(
            status=result.outcome(), at=now(), report=str(report.name) if report else None,
            counts={level: result.count(level) for level in ('error', 'warning', 'judge', 'skipped') if result.count(level)})
        return self.save()


# ---- a built package, proven to be a run's -------------------------------------------------------------------------

def read_package(builds, variant):
    """The package of `variant` in the builds folder, read under its guard, each file checked against its manifest
    (as the editor's own verify reads it): (manifest, {file name: sha256}, folder). Stop when it is not there, torn
    or held."""
    import installs
    import publication
    folder = Path(builds) / variant
    try:
        with publication.guard(builds, variant, wait=publication.READ_WAIT):
            manifest, files = installs.read_package(folder)
    except Exception as error:      # noqa: BLE001 (no package, a torn one, a guard that stays held)
        raise Stop(UNAVAILABLE, 'no whole package of %s in the builds folder (%s)' % (variant, error), code='no-package')
    return manifest, {src.name: digest for src, _, digest in files}, folder


def build_record(manifest, files, folder, captured_sha=None):
    """What a run records of a verified package."""
    project = manifest.get('project') or {}
    return dict(mode='quick' if manifest.get('quick') else 'baked', attempt=manifest.get('attempt'),
                buildId=manifest.get('buildId'), variant=manifest.get('variant') or Path(folder).name,
                revision=project.get('revision'), sha256=captured_sha, sourceDigest=(manifest.get('source') or {}).get('sha256'),
                files=files, folder=str(folder), verified=now())


def package_of(run, builds=None):
    """The folder of the package the run built, after reading it again: the same attempt, revision and files. Stop
    (a conflict, code `stale-build`) when a later build replaced it or the project moved on."""
    build = run.record.get('build')
    if not build:
        raise Stop(UNAVAILABLE, 'the run %s has no build' % run.name, next='mapmaker build %s --quick' % run.map.key)
    builds = builds or run.map.ws.builds
    manifest, files, folder = read_package(builds, build['variant'])
    project = manifest.get('project') or {}
    same = (manifest.get('attempt') == build['attempt'] and project.get('revision') == build['revision']
            and bool(manifest.get('quick')) == (build['mode'] == 'quick') and files == build['files'])
    if not same:
        raise Stop(CONFLICT, 'the package of %s is no longer the one run %s built (a later build replaced it): what that '
                   'run found about it is stale' % (build['variant'], run.name), code='stale-build',
                   next='mapmaker build %s%s, then the checks again' % (run.map.key, ' --quick' if build['mode'] == 'quick' else ''))
    return folder, manifest
