"""The workspace's own assets (the asset library plan, 22.1 and 22.2): models made outside the game, materials and
saved looks, in the workspace's assets store (its settings' `assets`, `.mapmaker/assets`), read and written through
the editor's own store (tools/viewer/asset_store.py) and the one checked reader of a model (tools/bake/model_file.py).

    mapmaker asset list [<words>] [--type model|material|look]   the workspace's assets, newer or unreadable ones said
    mapmaker asset show <id> [--type ...]       one asset: its size in tiles and storeys, slots, limits, revision and
                                                digests, and how it breaks in battle (its wreck's tiles)
    mapmaker asset import <file> [<file> ...] [--preview]
                                                a self-contained .glb, or a .gltf with its files (those given, or its
                                                folder's), copied into the workspace as a new model, read through the
                                                checked reader first; --preview writes nothing; a bundle (.zip) is
                                                asset_bundle_commands.py's, with --keep-both or --replace
    mapmaker asset set <id> [--collision ...] [--cell ...] [--solids <file.json> [--solids-for <name>]]
                    [--density ...] [--charts ...] [--detail ...]
                    [--glow <slot>=<n>] [--backs <slot>=on|off] [--base <slot>=<base>] [--reset-slot <slot>]
                    [--breaks nothing|wreck=<id>|off] [--hit-points <n>] [--effect <preset>|none]
                    [--blast <preset>|none] [--burns-first on|off] [--wreck-offset ...] [--preview]
                                                change what a model is built as: its collision and cell (or boxes
                                                of its own: asset_solids.py), its light
                                                density and chart method, its detail level, a slot's glow strength, a
                                                double-sided slot's backs, a slot's base where more than one serves it,
                                                a slot back to the file's own, how it breaks in battle
                                                (asset_break_commands.py); a new revision, or with --preview nothing
                    [--material <slot>=<material>|file]   a slot built from a material made from pictures
    mapmaker asset check <id> [--type ...]      its files against their hashes, its model read again with the import's
                                                limits, and what the cache keeps of it made again where it is missing
    mapmaker asset new material <id> ...        a material made from pictures (material_commands.py, as are a
                                                material's show, set, check and delete)
    mapmaker asset new look <id> --from <key> --piece <target>
                                                a made wall's look kept (look_commands.py, as is a look's show)
    mapmaker asset delete <id> [--type ...]     into the deleted assets, what names a material said first

Everything here is the workspace's. The user's own asset library is read and written by asset_transfers.py alone:
`asset list --editor`, `asset fetch`, `asset import <id> --editor` (an offer, written only on the user's yes with
--proposal <reference> --apply) and `asset recover`. An asset is named by its id, local to its kind.
"""
from pathlib import Path

import paths
paths.use('viewer', 'bake')
import asset_model  # noqa: E402
import asset_store  # noqa: E402
import asset_break_commands  # noqa: E402
import asset_solids  # noqa: E402
import model_file  # noqa: E402
from projects import ProjectError  # noqa: E402

from command_results import CONFLICT, FAILED, UNAVAILABLE, USAGE, Result, Stop
from editor_client import MAIN
import workspace


def store_of(ws):
    """The workspace's asset store and its cache folder."""
    settings = ws.settings()
    return asset_store.AssetStore(settings['assets']), settings['cache']


def stopped(error):
    """A store's refusal as a command's: its words, its code and its numbers."""
    status = {400: USAGE, 404: UNAVAILABLE, 409: CONFLICT}.get(error.status, FAILED)
    extra = dict(error.extra)
    code = extra.pop('code', None) or 'asset'
    return Stop(status, error.message, code=code, **extra)


def _asset(args):
    ws = workspace.current(args)
    store, cache = store_of(ws)
    return ws, store, cache


def run_list(args):
    if getattr(args, 'editor', None):
        import asset_transfers
        return asset_transfers.run_editor_list(args)
    ws, store, _ = _asset(args)
    result = Result('asset list', str(ws.root))
    try:
        rows = store.list(args.type, args.words)
    except ProjectError as error:
        raise stopped(error)
    for row in rows:
        if row['state'] == 'newer':
            result.warn('newer', '%s %s was saved by a newer editor (schema %s): it is left as it is' % (
                row['kind'], row['id'], row.get('schemaVersion')), where=row['id'])
        elif row['state'] == 'unreadable':
            result.warn('unreadable', '%s %s can\'t be read: %s' % (row['kind'], row['id'], row.get('error')), where=row['id'])
    for found in store.recovered:
        result.note('recovered', 'a save that stopped was settled (%s): %s' % (found['state'], found['reason']))
    result.data.update(assets=rows, folder=str(store.root))
    kinds = sorted({r['kind'] for r in rows})
    result.summary = ('%d asset(s) here (%s).' % (len(rows), ', '.join(kinds)) if rows else
                      'No asset here%s.' % (' holds %s' % ' '.join(args.words) if args.words else ''))
    if not rows:
        result.next = 'mapmaker asset import <file> brings a model in (--preview first says what it would be)'
    return result


def _model_facts(store, cache, asset_id, result):
    """(record, the model as read, its geometry's facts, its limits, the digest, the files' bytes, its geometry) of a
    model."""
    record, files, digest = store.capture('model', asset_id)
    data = files['model.glb']
    model = model_file.read(data)
    geo, made = asset_model.cached(cache, digest, record, data)
    result.note('cache', 'its geometry was %s' % ('made and kept in the cache' if made else 'read from the cache'),
                where=str(asset_model.folder_of(cache, digest)) if cache else None)
    return record, model, asset_model.facts(geo), asset_model.limit_table(record, model, len(data)), digest, files, geo


def run_show(args):
    ws, store, cache = _asset(args)
    if args.type == 'material':
        import material_commands
        return material_commands.run_show(args, ws, store, cache)
    if args.type == 'look':
        import look_commands
        return look_commands.run_show(args, ws, store)
    result = Result('asset show', args.id)
    try:
        if args.type != 'model':
            record, files, digest = store.capture(args.type, args.id)
            result.data.update(kind=args.type, record=record, digest=digest)
            result.revision = record['revision']
            result.summary = '%s %s, "%s", revision %d.' % (args.type, args.id, record['name'], record['revision'])
            return result
        record, model, facts, limits, digest, files, geo = _model_facts(store, cache, args.id, result)
    except ProjectError as error:
        raise stopped(error)
    except model_file.ModelError as error:
        raise Stop(FAILED, 'its model no longer reads: %s' % error, code=error.code, next='mapmaker asset check %s' % args.id)
    for note in model['notes']:
        result.note(note['code'], note['message'], where=note['where'])
    result.revision = record['revision']
    result.data.update(kind='model', id=args.id, name=record['name'], tags=record['tags'], revision=record['revision'],
                       digest=digest, size=record['size'], pivot=record['pivot'], slots=record['slots'],
                       collision=record['collision'], light=record['light'], flags=record.get('flags'), facts=facts,
                       limits=limits, origin=record['origin'], licence=record.get('licence'), credits=record.get('credits'),
                       files={name: dict(record['files'][name]) for name in files},
                       pictures=[dict(name=i['name'], width=i['width'], height=i['height'], bytes=len(i['data']))
                                 for i in model['images']], record=record)
    result.data['materials'] = report_slots(result, geo.get('materials') or [], store=store)
    result.data['detail'] = report_detail(result, geo.get('detail'))
    # (the roles a placement takes before its own flags, as the Build writes them: a floor where it breaks into a
    # wreck, F-776)
    import piece_flags
    result.data['roles'] = piece_flags.model_roles(record)
    result.keep(store.place('model', args.id), 'the asset\'s folder')
    result.summary = ('model %s, "%s", revision %d: %s by %s tiles and %s storeys (%s levels) at size %g, %d triangles, '
                      '%d slot(s)' % (args.id, record['name'], record['revision'], facts['tiles'][0], facts['tiles'][1],
                                      facts['storeys'], facts['levels'], record['size'], facts['triangles'], facts['slots']))
    import model_tiles
    _report_solids(result, record)
    tiles = report_collision(result, record, geo)
    if tiles is not None:
        result.summary += '; on a tile corner %s' % model_tiles.words(tiles)
    breaking = asset_break_commands.show(result, store, cache, record, geo)
    result.summary += '. %s' % breaking if breaking else '; it stays whole in battle'
    weight = _forecast(record, files, digest, cache, result, ws.settings().get('game'))
    if weight:
        result.summary += '. ' + weight
    return result


def _report_solids(result, record):
    """Its own boxes (kept whatever its mode) as --solids takes them, in data.solids and a note."""
    solids = asset_solids.as_input(record['collision'].get('boxes'), record['pivot'])
    if not solids:
        return
    result.data['solids'] = solids
    built = record['collision']['mode'] == 'own'
    result.note('solids', 'its %d box(es) of its own%s (from its pivot at size 1, as --solids takes them): %s' % (
        len(solids), '' if built else ', kept but not built while its collision is %s' % record['collision']['mode'],
        '; '.join('%d: x %g to %g, y %g to %g, z %g to %g%s' % ((k + 1,) + tuple(b['box']) + (
            ', turned %g degrees' % b['turn'] if b.get('turn') else '',)) for k, b in enumerate(solids))))


def _forecast(record, files, digest, cache, result, game=None):
    """What one placement would add to a built map (model_forecast.py; `game` the workspace's game install, whose control
    instance gives each slot's material instance its bytes), in data.forecast and words; a build's `mapmaker check
    size` gives what it did add."""
    import made_model
    import model_forecast
    try:
        table, counted = model_forecast.forecast(record, files, digest, cache, instance=model_forecast.instance_bytes(game))
    except (made_model.ModelBuildError, ValueError) as error:
        result.note('no-forecast', 'what a placement would add to a map can\'t be worked out before a build: %s' % error)
        return None
    result.data['forecast'] = dict(table, counted=counted)
    mesh = counted['mesh']
    result.data['mesh'] = mesh
    result.note('mesh', 'its mesh at its own size: %d triangles, %d vertices with its identical corners joined (%d '
                'corners, three a triangle), in %d mesh(es); its lightmap of %d charts laid out by the %s method%s, %s '
                'texels at its light density' % (
                    mesh['triangles'], mesh['vertices'], mesh['corners'], counted['meshes'], mesh['charts'],
                    mesh['method'],
                    ' (%d islands split)' % mesh['split'] if mesh['method'] == 'first' and mesh['split'] else '',
                    ', '.join('%d by %d' % tuple(r) for r in mesh['rects'])))
    for method, why in mesh['tried']:
        result.note('light-charts-tried', 'its light charts by the %s method could not serve: %s' % (method, why))
    if mesh['method'] == 'second':
        # (its own unwrap kept, though in pieces too thin to light evenly at its density: stage C1, F-822)
        for words in mesh.get('thin') or ():
            result.note('light-charts-thin', 'its light charts: %s' % words)

    def mb(n):
        return '%.2f MB' % (n / 1048576) if n >= 104858 else '%.1f KB' % (n / 1024)
    result.note('forecast', 'one placement at its own size adds about %s to the map on disk and %s to the game\'s memory: '
                'its %d mesh(es)%s, %d texture(s) and %d material instance(s), the Build\'s own writers\' bytes; not '
                'counted: %s. A build\'s mapmaker check size <key> gives what it added' % (
                    mb(table['disk']), mb(table['memory']), counted['meshes'], ' with their collision' if counted['collision'] else '',
                    counted['textures'], counted['instances'], '; '.join(counted['left'])))
    return 'One placement adds about %s on disk and %s in the game\'s memory (meshes, textures%s)' % (
        mb(table['disk']), mb(table['memory']), ' and material instances' if counted['instances'] else '')


def _gltf_files(source, more):
    """(gltf's name, {name: size}, read) of a .gltf (or a folder holding one) and the files given with it
    (model_bundle's listing); a Stop where there is no one .gltf."""
    import model_bundle
    try:
        if more:
            sizes, gltf, where = model_bundle.files_listing([source] + list(more))
            return gltf, sizes, lambda name: Path(where[name]).read_bytes()
        folder = source if source.is_dir() else source.parent
        sizes = model_bundle.listing(folder)
        if source.is_dir():
            found = [n for n in sizes if n.lower().endswith('.gltf')]
            if len(found) != 1:
                raise Stop(USAGE, '%s holds %d .gltf files: name the one to import' % (source, len(found)),
                           code='bundle-gltf', next='mapmaker asset import <folder>/<model.gltf>')
            gltf = found[0]
        else:
            gltf = source.name
        return gltf, sizes, lambda name: (folder / name).read_bytes()
    except model_bundle.BundleError as error:
        raise Stop(FAILED, 'This model can\'t be imported: %s' % error, code=error.code,
                   next='fix the files as the message says and import again (nothing was written)')


def run_import(args):
    if getattr(args, 'editor', None):
        import asset_transfers
        return asset_transfers.run_offer(args)
    if args.apply or args.proposal is not None or args.as_id:
        raise Stop(USAGE, '--proposal, --apply and --as offer a model of the workspace to the user\'s library: give '
                   '--editor with them', code='usage', next='mapmaker asset import <id> --editor --proposal')
    # (a bundle: models and a prefab exported by the editor or by mapmaker asset export)
    if Path(args.file).suffix.lower() == '.zip':
        import asset_bundle_commands
        return asset_bundle_commands.run_bundle_import(args)
    if args.keep_both or args.replace:
        raise Stop(USAGE, '--keep-both and --replace answer a bundle\'s conflicts: a .glb or .gltf is imported as a new '
                   'model', code='usage', next='mapmaker asset import <bundle.zip> --keep-both')
    ws, store, _ = _asset(args)
    source = Path(args.file)
    result = Result('asset import', str(source))
    gltf = source.is_dir() or source.suffix.lower() == '.gltf' or bool(args.more)
    if not source.exists() or (not gltf and not source.is_file()):
        raise Stop(UNAVAILABLE, '%s is not a file' % source, code='missing', next='name the .glb or .gltf file to import')
    options = dict(name=args.name, tags=args.tag or (), licence=args.licence, credits=args.credits, asset_id=args.id,
                   preview=args.preview)
    try:
        if gltf:
            name, sizes, read = _gltf_files(source, args.more)
            if not getattr(args, 'as_one', False):
                # (a .gltf made one .glb first, as import_gltf makes it, to read its objects)
                import model_bundle
                made = model_bundle.bundle(name, sizes, read)
                if getattr(args, 'pair', False) or model_pair_of(made['glb']):
                    stored = model_bundle.stored_names(made['sources'])
                    extra = dict(files={stored[s['name']]: s['data'] for s in made['sources']},
                                 sources=[dict(file=stored[s['name']], name=s['name']) for s in made['sources']],
                                 notes=made['notes'])
                    return _import_pair(args, result, store, source, made['glb'], Path(name).name, extra, options)
            answer = store.import_gltf(name, sizes, read, **options)
        else:
            if not getattr(args, 'as_one', False) and (getattr(args, 'pair', False) or model_pair_of(source)):
                return _import_pair(args, result, store, source, source, source.name, None, options)
            answer = store.import_model(source, **options)
    except model_file.ModelError as error:
        raise Stop(FAILED, 'This model can\'t be imported: %s' % error, code=error.code,
                   next='fix the file as the message says and import it again (nothing was written)')
    except ProjectError as error:
        stop = stopped(error)
        if error.status == 422 and error.extra.get('where'):
            stop.next = 'fix the file as the message says and import it again (nothing was written)'
        raise stop
    for note in answer['facts']['notes']:
        result.note(note['code'], note['message'], where=note['where'])
    for row in answer['facts'].get('sources') or []:
        result.note('source', '%s keeps "%s" (%d bytes)' % (row['file'], row['name'], row['bytes']))
    report_slots(result, answer['facts'].get('slots') or [])
    levels = answer['facts'].get('detail')
    if levels:
        result.note('detail-levels', 'its parts are named as %d levels of detail (%s): the import builds level %d, the '
                    'finest, and lists the others (mapmaker asset set <id> --detail <level> builds another)' % (
                        len(levels['levels']), ', '.join('level %d %d triangles' % (r['level'], r['triangles'])
                                                         for r in levels['levels']), levels['finest']))
    facts = answer['facts']
    result.data.update(answer, file=str(source))
    if args.preview:
        if answer['exists']:
            result.warn('id-taken', 'the workspace has a model %s already: the import would be refused' % answer['id'])
        result.summary = ('Would import %s as model %s: %d triangles, %d slot(s), %.2f by %.2f by %.2f metres. Nothing '
                          'was written.' % (source.name, answer['id'], facts['triangles'], len(facts['slots']), *facts['size']))
        result.next = 'mapmaker asset import "%s"%s' % (source, ' --id <another id>' if answer['exists'] else '')
        return result
    result.revision = answer['revision']
    result.keep(store.place('model', answer['id']), 'the asset\'s folder')
    result.data['pair'] = None
    result.summary = 'Imported %s as model %s (revision %d, %d triangles); the workspace keeps its own copy.' % (
        source.name, answer['id'], answer['revision'], facts['triangles'])
    result.next = 'mapmaker asset show %s' % answer['id']
    if args.collision is not None or args.cell is not None or args.solids is not None:
        _import_collision(args, store, answer['id'], result)
    return result


def model_pair_of(source):
    """Whether the .glb `source` (a path or its bytes) holds a wreck beside its model (model_pair.halves); a file the
    reader refuses is left to the import to refuse."""
    import model_pair
    try:
        return model_pair.halves(source) is not None
    except (model_file.ModelError, OSError):
        return False


def _import_pair(args, result, store, source, data, file_name, extra, options):
    """A file holding a wreck beside its model imported as the two (asset_pairs.import_pair), said in the result."""
    import asset_pairs
    try:
        answer = asset_pairs.import_pair(store, data, file_name=file_name, extra=extra, **options)
    except ProjectError as error:
        stop = stopped(error)
        if error.extra.get('code') == 'no-pair':
            stop.next = 'mapmaker asset import "%s" --as-one' % source
        elif error.status == 422 and error.extra.get('where'):
            stop.next = 'fix the file as the message says and import it again (nothing was written)'
        raise stop
    pair, facts = answer['pair'], answer['facts']
    wreck = pair['wreck']
    for side, rec in (('model', answer), ('wreck', wreck)):
        for note in rec['facts']['notes']:
            result.note(note['code'], ('its wreck: ' if side == 'wreck' else '') + note['message'], where=note['where'])
    report_slots(result, facts.get('slots') or [])
    result.data.update({k: v for k, v in answer.items() if k != 'pair'}, file=str(source))
    result.data['pair'] = dict(wreck=dict(id=wreck['id'], name=wreck['name'], revision=wreck.get('revision'),
                                          exists=wreck.get('exists'), triangles=wreck['facts']['triangles']),
                               objects=pair['objects'], breaks=answer['record']['breaks'])
    objects = lambda side: ', '.join(pair['objects'][side][:6]) + (' ...' if len(pair['objects'][side]) > 6 else '')  # noqa: E731
    result.note('pair', 'the file holds a wreck beside its model: model %s from %s, its wreck %s from %s; it breaks at %d '
                'hit points and leaves the wreck where the file puts it (mapmaker asset set %s --hit-points <n>, '
                '--effect, --blast to change it; --as-one imports the whole file as one model)' % (
                    answer['id'], objects('whole'), wreck['id'], objects('wreck'), answer['record']['breaks']['hitPoints'],
                    answer['id']))
    if args.preview:
        for rid, taken in ((answer['id'], answer['exists']), (wreck['id'], wreck['exists'])):
            if taken:
                result.warn('id-taken', 'the workspace has a model %s already: the import would be refused' % rid)
        result.summary = ('Would import %s as model %s (%d triangles) and its wreck %s (%d triangles). Nothing was written.'
                          % (source.name, answer['id'], facts['triangles'], wreck['id'], wreck['facts']['triangles']))
        result.next = 'mapmaker asset import "%s"%s' % (source, ' --id <another id>' if answer['exists'] or wreck['exists'] else '')
        return result
    result.revision = answer['revision']
    result.keep(store.place('model', answer['id']), 'the asset\'s folder')
    result.keep(store.place('model', wreck['id']), 'its wreck\'s folder')
    result.summary = ('Imported %s as model %s (revision %d, %d triangles) and its wreck %s (revision %d, %d triangles): '
                      '%s breaks and leaves %s; the workspace keeps its own copies.' % (
                          source.name, answer['id'], answer['revision'], facts['triangles'], wreck['id'],
                          wreck['revision'], wreck['facts']['triangles'], answer['id'], wreck['id']))
    result.next = 'mapmaker asset show %s' % answer['id']
    if args.collision is not None or args.cell is not None or args.solids is not None:
        # (an import's collision options are the whole model's; its wreck keeps what the import gave it)
        _import_collision(args, store, answer['id'], result)
        result.note('pair-collision', 'the collision asked for is set on the whole model %s; its wreck %s keeps its own '
                    '(mapmaker asset set %s --collision ... to change it)' % (answer['id'], wreck['id'], wreck['id']))
    return result


def _import_collision(args, store, aid, result):
    """An import's --collision, --cell and --solids: the model just imported set so, as asset set does (its second
    revision), and its collision and tile forecast said."""
    _, _, cache = _asset(args)
    try:
        record = store.load('model', aid)
        new, said = changed_record(record, _SetOptions(args, aid), store)
        if not said:
            return
        answer = store.save('model', aid, new, expected=record['revision'])
        record, files, digest = store.capture('model', aid)
        geo, _ = asset_model.cached(cache, digest, record, files['model.glb'])
    except ProjectError as error:
        raise stopped(error)
    result.revision = answer['revision']
    result.data.update(revision=answer['revision'], digest=answer['digest'], changes=said)
    report_collision(result, record, geo, warn=True)
    result.summary += ' Then set: %s (revision %d).' % ('; '.join(said), answer['revision'])


class _SetOptions:
    """An import's arguments as asset set's changed_record reads them: its collision options, nothing else."""

    def __init__(self, args, aid):
        self.collision, self.cell, self.solids, self.solids_for, self.id = (
            args.collision, args.cell, args.solids, args.solids_for, aid)

    def __getattr__(self, name):
        return None


def run_check(args):
    ws, store, cache = _asset(args)
    result = Result('asset check', args.id)
    try:
        record, files, digest = store.capture(args.type, args.id)
    except ProjectError as error:
        raise stopped(error)
    result.revision = record['revision']
    result.data.update(kind=args.type, digest=digest, files=record.get('files') or {})
    if args.type == 'look':
        # (a saved look keeps no file: its record read whole by the store's rule, the materials it names said)
        import look_commands
        for r in look_commands.materials_of(store, record['choices']):
            if r.get('state') not in (None, 'held'):
                result.warn('look-material-%s' % r['state'], 'its %s names the material %s, which the workspace %s' % (
                    r['zone'], r['asset'], 'lacks' if r['state'] == 'missing' else 'holds at an older revision'), where=r['zone'])
        result.summary = 'look %s, revision %d: its record reads by the editor\'s rule.' % (args.id, record['revision'])
        return result
    result.note('files', 'its %d file(s) are the ones its record names' % len(files))
    if args.type == 'material':
        import material_commands
        return material_commands.run_check(args, result, record, files, cache)
    if args.type != 'model':
        result.summary = '%s %s, revision %d: its record and files read.' % (args.type, args.id, record['revision'])
        return result
    return _check_model(args, result, record, files, digest, cache, store)


SLOT_WARNINGS = ('slot-opaque', 'slot-glass', 'slot-base-unavailable', 'slot-backs-unavailable', 'slot-material-missing')
KINDS_WORDS = dict(OPAQUE='opaque', MASK='a cut-out', BLEND='see-through')


def _glass_binding(row, store):
    """A material from pictures replaces the glass as it does in model_edits.slot_plans. The cached row still
    describes the file's own slot, which Reset and the fallback for a missing binding need."""
    aid = (row.get('material') or {}).get('asset')
    if not aid or row.get('built') != 'BLEND' or store is None:
        return row
    import material_pictures
    try:
        store.load('material', aid)
    except ProjectError:
        notes = [n for n in row['notes'] if n['code'] != 'slot-library']
        notes.append(dict(code='slot-material-missing', words="Material %s is unavailable. The file's glass is used." % aid))
        return dict(row, notes=notes)
    base, route = material_pictures.USE_BASES['slot']
    return dict(row, built='OPAQUE', base=base, route=route, notes=[n for n in row['notes'] if n['code'] != 'slot-glass'])


def report_slots(result, rows, warn=False, store=None):
    """Each slot's kind as its file reads it and as it is built, its base and how it is written, its backs and the
    bases that serve it (model_slots.rows: material_bases.plan), then its notes (what its conversion changes or leaves
    out, including the fixed opacity of glass), each said with the slot's name; the rows back."""
    rows = [_glass_binding(row, store) for row in rows]
    for row in rows:
        if row.get('base'):
            read, built = row.get('alpha', 'OPAQUE'), row.get('built', 'OPAQUE')
            words = 'read %s%s, built %s on %s (%s)' % (
                KINDS_WORDS.get(read, read), ' (cut at %g)' % row['cutoff'] if read == 'MASK' and row.get('cutoff') is not None
                else '', KINDS_WORDS.get(built, built), row['base'], 'the control copied' if row.get('route') == 'copy'
                else 'written from names and values')
            if row.get('doubleSided'):
                words += ', double-sided: backs %s' % ('built' if row.get('backs') else 'off')
            if len(row.get('bases') or []) > 1:
                words += '; bases that serve it: %s' % ', '.join(row['bases'])
            result.note('slot', 'its slot "%s": %s' % (row['name'], words), slot=row['name'])
        for n in row.get('notes') or []:
            say = result.warn if warn and n['code'] in SLOT_WARNINGS else result.note
            say(n['code'], 'its slot "%s": %s' % (row['name'], n['words']), slot=row['name'])
    return rows


def report_detail(result, detail):
    """The model's levels of detail and the one built (asset_model.detail_of's `detail`), said; the record back."""
    if not detail or not detail.get('levels'):
        return None
    for n in detail.get('notes') or []:
        result.note(n['code'], n['words'])
    return detail


def tile_forecast(record, geo):
    """What one placement of the model at its pivot, unturned and at its own size, with the grid's tile lines through
    its pivot and flat ground at its foot, does to the tiles (model_tiles.of_asset, the Build's tile emulation on its
    collision: the asset view's Collision section says the same), or None where it has no collision."""
    import model_tiles
    return model_tiles.of_asset(record, geo)


def report_collision(result, record, geo, warn=False):
    """The model's collision (asset_model.collision_facts) and its tile forecast into data.collision and data.tiles,
    in words; `warn`: a closed passage and a cover gap as warnings (what can keep a soldier from a tile or from
    cover), else notes. A collision that can't be made is an error with its remedy."""
    import made_model
    import model_tiles
    facts = asset_model.collision_facts(geo['collision'])
    if facts is None or facts['mode'] != record['collision']['mode']:
        facts = asset_model.collision_facts(made_model.made_collision(geo, record['collision']['mode'],
                                                                       record['collision'].get('cell')))
    result.data['collision'] = facts
    if facts.get('error'):
        result.error(facts['error']['code'], facts['error']['message'])
        return None
    say = result.warn if warn else result.note
    for n in facts['notes']:
        code = n['code']
        (say if code in ('collision-closed', 'collision-given-none', 'collision-own-closed') else result.note)(code, n['words'])
    kind = {'boxes': 'filled boxes of %s units' % facts.get('cell'), 'given': 'the file\'s own solids',
            'hulls': 'a convex hull round each part', 'own': '%d box(es) of its own' % facts.get('given', 0),
            'none': 'none'}[facts['mode']]
    result.note('collision', 'its collision is %s: %d piece(s) (%d box(es), %d hull(s)), %d leak(s), %d closed '
                'space(s)' % (kind, facts['pieces'], facts['boxes'], facts['hulls'], len(facts['leaks']),
                              len(facts['closed'])))
    try:
        tiles = tile_forecast(record, geo)
    except made_model.ModelBuildError as error:
        result.error(error.code, str(error))
        return None
    if tiles is None:
        return None
    result.data['tiles'] = tiles
    result.note('tiles', 'placed with its pivot on a tile corner, unturned, on flat ground at its foot (a forecast: the '
                'Build\'s tile rule on its collision; a built map\'s tiles are read with mapmaker tactical): '
                + model_tiles.words(tiles))
    if tiles['gaps']:
        say('cover-gap', '%d tile(s) beside one it fills get no cover from it (a side 32 to 56 units into its tile, '
            'F-318), at %s: placed elsewhere on the grid, or turned, the sides fall otherwise' % (
                len(tiles['gaps']), ', '.join('%.0f, %.0f' % (g['at'][0], g['at'][1]) for g in tiles['gaps'][:6])))
    return tiles


def _check_model(args, result, record, files, digest, cache, store=None):
    data = files['model.glb']
    try:
        model = model_file.read(data)
        model_file.verify_pictures(model)
    except model_file.ModelError as error:
        result.error(error.code, str(error), where=error.where)
        result.summary = 'model %s no longer reads through the import\'s checks.' % args.id
        return result
    have = sorted(map(str, [s if s >= 0 else None for s in model['slots']]))
    if have != sorted(map(str, [s['source'] for s in record['slots']])):
        result.error('slots', 'its record\'s slots are not the materials its file\'s triangles take')
    limits = asset_model.limit_table(record, model, len(data))
    for name, row in limits.items():
        if not row['within']:
            result.error('limit-' + name, '%s: %d, more than the %d an import takes' % (name, row['found'], row['limit']))
    for note in model['notes']:
        result.note(note['code'], note['message'], where=note['where'])
    fresh = asset_model.geometry(record, data)
    geo, made = asset_model.cached(cache, digest, record, data)
    if not made and any((geo[k] != fresh[k]).any() for k in ('positions', 'normals', 'uvs')):
        result.error('cache-stale', 'the cache\'s geometry is not what the files make now')
    result.note('cache', 'its geometry was %s' % ('made again and kept in the cache' if made else
                                                  'read from the cache, as the files make it'))
    report_collision(result, record, geo, warn=True)
    result.data['materials'] = report_slots(result, geo.get('materials') or [], warn=True, store=store)
    if store is not None:
        asset_break_commands.check(result, store, record, geo)
    facts = asset_model.facts(geo)
    result.data.update(limits=limits, facts=facts)
    result.summary = 'model %s, revision %d: %s.' % (
        args.id, record['revision'], 'its files, limits and cached geometry hold' if not result.count('error') else
        'see the errors')
    return result


def _slot_index(record, word):
    """The index of the slot `word` names (its name, any case, or its number from 1), or a Stop naming the slots."""
    slots = record['slots']
    names = [s['name'] for s in slots]
    if word.isdigit() and 1 <= int(word) <= len(slots):
        return int(word) - 1
    found = [k for k, n in enumerate(names) if n.lower() == word.lower()]
    if len(found) == 1:
        return found[0]
    raise Stop(USAGE, 'the model has no slot "%s": its slots are %s (by name or number from 1)' % (
        word, ', '.join('%d "%s"' % (k + 1, n) for k, n in enumerate(names))), code='slot')


def changed_record(record, args, store=None):
    """(the record with the options' changes, [what changed in words]), nothing changed in `record` itself."""
    import copy
    new = copy.deepcopy(record)
    said = []
    asset_break_commands.changed(new, args, said, store)
    # (--solids sets the boxes and the mode together: asset_solids.change)
    if (args.collision is not None or args.cell is not None) and getattr(args, 'solids', None) is None:
        mode = args.collision or new['collision']['mode']
        coll = dict(mode=mode)
        cell = args.cell if args.cell is not None else new['collision'].get('cell')
        if mode == 'boxes':
            coll['cell'] = cell or asset_store.COLLISION_CELL
        elif args.cell is not None:
            raise Stop(USAGE, '--cell is the filled boxes\' cell: give it with --collision boxes, or to a model whose '
                       'collision is boxes', code='cell')
        # (its own boxes are kept whatever the mode, as the asset view keeps them: asset_solids.py)
        if new['collision'].get('boxes'):
            coll['boxes'] = new['collision']['boxes']
        if mode == 'own' and not coll.get('boxes'):
            raise Stop(USAGE, 'the model keeps no boxes of its own: give them with --solids <file.json>, or add them in '
                       'the asset view\'s Collision view (My boxes)', code='solids-none')
        if coll != new['collision']:
            said.append('collision %s -> %s' % (asset_solids.words(new['collision']), asset_solids.words(coll)))
            new['collision'] = coll
    asset_solids.change(new, args, said)
    if args.density is not None or args.charts is not None:
        light = dict(new['light'])
        if args.density is not None:
            light['density'] = args.density
        if args.charts is not None:
            if args.charts == 'auto':
                light.pop('charts', None)
            else:
                light['charts'] = args.charts
        if light != new['light']:
            said.append('light %s -> %s' % (_words(new['light']), _words(light)))
            new['light'] = light
    if args.detail is not None:
        if args.detail != 'all' and not args.detail.isdigit():
            raise Stop(USAGE, '--detail is a level\'s number (0 the finest) or all, not %r' % args.detail, code='detail')
        detail = None if args.detail == 'all' else dict(level=int(args.detail))
        if detail != new.get('detail'):
            said.append('detail %s -> %s' % ((new.get('detail') or {}).get('level', 'all'), args.detail))
            if detail is None:
                new.pop('detail', None)
            else:
                new['detail'] = detail
    for word in args.reset_slot or ():
        k = _slot_index(new, word)
        reset = asset_store.reset_slot(new['slots'][k])
        if reset != new['slots'][k]:
            said.append('slot "%s" back to the file\'s own' % new['slots'][k]['name'])
            new['slots'][k] = reset
    for item in args.glow or ():
        word, _, value = item.rpartition('=')
        if not word:
            raise Stop(USAGE, '--glow is <slot>=<strength> (a slot\'s name or number from 1), not %r' % item, code='glow')
        try:
            strength = float(value)
        except ValueError:
            raise Stop(USAGE, 'a glow strength is a number, not %r' % value, code='glow')
        k = _slot_index(new, word)
        slot = dict(new['slots'][k])
        if strength == 1.0:
            slot.pop('glow', None)
        else:
            slot['glow'] = strength
        if slot != new['slots'][k]:
            said.append('slot "%s" glow %g -> %g' % (slot['name'], new['slots'][k].get('glow', 1.0), strength))
            new['slots'][k] = slot
    for item in args.backs or ():
        word, _, value = item.rpartition('=')
        if not word or value not in ('on', 'off'):
            raise Stop(USAGE, '--backs is <slot>=on or <slot>=off (a slot\'s name or number from 1), not %r' % item,
                       code='backs')
        k = _slot_index(new, word)
        slot = dict(new['slots'][k])
        if value == 'on':
            slot['backs'] = True
        else:
            slot.pop('backs', None)
        if slot != new['slots'][k]:
            said.append('slot "%s" backs %s -> %s' % (slot['name'], 'on' if new['slots'][k].get('backs') else 'off', value))
            new['slots'][k] = slot
    for item in args.base or ():
        word, _, value = item.rpartition('=')
        if not word or (value not in asset_store.SLOT_BASES and value != 'default'):
            raise Stop(USAGE, '--base is <slot>=<base>, a base one of %s (or default), not %r' % (
                ', '.join(asset_store.SLOT_BASES), item), code='base')
        k = _slot_index(new, word)
        slot = dict(new['slots'][k])
        if value == 'default':
            slot.pop('base', None)
        else:
            slot['base'] = value
        if slot != new['slots'][k]:
            said.append('slot "%s" base %s -> %s' % (slot['name'], new['slots'][k].get('base', 'default'), value))
            new['slots'][k] = slot
    return new, said


def _words(value):
    return ', '.join('%s %s' % (k, v) for k, v in sorted(value.items()))


def run_set(args):
    ws, store, cache = _asset(args)
    # (a material from pictures: its own options, material_commands.py; an id that is a material and no model is one)
    kind = args.type or ('material' if store.place('material', args.id).exists()
                         and not store.place('model', args.id).exists() else 'model')
    import material_commands
    if kind == 'material':
        return material_commands.run_set(args, ws, store, cache)
    given = [r for r in material_commands.ROLE_OPTIONS + ('repeat', 'surface', 'size', 'normal_green', 'shine_value',
                                                           'glow_value', 'tint', 'drop', 'name')
             if r != 'glow' and getattr(args, r, None)] + [f for f in ('fit_across', 'tile') if getattr(args, f, False)]
    if given:
        raise Stop(USAGE, '--%s is a material\'s: give --type material, or name a material' % given[0].replace('_', '-'),
                   code='usage')
    result = Result('asset set', args.id)
    try:
        record = store.load('model', args.id)
    except ProjectError as error:
        raise stopped(error)
    new, said = changed_record(record, args, store)
    # (a slot bound to a material from pictures, or back to its file's own: --material <slot>=<material>|file)
    for item in args.material or ():
        word, _, value = item.rpartition('=')
        if not word or not value:
            raise Stop(USAGE, '--material is <slot>=<material id> or <slot>=file (a slot\'s name or number from 1), not %r'
                       % item, code='material')
        k = _slot_index(new, word)
        slot = dict(new['slots'][k])
        if value == 'file':
            slot.pop('material', None)
        else:
            try:
                bound = store.load('material', value)
            except ProjectError as error:
                raise Stop(UNAVAILABLE, 'the workspace holds no material %s to bind (%s)' % (value, error.message),
                           code='material-missing', next='mapmaker looks material --mine')
            slot['material'] = dict(asset=value, revision=bound['revision'])
        if slot != new['slots'][k]:
            said.append('slot "%s" material %s -> %s' % (
                slot['name'], (new['slots'][k].get('material') or {}).get('asset', 'the file\'s own'),
                'the file\'s own' if value == 'file' else value))
            new['slots'][k] = slot
    result.data.update(id=args.id, changes=said, before={k: record.get(k) for k in FIELDS},
                       after={k: new.get(k) for k in FIELDS})
    if not said:
        result.summary = 'Model %s, revision %d already has these settings.' % (args.id, record['revision'])
        result.revision = record['revision']
        return result
    if args.preview:
        result.summary = 'Would set model %s: %s. Nothing was written.' % (args.id, '; '.join(said))
        result.revision = record['revision']
        result.next = 'mapmaker asset set %s ... without --preview' % args.id
        return result
    try:
        answer = store.save('model', args.id, new, expected=record['revision'])
        record, files, digest = store.capture('model', args.id)
        geo, _ = asset_model.cached(cache, digest, record, files['model.glb'])
    except ProjectError as error:
        raise stopped(error)
    except model_file.ModelError as error:
        raise Stop(FAILED, 'the model no longer reads as set: %s' % error, code=error.code)
    result.revision = answer['revision']
    result.data.update(revision=answer['revision'], digest=answer['digest'])
    result.keep(store.place('model', args.id), 'the asset\'s folder')
    report_collision(result, record, geo, warn=True)
    result.data['materials'] = report_slots(result, geo.get('materials') or [], warn=True, store=store)
    result.data['detail'] = report_detail(result, geo.get('detail'))
    for n in answer.get('notes') or []:
        result.warn(n['code'], n['words'])
    asset_break_commands.check(result, store, record, geo)
    result.summary = 'Set model %s (revision %d): %s. A build takes it from now; one built before is stale.' % (
        args.id, answer['revision'], '; '.join(said))
    result.next = 'mapmaker asset show %s' % args.id
    return result


FIELDS = ('collision', 'light', 'detail', 'slots', 'breaks')


def add_commands(commands):
    commands.group('asset', 'The workspace\'s own assets (models made outside the game, materials and saved looks), and '
                   'the user\'s asset library through their editor')
    kinds = asset_store.KINDS
    p = commands.leaf('list', run_list, 'List the workspace\'s assets, or with --editor the user\'s', group='asset', description=(
        'List the workspace\'s own assets (its store: .mapmaker/assets), each with its kind, id, name, tags, revision and '
        'schema. One saved by a newer editor is listed as such and left as it is; one that can\'t be read is listed with '
        'why. A save that stopped part way is settled first. With --editor, the user\'s own asset library instead, read '
        'through their running editor and only read there: each model\'s id, name, tags, revision, content digest, size '
        'in tiles and storeys, triangles, what one placement adds to a map (on disk and in the game\'s memory), whether a '
        'page keeps unsaved changes of it, and what this workspace holds of it (the same model, an older copy, another '
        'model of its id); mapmaker asset fetch <id> --editor copies one here.'))
    p.add_argument('words', nargs='*', help='words the asset\'s name, id or tags must all hold (any case)')
    p.add_argument('--type', choices=kinds, help='only assets of this kind')
    p.add_argument('--editor', nargs='?', const=MAIN, metavar='<url>', help='the user\'s editor, on this computer (alone: '
                   '%s): list its asset library instead, only reading there' % MAIN)
    p = commands.leaf('show', run_show, 'Say what one of the workspace\'s assets is', group='asset', description=(
        'One asset of the workspace: a model\'s size in tiles (96 units across), levels (64 up) and storeys (three '
        'levels) at its size and pivot, its slots (each one\'s kind as its file reads it and as it is built, its base, '
        'its backs and the bases that serve it: data.materials), collision and light, each import limit beside what it comes to, its '
        'revision, its content digest and each file\'s SHA-256, and what the reader noted of its file. Its collision '
        '(data.collision: its mode, pieces, leaks and closed spaces; its own boxes in data.solids, as --solids takes them) '
        'and a forecast of the tiles one placement fills and '
        'gives cover to (data.tiles), and what one placement adds to a map (data.forecast). Its geometry is read from the '
        'cache, or made and kept there. A material made from pictures (--type material): each picture as read and as '
        'built, its normal map\'s green and what chose it, the uses it is built for and on what base, what it adds to a '
        'map at its sizes and at each smaller one (data.material.weight), and what names it (data.usedBy). A saved look '
        '(--type look): its base look, faces, trims, body and mapping in words (data.keeps), what each wall keeps of its '
        'own (data.left), and each material it names, one from pictures held here or not (data.materials).'))
    p.add_argument('id', help='the asset\'s id (mapmaker asset list gives them)')
    p.add_argument('--type', choices=kinds, default='model', help='its kind (default: model)')
    import material_commands
    material_commands.add_new(commands)
    p = commands.leaf('import', run_import, 'Copy a .glb or a .gltf into the workspace as a new model, or with --editor '
                      'offer a workspace model to the user\'s library', group='asset', description=(
        'Read a self-contained glTF binary file (.glb, as Blender exports one) through the editor\'s one checked reader '
        'and copy it into the workspace\'s assets as a new model: its id made from its name (or --id), size 1, pivot at '
        'the file\'s origin, a slot for each material its triangles take. A .gltf is read with the files it names: those '
        'given after it, or with none given the files of its folder (a folder may be given in its place when it holds '
        'one .gltf); only those files are opened (no address is fetched, no absolute, parent, drive or device path or '
        'link followed, names differing only in case refused), and they are made into one .glb and kept under the '
        'asset\'s source/. Refused, with what to do and nothing written, when the file is not one the reader takes: '
        'skins or shape keys, compression, more than 250,000 triangles (each instance counted), 16 materials, 4,096 '
        'pixels a picture\'s side or 256 MiB. --preview says what would be imported and writes nothing. The original '
        'files are never referred to again. A file whose top-level objects include some named <name>_wreck or '
        '<name>_destroyed (any case) beside others holds a model and its wreck: it is imported as two models, the whole '
        'one from the others (breaking at 90 hit points and leaving the other) and its wreck from those (id <id>-wreck, '
        'named "<name> wreck"), the wreck standing where the file puts it, both written together; --as-one imports the '
        'whole file as one model instead (--pair asks for the pair and refuses a file that holds none). '
        'files are never referred to again. --collision, --cell and --solids set its collision after the import, as '
        'mapmaker asset set does (its second revision); a file whose collision is a kit\'s list of boxes a model is read '
        'with --solids <file.json> (and --solids-for <name> where its key is not the model\'s name). '
        'A bundle (.zip: models and a prefab exported by the editor or by mapmaker asset export or prefab export '
        '--with-assets) is checked whole first (its manifest, every file\'s size and SHA-256, each model through the '
        'reader and the store\'s checks; a path outside it, a file cut short or larger than it may be refuses it whole), '
        'then each asset is judged against the workspace: new, the same (nothing written), the same content under another '
        'id (used in its place), or in conflict with one of its id, which stops it naming them unless --keep-both (the '
        'incoming one under a new id, the bundle\'s prefab pointed at it) or --replace (the workspace\'s next revision; '
        'the one before kept); never by a larger revision number. All of it is written together, or none. '
        'Before replacing, check --preview for the affected workspace projects and prefabs in each conflict\'s uses. '
        'With --editor <id> is a model of the workspace, offered to the user\'s own asset library through their running '
        'editor: the preview (--editor alone, or with --proposal) writes a proposal saying exactly what would be written '
        '(a new model, or a new revision over the user\'s revision N that the workspace\'s copy came from, with what '
        'differs: size, pivot, collision, light, slots, its files and their pictures; what a placement adds to a map) and '
        'names it by a reference, writing nothing there; --proposal <reference> --apply writes it, on the user\'s yes for '
        'that model, only while their library still holds what was reviewed (the revision, no unsaved changes kept by a '
        'page), the editor checking the same as it writes. A model of that id in their library that is another model, or '
        'one they saved since, is never written over: --as <id> offers it under another id (the workspace keeps a copy '
        'under that id for its maps to name). The model travels whole, with its kept source/ files. A material made from '
        'pictures (mapmaker asset new material) is offered the same way, its record and its pictures (--type material where '
        'a model has its id too); a model bound to one is offered after it. An offer cut short is settled by mapmaker asset '
        'recover, never by offering again.'))
    p.add_argument('file', type=Path, help='the .glb or .gltf file, or a folder holding one .gltf; with --editor, the id '
                   'of a model of the workspace')
    p.add_argument('more', type=Path, nargs='*', metavar='<file>',
                   help='a .gltf\'s files (its buffers and pictures), when not every file of its folder is to be read')
    p.add_argument('--preview', action='store_true', help='say what would be imported, and write nothing')
    pairing = p.add_mutually_exclusive_group()
    pairing.add_argument('--pair', action='store_true', help='a file holding a wreck beside its model (top-level objects '
                         'named <name>_wreck or <name>_destroyed): import it as the model and its wreck, refused when it '
                         'holds none (the default for such a file)')
    pairing.add_argument('--as-one', action='store_true', help='import the whole file as one model, a wreck it holds '
                         'included')
    p.add_argument('--keep-both', action='store_true', help='a bundle: keep the workspace\'s asset of a taken id and take '
                   'the incoming one under a new id')
    p.add_argument('--replace', action='store_true', help='a bundle: make the incoming asset of a taken id the workspace\'s '
                   'next revision of it')
    p.add_argument('--name', help='the asset\'s name (default: the file\'s name)')
    p.add_argument('--id', help='its id (default: one made from its name)')
    p.add_argument('--tag', action='append', metavar='<tag>', help='a tag (again for each)')
    p.add_argument('--licence', help='the licence it came with')
    p.add_argument('--credits', help='who made it, as they want to be credited')
    p.add_argument('--collision', choices=asset_store.COLLISION_MODES, help='its collision\'s mode, set after the import '
                   '(its second revision), as asset set sets it')
    p.add_argument('--cell', type=int, choices=asset_store.COLLISION_CELLS, help='the filled boxes\' cell, in units')
    asset_solids.add_arguments(p)
    p.add_argument('--editor', nargs='?', const=MAIN, metavar='<url>', help='offer the workspace\'s model <id> to the '
                   'user\'s asset library through their editor, on this computer (alone: %s)' % MAIN)
    p.add_argument('--as', dest='as_id', metavar='<id>', help='with --editor: the id it takes in the user\'s library '
                   '(default: its own)')
    p.add_argument('--proposal', nargs='?', const='', metavar='<reference>', help='with --editor: alone, preview the offer '
                   'and write its proposal; with the reference the preview named and --apply, write it')
    p.add_argument('--apply', action='store_true', help='with --editor and --proposal <reference>: write the offer (only on '
                   'the user\'s yes)')
    p.add_argument('--type', choices=('model', 'material', 'look'), help='with --editor: the kind of the asset offered '
                   '(default: the workspace\'s model of that id, else its material made from pictures; a saved look: '
                   'look, its record alone, the materials from pictures it names said and offered on their own)')
    p = commands.leaf('set', run_set, 'Change what one of the workspace\'s models is built as', group='asset',
                      description=(
        'Change what a model of the workspace is built as, in a new revision of its asset (the store\'s checks, as an '
        'editor\'s save): its collision (given: the file\'s UCX_/UBX_ helpers; boxes: filled boxes of --cell 12, 24 or 48 '
        'units; hulls: a convex hull a part; own: boxes of its own, given with --solids <file.json> (a list of {"box": '
        '[min X, max X, min Y, max Y, min Z, max Z], "turn": <degrees>} in game units from its pivot at size 1, or an '
        'object keyed by models\' names, --solids-for picking one), kept on the mesh when its size or pivot changes, a '
        'turned one built as its hull, a space they fill that the drawing leaves open warned of; none), its light density (lightmap texels a unit, 0.001 to 4) and the way '
        'its light charts are laid (auto, or second, first or split to ask for one), its detail level where its file '
        'names levels (a number, or all), a slot\'s glow strength (--glow <slot>=<strength>, the game\'s EmsValue, 0 to '
        '16), a double-sided slot\'s backs (--backs <slot>=on: its faces drawn again from behind, in light charts of '
        'their own; off by default, when its backs are not drawn), a slot\'s base where more than one serves it '
        '(--base <slot>=<base>: PROP_Objects, PROP_DifOpc_Nrm, PROP_DifEms_Nrm or PROP_Glass; default its kind\'s; '
        'asset show lists the ones that serve each slot) and a slot back to the file\'s own material, glow, backs and '
        'base (--reset-slot). A BLEND slot builds as glass on PROP_Glass with one tint and fixed opacity 0.1. '
        'Use asset check to see which details are lost. The command reports what changed, the collision and its tile '
        'forecast and each slot as asset show does; a build made before is stale. --preview writes nothing. Nothing is '
        'changed by itself: a mode, a cell, a level or a base is the one given. How it breaks in battle: --breaks '
        'nothing (it breaks leaving nothing), --breaks wreck=<id> (leaving the workspace\'s model <id> where it stood, '
        'placed by --wreck-offset move=<x>,<y>,<z>, turn=<degrees>, size=<s>), --breaks off (it stays whole); its '
        '--hit-points (a placement\'s durability goes over them), an --effect and a --blast preset by name (or none) and '
        'whether a blast burns a turn first (--burns-first on|off). Loading after a blast can restart that fire and '
        'sound and replay damage. Use off to avoid the fire. A preset no game run has shown yet is kept and built '
        'without it, said; a blast is warned of with its reach. --material <slot>=<material> builds a slot from one of '
        'the workspace\'s materials made from pictures (on PROP_Objects, opaque), <slot>=file from the file\'s own '
        'again. A material (--type material, or an id that is a material) takes the options of asset new material: a '
        'picture given again replaces its role\'s, --drop takes one out, --tile repeats it both ways again.'))
    p.add_argument('id', help='the model\'s or material\'s id (mapmaker asset list gives them)')
    p.add_argument('--type', choices=('model', 'material'), help='its kind (default: a model, or a material of that id)')
    p.add_argument('--material', action='append', metavar='<slot>=<material>|file', help='a model\'s slot built from a '
                   'material made from pictures, or from its file\'s own again (again for each)')
    material_commands.add_set_options(p)
    p.add_argument('--collision', choices=asset_store.COLLISION_MODES, help='its collision\'s mode')
    p.add_argument('--cell', type=int, choices=asset_store.COLLISION_CELLS, help='the filled boxes\' cell, in units')
    asset_solids.add_arguments(p)
    p.add_argument('--density', type=float, metavar='<texels a unit>', help='its light density (0.001 to 4)')
    p.add_argument('--charts', choices=asset_store.LIGHT_CHARTS, help='how its light charts are laid (auto: in order)')
    p.add_argument('--detail', metavar='<level>|all', help='the detail level built, or all')
    p.add_argument('--glow', action='append', metavar='<slot>=<strength>', help='a slot\'s glow strength (again for each); '
                   'a material\'s: its grey glow picture, <file>')
    p.add_argument('--backs', action='append', metavar='<slot>=on|off', help='a double-sided slot\'s backs drawn or not '
                   '(again for each)')
    p.add_argument('--base', action='append', metavar='<slot>=<base>', help='a slot\'s base, or default (again for each)')
    p.add_argument('--reset-slot', action='append', metavar='<slot>', help='a slot back to the file\'s own (again for '
                   'each)')
    asset_break_commands.add_arguments(p)
    p.add_argument('--preview', action='store_true', help='say what would change, and write nothing')
    p = commands.leaf('check', run_check, 'Check one of the workspace\'s assets', group='asset', description=(
        'Check one asset of the workspace: every file against the SHA-256 its record names, a model read again through '
        'the checked reader with the import\'s limits (each limit beside what it comes to), its slots against its file, '
        'and its geometry in the cache, made again where it is missing or damaged and compared with what the files make '
        'now; each slot\'s kind as read and as built, its base and its notes, a cut-out, glass or backs built otherwise '
        'than its file draws them warned of. Its collision is made by its mode (filled boxes, the file\'s helpers, a hull per '
        'part, boxes of its own or none): a passage the boxes close or its own boxes fill, a file that gives no usable helper and a cover gap are warned of, a leak noted; and the tiles one '
        'placement at its pivot on a tile corner fills, gives cover to or leaves without cover are forecast by the Build\'s '
        'tile rule (data.tiles). A material (--type material): its files, each picture read whole by the one reader and '
        'each texture made with its mips.'))
    p.add_argument('id', help='the asset\'s id')
    p.add_argument('--type', choices=kinds, default='model', help='its kind (default: model)')
    material_commands.add_delete(commands, kinds)
