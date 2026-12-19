"""Saved looks for the map maker (the asset library plan, 12.4 and 22; stage M6; contracts section 27j): a made wall's
look kept in the workspace's assets, what it keeps and leaves in words, and a look given to walls by a generator or a
change list. What a look keeps is the editor's one rule (tools/viewer/saved_looks.py): taken by exclusion, so every
field of a wall's numbers but its size, place, gaps, break pattern and joins.

    mapmaker asset show <id> --type look        a saved look: its base look, faces, trims, body and mapping in words,
                                                each material it names (a material from pictures: held here or not)
    mapmaker asset new look <id> --from <key> --piece <target> [--name ...] [--setting ...] [--tag ...]
                    [--licence ...] [--credits ...] [--preview]
                                                a made wall of a map's saved project (mapmaker inspect <key> lists its
                                                targets: added:<id>) kept as a look; --prefab <prefab> takes the wall
                                                from a prefab of the workspace's library instead
    ctx.assets.look(<id>)                       a saved look for a generator's d.wall or p.wall (model_assets.py): the
                                                wall made in its base look, then given the look (given, below)
    {"op": "apply-look", "targets": [...], "look": "<id>"}
                                                a change list's look given to made walls (change_things.py op_apply_look)

A look's export and import are asset_bundle_commands.py's (mapmaker asset export <id> --type look, mapmaker asset
import <bundle.zip>), and its offer to the user's library asset_transfers.py's (mapmaker asset import <id> --type look
--editor, written only on the user's yes).
"""
import copy

import paths
paths.use('viewer', 'bake')
import asset_store  # noqa: E402
import saved_looks  # noqa: E402
from projects import ProjectError  # noqa: E402

from command_results import FAILED, UNAVAILABLE, USAGE, Result, Stop
import workspace

FIELDS = ('name', 'tags', 'setting', 'licence', 'credits')


def record_of(store, aid):
    """A saved look of `store` (asset_store.AssetStore), or a Stop naming the looks it holds."""
    try:
        return store.load('look', aid)
    except ProjectError as error:
        if error.extra.get('code') == 'missing':
            held = [r['id'] for r in store.list('look') if r.get('state') == 'ok']
            raise Stop(UNAVAILABLE, 'the workspace has no look %s (%s)' % (aid, 'its looks: %s' % ', '.join(held) if held
                                                                            else 'it has none yet'), code='no-look',
                       next='mapmaker asset new look <id> --from <key> --piece added:<id> keeps a made wall\'s look')
        raise Stop(FAILED, 'the workspace\'s look %s can\'t be read: %s' % (aid, error.message), code=error.extra.get('code') or 'look')


def materials_of(store, choices):
    """Each material the look names: {zone, game} or {zone, asset, revision, state: held | older | missing}, a material
    from pictures as the workspace's store holds it."""
    out = []
    for zone, m in saved_looks.references(choices):
        if 'game' in m:
            out.append(dict(zone=zone, game=m['game']))
            continue
        try:
            have = store.load('material', m['asset'])['revision']
        except ProjectError:
            have = None
        state = 'missing' if have is None else 'held' if have >= (m.get('revision') or 0) else 'older'
        out.append(dict(zone=zone, asset=m['asset'], revision=m.get('revision'), state=state))
    return out


def run_show(args, ws, store):
    """`mapmaker asset show <id> --type look`."""
    result = Result('asset show', args.id)
    record = record_of(store, args.id)
    choices = record['choices']
    names = {r['id']: r.get('name') for r in store.list('material') if r.get('state') == 'ok'}
    said = saved_looks.words(choices, names)
    rows = materials_of(store, choices)
    for r in rows:
        if r.get('state') != 'held' and 'asset' in r:
            result.warn('look-material-%s' % r['state'], 'its %s names the material %s (revision %s), which the workspace %s: '
                        'a wall given it draws its look\'s own material there until it is here' % (
                            r['zone'], r['asset'], r['revision'], 'lacks' if r['state'] == 'missing' else 'holds at an older revision'),
                        where=r['zone'], next='mapmaker asset import <bundle.zip> brings it in')
    base = saved_looks.base_of(choices)
    result.revision = record['revision']
    result.data.update(kind='look', id=args.id, name=record['name'], revision=record['revision'], record=record,
                       choices=choices, base=base, materials=rows, keeps=said['keeps'], leaves=said['leaves'],
                       left=sorted(saved_looks.LEFT), digest=asset_store.content_digest('look', record, {}))
    result.keep(store.place('look', args.id), 'the look\'s record')
    head = 'look %s, "%s", revision %d, on %s%s' % (
        args.id, record['name'], record['revision'], base['name'], ' (%s)' % record['setting'] if record.get('setting') else '')
    result.summary = '\n'.join([head + ':'] + ['  %s' % line for line in said['keeps']]
                                + ['Not kept: %s.' % '; '.join(said['leaves'])])
    result.next = ('give it to walls: a generator\'s d.wall(ctx.assets.look(%r), ...), or a change list\'s {"op": "apply-look", '
                   '"targets": [...], "look": %r}' % (args.id, args.id))
    return result


def _piece(document, target, where):
    """The added record of a made wall `target` names (added:<id>, its id or its output name) in `document`."""
    word = str(target)
    for prefix in ('added:',):
        if word.startswith(prefix):
            word = word[len(prefix):]
    records = list(document.get('added') or []) + list(document.get('pieces') or [])
    found = [r for r in records if isinstance(r, dict) and word in (r.get('id'), r.get('actor'), str(r.get('actor', '')).split('.')[-1])]
    if len(found) != 1:
        raise Stop(USAGE, '%s %s %s' % (where, 'names no piece' if not found else 'names %d pieces' % len(found), target),
                   code='no-piece', next='mapmaker inspect <key> lists its targets (added:<id>)')
    g = found[0].get('generated')
    if not isinstance(g, dict) or g.get('kind') != saved_looks.KIND:
        raise Stop(USAGE, '%s %s is no made wall: a look is a made wall\'s' % (where, target), code='look-piece')
    return found[0]


def run_new(args):
    """`mapmaker asset new look <id> --from <key> | --prefab <prefab> --piece <target>`."""
    import asset_commands
    ws, store, _ = asset_commands._asset(args)
    result = Result('asset new', args.id)
    problem = __import__('asset_refs').id_problem(args.id)
    if problem:
        raise Stop(USAGE, '%r is not an asset id: %s' % (args.id, problem[1]), code='id')
    if bool(getattr(args, 'source_key', None)) == bool(getattr(args, 'prefab', None)) or not getattr(args, 'piece', None):
        raise Stop(USAGE, 'a look is kept from a made wall: --from <map key> (or --prefab <prefab>) and --piece <target>',
                   code='usage', next='mapmaker inspect <key> lists a map\'s targets (added:<id>)')
    for word in ('colour', 'normal', 'mask', 'shine', 'metal', 'glow'):
        if getattr(args, word, None):
            raise Stop(USAGE, '--%s is a material\'s picture: a look takes none' % word, code='usage')
    if args.source_key:
        import map_ownership
        import map_runs
        folder = map_runs.map_of(ws, args.source_key)
        owner = map_ownership.classify(folder)
        record = owner.record or folder.record()
        document = map_ownership.saved_file(ws, record['id'])[0]
        where = 'maps/%s' % args.source_key
    else:
        import prefab_commands
        import prefab_store
        prefabs = prefab_store.PrefabStore(ws.prefabs)
        entry = prefab_commands.find_prefab(prefabs.list(), args.prefab)
        document = prefabs.load(entry['id'])
        where = 'the prefab %s' % entry.get('name')
    piece = _piece(document, args.piece, where)
    try:
        choices = saved_looks.choices_of(piece['generated'])
        saved_looks.check_choices(choices)
    except saved_looks.LookError as error:
        raise Stop(USAGE, 'its look can\'t be kept: %s' % error, code=error.code)
    except ProjectError as error:
        raise Stop(USAGE, 'its look can\'t be kept: %s' % error.message, code='look-choices')
    fields = dict(name=args.name or args.id, tags=list(args.tag or ()), origin=dict(how='made'), licence=args.licence,
                  credits=args.credits, piece='wall', choices=choices,
                  **({'setting': args.setting.strip()[:40]} if getattr(args, 'setting', None) else {}))
    names = {r['id']: r.get('name') for r in store.list('material') if r.get('state') == 'ok'}
    said = saved_looks.words(choices, names)
    for r in materials_of(store, choices):
        if r.get('state') != 'held' and 'asset' in r:
            result.warn('look-material-missing', 'its %s names the material %s, which the workspace does not hold: the look '
                        'keeps it by reference' % (r['zone'], r['asset']), where=r['zone'])
    result.data.update(kind='look', keeps=said['keeps'], leaves=said['leaves'], choices=choices, source=dict(
        where=where, piece=piece.get('id') or piece.get('actor')))
    if args.preview:
        if store.place('look', args.id).exists():
            result.warn('id-taken', 'the workspace has a look %s already: it would be refused' % args.id)
        head = 'Would keep the look of %s in %s as %s' % (args.piece, where, args.id)
        result.summary = '\n'.join([head + ':'] + ['  %s' % line for line in said['keeps']] + ['Nothing was written.'])
        result.next = 'mapmaker asset new look %s ... without --preview' % args.id
        return result
    try:
        answer = store.save('look', args.id, fields, expected=0)
    except ProjectError as error:
        raise asset_commands.stopped(error)
    result.revision = answer['revision']
    result.data.update(id=args.id, revision=answer['revision'], digest=answer['digest'])
    result.keep(store.place('look', args.id), 'the look\'s record')
    result.summary = 'Kept the look of %s in %s as look %s (revision %d):\n%s\nNot kept: %s.' % (
        args.piece, where, args.id, answer['revision'], '\n'.join('  %s' % line for line in said['keeps']), '; '.join(said['leaves']))
    result.next = ('give it to walls: d.wall(ctx.assets.look(%r), ...) in a generator, or {"op": "apply-look", "targets": '
                   '[...], "look": %r} in a change list; mapmaker asset export %s --type look passes it on' % (args.id, args.id, args.id))
    return result


# ---- a look given to walls (generators and change lists) -------------------------------------------------------------

def saved(store, aid):
    """A saved look for a generator's wall (model_assets.Assets.look): dict(kind 'saved-look', id, revision, name,
    choices, mesh: its base look's), or ValueError naming the looks the store holds."""
    try:
        record = store.load('look', aid)
    except ProjectError as error:
        held = [r['id'] for r in store.list('look') if r.get('state') == 'ok']
        raise ValueError('the workspace has no look %s (%s)' % (aid, 'its looks: %s' % ', '.join(held) if held else 'it has '
                         'none yet: mapmaker asset new look keeps one') if error.extra.get('code') == 'missing'
                         else 'the workspace\'s look %s can\'t be read: %s' % (aid, error.message)) from None
    return dict(kind='saved-look', id=aid, revision=record['revision'], name=record['name'],
                choices=copy.deepcopy(record['choices']), mesh=saved_looks.base_of(record['choices'])['mesh'])


def wall_look(sources, look):
    """(the wall look a made wall is cloned from, the saved look or None) of a wall's `look`: a look of the catalogues
    (sources.look('wall', ...)) as it is, or a saved look (saved) made in its base look's donor."""
    if isinstance(look, dict) and look.get('kind') == 'saved-look':
        return sources.look('wall', look['mesh']), look
    return look, None


def given(g, look, tag, notes):
    """A made wall's request `g` given the saved look `look` (saved_looks.applied: its size, place, gaps and break
    pattern its own), what does not fit added to `notes` as (code, words) and given as near as it can be."""
    try:
        out, said = saved_looks.applied(g, look['choices'])
    except saved_looks.LookError as error:
        raise ValueError('%s: the look %s can\'t be given: %s' % (tag, look['id'], error)) from None
    notes.extend((code, '%s: the look %s: %s' % (tag, look['id'], words)) for code, words in said)
    return out


__all__ = ['FIELDS', 'given', 'materials_of', 'record_of', 'run_new', 'run_show', 'saved', 'wall_look']
