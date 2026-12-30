"""The shape tools (tools/shapes) as map maker commands: the shape checks on a map's build, and the readings of the
game's kit and ground that a made shape is fitted to.

    mapmaker shapes check <key> [--quick] [--deck <name> ...] [...]       check.py on the newest build of the map
    mapmaker shapes check --prefab <name> [...]                           or on a prefab's newest ready test build
    mapmaker shapes kit <what> <map> [<more> ...] [...]                   kit.py: section, outline, edges, sockets,
                                                                          density, kit, bands
    mapmaker shapes kit-land <what> <map> [<more> ...] [...]              kit_land.py: heights, land

Each runs the tool itself, in this process, with the workspace's settings (the game and cache it reads), its options
passed on as the tool takes them: these commands add no rule of their own. `shapes check` keeps its pictures and its
report (report.json, report.md) in the run (shapes-check/) and answers with its two lists: each finding that must be
none as an error, each to judge as a thing to judge, and each check asked for that could not run as skipped (a missing
report fails the command). The kit commands keep their JSON in the workspace's shapes/ folder (or --out), their
pictures there too where the tool draws any.
"""
import contextlib
import datetime
import json
import os
from pathlib import Path
import sys
import types

import paths
paths.use('shapes', 'bake', 'upk', 'viewer')

from command_results import FAILED, UNAVAILABLE, USAGE, Result, Stop, progress
import game_scene
import project_checks
import workspace

KIT_WHATS = ('section', 'outline', 'edges', 'sockets', 'density', 'kit', 'bands')
LAND_WHATS = ('heights', 'land')
DRAWN = ('section', 'outline', 'edges', 'kit', 'bands')     # what kit.py draws with --shots
DATA_AT_MOST = 200000       # a tool's JSON up to this many characters goes into the answer's data as well


@contextlib.contextmanager
def tool_run(ws):
    """A shape tool run in this process as the workspace's own: its settings file in XCOM_MAP_WORKSHOP_SETTINGS, its
    printing sent to the error stream (the answer alone goes to standard output)."""
    before = os.environ.get('XCOM_MAP_WORKSHOP_SETTINGS')
    os.environ['XCOM_MAP_WORKSHOP_SETTINGS'] = str(ws.settings_file)
    try:
        with contextlib.redirect_stdout(sys.stderr):
            yield
    finally:
        if before is None:
            os.environ.pop('XCOM_MAP_WORKSHOP_SETTINGS', None)
        else:
            os.environ['XCOM_MAP_WORKSHOP_SETTINGS'] = before


def call(main, argv, ws, tool):
    """`main(argv)` of a shape tool run as the workspace's; a usage error or a tool that stops is a Stop."""
    progress('%s %s' % (tool, ' '.join(str(a) for a in argv)))
    try:
        with tool_run(ws):
            return main([str(a) for a in argv])
    except SystemExit as stop:
        if stop.code in (0, None):
            return 0
        if stop.code == 2:
            raise Stop(USAGE, '%s refused the line (its reason is on the error stream)' % tool,
                       next='mapmaker shapes ... --help, or the tool\'s own: python -B tools/shapes/%s --help' % tool)
        raise Stop(UNAVAILABLE if 'no map' in str(stop.code) or 'no export' in str(stop.code) or 'not set' in str(stop.code)
                   else FAILED, '%s: %s' % (tool, stop.code))


def options(args, names):
    """The tool's options given on the line: [--name value ...] (a flag alone; a list's values after it; an option
    given several times, as often)."""
    out = []
    for name, kind in names:
        value = getattr(args, name.replace('-', '_'), None)
        if value in (None, False, []):
            continue
        flag = '--' + name
        if kind == 'flag':
            out.append(flag)
        elif kind == 'list':
            out += [flag] + list(value)
        elif kind == 'append':
            for v in value:
                out += [flag] + list(v)
        else:
            out += [flag, value]
    return out


def stamp():
    return datetime.datetime.now().strftime('%Y%m%d-%H%M%S')


def read_json(path, tool):
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError) as error:
        raise Stop(FAILED, '%s wrote no report that reads (%s): nothing it checks is known' % (tool, error), code='no-report')


# ---- shapes check -------------------------------------------------------------------------------------------------------

CHECK_OPTIONS = (('opening', 'append'), ('pieces', 'list'), ('directions', 'value'), ('only', 'list'), ('deck', 'list'),
                 ('bands', 'value'), ('quick', 'flag'), ('family', 'value'), ('like', 'value'))


def built_name(piece):
    """A built actor's short name from a finding's piece, 'XComLevelActor_12 (Mesh)'."""
    return str(piece).split(' (')[0].strip()


def pasted_of(finding, pasted):
    """(the prefab's name, how many pieces) when every piece a finding names is a piece one paste of that prefab made
    (`pasted`: {built name: prefab name}), else (None, 0)."""
    names = [built_name(p) for p in finding.get('pieces') or []]
    prefabs = {pasted.get(n) for n in names}
    if not names or len(prefabs) != 1 or None in prefabs:
        return None, 0
    return prefabs.pop(), len(names)


def report_findings(result, report, pasted=None):
    """check.py's report as findings: must be none an error, to judge a thing to judge, a check asked for that could
    not run skipped. `pasted` ({built name: prefab name}, pasted_names): a must-be-none finding wholly between two or
    more pieces of one pasted prefab (the game's own decoration against its own walls, as the game's building has it)
    is to judge, as its prefab has it; one about a single piece of a pasted prefab stays, naming the prefab's own check."""
    pasted = pasted or {}
    for kind, rows in (('error', report.get('mustBeNone')), ('judge', report.get('toJudge'))):
        for f in rows or []:
            where = f.get('place')
            words = '%s (%s): %s%s%s' % (f.get('code'), f.get('name') or '', f.get('what'),
                                          '; pieces: %s' % ', '.join(f['pieces'][:4]) if f.get('pieces') else '',
                                          '; picture %s' % f['picture'] if f.get('picture') else '')
            level, more = kind, {}
            prefab, n = pasted_of(f, pasted) if kind == 'error' else (None, 0)
            if prefab and n >= 2:
                level = 'judge'
                words += ('; between pieces of the pasted prefab %s alone: it stands as its prefab %s has it (its own '
                          'check: mapmaker shapes check --prefab %s)' % (prefab, prefab, quoted(prefab)))
                more['pastedFrom'] = prefab
            elif prefab:
                words += ('; a piece of the pasted prefab %s: mapmaker shapes check --prefab %s shows whether the prefab '
                          'has it on its own, or only where it is pasted' % (prefab, quoted(prefab)))
                more['pastedFrom'] = prefab
            if f.get('prefab'):
                more['prefab'] = f['prefab']
            result.find(level, f.get('code') or 'shape', words, where, **more)
    for code, numbers in sorted((report.get('numbers') or {}).items()):
        if isinstance(numbers, dict) and numbers.get('skipped'):
            result.skip(code, '%s did not run: %s' % (code, numbers.get('skipped') if isinstance(numbers.get('skipped'), str)
                                                      else numbers.get('why') or 'its input was not found'))
    for note in report.get('notes') or []:
        result.note('shape-note', str(note))


class _Actor:
    """A built actor as deck_names matches it: its export and its short name."""
    __slots__ = ('actor', 'name')

    def __init__(self, actor, name):
        self.actor, self.name = actor, name


def built_actors(upk):
    """(package, [_Actor]) of a built map's level actors."""
    from package import Package
    import native_copy
    p = Package(str(upk))
    return p, [_Actor(a, p.name(a).split('.')[-1]) for a in native_copy.level_actors(p) if a]


def built_of(actors):
    """A cover_checks.Built over a built map's level actors ((package, [_Actor]), built_actors), to find the actor a
    record became."""
    import cover_checks
    p, found = actors
    return cover_checks.Built(loaded=types.SimpleNamespace(world=types.SimpleNamespace(pieces=found), corner=(0, 0, 0),
                                                           dims=(0, 0, 0), p=p))


def quoted(name):
    return '"%s"' % name if ' ' in name else name


def pasted_names(document, pasted, built, scene=None, donor=None):
    """{the build's actor short name: the prefab's name} of the pieces pastes made (`pasted`: {record actor: prefab
    name}, project_checks.pasted_pieces), each record found in the build at its place and turn, by its mesh where
    several stand there (cover_checks.Built.pieces_of). A built actor two records could have become is left out."""
    import project_checks
    if not pasted:
        return {}
    pieces = project_checks.Pieces(document, scene, donor=donor)
    items = {p['actor']: p for p in pieces.items}
    out, taken = {}, set()
    for r in document.get('added') or []:
        name = pasted.get(r.get('actor'))
        if not name:
            continue
        item = items.get(r.get('actor'))
        for pc in built.pieces_of(r, (lambda item=item: pieces.mesh_of(item)) if item else None):
            if out.get(pc.name, name) != name:
                taken.add(pc.name)
            out[pc.name] = name
    # (a built actor that a record of the map's own also stands on is not the prefab's alone)
    for r in document.get('added') or []:
        if r.get('actor') in pasted or not r.get('location'):
            continue
        for pc in built.pieces_of(r):
            if pc.name in out:
                taken.add(pc.name)
    return {k: v for k, v in out.items() if k not in taken}


def deck_names(names, document, actors=None, tags=None, stage=None, donor=None, scene=None, built=None):
    """--deck's names as check.py reads them, the build's own actor names. A name the project gives an added piece
    becomes the built actor that record became (at its place and turn, by its mesh where several stand there:
    cover_checks.Built.pieces_of): the record's actor short name (as the checks and mapmaker scene name it), its tag
    (`tags`: every piece of that tag) or, on a prefab's test, the prefab's own name of a piece (`stage`: {stage name:
    prefab name}). Any other name is passed as given (the build's own name, as check.py's report shows it). `built`:
    a cover_checks.Built (made from `actors`, (package, [_Actor]), when not given). Gives ([names], {given: [built
    names]})."""
    import project_checks
    records = {}
    for r in document.get('added') or []:
        records.setdefault(game_scene.short(r.get('actor')), []).append(r)
    for actor, tag in (tags or {}).items():
        records.setdefault(tag, []).extend(r for r in document.get('added') or [] if r.get('actor') == actor)
    for stage_name, own in (stage or {}).items():
        records.setdefault(own, []).extend(records.get(stage_name) or [])
    out, said = [], {}
    pieces = None
    for name in names:
        mine = records.get(name) or []
        if not mine:
            out.append(name)
            continue
        if built is None:
            built = built_of(actors)
        if pieces is None:
            pieces = project_checks.Pieces(document, scene, donor=donor)
            items = {p['actor']: p for p in pieces.items}
        got = []
        for r in mine:
            item = items.get(r.get('actor'))
            for pc in built.pieces_of(r, (lambda item=item: pieces.mesh_of(item)) if item else None):
                if pc.name not in got:
                    got.append(pc.name)
        said[name] = got
        out += got or [name]
    return out, said


def run_shapes_check(args):
    ws = workspace.current(args)
    if bool(args.key) == bool(args.prefab):
        raise Stop(USAGE, 'shapes check takes a map\'s key, or --prefab with a prefab\'s name, not both')
    if args.prefab:
        from build_checks import PrefabBuild
        build = PrefabBuild(ws, args.prefab)
        result = Result('shapes check', build.name)
        build.label(result)
        # (check.py finds the test's project and its translation beside the package, in the test's build folder)
        shapes_check(ws, args, result, build.upk, None, build.folder / ('shapes-check-%s' % build.test),
                     'test %s\'s %s' % (build.test, 'quick' if build.manifest.get('quick') else 'full'), build=build)
        return build.finish(result)
    with project_checks.BuiltRun(ws, args.key, getattr(args, 'build_run', None)) as run:
        result = Result('shapes check', args.key)
        run.label(result)
        source = run.run.folder / ((run.run.record.get('project') or {}).get('file') or 'project.json')
        shapes_check(ws, args, result, run.upk, source, run.run.path('shapes-check'),
                     'run %s\'s %s' % (run.run.name, 'quick' if run.manifest.get('quick') else 'full'), run=run)
        # (check.py's report.json beside its pictures; this answer, with what it inspected, is the run's report)
        return run.finish(result, 'shapes', 'shapes-check-report.json')


def shapes_check(ws, args, result, built, source, where, kind, run=None, build=None):
    """check.py on the package `built` (a map's build, read from its copy, with the project `source`; or a prefab
    test's), its pictures and report in `where` unless --shots and --out say otherwise; its findings into `result`.
    Gives the report's file."""
    import check
    found = None
    if args.deck:
        # (the project's names, or the prefab's, for the pieces meant as floors: check.py reads the build's)
        if build is not None:
            stage = {k: v for k, v in (build.names or {}).items()}
            document, tags, scene = build.document, {}, build.scene
        else:
            stage, document, tags, scene = None, run.document, run.tags, run.scene
        found = built_of(built_actors(built))
        args.deck, said = deck_names(args.deck, document, None, tags, stage, project_checks.donor_scenes(ws), scene, found)
        for given, names in said.items():
            if names:
                result.note('deck-names', '--deck %s: the build\'s %s' % (given, ', '.join(names)))
            else:
                result.warn('deck-names', '--deck %s: no built piece stands where that piece is; passed as given' % given)
    shots = Path(args.shots) if args.shots else where
    out = Path(args.out) if args.out else shots
    report_file = out / 'report.json'
    if report_file.exists():
        report_file.unlink()            # (a report left by an earlier check is never read as this one's)
    call(check.main, [built] + ([source] if source else []) + ['--shots', shots, '--out', out] + options(args, CHECK_OPTIONS),
         ws, 'check.py')
    report = read_json(report_file, 'check.py')
    pasted = {}
    if run is not None and run.pasted and report.get('mustBeNone'):
        # (the build's names of the pieces pastes made, so a finding between a pasted prefab's own pieces is told)
        pasted = pasted_names(run.document, run.pasted, found or built_of(built_actors(built)), run.scene,
                              project_checks.donor_scenes(ws))
    report_findings(result, report, pasted)
    result.keep(report_file, 'the shape checks\' report')
    result.keep(out / 'report.md', 'the report as a table')
    result.keep(shots, 'its pictures')
    result.data.update(counts=report.get('counts'), numbers=report.get('numbers'), objections=report.get('objections'),
                       shift=report.get('shift'))
    moved = sum(1 for f in result.findings if f['level'] == 'judge' and f.get('pastedFrom'))
    result.summary = '%s: %d must be none, %d to judge (shape checks on %s build)%s.' % (
        report.get('name'), len(report.get('mustBeNone') or []) - moved, len(report.get('toJudge') or []) + moved, kind,
        '; %d of check.py\'s must-be-none lie wholly between pieces of a pasted prefab and are to judge' % moved if moved else '')
    if result.count('error'):
        result.next = ('each finding names its place and picture: fix the shape (or its record), build again, check again'
                       if build is None else 'each finding names its place (and the prefab\'s own) and picture: fix '
                       'the prefab, mapmaker prefab test %s --quick, check again' % ('"%s"' % args.prefab if ' ' in args.prefab else args.prefab))
    return report_file


# ---- shapes kit, shapes kit-land ---------------------------------------------------------------------------------------

KIT_OPTIONS = (('cache', 'flag'), ('frame', 'value'), ('weld', 'value'), ('near', 'value'), ('reach', 'value'),
               ('least', 'value'), ('detail', 'value'), ('tolerance', 'value'), ('texture', 'flag'))
LAND_OPTIONS = (('step', 'value'), ('no-drawn', 'flag'), ('cache', 'flag'))


def kit_run(args, tool, main, names, drawn):
    ws = workspace.current(args)
    folder = ws.root / 'shapes'
    name = '%s-%s-%s' % (args.what, str(args.map).replace(':', '_').replace('\\', '_').replace('/', '_')[:40], stamp())
    out = Path(args.out) if args.out else folder / (name + '.json')
    out.parent.mkdir(parents=True, exist_ok=True)
    argv = [args.what, args.map] + list(args.more) + options(args, names) + ['--out', out]
    shots = None
    if args.what in drawn:
        shots = Path(args.shots) if getattr(args, 'shots', None) else folder
        argv += ['--shots', shots]
    if out.exists():
        out.unlink()
    before = {p.name for p in shots.glob('*.png')} if shots and shots.is_dir() else set()
    call(main, argv, ws, tool)
    value = read_json(out, tool)
    result = Result('shapes %s' % ('kit' if tool == 'kit.py' else 'kit-land'), '%s %s' % (args.what, args.map))
    result.keep(out, 'what %s %s read' % (tool, args.what))
    pictures = sorted(p for p in shots.glob('*.png') if p.name not in before) if shots and shots.is_dir() else []
    for p in pictures:
        result.keep(p, 'its picture')
    text = json.dumps(value)
    if len(text) <= DATA_AT_MOST:
        result.data['result'] = value
    sizes = ', '.join('%s: %d' % (k, len(v)) for k, v in value.items() if isinstance(v, (list, dict)) and k not in ('piece', 'plane'))
    result.summary = '%s %s %s: %s%s.' % (tool, args.what, args.map, sizes or 'read', '' if len(text) <= DATA_AT_MOST else
                                          ' (too large for the answer: read the file)')
    return result


def run_kit(args):
    import kit
    return kit_run(args, 'kit.py', kit.main, KIT_OPTIONS, DRAWN)


def run_kit_land(args):
    import kit_land
    return kit_run(args, 'kit_land.py', kit_land.main, LAND_OPTIONS, ())


def add_commands(commands):
    commands.group('shapes', 'The shape tools: the shape checks on a build, the game\'s kit and ground read as numbers')
    p = commands.leaf('check', run_shapes_check, 'The shape checks (leaks, seen backs, open edges, play, texture, light, '
                      'belonging) on the newest build', group='shapes', description=(
                          'Run tools/shapes/check.py on the newest build of the map and the project it was built from: '
                          'G1-G8 (geometry), P1-P12 (play), T1-T5 (texture), L1-L4 (light, a full build), F1, F4-F6 '
                          '(belonging). P1 checks roofs per building. P5 lists pieces shared by different buildings '
                          'for review and checks each building for a roof also listed below. '
                          'Its findings that must be none fail the command; those to judge are listed apart; '
                          'a check asked for that could not run is listed as skipped. The pictures and report.json/report.md '
                          'are kept in the run (shapes-check/). A quick build is enough for all but L1-L3. With --prefab, '
                          'the prefab\'s newest ready test build instead (mapmaker prefab test), its places given in the '
                          'prefab\'s own space too, its report kept with the prefab\'s tests. Options are check.py\'s own.'), )
    p.add_argument('key', nargs='?', help='the map\'s key')
    p.add_argument('--prefab', metavar='<name>', help='a prefab\'s newest ready test build instead of a map\'s')
    p.add_argument('--opening', nargs=6, type=float, action='append', default=[], metavar=('X0', 'X1', 'Y0', 'Y1', 'Z0', 'Z1'),
                   help='a meant opening (world units; repeat for each)')
    p.add_argument('--pieces', nargs='+', metavar='<actor>', help='the actors whose pieces are the building\'s own')
    p.add_argument('--directions', type=int, metavar='N', help='G1\'s directions a seed (default: check.py\'s 2000)')
    p.add_argument('--only', nargs='+', metavar='<code>', help='only these checks (G1 ... G8, P1 ... P12, T1 ... T5, L1 ... L4, '
                   'F1, F4, F5, F6)')
    p.add_argument('--deck', nargs='+', metavar='<name>', help='pieces whose tops are meant as floors (P1): the project\'s '
                   'names of added pieces (an actor\'s short name, or a generator\'s tag for every piece of it; with --prefab, '
                   'the prefab\'s own names), each made the build\'s actor at its place, or the build\'s own actor names '
                   'as the report shows them')
    p.add_argument('--bands', metavar='<file>', help='a band catalogue (JSON) for T3')
    p.add_argument('--quick', action='store_true', help='take the build as unbaked (no L1 to L3), whatever it says')
    p.add_argument('--family', metavar='<file>', help='a family\'s numbers (mapmaker shapes kit kit ... JSON) for F1')
    p.add_argument('--like', metavar='<file>', help='a game piece of ground\'s numbers (mapmaker shapes kit-land land ... '
                   'JSON) for F6')
    p.add_argument('--shots', metavar='<folder>', help='the pictures\' folder (default: the run\'s shapes-check/)')
    p.add_argument('--out', metavar='<folder>', help='report.json and report.md\'s folder (default: the pictures\')')
    p.add_argument('--build-run', metavar='<run>', help=project_checks.BUILD_RUN_HELP)

    p = commands.leaf('kit', run_kit, 'The game\'s kit pieces read as shapes (tools/shapes/kit.py)', group='shapes',
                      description=(
                          'Run tools/shapes/kit.py, the line as it takes it:\n'
                          '  section <map> <actor> <plane> [--frame piece|world] [--weld W] [--cache]\n'
                          '  outline <map> <actor> <height> [--frame world|piece] [--weld W] [--cache]\n'
                          '  edges <map> <actor> [--frame world|piece] [--reach 600] [--near 6] [--least 0] [--cache]\n'
                          '  sockets <map> <actor> <actor> ... [--tolerance 2] [--least 24] [--cache]\n'
                          '  density <map> <actor> [--cache]\n'
                          '  kit <map> <building or x0,y0,z0,x1,y1,z1> [--detail 128]\n'
                          '  bands <material> [--texture]\n'
                          'A plane is x=<v>, y=<v>, z=<v> (mid: the box\'s middle) or px,py,pz:nx,ny,nz; <actor> an actor\'s '
                          'short name in the map. The JSON goes to the workspace\'s shapes/ folder (or --out), and what '
                          'kit.py draws (section, outline, edges, kit, bands) beside it (or --shots).'))
    p.add_argument('what', choices=KIT_WHATS, help='what to read')
    p.add_argument('map', help='a map of the install (bands: the material)')
    p.add_argument('more', nargs='*', help='the rest of the line as kit.py takes it (actors, a plane, a height, a box)')
    p.add_argument('--cache', action='store_true', help='read the cache\'s newest export, not the install\'s map')
    p.add_argument('--frame', choices=('piece', 'world'), help='the frame the plane is given in, or the result in')
    p.add_argument('--weld', type=float, help='points closer than this are one (section, outline)')
    p.add_argument('--near', type=float, help='edges: what comes this near closes an edge')
    p.add_argument('--reach', type=float, help='edges: the neighbours read, within this of the piece')
    p.add_argument('--least', type=float, help='edges, sockets: leave out what is shorter than this')
    p.add_argument('--detail', type=float, help='kit: the detail size')
    p.add_argument('--tolerance', type=float, help='sockets: how far two edges may differ and fit')
    p.add_argument('--texture', action='store_true', help='bands: draw on the material\'s texture')
    p.add_argument('--shots', metavar='<folder>', help='the pictures\' folder (default: the workspace\'s shapes/)')
    p.add_argument('--out', metavar='<file>', help='the JSON\'s file (default: one in the workspace\'s shapes/)')

    p = commands.leaf('kit-land', run_kit_land, 'The game\'s ground read as ground (tools/shapes/kit_land.py)', group='shapes',
                      description=(
                          'Run tools/shapes/kit_land.py, the line as it takes it:\n'
                          '  heights <map or built map.upk> <x0> <x1> <y0> <y1> [--step 32] [--no-drawn]\n'
                          '  land <map> <actor> [--cache]\n'
                          'heights: the ground under a box as heights on a grid, against its collision and its drawn '
                          'triangles; land: a piece of the game\'s ground measured (tops, faces, slopes, roughness). The '
                          'JSON goes to the workspace\'s shapes/ folder (or --out).'))
    p.add_argument('what', choices=LAND_WHATS, help='what to read')
    p.add_argument('map', help='a map of the install, or (heights) a built map\'s .upk')
    p.add_argument('more', nargs='*', help='the rest of the line as kit_land.py takes it (a box, an actor)')
    p.add_argument('--step', type=float, help='heights: the grid\'s step (default 32)')
    p.add_argument('--no-drawn', action='store_true', help='heights: rays against collision only')
    p.add_argument('--cache', action='store_true', help='land: the cache\'s newest export, not the install\'s map')
    p.add_argument('--out', metavar='<file>', help='the JSON\'s file (default: one in the workspace\'s shapes/)')
