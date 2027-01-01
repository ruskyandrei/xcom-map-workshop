"""A map's folder in a workspace and the runs kept in it (the agent map making plan, sections 3 and 5.3).

    maps/<key>/
      map.json          {key, id, name, map, sha256, created}: the project's id and the base map it edits
      brief.md          what was asked for, the mission, the routes and landmarks (the agent's)
      generator.py      the script that lays the map out (the agent's)
      base.json         the cleared base as the page saved it: what every generation starts from
      sources.json      the pieces resolved and measured for it (piece_sources.py)
      runs/<run>/       a save's run or a build attempt's: run.json and what it wrote (snapshots, reports, pictures)
      published/        the user's editor's copy as last fetched or written: baseline.json (the document with its
                        revision), picture.png, record.json (project_patch.py)

A run records exactly what it looked at, so a later command can tell evidence from a guess. A run is of one of two
kinds:

- a save's run, about one saved file of the project: the generation, settings, paste or fetch that saved it, or the
  first command that read a save made elsewhere (run_for). It keeps that save's compile, project check and pictures;
- a build attempt's run (build_saved), one for every build, even of the same saved bytes as the last. It names its
  input (the save's run it was made from), keeps the saved bytes it was asked for as its snapshot, the compile it
  stands on and the generation whose files name its pieces, the build's request and outcome, and the checks of that
  build alone. No check's outcome is copied from another run, so a baked attempt starts unchecked beside a checked
  quick one, and each keeps its own manifest and reports.

    run.json  {run, key, started,
               project:    {id, revision, sha256 (of the saved file's bytes), file (the snapshot kept in the run),
                            raw (True: the snapshot is those very bytes)},
               compile:    {report, errors, warnings, compiled, at[, run (an attempt's: the save's run that compiled)]},
               input:      the save's run an attempt was made from                          (an attempt's only)
               generation: the run whose generator files name its pieces, or None           (an attempt's only)
               build:      {state, mode (quick | baked), attempt, request {requestId, queueId, expectedRevision,
                            itemId} (a baked one's), buildId, digest (the SHA-256 the editor said it captured), error;
                            once built and proven: identity, variant, revision, sha256, sourceDigest,
                            files {name: sha256}, folder (the package in the builds folder), verified},
               checks:     {name: {status, complete, report, at, counts[, historical, stale]}}}

A build's state is requested, running, built, failed, cancelled, refused, replaced (another build took its place),
timed-out (it may still be running; settle reads its package once it is there), mismatch (the package is not its
build) or unverified (the package names no hash to prove it by). It is recorded as built only when its package, read
under the variant's guard with every file checked against its manifest, names that very attempt's build of those bytes
(`identity_problems`): the project's id and revision, the SHA-256 of the bytes it captured, the base map and its
digest, the variant, the attempt, quick or baked, the build's id where the editor named one, and the map picture the
project names. A run recorded before builds were proven so (its build has no `identity`) is unverified: its reports
stay readable and a new build is the way on. A check of a build (project_checks.BuiltRun) reads a copy of the package
made under its guard and proven again (`copy_package`), and proves the package once more as it ends (`package_of`):
evidence about a replaced build is stale, never quietly reused.
"""
import argparse
import datetime
import hashlib
import json
from pathlib import Path

import paths
paths.use('viewer')
import atomic_files  # noqa: E402

from command_results import CONFLICT, UNAVAILABLE, Stop
from workspace import check_key

PENDING = ('requested', 'running', 'timed-out')     # a build whose outcome was not seen: settle may read it later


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

    def all_runs(self):
        """Every run that keeps its record, newest first."""
        names = sorted((p.name for p in self.runs.glob('*') if (p / 'run.json').is_file()), key=run_order, reverse=True)
        return [Run(self, name).load() for name in names]

    def replaced_ids(self):
        """The projects a `new --replace` replaced: a run about one is no evidence about the map's project now."""
        return set(self.record().get('replacedIds') or []) if self.exists() else set()

    def run(self, name=None, having=None):
        """The run `name`, or the newest (the newest that has the part `having`, such as 'build') that is not about a
        project a `new --replace` replaced (the record's `replacedIds`): such a run is no evidence about the map's
        project now. Stop when none."""
        if name:
            run = Run(self, name)
            if not run.file.is_file():
                raise Stop(UNAVAILABLE, 'the map %r has no run %r' % (self.key, name), next='mapmaker runs %s' % self.key)
            return run.load()
        replaced = self.replaced_ids()
        for run in self.all_runs():
            if (run.record.get('project') or {}).get('id') in replaced:
                continue
            if having is None or run.record.get(having): return run
        raise Stop(UNAVAILABLE, 'the map %r has no run%s yet' % (self.key, ' with a %s' % having if having else ''),
                   next={'build': 'mapmaker build %s --quick' % self.key, 'compile': 'mapmaker compile %s' % self.key}.get(
                       having, 'mapmaker generate %s' % self.key))

    def newest_save(self):
        """The newest save's run (a build attempt's run is never one) that is not about a replaced project, or None."""
        replaced = self.replaced_ids()
        return next((r for r in self.all_runs() if not r.is_attempt() and (r.record.get('project') or {}).get('id') not in replaced), None)

    def attempts(self):
        """The build attempts' runs, newest first: those made since each build has a run of its own, and the runs of
        builds recorded before (a build on a save's run, which is read as unverified)."""
        replaced = self.replaced_ids()
        return [r for r in self.all_runs() if r.record.get('build') and (r.record.get('project') or {}).get('id') not in replaced]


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

    def keep_saved(self, data):
        """The saved file's very bytes kept as the run's snapshot (project.json, the raw evidence a build was asked for:
        never a document read back and written again), and what it is about read from them."""
        document = json.loads(data.decode('utf-8'))
        self.folder.mkdir(parents=True, exist_ok=True)
        atomic_files.write_bytes(self.folder / 'project.json', data)
        self.record['project'] = dict(id=document.get('id'), revision=document.get('revision'), file='project.json',
                                      sha256=sha256(data), raw=True)
        return self.save()

    def saved_bytes(self):
        """The bytes of the snapshot kept as they were saved (keep_saved), or None when the run keeps none."""
        part = self.record.get('project') or {}
        return self.path(part['file']).read_bytes() if part.get('raw') and part.get('file') else None

    def of_project(self, project_id):
        """Whether the run is about the project `project_id` (a run that keeps no project, or no id to compare, is)."""
        kept = (self.record.get('project') or {}).get('id')
        return not (project_id and kept and kept != project_id)

    def is_attempt(self):
        """Whether the run is a build attempt's (made by build_saved, from its input save's run)."""
        return 'input' in self.record

    def input_run(self):
        """The save's run an attempt was made from (the run itself for any other run)."""
        if not self.is_attempt():
            return self
        other = Run(self.map, self.record['input'])
        return other.load() if other.file.is_file() else self

    def project(self):
        part = self.record.get('project')
        if not part:
            raise Stop(UNAVAILABLE, 'the run %s holds no saved project' % self.name, next='mapmaker generate %s' % self.map.key)
        return read_json(self.folder / part['file'])

    def note_check(self, name, result, report=None, **more):
        """A check's outcome noted on the run: its status, whether it covered all it was asked to (`complete`: nothing
        skipped), its counts, where its report is, and what `more` says of it (`historical`: a build of a save that is
        not the current one; `stale`: the save or the package changed while it ran, so its status is 'stale', never a
        pass)."""
        status = 'stale' if more.get('stale') else result.outcome()
        self.record.setdefault('checks', {})[name] = dict(
            status=status, complete=not result.count('skipped'), at=now(), report=str(report.name) if report else None,
            counts={level: result.count(level) for level in ('error', 'warning', 'judge', 'skipped') if result.count(level)},
            **{k: v for k, v in more.items() if v})
        return self.save()


# ---- what the generator wrote beside a run ------------------------------------------------------------------------------

GENERATED = ('tags.json', 'boxes.json', 'intent.json')     # a generation's files: tags.json and boxes.json always


def generator_run(run):
    """The run whose generator files stand for `run`'s: the run itself when a generation wrote it, else the newest
    earlier run of the same map that a generation wrote (a run made by settings, a paste, an unpaste or a by-hand save
    keeps the saved project alone, and its pieces keep the names the generation gave them). A build attempt's is the
    one its input stood on, named when the attempt was made. None when no run has them."""
    if run.is_attempt():
        name = run.record.get('generation')
        found = Run(run.map, name) if name else None
        return found.load() if found is not None and found.file.is_file() else None
    if run.path('tags.json').is_file():
        return run
    mine = run_order(run.name)
    project = (run.record.get('project') or {}).get('id')
    earlier = [Run(run.map, p.parent.name).load() for p in run.map.runs.glob('*/tags.json')
               if run_order(p.parent.name) < mine and (p.parent / 'run.json').is_file()]
    earlier = [r for r in earlier if r.of_project(project) and not r.is_attempt()]     # (not a replaced base's generation)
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


# ---- a built package, proven to be an attempt's ----------------------------------------------------------------------

# What proves a package is one attempt's build of one saved file, as the editor's capture and manifest name it
# (tools/viewer/builds.py capture, tools/editor/build.py): the field, and its words in a message.
IDENTITY = (('project', 'the project\'s id'), ('revision', 'the project\'s revision'),
            ('sha256', 'the SHA-256 of the project file\'s bytes the build read'), ('map', 'the base map'),
            ('sourceSha256', 'the base map\'s SHA-256'), ('variant', 'the variant'), ('attempt', 'the attempt'),
            ('mode', 'quick or baked'), ('packageOptions', 'the chosen package options'), ('buildId', 'the build\'s id'), ('picture', 'the map picture\'s SHA-256'))
REQUIRED = ('project', 'revision', 'sha256', 'map', 'sourceSha256', 'variant', 'attempt')   # none of these may be missing


def expected_identity(data, attempt, quick, build_id=None, options=None):
    """What the package of the attempt `attempt` (quick or baked) of the saved bytes `data` must name; `build_id`: the
    build's id as the editor named it to the attempt (its job or queue row), else None (not compared)."""
    import pictures
    document = json.loads(data.decode('utf-8'))
    source, output = document.get('source') or {}, document.get('output') or {}
    return dict(project=document.get('id'), revision=document.get('revision'), sha256=sha256(data), map=source.get('map'),
                sourceSha256=source.get('sha256'), variant=output.get('shipAs'), attempt=attempt,
                mode='quick' if quick else 'baked', buildId=build_id, picture=pictures.named(document),
                **({'packageOptions': options} if options else {}))


def manifest_identity(manifest):
    """The same fields as a package's manifest names them."""
    project, source = manifest.get('project') or {}, manifest.get('source') or {}
    return dict(project=project.get('id'), revision=project.get('revision'), sha256=project.get('sha256'), map=source.get('map'),
                sourceSha256=source.get('sha256'), variant=manifest.get('variant'), attempt=manifest.get('attempt'),
                mode='quick' if manifest.get('quick') else 'baked', buildId=manifest.get('buildId'),
                picture=(manifest.get('picture') or {}).get('sha256'),
                **({'packageOptions': manifest['packageOptions']} if manifest.get('packageOptions') else {}))


def identity_problems(expected, manifest):
    """What of the manifest is not the expected build's, field by field: [{field, expected, found, missing}]. A
    required field the manifest does not name is missing (the package can't be proven: unverified); the build's id is
    compared where one is expected; a map picture the project names and the package lacks is the Build's own note (it
    built the map without it), not a problem, while a picture the project does not name is."""
    found = manifest_identity(manifest)
    out = []
    for field, _ in IDENTITY:
        want, got = expected.get(field), found.get(field)
        if field == 'buildId' and want is None or field == 'picture' and got is None:
            continue
        if got is None and field in REQUIRED:
            out.append(dict(field=field, expected=want, found=None, missing=True))
        elif got != want:
            out.append(dict(field=field, expected=want, found=got, missing=False))
    return out


def problem_words(problems):
    words = dict(IDENTITY)
    return '; '.join('%s: %s' % (words[p['field']], 'not named' if p['missing'] else '%s, not %s' % (p['found'], p['expected']))
                     for p in problems)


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


def build_record(manifest, files, folder, captured_sha=None, identity=None):
    """What a run records of a verified package: the identity it was proven by, and its files."""
    project = manifest.get('project') or {}
    return dict(mode='quick' if manifest.get('quick') else 'baked', attempt=manifest.get('attempt'),
                buildId=manifest.get('buildId'), variant=manifest.get('variant') or Path(folder).name,
                revision=project.get('revision'), sha256=captured_sha, sourceDigest=(manifest.get('source') or {}).get('sha256'),
                files=files, folder=str(folder), verified=now(), **({'identity': identity} if identity else {}))


def package_of(run, builds=None):
    """The folder of the package the run built, after proving it again: the same identity (the attempt, the project's
    revision and bytes, the base map, the variant, quick or baked, the build's id, the picture) and files. Stop
    (a conflict, code `stale-build`) when a later build replaced it; unavailable when the run has no build that ended
    built, or one recorded before builds were proven field by field (code `unverified-build`)."""
    build = proven_build(run)
    manifest, files, folder = read_package(builds or run.map.ws.builds, build['variant'])
    prove(run, manifest, files)
    return folder, manifest


def build_again(key, build):
    """Keep the verified build's choices in retry instructions, including after a stale check."""
    from builds import PACKAGE_FLAGS
    options = build.get('packageOptions')
    if not isinstance(options, dict):
        options = {}
    quick = build.get('mode', 'quick') == 'quick'
    flags = ['--quick'] if quick else []
    for name, flag in PACKAGE_FLAGS.items():
        if options.get(name) is True:
            flags.append(flag)
        elif not quick or name == 'compact':
            # Older attempts predate one or both defaults. Replay the original choices.
            flags.append('--no-' + flag[2:])
    return ' '.join(['mapmaker', 'build', key, *flags])


def proven_build(run):
    """The run's build part, when it is one a package can be proven against: Stop (unavailable) when the run has no
    build, one that did not end built, or one recorded before builds were proven field by field."""
    build = run.record.get('build')
    if not build:
        raise Stop(UNAVAILABLE, 'the run %s has no build' % run.name, next='mapmaker build %s --quick' % run.map.key)
    again = build_again(run.map.key, build)
    if build.get('state', 'built') != 'built':
        raise Stop(UNAVAILABLE, 'the %s build of run %s did not end built (%s%s): it has no package to read' % (
            build.get('mode'), run.name, build['state'], ': %s' % build['error'] if build.get('error') else ''),
            code='no-package', next=again)
    if not build.get('identity'):
        raise Stop(UNAVAILABLE, 'the build of run %s was recorded before builds were proven field by field: its package is '
                   'unverified (its reports stay readable)' % run.name, code='unverified-build', next=again)
    return build


def prove(run, manifest, files):
    """Stop (a conflict, code `stale-build`) unless a package's manifest and files are those the run's build was
    proven by, and (code `stale-assets`) when a model or a material from pictures it was built with is not, in the
    workspace's assets now, the one it captured (asset_pins.build_changes on its manifest's table: an edit, a delete, a
    restore), or (code `stale-materials`) when a game material it brought came from a map that changed since."""
    build = run.record['build']
    problems = identity_problems(build['identity'], manifest)
    again = build_again(run.map.key, build)
    if problems or files != build['files']:
        raise Stop(CONFLICT, 'the package of %s is no longer the one run %s built (%s): what that run found about it is '
                   'stale' % (build['variant'], run.name, problem_words(problems) or 'its files differ'), code='stale-build',
                   next='%s, then the checks again' % again)
    changed = assets_changed(run.map.ws, manifest)
    # (the workspace's own assets, a material from pictures among them, apart from the game's materials: `game`)
    mine = [c for c in changed if not c.get('game')]
    if mine:
        raise Stop(CONFLICT, 'run %s built %s with other assets than the workspace holds now (%s): what that run found '
                   'about it is stale' % (run.name, build['variant'], '; '.join(c['words'] for c in mine)),
                   code='stale-assets', next='%s, then the checks again' % again)
    if changed:
        raise Stop(CONFLICT, 'run %s built %s with game materials from maps that changed since (%s): what that run found '
                   'about it is stale' % (run.name, build['variant'], '; '.join(c['words'] for c in changed)),
                   code='stale-materials', next='%s, then the checks again' % again)


def named_report(result, manifest):
    """What a build's manifest says of the game materials its made pieces name (tools/editor/build_materials.py: each
    with where it came from, the objects and bytes it brought), into the result: `namedMaterials`, a note, and a
    warning for each the Build left off (the zone keeping its look's own)."""
    named = manifest.get('namedMaterials')
    if not isinstance(named, dict):
        return
    rows = [m for m in named.get('materials') or [] if isinstance(m, dict)]
    result.data['namedMaterials'] = dict(
        materials=[dict(path=m.get('path'), how=m.get('how'), package=m.get('package'), sha256=m.get('sha256'),
                        zones=len(m.get('zones') or []), **({'twinOf': m['twinOf']} if m.get('twinOf') else {})) for m in rows],
        objects=named.get('objects', 0), bytes=named.get('bytes', 0), leftOff=named.get('leftOff') or [])
    if rows:
        result.note('named-materials', 'built with %d game material(s) named on made pieces, %d object(s) and %.1f KB brought '
                    'from %d map(s): %s' % (len(rows), named.get('objects', 0), named.get('bytes', 0) / 1024.0,
                                            len(named.get('maps') or []), ', '.join(
                                                '%s (%s)' % (m.get('path'), 'the map\'s own' if m.get('how') == 'here' else
                                                             m.get('package')) for m in rows)))
    # (materials made from pictures: each by its id and the zones it went on; what it added is mapmaker check size's)
    pictured = [m for m in named.get('pictured') or [] if isinstance(m, dict)]
    if pictured:
        result.data['namedMaterials']['pictured'] = pictured
        result.note('pictured-materials', 'built with %d material(s) made from pictures on made pieces: %s' % (
            len(pictured), ', '.join('%s revision %s on %d zone(s)' % (m.get('asset'), m.get('revision'),
                                                                        len(m.get('zones') or [])) for m in pictured)))
    for m in named.get('leftOff') or []:
        result.warn('material-left-off', 'the Build left %s off%s (the zone keeps its look\'s own material): %s' % (
            m.get('path'), ', the destroyed twin of %s' % m['twinOf'] if m.get('twinOf') else '', m.get('words')))


def assets_changed(ws, manifest):
    """The assets a build's manifest captured that the workspace's assets folder holds otherwise now, and the game
    materials it brought whose maps the workspace's install holds otherwise now (asset_pins.build_changes: [{kind, id,
    built, now, words}]); [] for a build of neither."""
    import asset_pins
    settings = ws.settings()
    return asset_pins.build_changes(manifest, settings['assets'], settings.get('game'))


def copy_package(run, into, builds=None):
    """The run's package copied, under the variant's guard (as the editor's own readers copy a package), into the new
    folder `into`, and proven there to be the run's build: (the copy's folder, its manifest). A check reads the copy,
    so a build that puts another package in place meanwhile changes nothing it reads. Stop as package_of does."""
    import installs
    import publication
    import shutil
    build = proven_build(run)
    builds = Path(builds or run.map.ws.builds)
    target = Path(into) / build['variant']
    try:
        with publication.guard(builds, build['variant'], wait=publication.READ_WAIT):
            shutil.copytree(builds / build['variant'], target)
        manifest, files = installs.read_package(target)
    except Exception as error:      # noqa: BLE001 (no package, a torn copy, a full disk, a guard that stays held)
        shutil.rmtree(target, ignore_errors=True)
        raise Stop(UNAVAILABLE, 'the package of %s could not be copied for the check (%s)' % (build['variant'], error), code='no-package')
    prove(run, manifest, {src.name: digest for src, _, digest in files})
    return target, manifest


def settle(run, builds=None):
    """A build attempt whose end this mapmaker did not see (it timed out, or an answer was lost) settled from the
    builds folder: when the variant's package names that very attempt and proves to be its build of the run's
    snapshot, the run is recorded as built, as if it had been followed to its end. Sends nothing to the editor; gives
    whether it settled."""
    build = run.record.get('build') or {}
    data = run.saved_bytes()
    if build.get('state') not in PENDING or not build.get('attempt') or not run.is_attempt() or data is None:
        return False
    expected = expected_identity(data, build['attempt'], build.get('mode') == 'quick', build.get('buildId'),
                                 build.get('packageOptions'))
    try:
        manifest, files, folder = read_package(builds or run.map.ws.builds, expected['variant'])
    except Stop:
        return False
    if manifest.get('attempt') != build['attempt'] or identity_problems(expected, manifest):
        return False
    run.record['build'] = dict(build, state='built', settled=now(), **build_record(manifest, files, folder, expected['sha256'], expected))
    run.keep_json('manifest.json', manifest)
    run.save()
    return True


# ---- compile and build: the saved project, exactly --------------------------------------------------------------------

def current_save(ws, project_id):
    """The project as the workspace's store keeps it now, read whole as a build captures it (the store's own capture,
    tools/viewer/projects.py): (the document read from the file's bytes, the bytes), or None when the store has no
    such project. Stop when its file can't be read."""
    import projects
    try:
        document, data, _, _ = projects.ProjectStore(ws.projects).capture(project_id)
    except projects.ProjectError as error:
        if error.status == 404:
            return None
        raise Stop(UNAVAILABLE, 'the workspace\'s saved project %s can\'t be read (%s)' % (project_id, error.message),
                   code='unreadable-project')
    return document, data


def saved_file(ws, client, project_id):
    """The saved project as the server keeps it: (the document read from the file's own bytes, the bytes). A build
    captures these bytes, so they are what a run is about, not a document read back and written again. The file is
    read as the server's own store captures it (current_save); `client` is the workspace server's, which keeps that
    store."""
    found = current_save(ws, project_id)
    if found is None:
        raise Stop(UNAVAILABLE, 'the workspace\'s server has no project %s' % project_id)
    return found


def run_for(folder, document, data):
    """The newest save's run when it is about this very saved file, else a new save's run that keeps its bytes. A build
    attempt's run is never the one: it holds that attempt's evidence alone."""
    newest = folder.newest_save()
    if newest is not None and (newest.record.get('project') or {}).get('sha256') == sha256(data):
        return newest
    run = folder.new_run()
    try:
        return run.keep_saved(data)
    except ValueError:      # (bytes that are no JSON document: the document kept as the caller read it)
        return run.keep_project(document, data)


def attempt_run(folder, source, data, quick, options=None):
    """A new run for one build attempt of the saved bytes `data`: linked to its input (the save's run `source`), the
    bytes kept as its snapshot, the compile it stands on and the generation whose files name its pieces. No check is
    copied: the checks of a build are that build's alone."""
    run = folder.new_run()
    generation = generator_run(source)
    run.record.update(input=source.name, generation=generation.name if generation else None,
                      build=dict(state='requested', mode='quick' if quick else 'baked', requested=now()))
    if options:
        run.record['build']['packageOptions'] = options
    if source.record.get('compile'):
        run.record['compile'] = dict(source.record['compile'], run=source.name)
    return run.keep_saved(data)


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
    # (the models it places captured from the workspace's assets beside the run, as a Build captures them)
    import model_assets
    spec, report = model_assets.compile_with(ws, document, run.path('assets'), lambda assets: compiler.compile_project(
        document, scene.s, [], compiler.Library(ws.cache, game, ws.imported), [], assets=assets))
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
    if 'mapIdentity' in document or 'blankBase' in document or 'loadoutArea' in document:
        import identity_settings
        identity_settings.show(result, ws, document)
    result.keep(kept, 'the compile report')
    result.summary = ('Compiled: %s; %d note(s).' % (count_words(counts), sum(notes.values()))
                      if spec is not None else 'Not compiled: its errors stop a Build.')
    if spec is not None: result.next = 'mapmaker build %s --quick' % key
    return result


def _follow_quick(client, run, project_id, key, wait):
    """A quick build through the project's own Build route, followed to the end of the very attempt it started (the
    run notes each state as it goes): (state, error, attempt, the build's id, the digest the job names, its last
    lines)."""
    from command_results import FAILED, progress
    from editor_client import EditorError
    build = run.record['build']
    try:
        started = client.post('/projects/%s/build' % project_id, dict(quick=True, packageOptions=_requested_options(build)))
    except EditorError as error:
        build.update(state='refused' if error.conflict else 'requested', error=error.message)
        run.save()
        if error.conflict:
            raise Stop(CONFLICT, 'not built: %s' % error.message, next='wait for the build that is running, then build again')
        raise
    job = started.get('job') or {}
    attempt = job.get('attempt')
    build.update(state='running', attempt=attempt, started=now(), **({'digest': job['digest']} if job.get('digest') else {}))
    run.save()
    progress('a quick build of revision %s started' % (run.record.get('project') or {}).get('revision'))

    def done(answer):
        job = answer.get('job') or {}
        if job.get('attempt') != attempt:
            build.update(state='replaced', error='another build of the project (attempt %s) took this one\'s place' % job.get('attempt'))
            run.save()
            raise Stop(CONFLICT, 'another build of the project took this one\'s place', next=build_again(key, build))
        return job.get('state') != 'running' and job
    try:
        job, _ = client.follow('/projects/%s/build.json' % project_id, done, wait, every=2,
                               progress=lambda a: (a.get('job') or {}).get('stage') and progress('  %s' % a['job']['stage']))
    except TimeoutError:
        build.update(state='timed-out', error='not ended in %d seconds' % wait)
        run.save()
        raise Stop(FAILED, 'the build did not end in %d seconds; it may still be running (run %s keeps its attempt, and a '
                   'check reads its package once it is in place)' % (wait, run.name),
                   next='mapmaker server status, then mapmaker runs %s' % key)
    return job.get('state'), job.get('error'), attempt, job.get('buildId'), job.get('digest') or build.get('digest'), job.get('lines') or []


def queue_ready(client, key):
    """The build queue's view when it can take a request; Stop when it is unavailable or stopped (nothing is asked)."""
    view = client.get('/manager/queue.json')
    if not view.get('available', True):
        raise Stop(UNAVAILABLE, 'the build queue: %s' % (view.get('reason') or view.get('error') or 'unavailable'))
    if view.get('state') == 'unreadable':
        raise Stop(CONFLICT, view.get('error') or 'The workspace build queue cannot be read.',
                   next='Review the queue in the workspace Project Manager before scheduling a build.',
                   code='queue-unreadable')
    if view.get('state') == 'stopped':
        raise Stop(CONFLICT, 'the workspace\'s build queue is stopped (%s)' % (view.get('notice') or view.get('fault') or 'it needs attention'),
                   next='open the server\'s page (mapmaker server start) and resume or clear the queue in the project manager')
    return view


def _follow_queue(client, view, run, project_id, key, wait):
    """A baked build through the build queue, its request (one request id, kept for a retry of a lost answer), its row
    (the item id first seen: a row put in its place is another build) and the attempt the queue gives it, followed to
    the row's end: (state, error, attempt, the build's id, None, no lines)."""
    from command_results import FAILED, progress
    from editor_client import EditorError
    import uuid
    build = run.record['build']
    request = dict(projects=[project_id], queueId=view.get('queueId'), expectedRevision=view.get('revision'), requestId=str(uuid.uuid4()))
    request['packageOptions'] = _requested_options(build)
    build['request'] = {k: request[k] for k in ('requestId', 'queueId', 'expectedRevision')}
    run.save()      # (kept before it is sent: a lost answer leaves the request it asked)
    try:
        client.post('/manager/queue', request)
    except EditorError as error:
        if error.unanswered:
            # the answer was lost, not the request: the same request again is taken once
            try:
                client.post('/manager/queue', request)
            except EditorError as retry:
                # Only an exact receipt on the active row can identify a lost submission.
                try:
                    seen = client.get('/manager/queue.json') if retry.unanswered else {}
                except EditorError:
                    seen = {}
                match = next((r for r in seen.get('items', []) if r.get('project') == project_id
                              and r.get('requestId') == request['requestId'] and r.get('itemId')), None)
                if not match:
                    build.update(state='unconfirmed', error='No queue row proves receipt of this request.')
                    run.save()
                    raise Stop(CONFLICT, build['error'], code='queue-unconfirmed',
                               next='Check the workspace build queue before scheduling another build.') from retry
                build['request']['itemId'] = match['itemId']
                build['request']['recovered'] = True
                if match.get('attempt'):
                    build['attempt'] = match['attempt']
        elif error.conflict:
            build.update(state='refused', error=error.message)
            run.save()
            raise Stop(CONFLICT, 'not queued: %s' % error.message, next=build_again(key, build))
        else:
            raise
    build.update(state='running', started=now())
    run.save()
    progress('a full build of revision %s is queued (the lighting bake takes minutes to an hour)' % (run.record.get('project') or {}).get('revision'))

    last_progress = []

    def ended(state, why, next_step):
        build.update(state=state, error=why)
        run.save()
        raise Stop(CONFLICT, why, next=next_step)

    def done(answer):
        row = next((i for i in answer.get('items') or [] if i.get('project') == project_id), None)
        if row is None:
            ended('replaced', 'the project left the build queue before it was built', build_again(key, build))
        if build['request'].get('recovered') and row.get('requestId') != request['requestId']:
            ended('replaced', 'The recovered queue request was replaced.', 'Check the workspace queue.')
        job = row.get('job') or {}
        line = '%s %s' % (row.get('state'), job.get('stage') or '')
        elapsed = int(row.get('elapsed') or 0)
        marker = (line, elapsed // 30)
        if last_progress != [marker]:
            progress('  %s (%ds)' % (line.strip(), elapsed))
            last_progress[:] = [marker]
        item = build['request'].get('itemId')
        if item is None and row.get('itemId'):
            build['request']['itemId'] = row['itemId']
            run.save()
        elif item is not None and row.get('itemId') != item:
            ended('replaced', 'the project\'s row of the build queue was put in another\'s place (item %s, now %s)' % (item, row.get('itemId')),
                  build_again(key, build))
        if row.get('attempt') and row['attempt'] != build.get('attempt'):
            if build.get('attempt'):
                build.setdefault('earlier', []).append(build['attempt'])     # (the queue started it again)
            build['attempt'] = row['attempt']
            run.save()
        if answer.get('state') == 'stopped' and row.get('state') in ('waiting', 'starting'):
            ended('stopped', 'the build queue stopped before this build (%s)' % (answer.get('notice') or answer.get('fault') or ''),
                  'resume the queue in the project manager of the server\'s page')
        return row.get('state') in ('built', 'failed') and row
    try:
        row, _ = client.follow('/manager/queue.json', done, wait, every=5)
    except TimeoutError:
        build.update(state='timed-out', error='not ended in %d seconds' % wait)
        run.save()
        raise Stop(FAILED, 'the build did not end in %d seconds; it may still be running (run %s keeps its request and '
                   'attempt, and a check reads its package once it is in place)' % (wait, run.name),
                   next='mapmaker server status, then mapmaker runs %s' % key)
    return row.get('state'), row.get('error'), row.get('attempt'), (row.get('result') or {}).get('buildId'), None, []


def _requested_options(build):
    """Send both choices explicitly, including a retry of an older build with standard compression.
    Attempt and manifest identities continue to store only the enabled options."""
    from builds import PACKAGE_FLAGS
    return dict.fromkeys(PACKAGE_FLAGS, False) | build.get('packageOptions', {})


def build_saved(ws, key, client, quick=True, wait=None, *, compact=None, paint256=None):
    """`mapmaker build`: a quick Build through the project's own Build route, or a baked one through the build queue.
    The saved file's bytes are read and hashed before the build is asked for, and every attempt gets a run of its own
    (attempt_run). It waits for the build (always a bounded wait), then reads the package under its guard and records
    it on the attempt's run only when it proves to be that attempt's build of those bytes (identity_problems)."""
    from command_results import FAILED, Result
    folder = map_of(ws, key)
    project_id = folder.record()['id']
    document, data = saved_file(ws, client, project_id)
    view = None if quick else queue_ready(client, key)
    from builds import package_options
    choices = {k: v for k, v in dict(compact=compact, paint256=paint256).items() if v is not None}
    options = package_options(choices, default_compact=True, default_paint256=not quick)
    run = attempt_run(folder, run_for(folder, document, data), data, quick, options)
    build = run.record['build']
    result = Result('build', key)
    result.revision, result.run = document.get('revision'), run.name
    wait = wait or (1800 if quick else 4 * 3600)
    if quick:
        state, error, attempt, build_id, digest, tail = _follow_quick(client, run, project_id, key, wait)
    else:
        state, error, attempt, build_id, digest, tail = _follow_queue(client, view, run, project_id, key, wait)
    build.update(attempt=attempt, ended=now(), **({'buildId': build_id} if build_id else {}))
    again = build_again(key, build)
    if state != 'built':
        build.update(state=state if state in ('failed', 'cancelled') else 'failed', error=error or (tail[-1] if tail else None))
        log = run.path('build-failed.txt')
        log.write_text('\n'.join(str(l) for l in tail) + '\n', encoding='utf-8', newline='\n')
        run.save()
        result.keep(log, 'what the build printed last')
        raise Stop(FAILED, 'the %s build %s: %s' % ('quick' if quick else 'full', state, error or (tail[-1] if tail else 'no reason given')),
                   next='mapmaker compile %s shows a project\'s own errors' % key)
    expected = expected_identity(data, attempt, quick, build_id, options)
    if digest and digest != expected['sha256']:
        build.update(state='mismatch', error='the editor built other bytes of the project (SHA-256 %s, not %s): it was saved '
                     'again after this command read it' % (digest[:12], expected['sha256'][:12]))
        run.save()
        raise Stop(CONFLICT, 'the editor built the project as saved after this command read it: %s' % build['error'],
                   code='stale-build', next=again)
    manifest, files, package = read_package(ws.builds, expected['variant'])
    problems = identity_problems(expected, manifest)
    if problems:
        unverified = all(p['missing'] for p in problems)
        build.update(state='unverified' if unverified else 'mismatch', problems=problems, error=problem_words(problems))
        run.keep_json('manifest.json', manifest)
        run.save()
        if unverified:
            raise Stop(UNAVAILABLE, 'the package in the builds folder can\'t be proven to be this build: its manifest does not name %s'
                       % ', '.join(dict(IDENTITY)[p['field']] for p in problems), code='unverified-build', next=again)
        raise Stop(CONFLICT, 'the package in the builds folder is not this build\'s (attempt %s of revision %s): %s; the project '
                   'was saved or built again meanwhile' % (attempt, document.get('revision'), problem_words(problems)),
                   code='stale-build', next=again)
    run.record['build'] = dict(build, state='built', **build_record(manifest, files, package, expected['sha256'], expected))
    kept = run.keep_json('manifest.json', manifest)
    run.save()
    import build_sizes
    sizes = build_sizes.measure(package, manifest)
    if not sizes:
        raise Stop(UNAVAILABLE, 'The published package could not be measured. Check its files and build again.', next=again)
    installed = sizes['packageBytes']
    result.data.update(mode=run.record['build']['mode'], attempt=attempt, variant=expected['variant'], folder=str(package),
                       input=run.record['input'], buildId=manifest.get('buildId'), sha256=expected['sha256'],
                       megabytes=round(installed / 1e6, 1))
    compressed = manifest.get('compressed') or {}
    light = next((s for s in manifest.get('stages') or [] if s.get('stage') == 'light'), {})
    result.data.update(packageOptions=options, **sizes,
                       savedBytes=compressed.get('savedBytes', 0),
                       receivers={k: light[k] for k in ('failed', 'excluded') if k in light})
    if 'mapIdentity' in document or 'blankBase' in document or 'loadoutArea' in document:
        result.data.update(mapIdentity=document.get('mapIdentity'), identity=(manifest.get('config') or {}).get('identity'),
                           blankBase=document.get('blankBase'))
        if 'loadoutArea' in document:
            result.data['loadoutArea'] = document['loadoutArea']
    if expected['picture'] and not (manifest.get('picture') or {}).get('sha256'):
        result.warn('picture-left-out', 'the build has no map picture of its own, though the project names one: %s'
                    % (manifest.get('pictureNote') or 'the Build gave no reason'))
    for item in manifest.get('leftOut') or []:
        result.warn(item.get('code') or 'left-out', 'left out of the build: %s' % item.get('message'), item.get('actor'))
    rows = [r for r in (manifest.get('assets') or {}).get('rows') or [] if isinstance(r, dict)]
    if rows:
        # (the models it was built with, captured from the workspace's assets: what its proof compares)
        result.data['assets'] = [dict(kind=r.get('kind'), id=r.get('id'), state=r.get('state'), revision=r.get('revision'),
                                      digest=r.get('digest')) for r in rows]
        result.note('assets', 'built with the workspace\'s %s' % ', '.join(
            '%s %s %s' % (r.get('kind'), r.get('id'), 'revision %s (%s)' % (r.get('revision'), str(r.get('digest'))[:12])
                          if r.get('state') == 'ok' else '(%s)' % r.get('state')) for r in rows))
        changed = [c for c in assets_changed(ws, manifest) if not c.get('game')]
        if changed:
            result.warn('stale-assets', 'an asset changed while it built: %s. Build again' % '; '.join(c['words'] for c in changed))
    named_report(result, manifest)
    result.keep(kept, 'the package\'s manifest')
    result.summary = 'A %s build of revision %s (attempt %s, run %s): %s%s.' % (
        'quick' if quick else 'full (lit)', document.get('revision'), attempt, run.name, expected['variant'],
        ' (unlit: its lighting is the base map\'s; a full build bakes its own)' if quick else '')
    result.summary += ' Build folder %.2f MB, including %.2f MB to install.' % (sizes['folderBytes'] / 1e6, installed / 1e6)
    if options.get('compact'):
        result.summary += ' Compact compression saved %.2f MB.' % (result.data['savedBytes'] / 1e6)
    result.summary += ' Paint pages are limited to %d pixels per side.' % (256 if options.get('paint256') else 512)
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
        return build_saved(ws, args.key, client, quick=args.quick, wait=args.wait, compact=args.compact,
                           paint256=args.paint256)


# ---- mapmaker runs -----------------------------------------------------------------------------------------------------

def package_now(ws, variant):
    """(attempt, build id) the builds folder's package of `variant` names in its manifest, read without proving its
    files (a listing's quick look), or (None, None)."""
    try:
        manifest = read_json(Path(ws.builds) / str(variant) / 'manifest.json')
    except (OSError, ValueError, TypeError):
        return None, None
    return manifest.get('attempt'), manifest.get('buildId')


def run_row(record, current_sha, package):
    """One run as `mapmaker runs` lists it."""
    project, build = record.get('project') or {}, record.get('build') or {}
    state = build.get('state') or ('built' if build else None)
    verified = state == 'built' and bool(build.get('identity'))
    row = dict(run=record.get('run'), kind='attempt' if 'input' in record else 'build' if build else 'save',
               revision=project.get('revision'), sha256=project.get('sha256'), compile=(record.get('compile') or {}).get('errors'),
               build=build.get('mode'), state=state, attempt=build.get('attempt'), verified=verified, input=record.get('input'),
               checkDetails=record.get('checks') or {},
               checks={k: v.get('status') for k, v in (record.get('checks') or {}).items()},
               historical=sorted(k for k, v in (record.get('checks') or {}).items() if v.get('historical')))
    same = bool(current_sha) and project.get('sha256') == current_sha
    row['current'] = same and (not build or verified and package == (build.get('attempt'), build.get('buildId')))
    if build.get('error') and state != 'built':
        row['error'] = build['error']
    return row


def row_words(r):
    if r['kind'] == 'save':
        what = 'save, %s' % ('compiled, %d error(s)' % r['compile'] if r['compile'] is not None else 'not compiled')
    elif r['kind'] == 'build':
        what = '%s build, unverified (recorded before builds were proven)' % r['build']
    else:
        what = '%s build %s: %s%s, of run %s' % (r['build'], r['attempt'] or '(no attempt yet)', r['state'],
                                                ' (%s)' % r['error'] if r.get('error') else '', r['input'])
    checks = checks_words(r) or ('unchecked' if r['kind'] != 'save' else '')
    return '%-18s revision %-4s %s%s%s' % (r['run'], r['revision'], what, ' [current]' if r['current'] else '',
                                           '; %s' % checks if checks else '')


def checks_words(r):
    """A run's checks and how each ended; one that read a build of an earlier save is marked historical."""
    words = []
    for name, status in r['checks'].items():
        detail = r['checkDetails'][name]
        suffix = ' (historical)' if name in r['historical'] else ''
        if detail.get('complete') is False:
            suffix += ' (incomplete, %d skipped)' % detail.get('counts', {}).get('skipped', 0)
        words.append('%s: %s%s' % (name, status, suffix))
    return ', '.join(words)


def run_runs(args):
    import workspace
    from command_results import Result
    ws = workspace.current(args)
    folder = map_of(ws, args.key)
    result = Result('runs', args.key)
    saved = current_save(ws, folder.record()['id'])
    current_sha = sha256(saved[1]) if saved else None
    variant = ((saved[0].get('output') or {}).get('shipAs')) if saved else None
    package = package_now(ws, variant) if variant else (None, None)
    runs = folder.all_runs()[:args.limit]
    rows = [run_row(r.record, current_sha, package) for r in runs]
    for run, row in zip(runs, rows):
        if row['current']:
            # (a build of the save as it is now, of models the workspace holds otherwise now, is no current build)
            try:
                changed = assets_changed(ws, read_json(run.path('manifest.json')))
            except (OSError, ValueError):
                changed = []
            if changed:
                row.update(current=False, assetsChanged=[c['words'] for c in changed])
    result.data['runs'] = rows
    result.revision = saved[0].get('revision') if saved else None
    # (the newest attempt of each kind, apart: a quick build's checks are never a baked one's)
    newest = {}
    for r in rows:
        if r['kind'] != 'save':
            newest.setdefault(r['build'], r)
    result.data['newest'] = {mode: r['run'] for mode, r in newest.items()}
    head = ['The saved project now: %s.' % ('revision %s' % result.revision if saved else 'none in the workspace\'s store')]
    for mode in ('quick', 'baked'):
        r = newest.get(mode)
        head.append('Newest %s build: %s.' % (mode, 'none' if r is None else '%s, %s%s; %s' % (
            r['run'], r['state'], newest_words(r, current_sha), checks_words(r) or 'unchecked')))
    result.summary = '\n'.join(head + [row_words(r) for r in rows]) if rows else 'No runs yet.'
    return result


def newest_words(r, current_sha):
    """Whether an attempt is of the save as it is now, in words."""
    if r['current']:
        return ', current'
    if r['state'] == 'built' and not r['verified']:
        return ', unverified'
    if r.get('assetsChanged'):
        return ', built with models changed since (%s)' % '; '.join(r['assetsChanged'])
    if r['sha256'] != current_sha:
        return ', of an earlier save'
    return ', its package replaced since' if r['state'] == 'built' else ''


def add_commands(commands):
    p = commands.leaf('compile', run_compile, 'Compile the saved project with the editor\'s compiler and keep the report',
                      description='Compile the project as it is saved on the workspace\'s server now (after any pasted prefabs), with '
                      'the same export, game and piece library a Build takes. Errors stop a Build; warnings say what the game '
                      'may show or play wrong and are resolved or explained. Spawn and landing checks ignore models and '
                      'generated shapes with collision None. Check the floor under each point separately.')
    p.add_argument('key', help='the map\'s key')
    p = commands.leaf('build', run_build, 'Build the saved project in the workspace: quick, or full with its lighting baked',
                      description='Build the saved project into the workspace\'s own builds folder and wait for it. --quick makes '
                      'the edit without baking its lighting (a minute or two): enough for the build, cover and play checks. '
                      'Without it the build queue makes a full build with the lighting baked (minutes to an hour): what '
                      'the final pictures and a game check need. Quick and full builds apply lossless compression automatically. '
                      'Queue stages go to stderr. If the queue is unreadable, '
                      'review it in the workspace Project Manager before retrying. Both modes clear mission script references to removed '
                      'base actors and check the written level for stale links. Every build is an attempt with a run of its own (its '
                      'checks are its own: a baked build starts unchecked beside a checked quick one). The package is '
                      'recorded on the run only when its manifest proves it to be that attempt\'s build of the bytes '
                      'saved when the command started: the project\'s id, revision and SHA-256, the base map and its '
                      'digest, the variant, the attempt, quick or baked, package settings, the build\'s id '
                      'and the map picture.')
    p.add_argument('key', help='the map\'s key')
    p.add_argument('--quick', action='store_true', help='without baking the lighting')
    # Keep old commands and exact diagnostic retries parseable.
    compression = p.add_mutually_exclusive_group()
    compression.add_argument('--compact', action='store_true', default=None, help=argparse.SUPPRESS)
    compression.add_argument('--no-compact', dest='compact', action='store_false', help=argparse.SUPPRESS)
    paint = p.add_mutually_exclusive_group()
    paint.add_argument('--paint-256', dest='paint256', action='store_true', default=None,
                       help='limit baked paint pages to 256 pixels per side, reducing fine detail (default for full builds)')
    paint.add_argument('--no-paint-256', dest='paint256', action='store_false',
                       help='keep up to 512 pixels per side for finer paint detail (default for Quick builds)')
    p.add_argument('--wait', type=int, metavar='<seconds>', help='how long to wait for it (default: 1800 quick, 14400 full)')
    p = commands.leaf('runs', run_runs, 'List a map\'s runs: each save\'s, and each build attempt\'s with its own checks',
                      description='List a map\'s runs, newest first: each save\'s run (its revision, its compile, its project '
                      'check) and each build attempt\'s (quick or baked, its attempt, how it ended, the save\'s run it was '
                      'built from, and the checks of that build alone). The newest quick and the newest baked build are '
                      'named apart. Incomplete checks show skips (checkDetails in JSON), and [current] marks the save as it is now and the attempt whose package is in the '
                      'builds folder for it.')
    p.add_argument('key', help='the map\'s key')
    p.add_argument('--limit', type=int, default=20)
