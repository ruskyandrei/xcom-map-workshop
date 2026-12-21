"""Complete, selected sets of library assets in Workshop bundles.

The ordered selection uses kind/id keys. The same walk expands it for export and
checks it against the actual incoming records on import. Ordinary single-asset
and prefab bundles can still name absent assets. A pack must stand on its own.
"""
import hashlib
import io
import zipfile

import asset_breaks
import asset_bundles as bundles
import asset_refs
import asset_store
import asset_writes
import saved_looks
from projects import ProjectError

import paths
paths.use('bake')
import model_file  # noqa: E402
import picture_file  # noqa: E402


def _selection(selected):
    if not isinstance(selected, list) or not selected or len(selected) > bundles.CONTENTS:
        raise ProjectError(400, f'Select between 1 and {bundles.CONTENTS} saved assets.', code='pack-selection')
    for key in selected:
        kind, _, aid = key.partition('/') if isinstance(key, str) else ('', '', '')
        if kind not in asset_store.KINDS or asset_refs.id_problem(aid):
            raise ProjectError(400, 'Select each asset by kind and ID (model, material or look).', code='pack-selection')
    return list(dict.fromkeys(selected))


def _dependencies(kind, record):
    if kind == 'model':
        wreck = asset_breaks.wreck_of(record)
        if wreck:
            yield 'model/' + wreck
        for mid in bundles._slot_materials(record):
            yield 'material/' + mid
    elif kind == 'look':
        for mid in saved_looks.assets_of(record['choices']):
            yield 'material/' + mid


def _walk(selected, read):
    """Ordered closure, plus direct parents for the review (including shared materials)."""
    queue = list(selected)
    parents = {key: [] for key in queue}
    records = {}
    for key in queue:
        try:
            record = read(key)
        except ProjectError as error:
            owner = parents[key]
            reason = f'{records[owner[0]]["name"]} needs {key}' if owner else f'Cannot include {key}'
            raise ProjectError(error.status, f'{reason}. {error.message}', code=error.extra.get('code', 'pack-file'),
                               where=key, requiredBy=owner) from None
        records[key] = record
        kind = key.partition('/')[0]
        for dep in _dependencies(kind, record):
            if dep not in parents:
                if len(queue) >= bundles.CONTENTS:
                    raise ProjectError(422, f'Including dependencies exceeds {bundles.CONTENTS} assets. '
                                       'Split the selection into smaller packs.', code='bundle-size')
                queue.append(dep)
                parents[dep] = []
            if key not in parents[dep]:
                parents[dep].append(key)
    for key, record in records.items():
        if key.startswith('model/') and parents[key] and record.get('breaks'):
            raise ProjectError(422, f'{key} is a wreck and cannot itself break. Choose a different wreck.',
                               code='wreck-breaks', where=key)
    return records, parents


def _pictures(record, files):
    for name, data in files.items():
        try:
            asset_store.check_picture(name, data)
            picture_file.read(data)
        except (picture_file.PictureError, ProjectError) as error:
            raise ProjectError(422, f'{record["name"]} needs a readable {name}. {error}', code='pack-picture') from None


def _game_assets(records):
    """Game materials and wall donors stay references to the receiving installation."""
    games = set()
    for key, record in records.items():
        if key.startswith('look/'):
            choices = record['choices']
            games.add(saved_looks.own_mesh(choices))
            games.update(saved_looks.face_of(choices, side)[0] for side in ('A', 'B'))
            games.update(m['game'] for _, m in saved_looks.references(choices) if 'game' in m)
        elif key.startswith('model/'):
            games.update(s['material']['game'] for s in record['slots'] if 'game' in s.get('material', {}))
    return sorted(games)


def check_incoming(manifest, assets):
    """Verify actual closure even if a modified manifest claims nothing was left out."""
    try:
        selected = _selection(manifest['selected'])
        if selected != manifest['selected'] or manifest.get('missing'):
            raise ProjectError(422, 'its selection repeats an asset or declares missing files')
        indexed = {a['row']['kind'] + '/' + a['id']: a for a in assets}

        def read(key):
            if key not in indexed:
                raise ProjectError(422, 'The pack does not include this asset.')
            return indexed[key]['record']

        records, _ = _walk(selected, read)
        if len(records) != len(assets):
            raise ProjectError(422, 'it contains duplicate or unrelated assets')
        for key, record in records.items():
            if key.startswith('material/'):
                _pictures(record, indexed[key]['files'])
    except ProjectError as error:
        raise bundles.BundleRefused('pack-incomplete', error.message.rstrip('.'), where=error.extra.get('where', 'the pack')) from None


def _capture(store, selected):
    """Bound the complete set before loading large payloads. Keep one consistent saved revision of each asset."""
    with store.locked(reading=True):
        records, parents = _walk(selected, lambda key: store.load(*key.split('/')))
        count, size = 2, 0  # manifest and README
        for record in records.values():
            files = record.get('files') or {}
            count += 1 + len(files)
            length = len(bundles.record_bytes(record))
            if length > bundles.RECORD_BYTES:
                raise ProjectError(422, f'The record for {record["name"]} is too large to import.', code='bundle-size')
            size += length + sum(f['bytes'] for f in files.values())
        if count > bundles.ENTRIES or size > min(bundles.EXPANDED, asset_writes.IMPORT_BYTES):
            raise ProjectError(422, f'The pack needs {count} ZIP entries and {size:,} bytes. Split it into smaller '
                               f'packs of at most {bundles.ENTRIES} entries and 1 GiB.', code='bundle-size')
        contents = []
        readers = dict(model=bundles.model_content, material=bundles.material_content, look=bundles.look_content)
        for key in records:
            kind, aid = key.split('/')
            try:
                contents.append(readers[kind](store, aid))
            except ProjectError as error:
                who = parents[key]
                reason = f'{records[who[0]]["name"]} needs {key}. ' if who else ''
                raise ProjectError(error.status, reason + error.message, code=error.extra.get('code', 'pack-file'),
                                   where=key, requiredBy=who) from None
    return contents, parents, _game_assets(records)


def _check_files(contents):
    for item in contents:
        record = item['record']
        if item['kind'] == 'material':
            _pictures(record, item['files'])
        elif item['kind'] == 'model':
            try:
                model = model_file.read(item['files']['model.glb'])
                model_file.verify_pictures(model)
                asset_store._same_slots(record, [s if s >= 0 else None for s in model['slots']])
                asset_store._same_detail(record, model)
            except (model_file.ModelError, ProjectError) as error:
                raise ProjectError(422, f'{record["name"]} needs a readable model. {error}', code='pack-model') from None


def prepare(store, selected):
    """(ZIP bytes, review) shared by the editor and mapmaker. The stamp covers every byte of the download."""
    selected = _selection(selected)
    contents, parents, games = _capture(store, selected)
    _check_files(contents)
    data, manifest = bundles.write(contents, selected=selected)
    if len(data) > asset_writes.IMPORT_BYTES:
        raise ProjectError(422, 'The ZIP exceeds 1 GiB. Split the selection into smaller packs.', code='bundle-size')
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        if (max(archive.getinfo(n).file_size for n in (bundles.MANIFEST, bundles.README)) > bundles.RECORD_BYTES
                or sum(i.file_size for i in archive.infolist()) > bundles.EXPANDED):
            raise ProjectError(422, 'The pack exceeds the import limits. Split the selection into smaller packs.',
                               code='bundle-size')
    summary = bundles.summary(manifest)
    for row in summary['contents']:
        row['requiredBy'] = parents[row['kind'] + '/' + row['id']]
    summary.update(selected=selected, zipBytes=len(data), file='Asset pack.zip', stamp=hashlib.sha256(data).hexdigest(),
                   bundleVersion=manifest['bundleVersion'], gameReferences=len(games))
    return data, summary


def check_stamp(preview, stamp):
    if stamp != preview['stamp']:
        raise ProjectError(409, 'The selected assets or their files changed. Review the pack again before exporting.',
                           code='changed')


def review_import(checked, store, rows):
    """Report incoming references and check actual local files before relying on 'same' or 'reuse'."""
    indexed = {a['row']['kind'] + '/' + a['id']: a['record'] for group in ('models', 'materials', 'looks')
               for a in checked.get(group) or []}
    records, parents = _walk(checked['manifest']['selected'], indexed.__getitem__)
    sizes = {r['kind'] + '/' + r['id']: r['bytes'] for r in bundles.summary(checked['manifest'])['contents']}
    local = []
    for row in rows:
        row['requiredBy'] = parents[row['key']]
        row['bytes'] = sizes[row['key']]
        if row['state'] in ('same', 'reuse'):
            local.append(row['kind'] + '/' + row.get('reuse', row['id']))
    if local:
        # A local model judged equal may name the same material under another ID.
        with store.locked(reading=True):
            _walk(local, lambda key: store.capture(*key.split('/'))[0])
    return _game_assets(records)
