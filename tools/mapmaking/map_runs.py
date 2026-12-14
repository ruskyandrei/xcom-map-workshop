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

def run_order(name):
    """What a run's name sorts by: its moment, then its number among the runs of that second (10 after 9)."""
    stamp, _, number = name.partition('-')[2].partition('-')
    return name.partition('-')[0], stamp, int(number) if number.isdigit() else 1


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
        """The run `name`, or the newest (the newest that has the part `having`, such as 'build') that is not about a
        project a `new --replace` replaced (the record's `replacedIds`): such a run is no evidence about the map's
        project now. Stop when none."""
        if name:
            run = Run(self, name)
            if not run.file.is_file():
                raise Stop(UNAVAILABLE, 'the map %r has no run %r' % (self.key, name), next='mapmaker runs %s' % self.key)
            return run.load()
        replaced = set(self.record().get('replacedIds') or []) if self.exists() else set()
        for folder in sorted((p for p in self.runs.glob('*') if (p / 'run.json').is_file()), key=lambda p: run_order(p.name), reverse=True):
            run = Run(self, folder.name).load()
            if (run.record.get('project') or {}).get('id') in replaced:
                continue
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

    def of_project(self, project_id):
        """Whether the run is about the project `project_id` (a run that keeps no project, or no id to compare, is)."""
        kept = (self.record.get('project') or {}).get('id')
        return not (project_id and kept and kept != project_id)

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


# ---- what the generator wrote beside a run ------------------------------------------------------------------------------

GENERATED = ('tags.json', 'boxes.json', 'intent.json')     # a generation's files: tags.json and boxes.json always


def generator_run(run):
    """The run whose generator files stand for `run`'s: the run itself when a generation wrote it, else the newest
    earlier run of the same map that a generation wrote (a run made by settings, a paste, an unpaste or a by-hand save
    keeps the saved project alone, and its pieces keep the names the generation gave them). None when no run has them."""
    if run.path('tags.json').is_file():
        return run
    mine = run_order(run.name)
    project = (run.record.get('project') or {}).get('id')
    earlier = [Run(run.map, p.parent.name).load() for p in run.map.runs.glob('*/tags.json')
               if run_order(p.parent.name) < mine and (p.parent / 'run.json').is_file()]
    earlier = [r for r in earlier if r.of_project(project)]     # (not a replaced base's generation)
    if not earlier:
        return None
    return max(earlier, key=lambda r: run_order(r.name))


def generator_file(run, name):
    """A file the generator wrote beside a run (tags.json, boxes.json, intent.json), read from generator_run(run):
    (its value, the run it came from), or (None, None) when that run has none (a generator that declared no intent)."""
    source = generator_run(run)
    if source is None or not source.path(name).is_file():
        return None, None
    return read_json(source.path(name)), source.name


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


# ---- compile and build: the saved project, exactly --------------------------------------------------------------------

def saved_file(ws, client, project_id):
    """The saved project as the server keeps it: (the document read from the file's own bytes, the bytes). A build
    captures these bytes, so they are what a run is about, not a document read back and written again."""
    listed = next((p for p in client.get('/projects.json').get('projects') or [] if p.get('id') == project_id), None)
    if listed is None or not listed.get('file'):
        raise Stop(UNAVAILABLE, 'the workspace\'s server has no project %s' % project_id)
    data = (ws.projects / listed['file']).read_bytes()
    return json.loads(data.decode('utf-8')), data


def run_for(folder, document, data):
    """The newest run when it is about this very saved file, else a new run that keeps it."""
    digest = sha256(data)
    try:
        run = folder.run()
        if (run.record.get('project') or {}).get('sha256') == digest: return run
    except Stop:
        pass
    return folder.new_run().keep_project(document, data)


def count_words(counts):
    """A compile's counts in words: the pieces added, moved and deleted, then each kind of the base map's own records
    the project changes (its spawn points, effects, sounds, flares, lights), where it changes any."""
    out = ['%s added, %s moved, %s deleted' % (counts.get('added'), counts.get('moved'), counts.get('deleted'))]
    for key, words in (('spawns', 'the base\'s spawn points'), ('effects', 'effects'), ('sounds', 'sounds'),
                       ('flares', 'lens flares'), ('lights', 'lights')):
        part = counts.get(key)
        if isinstance(part, dict):
            said = ', '.join('%d %s' % (n, k) for k, n in part.items() if isinstance(n, int) and not isinstance(n, bool) and n)
            if said:
                out.append('%s: %s' % (words, said))
    return '; '.join(out)


def compile_saved(ws, key, client):
    """`mapmaker compile`: the saved project compiled by the editor's own compiler, with the same export, game and
    library a Build takes. The report is kept with the run; an error fails the command."""
    import compiler
    import settings as editor_settings
    from command_results import Result
    import game_scene
    folder = map_of(ws, key)
    document, data = saved_file(ws, client, folder.record()['id'])
    run = run_for(folder, document, data)
    result = Result('compile', key)
    result.revision, result.run = document.get('revision'), run.name
    scene = game_scene.scene_of(ws, document)
    game, note = editor_settings.game_install(ws.settings())
    if game is None:
        raise Stop(UNAVAILABLE, 'the game install: %s' % note, code='no-game')
    spec, report = compiler.compile_project(document, scene.s, [], compiler.Library(ws.cache, game, ws.imported), [])
    report['export'] = str(scene.path)
    kept = run.keep_json('compile-report.json', report)
    for level, items in (('error', report.get('errors') or []), ('warning', report.get('warnings') or [])):
        for item in items:
            result.find(level, item.get('code') or level, item.get('message') or '',
                        item.get('entity') or item.get('target') or item.get('record'))
    for item in report.get('leftOut') or []:
        result.warn(item.get('code') or 'left-out', 'left out of the build: %s' % item.get('message'), item.get('entity') or item.get('target'))
    notes = {}
    for item in report.get('notes') or []:
        notes[item.get('code')] = notes.get(item.get('code'), 0) + 1
    counts = report.get('counts') or {}
    run.record['compile'] = dict(report=kept.name, errors=len(report.get('errors') or []), warnings=len(report.get('warnings') or []),
                                 compiled=spec is not None, at=now())
    run.save()
    result.data.update(counts=counts, notes=notes)
    result.keep(kept, 'the compile report')
    result.summary = ('Compiled: %s; %d note(s).' % (count_words(counts), sum(notes.values()))
                      if spec is not None else 'Not compiled: its errors stop a Build.')
    if spec is not None: result.next = 'mapmaker build %s --quick' % key
    return result


def build_saved(ws, key, client, quick=True, wait=None):
    """`mapmaker build`: a quick Build through the project's own Build route, or a baked one through the build queue.
    It waits for the build (always a bounded wait), then reads the package under its guard and records it on the run
    only when it is that very attempt's, of that revision and those bytes."""
    from command_results import FAILED, Result, progress
    from editor_client import EditorError
    import uuid
    folder = map_of(ws, key)
    project_id = folder.record()['id']
    document, data = saved_file(ws, client, project_id)
    run = run_for(folder, document, data)
    result = Result('build', key)
    result.revision, result.run = document.get('revision'), run.name
    wait = wait or (1800 if quick else 4 * 3600)
    if quick:
        try:
            started = client.post('/projects/%s/build' % project_id, {'quick': True})
        except EditorError as error:
            if error.conflict:
                raise Stop(CONFLICT, 'not built: %s' % error.message, next='wait for the build that is running, then build again')
            raise
        attempt = (started.get('job') or {}).get('attempt')
        progress('a quick build of revision %s started' % document.get('revision'))

        def done(answer):
            job = answer.get('job') or {}
            if job.get('attempt') != attempt:
                raise Stop(CONFLICT, 'another build of the project took this one\'s place', next='mapmaker build %s --quick' % key)
            return job.get('state') != 'running' and job
        try:
            job, _ = client.follow('/projects/%s/build.json' % project_id, done, wait, every=2,
                                   progress=lambda a: (a.get('job') or {}).get('stage') and progress('  %s' % a['job']['stage']))
        except TimeoutError:
            raise Stop(FAILED, 'the build did not end in %d seconds; it may still be running' % wait,
                       next='mapmaker server status, then mapmaker build %s --quick again once it has ended' % key)
        state, error, revision = job.get('state'), job.get('error'), job.get('revision')
        tail = job.get('lines') or []
    else:
        view = client.get('/manager/queue.json')
        if not view.get('available', True):
            raise Stop(UNAVAILABLE, 'the build queue: %s' % (view.get('reason') or view.get('error') or 'unavailable'))
        if view.get('state') == 'stopped':
            raise Stop(CONFLICT, 'the workspace\'s build queue is stopped (%s)' % (view.get('notice') or view.get('fault') or 'it needs attention'),
                       next='open the server\'s page (mapmaker server start) and resume or clear the queue in the project manager')
        request = dict(projects=[project_id], queueId=view.get('queueId'), expectedRevision=view.get('revision'), requestId=str(uuid.uuid4()))
        try:
            client.post('/manager/queue', request)
        except EditorError as error:
            if error.unanswered:
                # the answer was lost, not the request: the same request again is taken once
                client.post('/manager/queue', request)
            elif error.conflict:
                raise Stop(CONFLICT, 'not queued: %s' % error.message, next='mapmaker build %s again' % key)
            else:
                raise
        progress('a full build of revision %s is queued (the lighting bake takes minutes to an hour)' % document.get('revision'))

        def done(answer):
            row = next((i for i in answer.get('items') or [] if i.get('project') == project_id), None)
            if row is None:
                raise Stop(CONFLICT, 'the project left the build queue before it was built', next='mapmaker build %s' % key)
            if answer.get('state') == 'stopped' and row.get('state') in ('waiting', 'starting'):
                raise Stop(CONFLICT, 'the build queue stopped before this build (%s)' % (answer.get('notice') or answer.get('fault') or ''),
                           next='resume the queue in the project manager of the server\'s page')
            return row.get('state') in ('built', 'failed') and row
        try:
            row, _ = client.follow('/manager/queue.json', done, wait, every=5)
        except TimeoutError:
            raise Stop(FAILED, 'the build did not end in %d seconds; it may still be running' % wait,
                       next='mapmaker server status; build again once the queue has ended')
        state, error, revision, attempt = row.get('state'), row.get('error'), row.get('revision'), row.get('attempt')
        tail = []
    if state != 'built':
        log = run.path('build-failed.txt')
        log.write_text('\n'.join(str(l) for l in tail) + '\n', encoding='utf-8', newline='\n')
        result.keep(log, 'what the build printed last')
        raise Stop(FAILED, 'the %s build %s: %s' % ('quick' if quick else 'full', state, error or (tail[-1] if tail else 'no reason given')),
                   next='mapmaker compile %s shows a project\'s own errors' % key)
    variant = (document.get('output') or {}).get('shipAs')
    manifest, files, package = read_package(ws.builds, variant)
    project = manifest.get('project') or {}
    if (manifest.get('attempt') != attempt or project.get('id') != project_id or project.get('revision') != document.get('revision')
            or revision != document.get('revision') or bool(manifest.get('quick')) != bool(quick)):
        raise Stop(CONFLICT, 'the package in the builds folder is not this build\'s (attempt %s of revision %s; the package is '
                   'attempt %s of revision %s): the project was saved or built again meanwhile' % (
                       attempt, document.get('revision'), manifest.get('attempt'), project.get('revision')),
                   code='stale-build', next='mapmaker build %s%s' % (key, ' --quick' if quick else ''))
    run.record['build'] = build_record(manifest, files, package, sha256(data))
    kept = run.keep_json('manifest.json', manifest)
    run.save()
    result.data.update(mode=run.record['build']['mode'], attempt=attempt, variant=variant, folder=str(package),
                       megabytes=round(sum(f.stat().st_size for f in package.rglob('*') if f.is_file()) / 1e6, 1))
    for item in manifest.get('leftOut') or []:
        result.warn(item.get('code') or 'left-out', 'left out of the build: %s' % item.get('message'), item.get('actor'))
    result.keep(kept, 'the package\'s manifest')
    result.summary = 'A %s build of revision %s: %s, %.1f MB%s.' % (
        'quick' if quick else 'full (lit)', document.get('revision'), variant, result.data['megabytes'],
        ' (unlit: its lighting is the base map\'s; a full build bakes its own)' if quick else '')
    result.next = 'mapmaker check build %s, then mapmaker check cover %s' % (key, key)
    return result


def run_compile(args):
    import workspace
    import workspace_server
    ws = workspace.current(args)
    with workspace_server.session(ws, timeout=600) as client:
        return compile_saved(ws, args.key, client)


def run_build(args):
    import workspace
    import workspace_server
    ws = workspace.current(args)
    with workspace_server.session(ws, timeout=600) as client:
        return build_saved(ws, args.key, client, quick=args.quick, wait=args.wait)


def run_runs(args):
    import workspace
    from command_results import Result
    ws = workspace.current(args)
    folder = map_of(ws, args.key)
    result = Result('runs', args.key)
    rows = []
    for path in sorted(folder.runs.glob('*/run.json'), key=lambda p: run_order(p.parent.name), reverse=True)[:args.limit]:
        record = read_json(path)
        project, build = record.get('project') or {}, record.get('build') or {}
        rows.append(dict(run=record.get('run'), revision=project.get('revision'), compile=(record.get('compile') or {}).get('errors'),
                         build=build.get('mode'), checks={k: v.get('status') for k, v in (record.get('checks') or {}).items()}))
    result.data['runs'] = rows
    result.summary = '\n'.join('%-18s revision %-4s %-22s %-12s %s' % (
        r['run'], r['revision'], 'compiled, %d error(s)' % r['compile'] if r['compile'] is not None else 'not compiled',
        (r['build'] + ' build') if r['build'] else 'no build', ', '.join('%s: %s' % kv for kv in r['checks'].items()))
        for r in rows) or 'No runs yet.'
    return result


def add_commands(commands):
    p = commands.leaf('compile', run_compile, 'Compile the saved project with the editor\'s compiler and keep the report',
                      description='Compile the project as it is saved on the workspace\'s server now (after any pasted prefabs), with '
                      'the same export, game and piece library a Build takes. Errors stop a Build; warnings say what the game '
                      'may show or play wrong and are resolved or explained.')
    p.add_argument('key', help='the map\'s key')
    p = commands.leaf('build', run_build, 'Build the saved project in the workspace: quick, or full with its lighting baked',
                      description='Build the saved project into the workspace\'s own builds folder and wait for it. --quick makes '
                      'the edit without baking its lighting (a minute or two): enough for the build, cover and play checks. '
                      'Without it the build queue makes a full build with the lighting baked (minutes to an hour): what '
                      'the final pictures and a game check need. The package is recorded on the run only when it is '
                      'proven to be that build\'s.')
    p.add_argument('key', help='the map\'s key')
    p.add_argument('--quick', action='store_true', help='without baking the lighting')
    p.add_argument('--wait', type=int, metavar='<seconds>', help='how long to wait for it (default: 1800 quick, 14400 full)')
    p = commands.leaf('runs', run_runs, 'List a map\'s runs: what each compiled, built and checked')
    p.add_argument('key', help='the map\'s key')
    p.add_argument('--limit', type=int, default=20)
