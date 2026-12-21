"""One report for the saved map and one verified workspace build."""
from argparse import Namespace
import traceback

from command_results import CONFLICT, FAILED, OK, UNAVAILABLE, Result, Stop, progress
from editor_client import EditorError
import build_checks
import cover_checks
import map_ownership
import map_runs
import play_checks_map
import project_checks
import shape_commands
import weight_checks
import workspace


def checked(name, fn, args, result):
    """Keep each check's own result and continue after independent failures."""
    progress('Validating %s' % name)
    try:
        part = fn(args)
    except Stop as stop:
        part = Result(name).stop(stop.status, stop.message, stop.next, stop.code)
    except EditorError as error:
        part = Result(name).stop(CONFLICT if error.conflict else FAILED, str(error), code='editor')
    except Exception as error:
        traceback.print_exc()
        part = Result(name).stop(FAILED, str(error), code='internal')
    data = part.as_dict()
    data['complete'] = part.outcome() == OK and not part.count('skipped') and part.data.get('complete', True)
    result.data['steps'][name] = data
    if part.outcome() != OK and not part.count('error'):
        result.error(name, part.summary or part.outcome(), next=part.next)
    result.merge(part)
    return part


def validate(args):
    ws = workspace.current(args)
    key = args.key
    folder = map_runs.map_of(ws, key)
    pid = folder.record()['id']
    map_ownership.require_no_draft(ws, pid, key)
    doc, data, digest = map_ownership.saved_file(ws, pid)
    saved = map_runs.run_for(folder, doc, data)
    result = Result('validate', key)
    result.revision, result.run = doc['revision'], saved.name
    result.data.update(steps={}, sha256=digest, savedRun=saved.name, gameTested=False)
    options = Namespace(**vars(args), compact=None, paint256=None, only=None, prefab=None, build_run=None, wait=None, opening=[], pieces=None,
                        directions=None, deck=None, bands=None, family=None, like=None, shots=None, out=None)
    compiled = checked('compile', map_runs.run_compile, options, result)
    checked('project', project_checks.run_check_project, options, result)
    steps = [('build', build_checks.run_check_build), ('cover', cover_checks.run_check_cover),
             ('play', play_checks_map.run_check_play), ('size', weight_checks.run_check_size)]
    if args.shapes:
        steps.append(('shapes', shape_commands.run_shapes_check))
    attempt = None
    try:
        if compiled.outcome() != OK:
            raise Stop(compiled.outcome(), 'Compilation did not pass. Build checks need a compiled project.')
        if not args.quick and not args.baked:
            try:
                attempt = project_checks.BuiltRun(ws, key)
            except Stop as stop:
                if args.existing or (stop.status != UNAVAILABLE and stop.code != 'stale-save'):
                    raise
        if attempt is None:
            options.quick = not args.baked
            if map_ownership.saved_file(ws, pid)[2] != digest:
                raise Stop(CONFLICT, 'The save changed before the build.')
            made = checked('make', map_runs.run_build, options, result)
            if made.outcome() != OK:
                raise Stop(made.outcome(), 'No build was available for checking.')
            attempt = project_checks.BuiltRun(ws, key, made.run)
        if attempt.sha256 != digest or attempt.historical:
            raise Stop(CONFLICT, 'The build and the selected save differ.')
        attempt.label(result)
        options.build_run = attempt.run.name
        options.quick = attempt.build.get('mode') == 'quick'
        for name, fn in steps:
            part = checked(name, fn, options, result)
            if part.outcome() == CONFLICT or part.data.get('inspected', {}).get('historical'):
                raise Stop(CONFLICT, 'The project or build changed during validation.')
        stale = attempt.recheck()
        if stale:
            raise Stop(CONFLICT, stale[1])
    except Stop as stop:
        result.status = stop.status
        result.error(stop.code or 'validation', stop.message)
        result.next = stop.next
        for name, _ in steps:
            if name not in result.data['steps']:
                result.skip(name, 'Could not check %s. %s' % (name, stop.message))
    if map_ownership.saved_file(ws, pid)[2] != digest or folder.record()['id'] != pid:
        result.status = CONFLICT
        result.error('save-changed', 'The project changed while validating. Run validation again.')
    return report(result, folder.run(result.run), args.strict)


def report(result, run, strict):
    steps = result.data['steps']
    complete = result.outcome() == OK and all(s['complete'] for s in steps.values())
    result.data['complete'] = complete
    if strict and not complete and result.outcome() == OK:
        result.error('incomplete', 'Strict validation requires all requested checks to run.')
    label = result.data.get('inspected') or {}
    review = ['Confirm the landing, movement and cutaway in the game.', 'Check destruction and mission events.']
    if label.get('mode') != 'baked':
        review.insert(0, 'Check a baked build for lighting before handoff.')
    result.data['remaining'] = review
    lines = ['%s, revision %s, %s build, attempt %s' % (result.target, result.revision, label.get('mode', 'no'),
                                                      label.get('attempt', 'none'))]
    for name, step in steps.items():
        status = 'incomplete' if step['status'] == OK and not step['complete'] else step['status']
        counts = ', '.join('%s %s' % (v, k) for k, v in step['counts'].items() if k != 'note')
        lines.append('%s  %s%s' % (name, status, ' (' + counts + ')' if counts else ''))
    result.summary = '\n'.join(lines + ['Offline checks only. ' + ' '.join(review)])
    result.next = result.next or ('Read the skipped checks and supply the missing inputs.' if result.count('skipped')
                                  else 'Review the findings and pictures before handing over the map.')
    path = run.path('validation.json')
    result.keep(path, 'the validation report')
    run.keep_json(path.name, result.as_dict())
    return result


def add_commands(commands):
    p = commands.leaf('validate', validate, 'Compile and check the saved map, build, cover, play and size in one offline report',
                      description='Check the saved project and its current verified build. Without one, make a quick build. '
                      'Quick and full builds apply lossless compression automatically. '
                      'To choose a different paint limit, run mapmaker build with your flag and validate '
                      'with --existing. Records validation.json with each result, remaining game checks and skipped work. '
                      'No editor write or game launch.')
    p.add_argument('key')
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--existing', action='store_true', help='require a current build and never build')
    mode.add_argument('--quick', action='store_true', help='make a fresh quick build with 512 px paint')
    mode.add_argument('--baked', action='store_true', help='make a fresh baked build with 256 px paint')
    p.add_argument('--intent', help='the rooms and routes file described in check play --help')
    p.add_argument('--shapes', action='store_true', help='include the full shapes check')
    p.add_argument('--strict', action='store_true', help='also fail when a requested check skipped work')
