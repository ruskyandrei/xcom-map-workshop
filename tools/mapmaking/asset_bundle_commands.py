"""Bundles of the workspace's assets (the asset library plan, 5 and 22.2): a model, or a prefab with the models it places,
written as one file to pass on, and a bundle taken into the workspace, through the editor's own bundle format and
checks (tools/viewer/asset_bundles.py, asset_exchange.py) and its stores' one write of several assets together
(AssetStore.commit_many).

    mapmaker asset export <id> [--type model|material] [--out <file>]
                                                the model as a bundle (.zip): its record, its file and the files it
                                                was made from (and the materials from pictures its slots are bound to),
                                                with a manifest of their sizes and SHA-256s; the same content makes the
                                                same bytes; or a material made from pictures alone, its record and its
                                                pictures. Default: <workspace>/bundles/<name>.zip
    mapmaker asset import <bundle.zip> [--keep-both | --replace] [--preview]
                                                a bundle checked whole, then each model and the prefab judged against
                                                the workspace: new, the same (nothing written), the same content under
                                                another id (used), or in conflict with one of its id, which stops the
                                                import naming them unless --keep-both (the incoming one under a new id,
                                                the prefab's references remapped) or --replace (its next revision; the
                                                one before kept); then all written together or none
    mapmaker prefab export <prefab> [--with-assets] [--out <file>]
                                                the prefab as its file (.json, its models named by id only, as the
                                                editor's Export without its models), or with --with-assets as a bundle
                                                with every model it places, once each

A bundle is the user's to pass to their editor (its Open window's Import… takes it); an agent's offer to the user's
library sends one model at a time (mapmaker asset import <id> --editor) and a prefab by mapmaker prefab import.
"""
import json
from pathlib import Path

import paths
paths.use('viewer', 'bake')
import asset_bundles  # noqa: E402
import asset_exchange  # noqa: E402
import atomic_files  # noqa: E402
import prefabs as prefab_store  # noqa: E402
from projects import ProjectError  # noqa: E402

from command_results import CONFLICT, UNAVAILABLE, USAGE, Result, Stop
import asset_commands
import prefab_commands
import workspace

FOLDER = 'bundles'


def _out(ws, given, name):
    """Where a bundle or a prefab's file goes: --out, else <workspace>/bundles/<name>."""
    path = Path(given) if given else ws.root / FOLDER / name
    if path.exists() and path.is_dir():
        path = path / name
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _left_out(result, manifest):
    for m in manifest.get('missing') or []:
        result.warn('left-out', '%s %s is not in it: %s' % (m['kind'], m['id'], m.get('words') or 'the workspace lacks it'),
                    where=m['id'])


def run_export(args):
    ws = workspace.current(args)
    store, _ = asset_commands.store_of(ws)
    result = Result('asset export', args.id)
    # (the kind: --type, else the workspace's model of that id, else its material made from pictures)
    kind = getattr(args, 'type', None) or ('material' if not store.place('model', args.id).is_dir()
                                           and store.place('material', args.id).is_dir() else 'model')
    try:
        data, manifest = {'model': asset_bundles.of_model, 'material': asset_bundles.of_material,
                          'look': asset_bundles.of_look}[kind](store, args.id)
    except ProjectError as error:
        raise asset_commands.stopped(error)
    # (a look's bundle names it last, after the materials from pictures it names)
    row = manifest['contents'][-1 if kind == 'look' else 0]
    path = _out(ws, args.out, '%s.zip' % asset_exchange.file_word(row['name']))
    atomic_files.write_bytes(path, data)
    result.keep(path, 'the bundle')
    _left_out(result, manifest)
    result.data.update(file=str(path), bytes=len(data), manifest=manifest, kind=kind)
    result.revision = row['revision']
    carried = [c for c in manifest['contents'] if c['kind'] == 'material' and c is not row]
    result.summary = 'Exported %s %s (revision %d) as %s: %d bytes, %d file(s)%s.' % (
        kind, args.id, row['revision'], path.name, len(data), len(row['files']),
        ', with the material(s) %s (%s)' % ('it names' if kind == 'look' else 'its slots are bound to',
                                           ', '.join(c['id'] for c in carried)) if carried else '')
    result.next = 'the user imports it on their editor\'s Open window (Assets side, Import...); a workspace with mapmaker ' \
                  'asset import "%s"' % path
    return result


def run_prefab_export(args):
    ws = workspace.current(args)
    prefabs = prefab_store.PrefabStore(ws.prefabs)
    entry = prefab_commands.find_prefab(prefabs.list(), args.prefab)
    store, _ = asset_commands.store_of(ws)
    result = Result('prefab export', entry['id'])
    try:
        document = prefabs.load(entry['id'])
        models = asset_bundles.model_ids(document)
        if args.with_assets:
            data, manifest = asset_bundles.of_prefab(prefabs, store, entry['id'], True)
            name = '%s.zip' % asset_exchange.file_word(document.get('name'))
        else:
            data = (json.dumps(document, indent=1, ensure_ascii=False) + '\n').encode('utf-8')
            manifest = dict(missing=[dict(kind=k, id=m, words='named by id only: whoever imports it needs it in their '
                                                                'own library (--with-assets carries it)')
                                     for k, ids in (('model', models), ('material', asset_bundles.material_ids(document)))
                                     for m in ids])
            name = '%s.json' % asset_exchange.file_word(document.get('name'))
    except ProjectError as error:
        raise asset_commands.stopped(error)
    path = _out(ws, args.out, name)
    atomic_files.write_bytes(path, data)
    result.keep(path, 'the bundle' if args.with_assets else 'the prefab\'s file')
    _left_out(result, manifest)
    result.revision = document.get('revision')
    result.data.update(file=str(path), bytes=len(data), models=models, withAssets=bool(args.with_assets),
                       **({'manifest': manifest} if args.with_assets else {'missing': manifest['missing']}))
    carried = sum(1 for c in manifest.get('contents') or [] if c['kind'] == 'model') if args.with_assets else 0
    result.summary = 'Exported prefab "%s" (revision %s) as %s: %d bytes%s.' % (
        document.get('name'), document.get('revision'), path.name, len(data),
        ', with %d model(s)' % carried if args.with_assets else (', its %d model(s) named by id only' % len(models) if models else ''))
    if models and not args.with_assets:
        result.next = 'mapmaker prefab export "%s" --with-assets carries its models too' % args.prefab
    return result


def _choices(judged, args):
    """{key: keep | replace} for each conflict, as the flags say; a Stop naming them where none is given."""
    rows = _judged(judged)
    conflicts = [r for r in rows if r['state'] == 'conflict']
    if not conflicts:
        return {}
    if not args.keep_both and not args.replace:
        raise Stop(CONFLICT, 'the workspace holds %s already, as other content: nothing was written' % ', '.join(
            '%s %s (revision %s here)' % (r['kind'], r['id'], (r.get('here') or {}).get('revision')) for r in conflicts),
            code='bundle-conflict', conflicts=[r['key'] for r in conflicts],
            next='mapmaker asset import "%s" --keep-both (each incoming one under a new id), or --replace (each the next '
                 'revision of the workspace\'s; the one before kept)' % args.file)
    choice = 'keep' if args.keep_both else 'replace'
    refused = [r for r in conflicts if choice not in r.get('choices', ())]
    if refused:
        raise Stop(CONFLICT, '%s can\'t be replaced (the workspace\'s is newer or can\'t be read): nothing was written'
                   % ', '.join(r['key'] for r in refused), code='bundle-conflict',
                   next='mapmaker asset import "%s" --keep-both' % args.file)
    return {r['key']: choice for r in conflicts}


def _judged(judged):
    """Every asset of a bundle's plan: its models, its materials made from pictures, its saved look and its prefab."""
    return judged['models'] + list(judged.get('materials') or []) + list(judged.get('looks') or []) + (
        [judged['prefab']] if judged['prefab'] else [])


def run_bundle_import(args):
    """`mapmaker asset import <bundle.zip>` (asset_commands.run_import hands a .zip here)."""
    if args.keep_both and args.replace:
        raise Stop(USAGE, '--keep-both and --replace each answer every conflict: give one', code='usage')
    ws = workspace.current(args)
    store, cache = asset_commands.store_of(ws)
    prefabs = prefab_store.PrefabStore(ws.prefabs)
    source = Path(args.file)
    result = Result('asset import', str(source))
    if not source.is_file():
        raise Stop(UNAVAILABLE, '%s is not a file' % source, code='missing', next='name the bundle (.zip) to import')
    try:
        checked = asset_bundles.read(source, asset_exchange.IMPORT_BYTES)
    except asset_bundles.BundleRefused as error:
        stop = asset_commands.stopped(error)
        stop.next = error.extra.get('remedy')
        raise stop
    judged = asset_exchange.plan(checked, store, prefabs)
    rows = _judged(judged)
    for r in judged['missing']:
        result.warn('missing', '%s %s: %s' % (r['kind'], r['id'], r['words']), where=r['id'])
    result.data.update(file=str(source), plan=judged, editor=checked['manifest'].get('editor'))
    if args.preview:
        result.summary = 'The bundle holds %s. Nothing was written.' % '; '.join(
            '%s %s: %s' % (r['kind'], r['id'], r['state']) for r in rows)
        conflicts = [r for r in rows if r['state'] == 'conflict']
        if conflicts:
            result.next = 'mapmaker asset import "%s" --keep-both, or --replace' % source
        return result
    choices = _choices(judged, args)
    seen = {r['key']: dict(state=r['state'], revision=(r.get('here') or {}).get('revision')) for r in rows}
    try:
        items, prefab, outcome, look = asset_exchange.resolve(checked, judged, store, prefabs, choices, seen)
        answer = store.commit_many(items, prefab, look=look) if items or prefab or look else dict(assets=[], prefab=None)
    except ProjectError as error:
        raise asset_commands.stopped(error)
    for note in answer.get('notes') or []:
        result.note('kept', note)
    result.data.update(imported=outcome)
    written = [o for o in outcome if o['action'] in ('add', 'kept both', 'replaced')]
    for o in written:
        if o['kind'] in ('model', 'material', 'look'):
            result.keep(store.place(o['kind'], o['id']), '%s %s' % (o['kind'], o['id']))
    result.summary = ('Imported %s.' % ', '.join('%s %s (%s)' % (o['kind'], o.get('name') or o['id'], o['action']) for o in written)
                      if written else 'The workspace holds all of it already: nothing was written.')
    model = next((o['id'] for o in written if o['kind'] == 'model'), None)
    look = next((o['id'] for o in written if o['kind'] == 'look'), None)
    result.next = ('mapmaker asset show %s' % model if model else 'mapmaker asset show %s --type look' % look if look
                   else 'mapmaker prefab list')
    return result


def add_commands(commands):
    p = commands.leaf('export', run_export, 'Write one of the workspace\'s models as a bundle to pass on', group='asset',
                      description=(
        'Write a model of the workspace as a bundle: one .zip holding its record, its model.glb and the files it was made '
        'from (a .gltf\'s, under source/), a README and a manifest (bundle.json: the editor\'s version, each file\'s path, '
        'size and SHA-256, the model\'s content digest, licence and credits). Nothing of the game, of the cache or of the '
        'workspace\'s bookkeeping goes in, and no folder of this computer; the same content makes the same bytes. The user '
        'imports it in their editor (the Open window\'s Assets side, Import...); another workspace with mapmaker asset '
        'import <bundle.zip>. Default: <workspace>/bundles/<its name>.zip. A model whose slots are bound to materials '
        'made from pictures carries them; a material made from pictures is exported alone the same way (its record and '
        'its pictures; --type material where a model has its id too). A saved look (--type look) is exported with the '
        'materials from pictures it names (the game\'s go by name); a look in the user\'s editor is on the Assets side.'))
    p.add_argument('id', help='the model\'s, the material\'s or the look\'s id (mapmaker asset list gives them)')
    p.add_argument('--type', choices=('model', 'material', 'look'), help='its kind (default: the workspace\'s model of that '
                   'id, else its material)')
    p.add_argument('--out', type=Path, metavar='<file>', help='where to write it (a .zip; a folder takes its name)')
    p = commands.leaf('export', run_prefab_export, 'Write one of the workspace\'s prefabs to a file to pass on, with its '
                      'models or not', group='prefab', description=(
        'Write a prefab of the workspace\'s library to a file: its .json alone (its models named by id only, as the '
        'editor\'s Export without them: whoever imports it needs those models in their own library, each named as left '
        'out), or with --with-assets a bundle (.zip) holding the prefab and every model it places, once each, as mapmaker '
        'asset export writes one (a model the workspace lacks is named as left out). Default: <workspace>/bundles/.'))
    p.add_argument('prefab', help='the prefab\'s id, or its exact name (mapmaker prefab list)')
    p.add_argument('--with-assets', action='store_true', help='a bundle with the models it places (default: its file alone)')
    p.add_argument('--out', type=Path, metavar='<file>', help='where to write it (a folder takes its name)')


__all__ = ['FOLDER', 'add_commands', 'run_bundle_import', 'run_export', 'run_prefab_export']
