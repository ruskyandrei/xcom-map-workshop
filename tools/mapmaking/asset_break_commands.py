"""How a model of the workspace breaks in battle (the asset library plan, 32.3; stage B1): the options of `mapmaker asset
set` that write its record's `breaks`, and what `asset show` and `asset check` say of it, through the editor's own
checks and words (tools/viewer/asset_breaks.py, tools/bake/break_presets.py).

    mapmaker asset set <id> --breaks nothing|wreck=<id>|off [--hit-points <n>] [--effect <preset>|none]
                    [--blast <preset>|none] [--burns-first on|off] [--wreck-offset move=<x>,<y>,<z> | turn=<degrees> |
                    size=<s> | none] [--baked-shadow kept|none]
        --breaks nothing     it breaks and leaves nothing (its tiles freed)
        --breaks wreck=<id>  it breaks and leaves the workspace's model <id> where it stood (a wreck breaks no further)
        --breaks off         it stays whole (the record's `breaks` taken out)
        --hit-points <n>     its hit points, 1 to 2,147,483,647 (default 90 when it starts to break); a placement's
                             durability goes over them
        --effect, --blast    a preset by name or label (break_presets; offered: the effects dust shown as Rubble,
                             metal, splinters, glass, sparks and fire, the blasts small (counted from the model's
                             sides), car and large; one a game run has not shown is kept in the record and built
                             without it, said), none to take it out
        --burns-first        a blast's burning turn before it explodes (on or off; the car's burns by default)
        --wreck-offset       the wreck's place against the model, pivot on pivot (again for each part; none: no offset)
        --baked-shadow       kept (the default, as the game's props: its baked shadow stays on the ground after it
                             breaks) or none (it casts no baked shadow, before or after it breaks; it is still lit)

A model's break is checked as the editor's store checks it: a model may not be its own wreck, a wreck may not break, a
model that is another's wreck may not; a wreck the workspace lacks is said (the model leaves nothing until it is there).
"""
import paths
paths.use('viewer', 'bake')
import asset_breaks  # noqa: E402
import break_presets  # noqa: E402

from command_results import USAGE, Stop

OPTIONS = ('breaks', 'hit_points', 'effect', 'blast', 'burns_first', 'wreck_offset', 'baked_shadow')


def add_arguments(p):
    """The options of `asset set` that write how the model breaks."""
    p.add_argument('--breaks', metavar='nothing|wreck=<id>|off', help='how it breaks in battle: leaving nothing, leaving '
                   'the workspace\'s model <id> as its wreck (built with no baked light of its own: lit by the scene, '
                   'as the game\'s alien cover is), or off (it stays whole)')
    p.add_argument('--hit-points', type=int, metavar='<n>', help='its hit points when it breaks, 1 to 2147483647 (default '
                   '%d); a placement\'s durability goes over them' % asset_breaks.DEFAULT_HIT_POINTS)
    p.add_argument('--effect', metavar='<preset>|none', help='what it shows and sounds as it breaks: %s, or none'
                   % preset_words('effect'))
    p.add_argument('--blast', metavar='<preset>|none', help='its explosion: %s, or none (hurts units and breaks what is in '
                   'reach)' % preset_words('blast'))
    p.add_argument('--burns-first', choices=('on', 'off'), help='a blast\'s burning turn before it explodes')
    p.add_argument('--wreck-offset', action='append', metavar='move=<x>,<y>,<z>|turn=<deg>|size=<s>|none',
                   help='the wreck\'s place against the model, pivot on pivot, in game units (again for each part); none '
                   'takes it out')
    p.add_argument('--baked-shadow', metavar='kept|none', help='kept: its baked shadow stays on the ground '
                   'after it breaks, as the game\'s props\' (the default); none: it casts no baked shadow, before or after')


def preset_words(kind):
    """The presets of `kind` for the help: those offered by name (with the label each is shown by where it differs),
    then the others, kept in a record and built without them until a game run has shown them."""
    rows = break_presets.listing(kind)
    shown = ['%s (%s)' % (r['name'], r['label']) if r['label'].lower() != r['name'] else r['name']
             for r in rows if r['offered']]
    others = [r['name'] for r in rows if not r['offered']]
    return ', '.join(shown) + ('; not offered yet: %s' % ', '.join(others) if others else '')


def given(args):
    return any(getattr(args, k, None) is not None for k in OPTIONS)


def _offset(items, before):
    out = dict(before or {})
    for item in items:
        if item == 'none':
            out = {}
            continue
        key, _, value = item.partition('=')
        try:
            if key == 'move':
                parts = [float(v) for v in value.split(',')]
                if len(parts) != 3:
                    raise ValueError
                out['move'] = parts
            elif key in ('turn', 'size'):
                out[key] = float(value)
            else:
                raise ValueError
        except ValueError:
            raise Stop(USAGE, '--wreck-offset is move=<x>,<y>,<z>, turn=<degrees>, size=<s> or none, not %r' % item,
                       code='wreck-offset')
    return out


def _revision(store, wid):
    """The workspace's revision of the model `wid`, 1 where it lacks it (the store's save then says so: it leaves
    nothing until it is there)."""
    try:
        return store.load('model', wid)['revision']
    except Exception:       # noqa: BLE001
        return 1


def changed(record, args, said, store):
    """The record's `breaks` as the options set them (in `record`, a copy the caller made), each change in `said`."""
    if not given(args):
        return
    before = record.get('breaks') if isinstance(record.get('breaks'), dict) else None
    b = dict(before) if before else None
    if args.breaks is not None:
        if args.breaks == 'off':
            b = None
        elif args.breaks == 'nothing':
            b = dict(b or {}, hitPoints=(b or {}).get('hitPoints', asset_breaks.DEFAULT_HIT_POINTS))
            for k in ('wreck', 'wreckOffset'):
                b.pop(k, None)
        elif args.breaks.startswith('wreck='):
            wid = args.breaks[len('wreck='):]
            b = dict(b or {}, hitPoints=(b or {}).get('hitPoints', asset_breaks.DEFAULT_HIT_POINTS),
                     wreck=dict(asset=wid, revision=_revision(store, wid)))
        else:
            raise Stop(USAGE, '--breaks is nothing, wreck=<id> or off, not %r' % args.breaks, code='breaks')
    rest = [k for k in OPTIONS[1:] if getattr(args, k, None) is not None]
    if rest and b is None:
        raise Stop(USAGE, 'the model stays whole: give --breaks nothing or --breaks wreck=<id> with --%s'
                   % rest[0].replace('_', '-'), code='breaks')
    if b is not None:
        if args.hit_points is not None:
            b['hitPoints'] = args.hit_points
        for kind in ('effect', 'blast'):
            value = getattr(args, kind)
            if value is None:
                continue
            if value == 'none':
                b.pop(kind, None)
            elif break_presets.name_of(kind, value) is None:
                raise Stop(USAGE, 'no %s preset %r: they are %s' % (kind, value, ', '.join(break_presets.names(kind))),
                           code='break-preset')
            else:
                # (a label names its preset: rubble is dust, the name the record keeps)
                b[kind] = break_presets.name_of(kind, value)
        if 'blast' not in b:
            b.pop('burnsFirst', None)
        if args.burns_first is not None:
            if 'blast' not in b:
                raise Stop(USAGE, '--burns-first is a blast\'s: give it a --blast too', code='burns-first')
            b['burnsFirst'] = args.burns_first == 'on'
        if args.wreck_offset:
            if 'wreck' not in b:
                raise Stop(USAGE, '--wreck-offset places a wreck: give --breaks wreck=<id> too', code='wreck-offset')
            offset = _offset(args.wreck_offset, b.get('wreckOffset'))
            if offset:
                b['wreckOffset'] = offset
            else:
                b.pop('wreckOffset', None)
        if args.baked_shadow is not None:
            # (kept is the default: written as none, so a record that keeps it digests as before)
            if args.baked_shadow not in asset_breaks.BAKED_SHADOWS:
                raise Stop(USAGE, '--baked-shadow is kept or none, not %r' % args.baked_shadow, code='baked-shadow')
            if args.baked_shadow == 'none':
                b['bakedShadow'] = 'none'
            else:
                b.pop('bakedShadow', None)
    if b == before:
        return
    if b is None:
        record.pop('breaks', None)
        said.append('it stays whole (no longer breaks)')
    else:
        record['breaks'] = b
        said.append('breaks: %s' % '; '.join(asset_breaks.describe(record)[:1]))


def show(result, store, cache, record, geo):
    """What `asset show` says of how the model breaks: its record's `breaks`, the editor's words, the presets it can
    name (`data.breakPresets`: each one's name, label, whether it is offered, its words) and the tiles its wreck leaves
    (model_tiles.of_wreck); the summary's words, or None for one that stays whole."""
    b = record.get('breaks') if isinstance(record.get('breaks'), dict) else None
    result.data['breaks'] = b
    # (the presets an asset can name, each with the label it is shown by and whether this editor offers it)
    result.data['breakPresets'] = dict(effects=break_presets.listing('effect'), blasts=break_presets.listing('blast'))
    names = {}
    wid = asset_breaks.wreck_of(record)
    if wid:
        try:
            names[wid] = store.load('model', wid)['name']
        except Exception:       # noqa: BLE001  (a wreck the workspace lacks: said below)
            pass
    lines = asset_breaks.describe(record, names)
    for line in lines:
        result.note('breaks', line)
    if b is None:
        return None
    # (its baked shadow: kept, the default, said here; none is one of describe's lines)
    result.data['bakedShadow'] = asset_breaks.baked_shadow(record)
    if result.data['bakedShadow'] == 'kept':
        result.note('breaks', asset_breaks.SHADOW_WORDS['kept'])
    summary = lines[0].rstrip('.')
    if wid:
        tiles = wreck_tiles(store, cache, record, geo, wid)
        result.data['wreckTiles'] = tiles
        if tiles.get('words'):
            result.note('wreck-tiles', 'after it breaks: %s' % tiles['words'])
    return summary


def wreck_tiles(store, cache, record, geo, wid):
    """{wreck, words, counts?} of what the wreck does to the tiles, the model on a tile corner unturned (asset_page's
    tiles of the wreck, through model_tiles.of_wreck)."""
    import asset_model
    import model_tiles
    from projects import ProjectError
    try:
        wrec, wfiles, wdigest = store.capture('model', wid)
        wgeo, _ = asset_model.cached(cache, wdigest, wrec, wfiles['model.glb'])
        f = model_tiles.of_wreck(record, geo, wrec, wgeo)
    except ProjectError as error:
        return dict(wreck=wid, missing=True, words='its wreck %s can\'t be read (%s): it breaks and leaves nothing'
                    % (wid, error.message.rstrip('.')))
    except Exception as error:      # noqa: BLE001  (a collision that can't be made: said, never a stop)
        return dict(wreck=wid, words='its wreck\'s tiles can\'t be forecast (%s)' % error)
    if f is None:
        return dict(wreck=wid, words='its wreck has no collision: soldiers walk and see through it')
    return dict(wreck=wid, counts=f['counts'], words='its wreck ' + model_tiles.words(f))


def check(result, store, record, geo=None):
    """What `asset check` says of how the model breaks: a wreck the workspace lacks or that breaks (warnings: the model
    builds leaving nothing), each preset no game run has shown yet (a note: built without it), a blast's reach (with
    the model's geometry `geo`, on the model at its own size: how far beyond its sides, F-729)."""
    b = record.get('breaks') if isinstance(record.get('breaks'), dict) else None
    if b is None:
        return
    wid = asset_breaks.wreck_of(record)
    if wid:
        try:
            wreck = store.load('model', wid)
            if isinstance(wreck.get('breaks'), dict):
                result.warn('wreck-breaks', 'its wreck %s breaks itself, which a wreck may not: it builds leaving nothing '
                            '(mapmaker asset set %s --breaks off)' % (wid, wid), wreck=wid)
        except Exception as error:      # noqa: BLE001
            result.warn('model-wreck-missing', 'its wreck %s is not in the workspace (%s): it breaks and leaves nothing '
                        'until it is there (mapmaker asset import, or --breaks wreck=<another id>)'
                        % (wid, getattr(error, 'message', error)), wreck=wid)
    for kind in ('effect', 'blast'):
        name = b.get(kind)
        if name and break_presets.known(kind, name) and not break_presets.offered(kind, name):
            result.note('break-preset-waits', 'its %s preset %s is %s: it is built without it until then' % (
                kind, name, break_presets.STATUS_WORDS.get(break_presets.status(kind, name)[0], 'not offered yet')))
    if b.get('blast') and break_presets.known('blast', b['blast']):
        f = None
        if geo is not None:
            import model_breaks
            collision = record.get('collision') or {}
            f = model_breaks.footprint(geo, (1.0, 1.0, 1.0), collision.get('mode', 'none'), collision.get('cell'))
        far, damage = break_presets.reach(b['blast'], f)
        if break_presets.offered('blast', b['blast']) and break_presets.burns(b['blast'], b.get('burnsFirst')):
            result.warn('model-burn-replay', break_presets.BURN_REPLAY + ' Use --burns-first off.')
        result.warn('model-blast', 'it explodes as it breaks (%s), hurting soldiers and aliens and breaking what stands in '
                    'reach. Keep it away from where the squad starts and from objectives (mapmaker check says where one '
                    'stands too near)' % break_presets.words('blast', b['blast'], f),
                    blast=b['blast'], reach=far, damage=damage,
                    **({'beyond': list(break_presets.beyond(b['blast'], f))} if f else {}))


__all__ = ['OPTIONS', 'add_arguments', 'changed', 'check', 'given', 'show', 'wreck_tiles']
