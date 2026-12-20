"""The map maker's materials made from the user's pictures (the asset library plan, 8; stage L4a), in the workspace's
own store (.mapmaker/assets), through the editor's one reader of pictures and the store's one writer:

    mapmaker asset new material <id> --name <name> --colour <file> [--normal <file>] [--normal-green directx|opengl]
                                [--mask <file> | --shine <file> --metal <file> --glow <file>] [--repeat <u>[x<v>]]
                                [--fit-across] [--surface <surface>] [--size <n>] [--tag ...] [--preview]
    mapmaker asset set <id> --type material ...     the same options, a picture given again replacing its role's
    mapmaker asset show <id> --type material        its pictures as read and as built, its uses, its weight at its
                                                    sizes and at each smaller one, what names it
    mapmaker asset check <id> --type material       its files, each picture read whole, each texture made and its mips
    mapmaker asset delete <id> --type material      moved into the deleted assets, naming what names it
    mapmaker looks material --mine                  the workspace's materials from pictures, as a zone names them

A material is named on a made piece's zone as {asset, revision} (a generator's materials=, a change list's material
operation) and on a model's slot by `mapmaker asset set <model> --material <slot>=<material>`.
"""
from pathlib import Path

import paths
paths.use('viewer', 'bake')
import material_assets  # noqa: E402
import material_pictures  # noqa: E402
import picture_file  # noqa: E402
from projects import ProjectError  # noqa: E402

from command_results import FAILED, USAGE, Result, Stop

ROLE_OPTIONS = ('colour', 'normal', 'mask', 'shine', 'metal', 'glow')


def _mb(n):
    return '%.2f MB' % (n / 1048576.0) if n >= 104858 else '%.1f KB' % (n / 1024.0)


def _repeat(text):
    """`--repeat 192` or `192x96`: [along, up]."""
    if text is None:
        return None
    a, _, b = str(text).lower().partition('x')
    try:
        u = float(a)
        v = float(b) if b else u
    except ValueError:
        raise Stop(USAGE, '--repeat is <along>[x<up>] in game units (192, or 256x128), not %r' % text, code='repeat')
    if not (1 <= u <= 1e5 and 1 <= v <= 1e5):
        raise Stop(USAGE, 'a repeat is 1 to 100,000 game units each way', code='repeat')
    return [u, v]


def _pictures(args):
    """{role: (bytes, the name given)} of the picture files the options name; a Stop naming a file that isn't one."""
    out = {}
    for role in ROLE_OPTIONS:
        given = getattr(args, role, None)
        if isinstance(given, list):         # (asset set's --glow, shared with a model's <slot>=<strength>: its last)
            given = given[-1] if given else None
        if given is None:
            continue
        path = Path(given)
        if not path.is_file():
            raise Stop(USAGE, 'the %s picture %s is not a file' % (role, path), code='missing', next='name the file again')
        out[role] = (path.read_bytes(), path.name)
    return out


def _values(args, record=None):
    out = {}
    if getattr(args, 'shine_value', None) is not None:
        out['shine'] = float(args.shine_value)
    if getattr(args, 'glow_value', None) is not None:
        out['glow'] = float(args.glow_value)
    if getattr(args, 'tint', None) is not None:
        try:
            tint = [float(v) for v in args.tint.split(',')]
        except ValueError:
            tint = []
        if len(tint) != 3:
            raise Stop(USAGE, '--tint is r,g,b, each 0 to 1 (0.9,0.85,0.8), not %r' % args.tint, code='tint')
        out['tint'] = tint
    return out or None


def _mapping(args):
    if getattr(args, 'fit_across', False):
        return 'along'
    if getattr(args, 'tile', False):
        return 'tile'
    return None


def _stopped(error):
    import asset_commands
    stop = asset_commands.stopped(error)
    if error.extra.get('role'):
        stop.next = 'give the %s picture again in a kind the reader takes (nothing was written)' % error.extra['role']
    return stop


def report(result, record, files, cache, warn=False):
    """What is said of a material (asset show, new, set): its pictures as read and as built, its green, its uses,
    its weight at its sizes and each smaller one; data.material."""
    import material_weight
    facts = dict(pictures={}, built=material_pictures.sizes(record, files), uses=material_pictures.uses(record))
    for role, name in (record.get('pictures') or {}).items():
        f = picture_file.header(files[name])
        facts['pictures'][role] = dict(file=name, kind=f['kind'], width=f['width'], height=f['height'], alpha=f['alpha'])
    built_of = dict(colour='Diffuse', normal='Normal')
    for role, p in sorted(facts['pictures'].items()):
        size = facts['built'].get(built_of.get(role, 'Spc_Ems_Mpc_Opc'))
        result.note('picture', 'its %s picture: %s, %s %d by %d, built %d by %d' % (
            role, p['file'], p['kind'].upper(), p['width'], p['height'], size[0], size[1]), where=role)
    if 'normal' in (record.get('pictures') or {}):
        n = record['normal']
        result.note('normal-green', 'its normal map is read as %s (%s)' % (
            dict(directx='DirectX', opengl='OpenGL')[n['green']], dict(given='as given', name='as its file name says',
                                                                      default='by default, the game\'s own')[n['by']]))
    for u in facts['uses']:
        (result.note if u['works'] else result.warn)('use', u['words'], where=u['use'])
    card = material_weight.card(record, files, cache)
    facts['weight'] = card
    for t in card['textures']:
        sizes = ', '.join('%d by %d %s' % (c['size'][0], c['size'][1], _mb(c['memory'])) for c in card['choices'][t['role']])
        result.note('size', 'its %s texture at %d by %d takes %s of memory (%s on disk); each size: %s' % (
            t['role'], t['size'][0], t['size'][1], _mb(t['bytes']), _mb(t['disk']), sizes), where=t['role'])
    result.data['material'] = facts
    return facts


def _users(ws, store, aid):
    """What names the material: the store's models, the workspace's projects and prefabs."""
    documents = []
    try:
        from projects import ProjectStore
        from prefabs import PrefabStore
        settings = ws.settings()
        for kind, store_of in (('project', ProjectStore(settings['projects'])), ('prefab', PrefabStore(settings['prefabs']))):
            for row in store_of.list():
                if row.get('error'):
                    continue
                try:
                    documents.append((kind, row['id'], row.get('name'), store_of.load(row['id'])))
                except ProjectError:
                    continue
    except (OSError, ValueError, KeyError, ProjectError):
        pass
    return material_assets.users(store, aid, documents)


def summary_of(record, facts):
    card = facts['weight']
    mode = 'repeats along and fits once across' if record.get('mapping') == 'along' else 'tiles'
    return ('material %s, "%s", revision %d: %s by %s units, it %s, %s; in a map about %s on disk and %s in the game\'s '
            'memory, once however many pieces name it' % (
                record['id'], record['name'], record['revision'], '%g' % record['repeat'][0], '%g' % record['repeat'][1],
                mode, record.get('surface'), _mb(card['disk']), _mb(card['memory'])))


def run_new(args):
    import asset_commands
    if args.kind == 'look':
        import look_commands
        return look_commands.run_new(args)
    if args.kind != 'material':
        raise Stop(USAGE, 'mapmaker asset new makes a material from pictures (a model is imported: mapmaker asset '
                   'import <file.glb>)', code='usage')
    ws, store, cache = asset_commands._asset(args)
    result = Result('asset new', args.id)
    if not args.colour:
        raise Stop(USAGE, 'a material needs its colour picture: --colour <file>', code='material-colour')
    pictures = _pictures(args)
    try:
        fields, files, notes = material_assets.made(pictures, repeat=_repeat(args.repeat), mapping=_mapping(args),
                                                    surface=args.surface, green=args.normal_green, size=args.size,
                                                    values=_values(args))
        record = dict(name=args.name or args.id, tags=list(args.tag or ()), origin=dict(how='made'),
                      licence=args.licence, credits=args.credits, **fields)
        for note in notes:
            result.note(note['code'], note['words'])
        if args.preview:
            if store.place('material', args.id).exists():
                result.warn('id-taken', 'the workspace has a material %s already: it would be refused' % args.id)
            preview = dict(record, id=args.id, revision=0, files={n: dict(role='picture', bytes=len(b)) for n, b in files.items()})
            facts = report(result, preview, files, cache)
            result.data.update(record=preview, preview=True)
            result.summary = 'Would make %s. Nothing was written.' % summary_of(preview, facts)
            result.next = 'mapmaker asset new material %s ... without --preview' % args.id
            return result
        answer = store.save('material', args.id, record, files, expected=0)
        record, files, digest = store.capture('material', args.id)
    except ProjectError as error:
        raise _stopped(error)
    except picture_file.PictureError as error:
        raise Stop(FAILED, 'a picture can\'t be used: %s' % error, code=error.code)
    result.revision = answer['revision']
    result.data.update(kind='material', id=args.id, revision=answer['revision'], digest=digest, record=record)
    result.keep(store.place('material', args.id), 'the material\'s folder')
    facts = report(result, record, files, cache)
    result.summary = 'Made %s.' % summary_of(record, facts)
    result.next = ('name it on a zone as {"asset": "%s", "revision": %d} (a generator\'s materials=, a change list\'s '
                   'material operation), or on a model\'s slot: mapmaker asset set <model> --material <slot>=%s' % (
                       args.id, answer['revision'], args.id))
    return result


def run_show(args, ws, store, cache):
    result = Result('asset show', args.id)
    try:
        record, files, digest = store.capture('material', args.id)
    except ProjectError as error:
        raise _stopped(error)
    result.revision = record['revision']
    result.data.update(kind='material', id=args.id, name=record['name'], tags=record.get('tags', []),
                       revision=record['revision'], digest=digest, record=record,
                       files={n: dict(record['files'][n]) for n in files})
    facts = report(result, record, files, cache)
    users = _users(ws, store, args.id)
    result.data['usedBy'] = users
    if users:
        result.note('used-by', 'named by %s' % material_assets.users_words(users))
    result.keep(store.place('material', args.id), 'the material\'s folder')
    result.summary = summary_of(record, facts) + '.'
    result.next = 'name it as {"asset": "%s", "revision": %d}' % (args.id, record['revision'])
    return result


def run_check(args, result, record, files, cache):
    """Each picture read whole by the reader, each texture made on its use's base and its mips through the encoder."""
    import material_make
    for role, name in sorted((record.get('pictures') or {}).items()):
        try:
            got = picture_file.read(files[name])
        except picture_file.PictureError as error:
            raise Stop(FAILED, 'its %s picture %s no longer reads: %s' % (role, name, error), code=error.code)
        result.note('picture', 'its %s picture %s reads whole: %d by %d' % (role, name, got['width'], got['height']),
                    where=role)
    for role, t in material_pictures.textures(record, files).items():
        mips = material_make.encoded(cache, role, t['key'], t['make'], None, t['alpha'])
        w, h = mips[0][0], mips[0][1]
        if (w, h) != (max(t['width'], 4), max(t['height'], 4)) or (mips[-1][0], mips[-1][1]) != (4, 4):
            raise Stop(FAILED, 'its %s texture was made %d by %d, not %d by %d' % (role, w, h, t['width'], t['height']),
                       code='texture-size')
        result.note('texture', 'its %s texture: %d by %d, %d mips, DXT1' % (role, w, h, len(mips)), where=role)
    for u in material_pictures.uses(record):
        (result.note if u['works'] else result.warn)('use', u['words'], where=u['use'])
    result.summary = ('material %s, revision %d: its files are the ones its record names, every picture reads and every '
                      'texture is made.' % (record['id'], record['revision']))
    return result


def run_set(args, ws, store, cache):
    result = Result('asset set', args.id)
    try:
        record, files, _ = store.capture('material', args.id)
    except ProjectError as error:
        raise _stopped(error)
    pictures = _pictures(args)
    for role in args.drop or ():
        if role not in ROLE_OPTIONS:
            raise Stop(USAGE, '--drop takes a picture role, one of %s' % ', '.join(ROLE_OPTIONS), code='material-role')
        pictures[role] = None
    try:
        fields, new_files, notes = material_assets.changed(
            record, files, pictures, repeat=_repeat(args.repeat), mapping=_mapping(args), surface=args.surface,
            green=args.normal_green, size=args.size, values=_values(args))
    except ProjectError as error:
        raise _stopped(error)
    if args.name:
        fields['name'] = args.name
    for note in notes:
        result.note(note['code'], note['words'])
    before = {k: v for k, v in record.items() if k not in ('schema', 'schemaVersion', 'id', 'revision', 'savedAt',
                                                            'created', 'files')}
    said = sorted(k for k in set(before) | set(fields) if before.get(k) != fields.get(k)) + sorted(
        '%s picture' % r for r, given in pictures.items() if given is not None)
    result.data.update(id=args.id, changes=said)
    if not said:
        result.revision = record['revision']
        result.summary = 'material %s, revision %d: nothing to change.' % (args.id, record['revision'])
        return result
    if args.preview:
        result.revision = record['revision']
        result.summary = 'Would set material %s: %s. Nothing was written.' % (args.id, ', '.join(said))
        return result
    keep = {n: b for n, b in files.items() if n in set(fields['pictures'].values()) and n not in new_files}
    try:
        answer = store.save('material', args.id, dict(fields, tags=fields.get('tags', [])), dict(keep, **new_files),
                            expected=record['revision'])
        record, files, digest = store.capture('material', args.id)
    except ProjectError as error:
        raise _stopped(error)
    result.revision = answer['revision']
    result.data.update(revision=answer['revision'], digest=digest)
    facts = report(result, record, files, cache)
    result.summary = 'Set material %s (revision %d): %s. %s; a build made before is stale.' % (
        args.id, answer['revision'], ', '.join(said), summary_of(record, facts)[0].upper() + summary_of(record, facts)[1:])
    result.next = 'mapmaker asset show %s --type material' % args.id
    return result


def run_delete(args, ws, store):
    result = Result('asset delete', args.id)
    users = _users(ws, store, args.id) if args.type == 'material' else []
    try:
        answer = store.delete(args.type, args.id)
    except ProjectError as error:
        import asset_commands
        raise asset_commands.stopped(error)
    if users:
        result.warn('material-in-use', 'it is named by %s: a build leaves those zones and slots to their look until it '
                    'is restored' % material_assets.users_words(users))
    result.data.update(answer, usedBy=users)
    result.summary = '%s %s moved into the deleted assets (%s); it can be put back.' % (args.type, args.id, answer['entry'])
    return result


def run_mine(args):
    """mapmaker looks material --mine."""
    import asset_commands
    ws, store, cache = asset_commands._asset(args)
    result = Result('looks', 'material')
    rows = store.list('material', args.words)
    lines, found = [], []
    for r in rows[:args.limit]:
        if r['state'] != 'ok':
            lines.append('%-24s %s' % (r['id'], r['state']))
            continue
        record = store.load('material', r['id'])
        uses = [u['use'] for u in material_pictures.uses(record) if u['works']]
        found.append(dict(id=r['id'], name=record['name'], revision=record['revision'], repeat=record['repeat'],
                          mapping=record['mapping'], surface=record['surface'], uses=uses,
                          zone=dict(asset=r['id'], revision=record['revision']),
                          brush=dict(asset=r['id'], revision=record['revision']),
                          surfacePaint=dict(supported=True, sourceModes=['tiled', 'baked'],
                                            recipe=dict(id='texture-ground', version=1))))
        lines.append('%-24s %-28s rev %-3d %gx%g %-5s %-9s %s' % (
            r['id'][:24], record['name'][:28], record['revision'], record['repeat'][0], record['repeat'][1],
            record['mapping'], record['surface'], ', '.join(uses)))
    result.data.update(materials=found)
    result.summary = ('\n'.join(lines) + '\nName one on a zone as {"asset": <id>, "revision": <rev>} (a generator\'s '
                      'materials=, a change list\'s material operation), or on a model\'s slot with mapmaker asset set '
                      '<model> --material <slot>=<id>. Give the brush reference as stroke.source to paint '
                      'its opaque picture on a ground patch, block or ramp.') if lines else (
        'No material made from pictures here: mapmaker asset new material <id> --colour <file> makes one.')
    return result


def add_new(commands):
    p = commands.leaf('new', run_new, 'Make a material from pictures in the workspace\'s assets', group='asset',
                      description=(
        'Make a material from the user\'s own pictures in the workspace\'s assets: its colour picture (--colour) and '
        'optionally a normal map (--normal; DirectX by default, the game\'s own, or as its file name says: _NormalDX, '
        '_NormalGL, _nrm; --normal-green says it), and either a packed mask (--mask: red the shine, green the glow, '
        'blue the metal) or grey pictures of shine, metal and glow. PNG, JPEG, TGA and 2D DDS are read by the '
        'editor\'s one reader, at most 4,096 pixels a side and 64 MiB; a picture it refuses is named with what to do, '
        'and nothing is written. --repeat is the size of one repeat in game units, along and up (192 by default: two '
        'tiles; 96 a tile, 64 a level), and --fit-across makes it repeat along only and fit once across a zone (a band '
        'such as a dado, its foot at the zone\'s foot). --surface gives its physical material in the game (bullet marks '
        'and footsteps). --size caps each texture\'s longer side (64 to 1,024; the mask 512; default the picture\'s '
        'own, fitted to a power of two). It is built on PROP_Objects for every use: a made wall\'s face or trim, a '
        'floor\'s or roof\'s top and underside, a ground shape\'s top, a model\'s slot. It says each picture as read and '
        'as built, its uses and what it adds to a map at its sizes and at each smaller one. --preview writes nothing. '
        'A saved look (asset new look <id> --from <key> --piece added:<id>): a made wall\'s look kept in the workspace\'s '
        'assets, taken from a map\'s saved project (or --prefab <prefab>): every field of the wall\'s numbers but its '
        'size, place, gaps, break pattern and joins (its faces, trims, body, mapping and the zones\' materials, those '
        'from pictures by reference), said in words; a generator gives it with d.wall(ctx.assets.look(<id>), ...), a '
        'change list with the apply-look operation.'))
    p.add_argument('kind', choices=('material', 'look'), help='material, or look (a model is imported: mapmaker asset import)')
    p.add_argument('id', help='its id: letters, digits, - and _')
    _picture_options(p)
    p.add_argument('--name', help='its name (default: its id)')
    p.add_argument('--tag', action='append', metavar='<tag>', help='a tag (again for each)')
    p.add_argument('--licence', help='the licence its pictures came with')
    p.add_argument('--credits', help='who made them, as they want to be credited')
    p.add_argument('--from', dest='source_key', metavar='<key>', help='a look: the map whose saved project holds the wall')
    p.add_argument('--prefab', metavar='<prefab>', help='a look: the prefab of the workspace\'s library that holds the wall '
                   '(its id or exact name)')
    p.add_argument('--piece', metavar='<target>', help='a look: the made wall, added:<id> (mapmaker inspect <key> lists them)')
    p.add_argument('--setting', help='a look: the setting the editor\'s look picker shows it under (Urban, say)')
    p.add_argument('--preview', action='store_true', help='say what it would be, and write nothing')


def _picture_options(p, setting=False):
    for role, words in (('colour', 'its colour picture'), ('normal', 'its normal map'),
                        ('mask', 'a packed mask: red shine, green glow, blue metal'), ('shine', 'a grey shine picture'),
                        ('metal', 'a grey metal picture'), ('glow', 'a grey glow picture')):
        if setting and role == 'glow':
            continue            # (asset set's --glow is a model's <slot>=<strength>, and a material's glow picture)
        p.add_argument('--%s' % role, metavar='<file>', help='a material: %s%s' % (words, ' (given again: replaced)'
                                                                                   if setting else ''))
    p.add_argument('--normal-green', choices=material_assets.GREENS, help='a material: how its normal map\'s green runs')
    p.add_argument('--repeat', metavar='<u>[x<v>]', help='a material: one repeat in game units, along and up')
    p.add_argument('--fit-across', action='store_true', help='a material: repeat along only, fitted once across a zone')
    if setting:
        p.add_argument('--tile', action='store_true', help='a material: repeat both ways again')
    p.add_argument('--surface', choices=sorted(material_pictures.SURFACES), help='a material: its physical material')
    p.add_argument('--size', type=int, metavar='<n>', help='a material: each texture\'s longer side at most (64 to 1,024)')
    p.add_argument('--shine-value', type=float, metavar='<0-1>', help='a material: its shine where no picture gives it')
    p.add_argument('--glow-value', type=float, metavar='<0-16>', help='a material: its glow strength where it glows')
    p.add_argument('--tint', metavar='<r,g,b>', help='a material: a tint multiplied into its colour, each 0 to 1')


def add_set_options(p):
    """A material's options on `mapmaker asset set` (with --type material)."""
    _picture_options(p, setting=True)
    p.add_argument('--drop', action='append', metavar='<role>', help='a material: take a picture out (normal, mask, '
                   'shine, metal or glow; again for each)')
    p.add_argument('--name', help='a material: its name')


def _run_delete(args):
    import asset_commands
    ws, store, _ = asset_commands._asset(args)
    return run_delete(args, ws, store)


def add_delete(commands, kinds):
    p = commands.leaf('delete', _run_delete, 'Move one of the workspace\'s assets into the deleted assets', group='asset',
                      description=(
        'Move an asset of the workspace into its deleted assets (.mapmaker/assets/.workshop/deleted), its revision '
        'before with it, never erased. For a material, what names it is said first: the workspace\'s models whose '
        'slots are bound to it and its projects and prefabs whose made pieces name it; a build then leaves those '
        'zones and slots to their look. It goes ahead.'))
    p.add_argument('id', help='the asset\'s id')
    p.add_argument('--type', choices=kinds, default='material', help='its kind (default: material)')
    return p


__all__ = ['add_delete', 'add_new', 'add_set_options', 'report', 'run_check', 'run_delete', 'run_mine', 'run_new',
           'run_set', 'run_show']
