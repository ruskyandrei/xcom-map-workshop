"""Inspect a workspace surface and apply a change list to a saved prefab.

Map edits already have a conditioned save and retry log in project_edits. For a
prefab the checked import guards the revision, thumbnail and drafts. Keep a
digest of the exact candidate before sending so a lost reply can be recovered.
"""
import copy

import change_lists
from command_results import CONFLICT, FAILED, USAGE, Stop
import map_ownership
import map_runs
import paint_ops
import patch_ops
import project_edits
import project_patch
import project_view
import transfer_decisions
import workspace
import workspace_server


def _prefab_piece(doc, target):
    return paint_ops.resolve(doc['pieces'], target.removeprefix('piece:'))


def _map_surface(ws, key, target, point, result):
    folder = map_runs.map_of(ws, key)
    owner = map_ownership.classify(folder)
    doc, _, digest = map_ownership.saved_file(ws, (owner.record or folder.record())['id'])
    result.data['copy'] = project_edits.copy_record(folder, owner, doc, digest)
    if target == 'starter:ground':
        import starter_paint_ops
        scene, _ = project_edits.scene_or_none(ws, doc)
        return starter_paint_ops.inspect(doc, scene, point)
    entry = project_view.View(doc, None).resolve(target)
    if entry.part != 'added':
        raise ValueError('Paint needs an added ground patch. Use an added:<id> from mapmaker inspect.')
    return paint_ops.inspect(entry.record, point)


@project_patch.answering('paint inspect')
def run_inspect(args, result):
    ws = workspace.current(args)
    try:
        if args.prefab:
            doc, _ = project_patch.workspace_prefab(ws, args.key)
            result.data['copy'] = dict(project=doc['id'], revision=doc['revision'], sha256=change_lists.canonical_digest(doc),
                                       schemaVersion=doc['schemaVersion'], name=doc['name'])
            if not args.target:
                result.revision = doc['revision']
                result.data['targets'] = ['piece:' + p['actor'] for p in doc['pieces']]
                result.summary = 'Prefab targets\n' + '\n'.join(result.data['targets'])
                return
            piece = _prefab_piece(doc, args.target)
            target = 'piece:' + piece['actor']
            row = paint_ops.inspect(piece, args.at)
        else:
            if not args.target:
                raise Stop(USAGE, 'Supply starter:ground or an added:<id> from mapmaker inspect %s.' % args.key)
            target = args.target
            row = _map_surface(ws, args.key, target, args.at, result)
    except patch_ops.PatchError as error:
        raise Stop(project_edits.status_of(error.code), str(error), code=error.code) from None
    except ValueError as error:
        raise Stop(FAILED, str(error), code='bad-paint') from None
    current = result.data['copy']
    result.revision = current['revision']
    result.data.update(target=target, **row)
    counts = row.get('forecast', row['cost'])
    result.summary = '%s top, %s %s. %d stroke(s), %d bytes of paint. %s%d vertices, %d triangles.' % (
        target, row['frame'], row['bounds'], row['cost']['strokes'], row['cost']['paintBytes'],
        'If assigned, ' if row.get('assigned') is False else '', counts['vertices'], counts['triangles'])
    if row.get('assigned') is False:
        result.note('assignment', 'This is the stock ground. Assign the dirt and grass base before painting.')
    else:
        result.note('layers', 'Paint earth, grass or leaves on this surface.')
    if row.get('generatedVersion') != row.get('editVersion'):
        result.note('paint-upgrade', 'Painting this tile-drawn patch will keep its dimensions in free-form ground version 5.')
    if row.get('skipped'):
        result.warn('skipped-blocks', '%d starter block(s) are inactive. See data.skipped for locations and reasons.' % len(row['skipped']))
    if (row.get('sample') or {}).get('skipped'):
        result.warn('skipped-sample', 'The sample is on an inactive starter block.')
    elif 'sample' in row and row.get('assigned') is not False:
        sample = row['sample']
        result.note('sample', 'At %s red is %s and green is %s. Brush weights %s. The shader also uses texture alpha.'
                    % (sample['at'], sample['red'], sample['green'], sample['weights']))
    result.note('copy', 'Project %s, revision %s, SHA-256 %s.' % (current['project'], current['revision'], current['sha256']))
    result.next = ('mapmaker paint apply "%s" <changes.json> --prefab --dry-run' if args.prefab else
                   'mapmaker patch apply %s <changes.json> --dry-run') % args.key


def _candidate(doc, changes, result):
    import prefabs
    from projects import ProjectError
    candidate = copy.deepcopy(doc)
    edits = []
    for i, c in enumerate(changes.changes):
        targets = [c['target']] if 'target' in c else c.get('targets', [])
        if c['op'] != 'paint' or not all(t.startswith('piece:') for t in targets) or 'assign' in c:
            raise Stop(USAGE, 'changes[%d] must be a paint operation on piece:<actor>.' % i, code='usage')
        try:
            pieces = [_prefab_piece(candidate, t) for t in targets]
            for piece, target in zip(pieces, targets):
                if any(piece.get(k) != v for k, v in c.get('was', {}).items()):
                    raise Stop(CONFLICT, '%s changed since inspection.' % target, code='target-changed')
            if 'targets' in c:
                updates = paint_ops.apply_group(pieces, c['stroke'], changes.snap_name)
            else:
                updates = [paint_ops.apply(pieces[0], c['stroke'], changes.snap_name)]
        except ValueError as error:
            raise Stop(FAILED, 'changes[%d] %s. %s' % (i, ', '.join(targets), error), code='bad-paint') from None
        for target, update in zip(targets, updates):
            edits.append(dict(update, target=target, dryRun=result.data['dryRun']))
            if update['upgrade']:
                result.note('paint-upgrade', '%s keeps its dimensions in free-form ground version 5.' % target)
            result.note('paint', '%s top %s. Affected bounds %s, %s stroke(s).' % (
                target, update['op'], update['bounds'], update['cost']['strokes']))
    if candidate != doc:
        candidate['schemaVersion'] = prefabs.SCHEMA_VERSION
    try:
        prefabs.validate(candidate, doc['id'])
    except ProjectError as error:
        raise Stop(FAILED, error.message, code='bad-prefab') from None
    result.data.update(paint=edits, changed=candidate != doc, diff=patch_ops.diff(doc, candidate))
    return candidate


def _content(doc):
    return change_lists.canonical_digest({k: v for k, v in doc.items() if k not in transfer_decisions.SERVER_KEYS})


def _retry(path, doc, changes, result):
    if not path.exists():
        return False
    try:
        record = map_runs.read_json(path)
    except (ValueError, OSError) as error:
        raise Stop(CONFLICT, 'Cannot read the saved operation. %s' % error, code='operation-unreadable') from None
    if not isinstance(record, dict) or record.get('digest') != changes.digest:
        raise Stop(CONFLICT, 'This operation name already belongs to another list.', code='operation-reused')
    if (record.get('state') not in ('pending', 'done') or type(record.get('changed')) is not bool
            or not isinstance(record.get('content'), str)
            or (record['state'] == 'done' and type(record.get('revision')) is not int)):
        raise Stop(CONFLICT, 'The saved operation record is incomplete.', code='operation-unreadable')
    if record.get('state') == 'pending':
        if doc['revision'] == changes.revision:
            return False
        if doc['revision'] != changes.revision + 1 or _content(doc) != record['content']:
            raise Stop(CONFLICT, 'The prefab changed during this save. Inspect the current copy.', code='copy-moved')
        record.update(state='done', revision=doc['revision'])
        if not result.data['dryRun']:
            map_runs.write_json(path, record)
    result.revision = record['revision']
    result.data.update(retried=True, changed=record['changed'])
    result.summary = 'Operation %s already completed at revision %s. Nothing saved again.' % (changes.operation, result.revision)
    return True


@project_patch.answering('paint apply')
def run_apply(args, result):
    ws = workspace.current(args)
    doc, _ = project_patch.workspace_prefab(ws, args.key)
    changes = project_edits.load_changes(args.changes)
    result.revision = doc['revision']
    result.data.update(operation=changes.operation, saved=False, dryRun=args.dry_run, retried=False)
    if changes.project != doc['id'] or changes.revision is None:
        raise Stop(CONFLICT, 'Use the prefab id and copy revision from paint inspect --prefab.', code='other-prefab')
    path = ws.state / 'prefab-edits' / doc['id'] / ('paint-' + changes.operation + '.json')
    if _retry(path, doc, changes, result):
        return
    if changes.revision != doc['revision'] or changes.sha256 != change_lists.canonical_digest(doc):
        raise Stop(CONFLICT, 'The prefab changed since inspection.', code='copy-moved')
    with workspace_server.session(ws) as client:
        _, _, target = project_patch.library_now(client, doc['id'], doc['name'])
        if target['revision'] != doc['revision'] or target['drafts']:
            raise Stop(CONFLICT, 'The prefab changed or has unsaved edits. Check the saved revision.', code='copy-moved')
        candidate = _candidate(doc, changes, result)
        if args.dry_run:
            result.summary = 'Dry run against prefab revision %d. Nothing saved.' % doc['revision']
            return
        record = dict(digest=changes.digest, changed=candidate != doc, content=_content(candidate))
        if candidate != doc:
            map_runs.write_json(path, dict(record, state='pending'))
            revision = project_patch.send_import(client, candidate, target, result)
            saved = client.get('/prefabs/%s/prefab.json' % doc['id'])
            if (saved.get('revision') != revision or revision != doc['revision'] + 1
                    or _content(saved) != record['content']):
                raise Stop(CONFLICT, 'The saved prefab differs from the candidate. Check its latest revision.', code='copy-moved')
            result.revision, result.data['saved'] = revision, True
        map_runs.write_json(path, dict(record, state='done', revision=result.revision))
    result.summary = ('Paint saved on the workspace prefab at revision %d.' % result.revision
                      if result.data['saved'] else 'No change to the workspace prefab.')


def add_commands(commands):
    commands.group('paint', 'Inspect native ground strokes and edit workspace prefabs')
    p = commands.leaf('inspect', run_inspect, 'Inspect a ground piece or New map starter ground and sample a point',
                      group='paint', description='Show the bounds, layers, protected channels, cost and saved controls. '
                      'Use mapmaker patch apply to edit a workspace map. Use paint apply --prefab for a workspace prefab.')
    p.add_argument('key', help='workspace map key, or exact workspace prefab name or id with --prefab')
    p.add_argument('target', nargs='?', help='starter:ground or added:<id> on a map, piece:<actor> in a prefab. Omit to list prefab targets.')
    p.add_argument('--at', type=float, nargs=2, metavar=('X', 'Y'),
                   help='world XY for starter ground, otherwise local XY with X by distance uphill on ramps')
    p.add_argument('--prefab', action='store_true', help='read the saved workspace prefab')
    p = commands.leaf('apply', run_apply, 'Apply a paint list to a saved workspace prefab', group='paint',
                      description='Use a mapmaker-changes v1 list as in mapmaker patch apply --help. Only paint operations '
                      'are allowed. Use the project, SHA-256 and revision from paint inspect --prefab, with piece:<actor> '
                      'targets. A new operation name starts a new edit. Reuse it only to retry the identical request.\n'
                      'Use a change {"op":"paint","target":"piece:<actor>","stroke":{...}}. For joined pieces '
                      'replace target with targets [piece:<first>, piece:<second>] in the first local frame. Example stroke '
                      + change_lists.STROKE_HELP)
    p.add_argument('key', help='exact workspace prefab name or id')
    p.add_argument('changes', help='JSON change list')
    p.add_argument('--prefab', action='store_true', required=True, help='edit the workspace prefab')
    p.add_argument('--dry-run', action='store_true', help='report the candidate without writing or consuming the operation')
