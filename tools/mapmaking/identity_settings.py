"""The map identity command and the shared identity readout for mapmaker.

The planner in the editor owns every game-record rule. Read-only previews read the workspace's
saved bytes and game inputs directly. A save uses the same ownership, revision, draft and
interruption checks as the other settings commands.
"""
import subprocess

import paths
paths.use('viewer', 'editor')
import map_sources  # noqa: E402
import projects  # noqa: E402
import settings  # noqa: E402

from command_results import CONFLICT, FAILED, UNAVAILABLE, USAGE, Result, Stop
from editor_client import EditorError
import map_ownership
import map_runs
import workspace
import workspace_server

COMMAND = 'settings identity'
FIELDS = ('mapIdentity',)


def preview(ws, doc):
    """The same record preview as the page. No server, file creation or source regeneration."""
    import map_identity
    game, why = settings.game_install(ws.settings())
    source = doc.get('source') or {}
    name = source.get('map')
    output = (doc.get('output') or {}).get('shipAs')
    blank = 'blankBase' in doc
    identity = doc.get('mapIdentity')
    problem = map_identity.problem(identity, blank=blank)
    if not problem and not game:
        problem = why
    if not problem and (not name or not output):
        problem = 'The project needs a source map and an allocated output name.'
    if not problem:
        if blank:
            import new_map
            try:
                new_map.requirements(game, ws.imported, ws.cache, doc['blankBase'], source)
                records = [new_map.record(game, doc['blankBase'])]
            except projects.ProjectError as error:
                problem = error.message
        else:
            records = map_sources.records_of(game, ws.imported, name)
    if problem:
        return dict(ok=False, mode='independent' if identity else 'variant', source=name, output=output,
                    family=None, rows=[], errors=[problem], warnings=[])
    return dict(map_identity.preview(records, output, identity, doc.get('missions'),
                                     lwr=settings.game_kind(game) == 'lwr', blank=blank, game=game),
                source=name, provisional=False)


def transfer_preview(ws, client, sent, result):
    """Re-evaluate the offered output on both sides. The receipt binds the reviewed records and blockers."""
    import blank_maps
    local = preview(ws, sent)
    draft = {k: sent[k] for k in ('source', 'output', 'mapIdentity', 'missions', 'blankBase') if k in sent}
    try:
        if 'blankBase' in sent:
            check = client.post(blank_maps.ROUTE, dict(preview=True, blankBase=sent['blankBase'], source=sent['source']))
            result.data['blankRequirements'] = check['requirements']
            result.note('blank-base', 'The editor will prepare the same starter from its game files if needed.')
        remote = client.post('/projects/map-identity', dict(document=draft))
    except EditorError as error:
        raise Stop(UNAVAILABLE, 'The receiving editor cannot check this project. %s' % error.message,
                   code='identity-unavailable', next='Check the editor version and matching game files before retrying.')
    if remote != local:
        raise Stop(CONFLICT, 'The receiving editor resolved different mission records. Check both sources before sending.',
                   code='identity-mismatch', local=local, editor=remote)
    result.data['identity'] = remote
    for row in remote['rows']:
        result.note('mission-identity', '%s (%s)' % (row['display'], row['family']), row['id'])
    for text in remote['errors'] + remote['warnings']:
        result.warn('identity-review', text)
    return remote


def show(result, ws, doc, strict=False):
    plan = preview(ws, doc)
    result.data.update(identity=plan, mapIdentity=doc.get('mapIdentity'))
    if 'blankBase' in doc:
        result.data['blankBase'] = doc['blankBase']
    result.note('map-identity', '%s on %s, output %s, family %s.' % (
        plan['mode'].capitalize(), plan['source'], plan['output'] or 'unallocated', plan.get('family') or 'see records'))
    for row in plan.get('rows') or []:
        result.note('mission-identity', '%s (%s)' % (row.get('display') or row.get('label'), row.get('family')), row['id'])
    for text in plan.get('warnings') or []:
        result.warn('identity-warning', text)
    for text in plan.get('errors') or []:
        (result.error if strict else result.warn)('identity-blocked', text)
    return plan


def requested(args, current):
    import map_identity
    if args.variant:
        if any(v is not None for v in (args.title, args.borrow_picture, args.include_minimods)):
            raise Stop(USAGE, 'Title, picture and MiniMods options apply only with --independent.', code='identity-options')
        value = None
    else:
        value = dict(current.get('mapIdentity') or {}, mode='independent')
        for field, choice in [('title', args.title), ('borrowPicture', args.borrow_picture),
                              ('includeMiniMods', args.include_minimods)]:
            if choice is None:
                continue
            if choice:
                value[field] = choice
            else:
                value.pop(field, None)
    problem = map_identity.problem(value, blank='blankBase' in current)
    if problem:
        raise Stop(USAGE, problem, code='invalid-identity', mapIdentity=value,
                   next='mapmaker settings show %s' % args.key)
    return value


def repeat(args):
    words = ['mapmaker', 'settings', 'identity', args.key, '--variant' if args.variant else '--independent']
    if args.title is not None:
        words += ['--title', args.title] if args.title else ['--clear-title']
    for flag, value in [('borrow-picture', args.borrow_picture), ('include-minimods', args.include_minimods)]:
        if value is not None:
            words.append(('--' if value else '--no-') + flag)
    return subprocess.list2cmdline(words)


def run_identity(args):
    import map_settings
    ws = workspace.current(args)
    folder = map_runs.MapFolder(ws, args.key)
    owner = map_settings.owner_of(folder, COMMAND)
    before = map_settings.Saved(ws, folder, owner)
    doc = before.document
    value = requested(args, doc)
    proposed = {k: v for k, v in doc.items() if k not in map_settings.SERVER_KEYS + FIELDS}
    if value is not None:
        proposed['mapIdentity'] = value
    result = Result(COMMAND, args.key)
    result.revision = doc['revision']
    result.data.update(preview=args.preview, previous=doc.get('mapIdentity'), owner=owner.kind)
    plan = show(result, ws, proposed, strict=args.preview)
    if not plan['ok']:
        result.data['code'] = 'identity-blocked'
        result.next = 'Check the selected missions and source records with mapmaker settings show %s.' % args.key
    if args.preview:
        result.summary = 'Preview of saved revision %s. No files changed.' % doc['revision']
        return result
    if (doc.get('schemaVersion') != projects.SCHEMA_VERSION or
            (owner.kind == map_ownership.GENERATOR and owner.base.get('schemaVersion') != projects.SCHEMA_VERSION)):
        raise Stop(UNAVAILABLE, 'Upgrade this working copy before changing its identity.', code='older-schema',
                   next='mapmaker upgrade %s' % args.key)
    map_ownership.require_no_draft(ws, doc['id'], args.key)
    again = repeat(args)
    after = None
    if value != doc.get('mapIdentity'):
        with workspace_server.session(ws) as client:
            try:
                saved = client.save_project(doc['id'], proposed, doc['revision'], require=dict(drafts='none'))
            except EditorError as error:
                if error.conflict:
                    raise Stop(CONFLICT, 'The project changed or has unsaved edits. Check it before retrying.',
                               code='project-moved', next='mapmaker settings show %s' % args.key)
                raise
        after = map_settings.Saved(ws, folder, owner)
        if after.document.get('revision') != saved.get('revision') or after.document.get('mapIdentity') != value:
            raise Stop(FAILED, 'The saved identity or revision could not be confirmed.', code='not-as-saved',
                       next='mapmaker settings show %s' % args.key)
    map_settings.finish(folder, owner, COMMAND, FIELDS, before, after, result, again)
    result.summary = ('Saved the %s identity in this workspace.' % plan['mode'] if after else
                      'The saved project already has this identity. No new revision.')
    result.next = result.next or 'mapmaker compile %s' % args.key
    return result


def add_command(commands):
    p = commands.leaf('identity', run_identity, 'Preview or set the mission names and map family', group='settings',
                      description='Keep this source and all saved edits. Independent uses its own game family for '
                      'Additional installs. A blank map requires Independent. Omitted options keep their values. '
                      'Changes stay in the workspace. For generator maps the setting also survives generation.')
    p.add_argument('key', help='workspace map key')
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--variant', action='store_true', help='restore the original mission naming rules')
    mode.add_argument('--independent', action='store_true', help='give the map its own game family')
    title = p.add_mutually_exclusive_group()
    title.add_argument('--title', help='optional mission title')
    title.add_argument('--clear-title', action='store_const', const='', dest='title', help='use just the mission labels')
    for flag, help_text in [('borrow-picture', 'allow the source map picture when the project has none'),
                            ('include-minimods', 'include matching MiniMods rules in the build notes')]:
        pair = p.add_mutually_exclusive_group()
        pair.add_argument('--' + flag, action='store_true', default=None, help=help_text)
        pair.add_argument('--no-' + flag, action='store_false', dest=flag.replace('-', '_'), default=None,
                          help='turn this option off')
    p.add_argument('--preview', action='store_true', help='show the proposed game records without writing anything')
