"""Align to Floor or Ceiling on a saved map or prefab in the workspace.

The headless editor chooses the whole selection and measures the contact. Undo it in the page before the
browser can keep a draft. Only the vertical shift is carried to the saved records, so a change of view or a
round trip through the page's older record formats cannot change anything else.
"""
import copy
import math

from change_ops import tidy
from command_results import CONFLICT, FAILED, USAGE, Stop
from page_runner import PageSession
import patch_ops
import project_patch
import project_view
import transfer_decisions
import workspace
import workspace_server


DROP = """
const [id, revision, pieces, target] = arg;
const doc = viewer.builderMode ? viewer.builderDocument() : viewer.project();
if (doc?.id !== id || doc.revision !== revision) return {conflict: true};
const short = name => name.split('.').at(-1);
const describe = ({source: s, volume}) => {
  if (volume) return {name: 'building:' + volume.building, building: volume.building};
  if (s.added) return {name: short(s.actor), added: s.actor};
  const name = s.layer === 'base' ? 'base:' + short(s.actor) : s.layer + ':' + s.sourcePackage + ':' + short(s.actor);
  return {name, target: {actor: s.actor, package: s.sourcePackage, level: s.layer}, location: s.location, rotation: s.rotation};
};
const roots = [...viewer.roots.values()].filter(r => !r.userData.deleted);
const made = roots.filter(({userData: {source}}) => ['fracWall', 'fracSlab', 'ground'].includes(source.added?.generated?.kind));
// (a placed model's mesh, its asset's geometry, is waited on through the page's hook for it, where the page has one)
const modelReady = typeof viewer.modelMeshReady === 'function' ? viewer.modelMeshReady : null;
const models = roots.filter(({userData: {source}}) => source.added?.generated?.kind === 'model');
const waited = modelReady ? models : [];
const deadline = Date.now() + 60000;
while (made.some(r => !viewer.wallMeshReady(r.userData.source.id)) || waited.some(r => !modelReady(r.userData.source.id))) {
  if (Date.now() > deadline) return {refused: 'A made mesh did not load. Check the project sources and try again.'};
  await new Promise(resolve => setTimeout(resolve, 100));
}
const ids = [];
for (const wanted of pieces) {
  const matches = roots.filter(({userData: u}) => describe(u).name === wanted ||
    (u.source.added && (u.source.actor === wanted || 'added:' + u.source.added.entity === wanted)));
  if (!matches.length) return {refused: wanted + ' is missing from the open scene. Check the actor name and its sources.'};
  if (new Set(matches.map(r => r.userData.source.actor)).size > 1)
    return {refused: 'More than one piece matches ' + wanted + '. Use a full actor name or an added id.'};
  const s = matches[0].userData.source;
  if (s.environment || s.hidden || s.layer === 'stream')
    return {refused: wanted + ' is a helper, environment or streamed piece. Select an editable piece.'};
  ids.push(matches[0].userData.source.id);
}
viewer.gizmo.setSelection(ids);
const group = viewer.gizmo.selection();
if (!ids.every(id => group.some(r => r.userData.source.id === id)))
  return {refused: 'The editor cannot move every named piece. Check for fixed pieces.'};
const members = [...new Map(group.map(r => {
  const m = describe(r.userData);
  return [m.target ? JSON.stringify(m.target) : m.added ?? 'building:' + m.building, m];
})).values()];
const drop = viewer.dropToSurface(target);
if (drop.moved) viewer.gizmo.undo();
return {...drop, members, unwaitedModels: modelReady ? 0 : models.length};
"""


def shifted(document, members, dz, prefab):
    """The selected actors and whole buildings, as named by the gizmo. An original needs a pose override
    on its first move. Keep existing overrides and all other authored values exactly."""
    # A prefab can carry a piece whose source could not be loaded. Such a piece has no root
    # for the gizmo to select. Never move just the visible half of a saved locked group.
    view = project_view.View(document)
    picked = {patch_ops.member_key(m.get('target', m)) for m in members}
    for gid, group in view.groups.items():
        if group.get('locked') is False:
            continue
        leaves = {patch_ops.member_key(m) for m in view.leaves(gid)}
        if picked & leaves and leaves - picked:
            raise Stop(FAILED, 'The editor could not select all of locked group %s. Check its missing sources.' % gid,
                       code='incomplete-group')
    doc = copy.deepcopy(document)
    added = {a['actor']: a for a in doc['pieces' if prefab else 'added']}
    overrides = {patch_ops.target_key(o['target']): o for o in doc.get('overrides', [])}
    buildings = {b['id']: b for b in doc.get('buildings', [])}
    for m in members:
        if 'building' in m and m['building'] in buildings:
            for floor in buildings[m['building']]['floors']:
                for box in floor['boxes']:
                    for k in (2, 5):
                        box[k] = round(box[k] + dz, 3)  # project.js tidyBox
            continue
        record = added.get(m.get('added'))
        if 'target' in m and not prefab:
            record = overrides.get(patch_ops.target_key(m['target']))
            if record is None:
                record = dict(target=m['target'])
                doc['overrides'].append(record)
            if 'location' not in record:
                record.update(location=list(m['location']), rotation=m['rotation'])
        if not record or record.get('deleted') or not record.get('location'):
            raise Stop(FAILED, 'Cannot move %s in this document. Check the group before aligning it.' % m['name'])
        z = record['location'][2]
        record['location'][2] = tidy(z, z + dz)
    return doc


def measure(client, args, result, doc):
    """One fresh page, using its ordinary linked selection and Align to menu."""
    result.revision = doc['revision']
    target = 'ceiling' if args.ceiling else 'floor'
    with PageSession(client) as page:
        if args.prefab:
            page.open(None, prefab=doc['id'])
        else:
            page.open(doc['source']['map'], project=doc['id'])
        drop = page.run(DROP, [doc['id'], doc['revision'], args.pieces, target])
    if drop.get('conflict'):
        raise Stop(CONFLICT, 'The saved revision changed before the editor opened it. Check it again.', code='moved')
    if drop.get('refused'):
        raise Stop(FAILED, drop['refused'], code='selection')
    # Older pages ignore the argument and measure a floor even for an upward request.
    if drop.get('target', 'floor') != target:
        raise Stop(FAILED, 'The editor did not measure the requested surface. Update the workspace editor and retry.',
                   code='surface-target')
    members, distance = drop['members'], drop['distance']
    names = [m['name'] for m in members]
    result.data.update(selection=names, target=target, distance=distance, dryRun=args.dry_run, saved=False,
                       offPose=drop.get('offPose', False))
    result.note('selection', 'Selection with linked pieces and locked groups included: ' + ', '.join(names))
    if drop.get('unwaitedModels'):
        result.note('models-not-waited', '%d placed model(s) are in the scene, and this editor\'s page gives no hook that says '
                    'when a model\'s mesh has loaded. Only loaded meshes were measured. Check the result in the '
                    'view before building' % drop['unwaitedModels'])
    if not drop['moved']:
        result.summary = drop['message']
        return doc
    if not members or not math.isfinite(distance) or distance <= 0:
        raise Stop(FAILED, 'The editor did not return a valid distance.')
    result.note('distance', '%s %.10g game units.' % ('Up' if args.ceiling else 'Down', distance))
    if result.data['offPose']:
        result.warn('off-pose', 'The move takes a piece off its game pose. Check its tiles before building.')
    candidate = shifted(doc, members, distance if args.ceiling else -distance, args.prefab)
    if candidate == doc:
        result.summary = 'The remaining gap is below the saved position precision. Nothing was saved.'
        return doc
    if args.dry_run:
        result.summary = 'Would %s the selection by %.10g game units. Nothing was saved.' % (
            'raise' if args.ceiling else 'lower', distance)
        return doc
    return candidate


def drop_prefab(client, args, result, doc):
    pid = doc['id']
    result.revision = doc['revision']
    _, _, target = project_patch.library_now(client, pid, doc['name'])
    if target['revision'] != doc['revision'] or target['drafts']:
        raise Stop(CONFLICT, 'The prefab changed or has unsaved edits. Check its saved revision before aligning.')
    candidate = measure(client, args, result, doc)
    if candidate is doc:
        return
    revision = project_patch.send_import(client, candidate, target, result)
    saved = client.get('/prefabs/%s/prefab.json' % pid)
    if saved.get('revision') != revision or not transfer_decisions.same_prefab(candidate, saved):
        raise Stop(CONFLICT, 'The saved prefab differs from the requested move. Check the latest revision.')
    result.revision, result.data['saved'] = revision, True
    result.summary = 'Saved the move in the workspace prefab at revision %s.' % revision


@project_patch.answering('drop')
def run_drop(args, result):
    ws = workspace.current(args)
    if args.prefab:
        doc, _ = project_patch.workspace_prefab(ws, args.key)
        if not args.pieces:
            result.revision = doc['revision']
            result.data['pieces'] = [p['actor'] for p in doc['pieces']]
            result.summary = 'Prefab actors (give one or more to move them together)\n' + '\n'.join(result.data['pieces'])
            return
    elif not args.pieces:
        raise Stop(USAGE, 'Name one or more pieces from mapmaker inspect %s.' % args.key)
    with workspace_server.session(ws) as client:
        if args.prefab:
            return drop_prefab(client, args, result, doc)

        project_patch.run_patch(args, result, lambda d: patch_ops.Outcome(measure(client, args, result, d)))
        result.data['saved'] = bool(result.run)


def add_commands(commands):
    p = commands.leaf('drop', run_drop, 'Align map or prefab pieces to the floor or ceiling',
                      description='Run Align to > Floor (End) or Align to > Ceiling (--ceiling) in the headless workspace editor.\n'
                      'Move the selection as one, including linked pieces and locked groups, without turning or snapping.\n'
                      'Stop at the first visible mesh. If blocked at the start or no surface lies ahead, stay put.\n'
                      'A roof the game keeps whole supports a drop. Open holes let the selection pass through.\n'
                      'Only the saved workspace copy changes. Check --dry-run first. A later generation can replace this edit.')
    p.add_argument('key', help='workspace map key, or with --prefab the exact prefab name or id')
    p.add_argument('pieces', nargs='*', help='actor names or mapmaker inspect targets (added:<id>, base:<actor>). '
                   'With --prefab, omit them to list actor names.')
    p.add_argument('--prefab', action='store_true', help='use the workspace prefab builder')
    p.add_argument('--ceiling', action='store_true', help='raise the selection to the first visible surface above it')
    p.add_argument('--dry-run', action='store_true', help='report the whole selection and distance in game units without saving')
