"""List a base level's script cues. Preview and audit translations in a saved map."""
import hashlib
from pathlib import Path

from command_results import Result, Stop, UNAVAILABLE, CONFLICT
import map_runs
import paths
import workspace


def source_file(ws, source):
    """Use only the matching original at the workspace install."""
    import settings
    game, why = settings.game_install(ws.settings())
    if game is None:
        raise Stop(UNAVAILABLE, 'No workspace game. %s' % why)
    name = source['map'] + '.upk'
    if name != Path(name).name or any(c in name for c in '\\/:'):
        raise ValueError('Invalid base package name.')
    path = settings.game_cooked(game) / name
    with path.open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != source['sha256']:
            raise Stop(CONFLICT, 'The workspace game has a different original for %s.' % name, code='cue-source')
    return path


def describe(result, ws, doc, built=None):
    paths.use('upk', 'bake')
    import base_cues
    from package import Package
    source = doc['source']
    cues, unread = base_cues.inventory(Package(source_file(ws, source)), source['sha256'])
    result.data.update(cues=list(cues.values()), source=source, revision=doc.get('revision'))
    if unread:
        result.error('cue-links', 'Could not read all original Kismet references.', unread=unread)
    cleared = doc.get('cleared')
    if cleared is True or (isinstance(cleared, dict) and 'triggers' in cleared) or doc.get('blankBase'):
        result.warn('cue-clear', 'This project does not retain the original triggers. Keep them before moving cues.')
    moves = [base_cues.wish(r, source) for r in doc.get('overrides') or [] if 'cue' in r]
    target = base_cues.expect(moves, cues)
    result.data['destinations'] = list(target.values())
    if built is not None:
        read = base_cues.check(Package(built), target, source['sha256'])
        result.data['verified'] = list(read.values())
    for name, row in cues.items():
        where = list(row['location'])
        to = ' to %s' % target[name]['location'] if name in target else ''
        problem = ' (%s)' % ', '.join(row['blocked']) if row['blocked'] else ''
        result.note('cue', '%s at %s%s, %d direct links%s' % (name, where, to, len(row['references']), problem))
    result.summary = '%d original cues, %d translations %s.' % (len(cues), len(target),
                                                              'read back' if built else 'previewed')


def inspect(result, ws, doc, built=None):
    try:
        describe(result, ws, doc, built)
    except (OSError, ValueError, KeyError, TypeError) as error:
        result.error('cue-read', 'Cannot check the base script cues (%s).' % error)
    return result


def run_cues(args):
    ws = workspace.current(args)
    result = Result('cues', args.key)
    if args.built:
        from project_checks import BuiltRun
        with BuiltRun(ws, args.key) as run:
            run.label(result)
            inspect(result, ws, run.document, run.upk)
            return run.finish(result, 'cues', 'cues-report.json')
    folder = map_runs.map_of(ws, args.key)
    identity = folder.record()['id']
    saved = map_runs.current_save(ws, identity)
    inspect(result, ws, saved[0] if saved else folder.base())
    if saved != map_runs.current_save(ws, identity):
        raise Stop(CONFLICT, 'The saved project changed while reading the cues. Ask again.', code='stale-save')
    return result


def add_commands(commands):
    p = commands.leaf('cues', run_cues, 'List the base script triggers, sight and focus points and preview their moves',
                      description='List the persistent level’s TriggerVolume, XComSquadVisiblePoint and PointInSpace '
                      'actors from the matching original game package. With --json, data.cues gives each original pose, '
                      'world brush bounds and direct script references. Pass an original row to d.move_cue in a generator '
                      '(mapmaker api move_cue). Preview all saved translations in data.destinations. Retain triggers and '
                      'move linked scenery separately. Check activation, damage and save/load in a battle.')
    p.add_argument('key', help='the workspace map key')
    p.add_argument('--built', action='store_true', help='verify translated cues in the latest current build and keep its readback')
