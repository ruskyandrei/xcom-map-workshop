"""Bundles of the workspace's assets (the asset library plan, 5 and 22.2): an asset, a pack of selected assets,
or a prefab with the models it places, written as one file to pass on, and a bundle taken into the workspace through
the editor's bundle format and checks (tools/viewer/asset_bundles.py, asset_packs.py, asset_exchange.py) and
its stores' one write of several assets together
(AssetStore.commit_many).

    mapmaker asset export --select <kind/id> [--select <kind/id> ...] [--preview] [--stamp <stamp>] [--out <file>]
                                                one checked pack of models, materials and saved looks, with their
                                                dependencies. --preview checks without writing, --stamp holds an
                                                export to the reviewed contents.
    mapmaker asset export <id> [--type model|material|look] [--preview] [--out <file>]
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
                                                the prefab as JSON with asset IDs or, with --with-assets, a bundle
                                                with each available model and picture material once

A bundle is the user's to pass to their editor (its Open window's Import… takes it); an agent's offer to the user's
library sends one model at a time (mapmaker asset import <id> --editor) and a prefab by mapmaker prefab import.
"""
import json
from pathlib import Path

import paths
paths.use('viewer', 'bake')
import asset_bundles  # noqa: E402
import asset_exchange  # noqa: E402
import asset_packs  # noqa: E402
import atomic_files  # noqa: E402
import prefabs as prefab_store  # noqa: E402
from projects import ProjectError, ProjectStore  # noqa: E402

from command_results import CONFLICT, UNAVAILABLE, USAGE, Result, Stop
import asset_commands
import prefab_commands
import workspace

FOLDER = 'bundles'


def _out(ws, given, name, preview=False):
    """Where a bundle or a prefab's file goes: --out, else <workspace>/bundles/<name>."""
    path = Path(given) if given else ws.root / FOLDER / name
    if path.exists() and path.is_dir():
        path = path / name
    if not preview:
        path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _left_out(result, manifest):
    for m in manifest.get('missing') or []:
        result.warn('left-out', '%s %s is not in it: %s' % (m['kind'], m['id'], m.get('words') or 'the workspace lacks it'),
                    where=m['id'])


def run_export(args):
    ws = workspace.current(args)
    store, _ = asset_commands.store_of(ws)
    if args.select:
        if args.id is not None or args.type:
            raise Stop(USAGE, 'Give each pack entry as --select kind/id. The single ID and --type are for one asset.',
                       code='usage', next='mapmaker asset export --select model/crate --select look/brick --preview')
        return _pack(ws, store, args)
    if args.id is None or args.stamp is not None:
        raise Stop(USAGE, 'Give an asset ID or use --select for a pack. Only packs take --stamp.',
                   code='usage', next='mapmaker asset export --help')
    result = Result('asset export', args.id)
    try:
        kind = args.type or ('material' if not store.place('model', args.id).is_dir()
                             and store.place('material', args.id).is_dir() else 'model')
        data, manifest = {'model': asset_bundles.of_model, 'material': asset_bundles.of_material,
                          'look': asset_bundles.of_look}[kind](store, args.id)
    except ProjectError as error:
        raise asset_commands.stopped(error)
    # A model's wreck can precede it in the manifest.
    row = next(r for r in manifest['contents'] if r['kind'] == kind and r['id'] == args.id)
    path = _out(ws, args.out, '%s.zip' % asset_exchange.file_word(row['name']), args.preview)
    _left_out(result, manifest)
    result.data.update(file=str(path), bytes=len(data), manifest=manifest, kind=kind)
    result.revision = row['revision']
    if args.preview:
        result.data['preview'] = True
        result.summary = 'Would export %s (%d bytes) with %s. Nothing was written.' % (
            path.name, len(data), ', '.join('%s/%s' % (c['kind'], c['id']) for c in manifest['contents']))
        result.next = 'Repeat without --preview to write the bundle.'
        return result
    atomic_files.write_bytes(path, data)
    result.keep(path, 'the bundle')
    carried = [c for c in manifest['contents'] if c['kind'] == 'material' and c is not row]
    result.summary = 'Exported %s %s (revision %d) as %s: %d bytes, %d file(s)%s.' % (
        kind, args.id, row['revision'], path.name, len(data), len(row['files']),
        ', with the material(s) %s (%s)' % ('it names' if kind == 'look' else 'its slots are bound to',
                                           ', '.join(c['id'] for c in carried)) if carried else '')
    result.next = 'the user imports it on their editor\'s Open window (Assets side, Import...); a workspace with mapmaker ' \
                  'asset import "%s"' % path
    return result


def _pack(ws, store, args):
    """Use the same saved assets, dependency checks and ZIP as Open → Assets → Export pack."""
    if args.out and not args.out.is_dir() and args.out.suffix.lower() != '.zip':
        raise Stop(USAGE, 'Give --out a .zip filename or an existing folder to make the pack importable.',
                   code='usage', next='Use --out assets.zip or omit --out to save under bundles/.')
    try:
        data, preview = asset_packs.prepare(store, args.select)
        if args.stamp is not None:
            asset_packs.check_stamp(preview, args.stamp)
    except ProjectError as error:
        stop = asset_commands.stopped(error)
        if stop.code == 'changed':
            stop.next = 'Repeat with --preview and without --stamp to review the current contents.'
        else:
            stop.next = error.extra.get('remedy') or 'Check the saved IDs with mapmaker asset list and preview the selection again.'
        raise stop
    path = _out(ws, args.out, preview['file'], args.preview)
    result = Result('asset export', str(path))
    result.data.update(preview)
    result.data.update(file=str(path), kind='pack', preview=args.preview, bytes=len(data))
    selected = set(preview['selected'])
    for row in preview['contents']:
        key = '%s/%s' % (row['kind'], row['id'])
        if key not in selected:
            result.note('included', '%s is required by %s.' % (key, ', '.join(row['requiredBy'])))
        elif args.preview:
            result.note('selected', '%s (revision %d, %d bytes)' % (key, row['revision'], row['bytes']))
    if preview['gameReferences']:
        result.note('game-assets', 'The receiving installation supplies the referenced game assets.')
    if preview['bundleVersion'] > 1:
        result.note('bundle-version', 'Several saved looks need an editor that reads version 2 bundles.')
    result.summary = '%s %s (%d bytes). %d selected, %d included automatically.' % (
        'Would export' if args.preview else 'Exported', path.name, len(data), len(selected), len(preview['contents']) - len(selected))
    if args.preview:
        result.next = 'Repeat without --preview and add --stamp %s to export exactly this pack.' % preview['stamp']
    else:
        atomic_files.write_bytes(path, data)
        result.keep(path, 'asset pack')
        result.next = 'Open → Assets → Import… in the editor, or mapmaker asset import "%s" --preview in a workspace.' % path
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
    rows = manifest['contents'] if args.with_assets else manifest['missing']
    counts = []
    for kind in ('model', 'material'):
        n = sum(c['kind'] == kind for c in rows)
        if n:
            counts.append('%d %s%s' % (n, kind, '' if n == 1 else 's'))
    result.summary = 'Exported prefab "%s" (revision %s) as %s (%d bytes).' % (
        document.get('name'), document.get('revision'), path.name, len(data))
    if counts:
        result.summary += (' Includes %s.' if args.with_assets else ' References %s by ID only.') % ' and '.join(counts)
    if counts and not args.with_assets:
        result.next = 'mapmaker prefab export "%s" --with-assets includes the available assets' % args.prefab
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
    """Every asset of a bundle's plan, including all saved looks and the optional prefab."""
    return judged['models'] + list(judged.get('materials') or []) + list(judged.get('looks') or []) + (
        [judged['prefab']] if judged['prefab'] else [])


def run_bundle_import(args):
    """`mapmaker asset import <bundle.zip>` (asset_commands.run_import hands a .zip here)."""
    if args.keep_both and args.replace:
        raise Stop(USAGE, '--keep-both and --replace each answer every conflict: give one', code='usage')
    ws = workspace.current(args)
    store, _ = asset_commands.store_of(ws)
    prefabs = prefab_store.PrefabStore(ws.prefabs)
    source = Path(args.file)
    result = Result('asset import', str(source))
    if not source.is_file():
        raise Stop(UNAVAILABLE, '%s is not a file' % source, code='missing', next='name the bundle (.zip) to import')
    try:
        checked = asset_bundles.read(source, asset_exchange.IMPORT_BYTES)
        judged = asset_exchange.plan(checked, store, prefabs, ProjectStore(ws.projects))
    except ProjectError as error:
        stop = asset_commands.stopped(error)
        stop.next = error.extra.get('remedy') or 'Run mapmaker asset check <id> --type <kind> for the named asset, then preview again.'
        raise stop
    rows = _judged(judged)
    for r in judged['missing']:
        result.warn('missing', '%s %s: %s' % (r['kind'], r['id'], r['words']), where=r['id'])
    result.data.update(file=str(source), plan=judged, editor=checked['manifest'].get('editor'))
    selected = judged.get('selected')
    if selected:
        result.data['selected'] = selected
        if judged['gameAssets']:
            result.note('game-assets', 'Check the local game installation for %s.' % ', '.join(judged['gameAssets']))
    if args.preview:
        result.summary = 'The bundle holds %s. Nothing was written.' % '; '.join(
            '%s %s: %s' % (r['kind'], r['id'], r['state']) for r in rows)
        conflicts = [r for r in rows if r['state'] == 'conflict']
        if conflicts:
            result.next = 'mapmaker asset import "%s" --keep-both, or --replace' % source
        return result
    choices = _choices(judged, args)
    seen = asset_exchange.seen_of(judged)
    try:
        _, outcome, answer = asset_exchange.commit_import(checked, store, prefabs, ProjectStore(ws.projects), choices, seen)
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
    # A pack can start with a wreck or binding. Point at the first selection, including an existing copy reused by ID.
    by_source = {o['kind'] + '/' + o['source']: o for o in outcome}
    first = next((by_source[k] for k in selected or [] if k in by_source), None)
    if not first:
        first = next((o for kind in ('model', 'look', 'material') for o in written if o['kind'] == kind), None)
    if first:
        option = '' if first['kind'] == 'model' else ' --type ' + first['kind']
        result.next = 'mapmaker asset show %s%s' % (first['id'], option)
    else:
        result.next = 'mapmaker prefab list' if judged['prefab'] else 'mapmaker asset list'
    return result


def add_commands(commands):
    p = commands.leaf('export', run_export, 'Export a workspace asset or a checked asset pack as a Workshop ZIP',
                      group='asset', description=(
        'Use mapmaker asset list for saved IDs. Give one ID for a single bundle, or repeat --select\n'
        'for an asset pack of models, materials and saved wall looks. For example, run\n'
        '  mapmaker asset export --select model/crate --select look/brick --preview --json\n'
        'Check data.contents for revisions, bytes and requiredBy. Repeat without --preview using\n'
        '--stamp from data.stamp to export the reviewed pack. Packs include wrecks and picture\n'
        'materials once each. Missing or damaged dependencies stop the pack. A single-asset\n'
        'bundle can still report a left-out warning. Several looks require a v2 bundle reader.\n\n'
        'The ZIP keeps saved settings, model.glb, retained source/ files, pictures, credits,\n'
        'licences, a README and bundle.json with file sizes and SHA-256s. Game assets stay\n'
        'references. The same contents make the same bytes, without caches or local history.\n'
        'Import through Open → Assets → Import… or mapmaker asset import <bundle.zip> --preview.\n'
        'The default output folder is <workspace>/bundles/.'))
    p.add_argument('id', nargs='?', help='one asset ID for a single bundle')
    p.add_argument('--type', choices=('model', 'material', 'look'), help='its kind (default: the workspace\'s model of that '
                   'id, else its material)')
    p.add_argument('--select', action='append', metavar='<kind/id>', help='pack a model/<id>, material/<id> or look/<id>. '
                   'Repeat for each selection in place of the single ID.')
    p.add_argument('--preview', action='store_true', help='check and list the contents without writing a ZIP')
    p.add_argument('--stamp', help='only write a pack matching this preview stamp')
    p.add_argument('--out', type=Path, metavar='<file>', help='where to write it (a .zip; a folder takes its name)')
    p = commands.leaf('export', run_prefab_export, 'Write one of the workspace\'s prefabs to a file to pass on, with its '
                      'models or not', group='prefab', description=(
        'Write the prefab as JSON with references by ID. With --with-assets the ZIP carries the prefab, models, '
        'wrecks and materials from pictures, each once. Check left-out warnings for missing files. '
        'The default output folder is <workspace>/bundles/.'))
    p.add_argument('prefab', help='the prefab\'s id, or its exact name (mapmaker prefab list)')
    p.add_argument('--with-assets', action='store_true', help='include the available models and picture materials in a ZIP')
    p.add_argument('--out', type=Path, metavar='<file>', help='where to write it (a folder takes its name)')


__all__ = ['FOLDER', 'add_commands', 'run_bundle_import', 'run_export', 'run_prefab_export']
