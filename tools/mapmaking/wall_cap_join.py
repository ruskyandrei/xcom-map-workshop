"""Join a separate coping to its support in a saved map or prefab. Same cases as web/wall_cap_join.js."""
import copy
import math

from command_results import CONFLICT, FAILED, Stop
import made_materials
import patch_ops
import project_patch
import transfer_decisions
import workspace
import workspace_server


EPS = 1e-6  # numerical noise in a turn, in world units


def refuse(message):
    raise Stop(FAILED, message, code='wall-cap')


def cap_shape(a, b):
    """The upper wall b in the supporting wall a's frame. Keep both authored poses untouched."""
    wall, top = a['generated']['wall'], b['generated']['wall']
    if 'cap' in wall or 'cap' in top:
        refuse('One wall already has a joined cap.')
    if (any(p['rotation'][0] % 65536 or p['rotation'][2] % 65536 or p['generated'].get('blasts') for p in (a, b))
            or top.get('openings') or any(o['z1'] >= wall['z1'] for o in wall.get('openings') or [])):
        refuse('Use level, undamaged walls with no openings through the join or cap.')
    turn = b['rotation'][1] - a['rotation'][1]
    dx, dy, dz = (v - u for u, v in zip(a['location'], b['location']))
    if turn % 32768 or abs(dz + top['z0'] - wall['z1']) > EPS:
        refuse('The cap must run parallel and rest directly on the wall.')
    angle, sign = a['rotation'][1] * math.pi / 32768, -1 if turn % 65536 else 1
    x = dx * math.cos(angle) + dy * math.sin(angle)
    y = dy * math.cos(angle) - dx * math.sin(angle)
    lo, hi = sorted((x + sign * top['x0'], x + sign * top['x1']))
    if abs(y + sign * (top['y1'] + top['y0']) / 2 - (wall['y1'] + wall['y0']) / 2) > EPS:
        refuse('Centre the cap across the wall so both sides overhang equally.')
    height = top['z1'] - top['z0']
    sizes = dict(start=wall['x0'] - lo, end=hi - wall['x1'], overhang=(top['y1'] - top['y0'] - (wall['y1'] - wall['y0'])) / 2)
    if not 0 < height <= 24 or any(not -EPS <= v <= 24 + EPS for v in sizes.values()):
        refuse('The cap must cover the wall, be at most 24 units high and extend at most 24 units on each side and end.')
    return dict(height=height, **{k: min(24, max(0, v)) for k, v in sizes.items()})


def cap_trim(lower, upper):
    """The existing trim stays unless a uniform top specifies its own material."""
    g = upper['generated']
    top = g['wall']
    sides = top.get('sides') or {}
    if (made_materials.bases(sides) or any(v != 'none' for v in (made_materials.trims_of(sides) or {}).values())
            or top.get('mapping') or top.get('fragments') or g.get('posts') is False
            or upper.get('durability') is not None or upper.get('flags') is not None
            or upper.get('hidesWithFloor') or upper.get('tinted')):
        refuse('Use a plain cap without custom profiles, mapping, break settings or flags.')
    zones = dict(made_materials.named(g))
    trim = zones.get('trim')
    if zones and (not trim or trim.get('mapping') or 'inside' in zones or not {'A.surface', 'B.surface'} <= zones.keys()
                  or any(v != trim for v in zones.values())):
        refuse('Use one material across both faces and the trim of the cap.')
    if not zones and lower['generated']['wall'].get('look') != top.get('look'):
        refuse('Use the same look or name one cap material.')
    return trim


def joined(document, names, prefab=False):
    """Return a candidate, its surviving actor, removed actor and whether joining replaces the trim."""
    doc = copy.deepcopy(document)
    pieces = doc['pieces' if prefab else 'added']
    view = dict(added=pieces)
    try:
        pair = [patch_ops.find_added(view, name) for name in names]
    except patch_ops.PatchError as error:
        raise Stop(FAILED, str(error), code=error.code) from None
    if pair[0] is pair[1]:
        refuse('Pick two separate walls.')
    groups = {m.get('added') for g in doc.get('groups') or [] for m in g['members']}
    for piece in pair:
        g = piece.get('generated') or {}
        if (g.get('kind') != 'fracWall' or g.get('version') != 5 or not isinstance(g.get('wall'), dict)
                or g['wall'].get('free') != 1):
            refuse('Pick two separate free-form walls.')
        problem = made_materials.problem(g)
        if problem:
            refuse(problem[1])
        if (piece['actor'] in groups or piece.get('prefab') or piece.get('partner')
                or len(patch_ops.linked(view, piece)) != 1):
            refuse('Pick two ungrouped, unlinked walls.')
    try:
        a, b = sorted(pair, key=lambda r: r['location'][2] + r['generated']['wall']['z0'])
        shape = cap_shape(a, b)
    except (IndexError, KeyError, TypeError, ValueError):
        refuse('Check the walls for invalid dimensions, openings or poses before joining.')
    trim = cap_trim(a, b)
    wall = a['generated']['wall']
    changed = bool(trim and trim != (wall.get('materials') or {}).get('trim'))
    wall['cap'] = shape
    if changed:
        try:
            a['generated'] = made_materials.set_zone(a['generated'], 'trim', trim)
        except made_materials.ZoneError as error:
            refuse(str(error))
    pieces.remove(b)
    return doc, a, b, changed


def prepare(doc, args, result):
    candidate, lower, upper, changed = joined(doc, args.actors, args.prefab)
    shape = lower['generated']['wall']['cap']
    result.revision = doc['revision']
    result.data.update(support=lower['actor'], removed=upper['actor'], cap=shape, trimChanged=changed,
                       saved=False, dryRun=args.dry_run)
    result.note('wall-cap', '%s becomes a cap on %s, height %g, overhang %g per side, start %g and end %g.' %
                (upper['actor'], lower['actor'], shape['height'], shape['overhang'], shape['start'], shape['end']))
    if changed:
        result.warn('trim-change', "The upper wall's material will also replace the supporting wall's trim.")
    if args.dry_run:
        result.summary = 'Would join the cap. Nothing was saved.'
        return doc
    return candidate


@project_patch.answering('join-cap')
def run_join(args, result):
    if not args.prefab:
        project_patch.run_patch(args, result, lambda doc: patch_ops.Outcome(prepare(doc, args, result)))
        result.data['saved'] = bool(result.run)
        return
    ws = workspace.current(args)
    doc, _ = project_patch.workspace_prefab(ws, args.key)
    pid = doc['id']
    with workspace_server.session(ws) as client:
        _, _, target = project_patch.library_now(client, pid, doc['name'])
        if target['revision'] != doc['revision'] or target['drafts']:
            raise Stop(CONFLICT, 'The prefab changed or has unsaved edits. Check it before joining the cap.')
        candidate = prepare(doc, args, result)
        if args.dry_run:
            return
        revision = project_patch.send_import(client, candidate, target, result)
        saved = client.get('/prefabs/%s/prefab.json' % pid)
        if saved.get('revision') != revision or not transfer_decisions.same_prefab(candidate, saved):
            raise Stop(CONFLICT, 'The saved prefab differs from the join. Check the latest revision.')
        result.revision, result.data['saved'] = revision, True
        result.summary = 'Joined the cap in the workspace prefab at revision %s.' % revision


def add_commands(commands):
    p = commands.leaf('join-cap', run_join, 'Join a separate wall cap to the wall below so they break together',
                      description='Join two aligned, ungrouped made walls in the workspace. Check --dry-run first. '
                      'The upper actor is removed. A single material on its faces and trim also replaces the '
                      'supporting wall trim. A later generation can replace this edit.')
    p.add_argument('key', help='workspace map key, or with --prefab the exact prefab name or id')
    p.add_argument('actors', nargs=2, metavar='actor', help='two added wall actor names in either order')
    p.add_argument('--prefab', action='store_true', help='use the workspace prefab')
    p.add_argument('--dry-run', action='store_true', help='show the surviving wall, cap dimensions and material change without saving')
