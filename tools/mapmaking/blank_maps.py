"""Create and restore New map projects in a private mapmaker workspace.

Only the local editor builds the derived stage. The agent stores the same saved project as
the page and keeps base.json alongside it for generators. The recipe travels with the
document. Its UPK and export can be regenerated from the specified game files.
"""
import argparse
import uuid

import paths
paths.use('viewer')
import outputnames  # noqa: E402
import projects  # noqa: E402
import settings  # noqa: E402

from command_results import CONFLICT, FAILED, UNAVAILABLE, USAGE, Result, Stop
from editor_client import EditorError
import map_ownership
import map_runs
import workspace
import workspace_server

ROUTE = '/projects/new-map'


def source_check(ws, request):
    """Use the server's planner without starting a server or writing a cache or log."""
    import new_map
    game, why = settings.game_install(ws.settings())
    if not game:
        raise Stop(UNAVAILABLE, why, code='no-game')
    store = projects.ProjectStore(ws.projects)
    store.names = outputnames.Service(store, ws.builds, lambda: [(game, 'the game install')], imported=ws.imported)
    try:
        return new_map.preview(game, ws.imported, ws.cache, store, request)
    except projects.ProjectError as error:
        extra = dict(error.extra)
        code = extra.pop('code', 'blank-unavailable')
        raise Stop(CONFLICT if error.status == 409 else USAGE if error.status in (400, 422) else UNAVAILABLE,
                   error.message, code=code, **extra)


def starter_notes(result, plan):
    if plan.get('note'):
        result.note('blank-status', plan['note'])
    for warning in plan.get('warnings', []):
        result.warn('blank-grid', warning)


def note_ground(result, document, scene=None):
    """Discover an editable starter patch or an older LWR starter's original field."""
    import new_map_ground
    if patch := new_map_ground.find(document):
        target = 'added:%s' % patch['id']
        result.data['starterGround'] = dict(target=target, actor=patch['actor'])
        result.note('starter-ground', 'Edit the starter patch as ordinary ground. Inspect its local XY with '
                    'mapmaker paint inspect %s %s.' % (result.target, target))
    elif scene is not None and document['blankBase']['game'] == 'lwr':
        import starter_surface
        try:
            if not starter_surface.layout(document, scene.s)['blocks']:
                return
        except ValueError:
            return
        result.data['starterGround'] = dict(target='starter:ground', assigned='starterSurface' in document)
        result.note('starter-ground', 'Inspect the original starter ground in world XY with '
                    'mapmaker paint inspect %s starter:ground.' % result.target)


def run_blank(args):
    ws = workspace.current(args)
    key = args.key or ''.join(c for c in args.name.lower().replace(' ', '-') if (c.isascii() and c.isalnum()) or c in '-_')[:40]
    folder = map_runs.MapFolder(ws, key)
    request = dict(name=args.name, grid=args.size, ground=args.ground, mission=args.mission)
    if args.title is not None:
        request['title'] = args.title
    journal = folder.folder / 'blank.json'
    if folder.exists() or (folder.folder.exists() and not journal.is_file()):
        raise Stop(CONFLICT, 'This workspace key is taken. Choose another key.', code='key-taken')
    result = Result('blank', folder.key)
    if journal.is_file():
        pending = map_runs.read_json(journal)
        if pending['request'] != request or args.preview:
            raise Stop(CONFLICT, 'An interrupted New map owns this key. Repeat its original command or use a fresh key.',
                       code='blank-pending', request=pending['request'])
        # An interrupted command may have recorded an older editor's status text.
        import new_map
        plan = pending['plan']
        plan['note'] = new_map.NOTE
    else:
        plan = source_check(ws, request)
        if args.preview:
            result.data.update(plan, preview=True)
            result.summary = 'Would start %s on a %s grid as %s. No files changed.' % (
                plan['name'], ' x '.join(map(str, plan['grid'])), plan['output']['shipAs'])
            starter_notes(result, plan)
            return result
        pending = dict(request=request, plan=plan, id=str(uuid.uuid4()))
        try:
            folder.folder.mkdir(parents=True, exist_ok=False)
        except FileExistsError:
            raise Stop(CONFLICT, 'Another command took this workspace key.', code='key-taken')
        map_runs.write_json(journal, pending)
    saved = create_or_resume(folder, pending)
    source = saved['source']
    if folder.base_file.exists() and folder.base() != saved:
        raise Stop(CONFLICT, 'The starter document was edited. Inspect it before continuing.', code='blank-changed')
    try:
        map_runs.write_json(folder.base_file, saved)
        folder.write_record(id=saved['id'], name=saved['name'], map=source['map'], sha256=source['sha256'], output=saved['output'])
    except OSError as error:
        raise Stop(FAILED, 'The starter was saved, but its workspace record was interrupted (%s).' % error,
                   code='blank-pending', next='Repeat the original blank command with the same key.')
    try:
        journal.unlink(missing_ok=True)
    except OSError:
        result.warn('blank-receipt', 'The completed workspace record prevents further retries. Its temporary receipt remains.')
    result.data.update(plan, id=saved['id'], source=source, output=saved['output'], preview=False, folder=str(folder.folder))
    result.revision = saved['revision']
    result.keep(folder.base_file, 'starter layout for generation')
    result.summary = 'Created %s in this workspace with an independent Abduction record.' % saved['name']
    starter_notes(result, plan)
    note_ground(result, saved)
    result.next = 'mapmaker settings show %s, then mapmaker inspect %s' % (key, key)
    return result


def create_or_resume(folder, pending):
    """A lost reply may still have created a project. Never bind another or an edited one."""
    pid, plan = pending['id'], pending['plan']
    with workspace_server.session(folder.ws, timeout=600) as client:
        saved = client.project_or_none(pid)
        resuming = saved is not None
        if saved is None:
            try:
                made = client.post(ROUTE, dict(pending['request'], id=pid, preview=False,
                                               expectedOutput=plan['output']['shipAs']))
            except EditorError as error:
                raise Stop(UNAVAILABLE if error.unanswered else CONFLICT if error.conflict else FAILED, error.message,
                           code='blank-pending', next='Repeat the same blank command to resume this key.')
            if made.get('id') != pid:
                raise Stop(CONFLICT, 'The editor returned a different project ID. Check the workspace.', code='blank-changed')
            plan['requirements'] = made['requirements']
            saved = client.project(pid)
        if (saved['id'] != pid or saved['revision'] != 1 or saved['name'] != plan['name'] or
                saved['source']['map'] != plan['map'] or saved.get('blankBase') != plan['blankBase'] or
                saved.get('mapIdentity') != plan['mapIdentity'] or saved['output'] != plan['output']):
            raise Stop(CONFLICT, 'The saved project differs from the requested starter. Inspect it before continuing.',
                       code='blank-changed')
        map_ownership.require_no_draft(folder.ws, pid, folder.key)
        if resuming:
            plan['requirements'] = client.post(ROUTE, dict(restore=pid))['requirements']
    if saved['source']['sha256'] != plan['requirements']['sha256'] or not plan['requirements']['ready']:
        raise Stop(CONFLICT, 'The prepared map differs from the project source.', code='blank-changed')
    return saved


def restore(ws, client, key, result):
    """Prepare the exact starting package and export for a fetched or cold project."""
    folder = map_runs.map_of(ws, key)
    doc, _, _ = map_ownership.saved_file(ws, folder.record()['id'])
    if 'blankBase' not in doc:
        raise Stop(USAGE, 'This is an ordinary map. Prepare its source by map ID.', code='not-blank')
    try:
        restored = client.post(ROUTE, dict(restore=doc['id']), timeout=600)
    except EditorError as error:
        body = error.body if isinstance(error.body, dict) else {}
        if error.conflict and body.get('code') == 'blank-digest':
            raise Stop(CONFLICT, error.message, code='blank-digest', found=body.get('found'),
                       expected=doc['source']['sha256'], next='Keep the project unchanged. Restore the original '
                       'local starter package and its matching map.json from this installation.') from None
        raise
    if restored['source']['sha256'] != doc['source']['sha256'] or restored['map'] != doc['source']['map']:
        raise Stop(CONFLICT, 'The restored starting package does not match this project.', code='blank-changed')
    result.data.update(key=key, source=restored['source'], requirements=restored['requirements'], blankBase=doc['blankBase'])
    if report := restored.get('starterBuild'):
        result.data['starterBuild'] = report
        if report['method'].startswith('legacy-'):
            result.note('blank-historical', 'Earlier build settings reproduced the exact saved starter. '
                        'Quick and baked builds of the playable map still use current settings.')
    result.note('blank-prepared', 'Prepared the matching New map package and export.', restored['map'])


def add_command(commands):
    p = commands.leaf('blank', run_blank, 'Start an independent Abduction map with a flat floor',
                      description='Create an independent Abduction map from the installed game in this workspace only. '
                      'The editor generates mission names automatically. For LWR loadout text see settings identity --help. '
                      'The flat layout includes one editable landing zone with six soldier starts. '
                      'New maps use the Bar map\'s blue fog of war. Check lighting and fog with settings show. '
                      'The floor is an editable patch. Use mapmaker paint inspect <key> added:starter-ground '
                      'to find its local paint bounds. To lay your own floor, delete this patch first. '
                      'Choose Skyranger or Rope in Landing zones. Change missions and resize the grid later '
                      'in the editor or set missions and stage in a generator. '
                      'Use an unused key. The saved starter is kept for generation. Repeat the same command '
                      'after an interruption. Use new <map> instead to start from an existing layout.')
    p.add_argument('name', help='project name')
    p.add_argument('--key', help='new workspace key, otherwise derived from the project name')
    # Older scripts and interrupted creation receipts can still supply the original name.
    p.add_argument('--title', help=argparse.SUPPRESS)
    p.add_argument('--size', type=int, nargs=3, default=[54, 54, 12], metavar=('WIDTH', 'DEPTH', 'LEVELS'),
                   help='5 to 256 tiles per side, at least one side 8 or more, and 3 to 30 levels '
                        '(default 54 54 12). Startup memory warning at 21 levels or 144,480 cells '
                        '(width × depth × levels). LWR can crash before turn one. Leave roof clearance '
                        'when removing levels and play a Quick Build.')
    p.add_argument('--ground', default='flat', choices=['flat'])
    p.add_argument('--mission', default='Abduction', choices=['Abduction'], help='initial mission before editing')
    p.add_argument('--preview', action='store_true', help='check local inputs and names without writing any files')
