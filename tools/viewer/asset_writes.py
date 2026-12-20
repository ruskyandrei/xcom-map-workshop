"""The writes under /assets/ (the asset library plan, 10.7 and 4.2; contracts section 27a): a model's file sent to be
imported, its check, the import, a model's edits saved at the revision they were made on, Save as new, duplicate,
favourites, delete into the deleted assets and restore. viewer.py handle_assets routes them (beside asset_page's
reads, behind the server's same-origin check); each write names the asset in the editor log (`asset` lines).

    receive(store, rfile, length, file_name)   POST /assets/uploads?name=<file name>, the file's bytes as the body:
                                               {upload, bytes, fileName}. Streamed into .workshop/uploads/<token>.glb
                                               in CHUNK pieces, never more than UPLOAD_BYTES (the import's file limit),
                                               refused before a byte is kept when its length says more, with no more
                                               than UPLOADS_MOST waiting at once. The token is the server's (32 hex):
                                               the file's name is kept as words only, never a path.
    check(store, cache, token)                 GET /assets/uploads/<token>.json: what the reader found (found) or why
                                               it refuses the file (refused: the reader's code, message, where and
                                               remedy, and a limit's limit and found). A refused file is let go there
                                               and then: nothing of it is kept. A file holding a wreck beside its model
                                               (asset_pairs.py, D26) adds `pair`: its halves' objects, ids and rows.
    import_upload(store, token, body)          POST /assets/uploads/<token>/save {name, tags, as?}: the file read again
                                               by the store's import and kept as a new model, or with `as` 'pair' as
                                               a model and its wreck (asset_pairs.import_pair; absent or 'one': one
                                               model); the upload let go either way.
    discard(store, token)                      DELETE /assets/uploads/<token>: Cancel. An upload left UPLOAD_HOURS is
                                               let go by the next one.
    save_edit(store, aid, body)                PUT /assets/models/<id>.json {expectedRevision, changes, asNew?}: the
                                               saved record with `changes` (EDITABLE fields only; `slots` a list of
                                               {source, glow} or {source, material}, a slot named by the file's
                                               material it is, the asset view's; `breaks` the
                                               whole of it or null, the Breaking fold's) over
                                               it, as the next
                                               revision, or (asNew: {name}) as a new model with the same file. Fields
                                               this editor does not edit are sent back as they were read, so a newer
                                               tool's fields are never dropped. 409 code conflict with `revision`.
    duplicate(store, aid, body)                POST /assets/models/<id>/duplicate {name?}
    star(store, aid, body, kind)               POST /assets/models/<id>/favourite {on} (a material's: material_writes.py)
    delete(store, aid, query, kind)            DELETE /assets/models/<id>.json?expectedRevision=<n> (a material's too)
    restore(store, body)                       POST /assets/restore {kind: model | material | look, entry}
    deleted(store)                             GET /assets/deleted.json: the deleted models, materials and looks, each row with
                                               its kind, newest first

A material's pictures sent from the page wait in a pile of their own (`pile` PICTURES: receive, discard and _staged
take it; material_writes.py), so a draft's few never count against the models waiting to be imported.
"""
import hashlib
import json
import os
import re
import secrets
import shutil
import sys
import time
from pathlib import Path

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))     # tools/paths.py
import paths  # noqa: E402
import asset_store  # noqa: E402
import editor_log  # noqa: E402
from projects import ProjectError, os_reason  # noqa: E402

paths.use('bake')
import asset_model  # noqa: E402
import model_file  # noqa: E402

UPLOAD_BYTES = model_file.FILE_BYTES        # a file sent to be imported: the import's own limit (256 MiB)
UPLOADS_MOST = 4                            # files waiting to be imported at once
UPLOAD_HOURS = 6.0                          # a file left longer waiting is let go by the next upload
FREE_MARGIN = 64 << 20                      # room left on the disk after an upload
CHUNK = 1 << 20
BUNDLE_BYTES = 2 * UPLOAD_BYTES + CHUNK              # an agent's offer: a model and its kept sources (asset_offers.py)
IMPORT_BYTES = 1 << 30                               # a bundle of assets sent to be imported (asset_exchange.py)
TOKEN = re.compile(r'[0-9a-f]{32}')
UPLOADS = 'uploads'
# a material's pictures sent from the page (material_writes.py, stage L4b): a pile of their own, kept as `.pic`, more of
# them waiting at once (a draft holds up to five, and a picture replaced waits until the draft is saved or let go)
PICTURES = 'pictures'
PICTURES_MOST = 24
PILES = {UPLOADS: '.glb', PICTURES: '.pic'}
# what an edit may change of a model's record; anything else is sent back as it was read
EDITABLE = ('name', 'tags', 'size', 'pivot', 'collision', 'light', 'flags', 'slots', 'breaks')
CONTAINERS = 'glTF 2.0, binary'


def _log(do, aid, **fields):
    editor_log.write('asset', do=do, assetKind='model', id=aid, **{k: v for k, v in fields.items() if v is not None})


def _folder(store, pile=UPLOADS):
    folder = store.state(pile)
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        raise ProjectError(500, f'The asset library can\'t be written: {os_reason(error)}.') from None
    return folder


def _paths(store, token, pile=UPLOADS):
    if not isinstance(token, str) or not TOKEN.fullmatch(token):
        raise ProjectError(404, 'No such upload.', code='missing')
    folder = store.state(pile)
    return folder / f'{token}{PILES[pile]}', folder / f'{token}.json'


def _staged(store, token, pile=UPLOADS):
    """(path, its record {fileName, bytes, at}) of a file waiting; 404 when there is none."""
    path, meta = _paths(store, token, pile)
    try:
        kept = json.loads(meta.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        kept = None
    if not isinstance(kept, dict) or not path.is_file():
        raise ProjectError(404, 'No such upload: it was imported, cancelled or let go.', code='missing')
    return path, kept


def _forget(path):
    for _ in range(5):
        try:
            path.unlink()
            return True
        except FileNotFoundError:
            return True
        except OSError:
            time.sleep(0.05)
    return False


def discard(store, token, why='cancel', pile=UPLOADS):
    """The upload `token` let go: its file and record removed (none is not an error)."""
    path, meta = _paths(store, token, pile)
    gone = _forget(path) and _forget(meta)
    if why:
        editor_log.write('asset', do='upload ' + why, assetKind='material' if pile == PICTURES else 'model', upload=token)
    return dict(ok=gone, upload=token)


def _prune(folder):
    """Uploads left longer than UPLOAD_HOURS, and pieces of one cut off, let go."""
    stale = time.time() - UPLOAD_HOURS * 3600
    for entry in folder.iterdir():
        try:
            if entry.stat().st_mtime < stale or (entry.suffix == '.part' and entry.stat().st_mtime < time.time() - 3600):
                _forget(entry)
        except OSError:
            pass


def _clean_name(file_name):
    name = ''.join(c for c in str(file_name or '') if ord(c) >= 32 and c not in '\\/:*?"<>|').strip()[:255]
    return name or 'model.glb'


def receive(store, rfile, length, file_name, started=None, most=UPLOAD_BYTES, pile=UPLOADS):
    """A file sent to be imported, kept until it is imported or let go (the module's notes). `started()` is called
    as the body begins to be read (until then a refusal leaves it for the server to drain). `most`: the bytes it may
    be (an agent's offer of a model with its kept sources sends them together: asset_offers.BUNDLE_BYTES). `pile`:
    where it waits (PILES: a model's file, or a material's picture, material_writes.py)."""
    if store is None:
        raise ProjectError(404, 'No assets folder is set: Settings name one.', code='missing')
    if length <= 0:
        raise ProjectError(400, 'Send the file\'s bytes.')
    picture = pile == PICTURES
    if length > most:
        raise ProjectError(413, f'This file is {length / 1048576:.0f} MB, more than the {most >> 20} MB a '
                                f'{"picture" if picture else "model"} may be.', code='limit-bytes', limit=most, found=length,
                           remedy='Save it smaller: the game draws at most 1,024 pixels a side of a picture.' if picture else
                           'Make it lighter (Decimate in Blender, smaller pictures) or split it into several models.')
    folder = _folder(store, pile)
    _prune(folder)
    most_waiting = PICTURES_MOST if picture else UPLOADS_MOST
    waiting = [p for p in folder.glob('*' + PILES[pile])]
    if len(waiting) >= most_waiting:
        # (a material's pictures wait until the material that names them is saved or closed: KB-191)
        raise ProjectError(409, f'{len(waiting)} pictures sent are waiting already, the most the editor keeps at once.'
                           if picture else f'{len(waiting)} files are waiting to be imported already: import or cancel '
                           'one first.', code='busy', limit=most_waiting,
                           **({'remedy': f'Save or close the material open (its pictures wait until then); a picture '
                                         f'left {UPLOAD_HOURS:g} hours is let go.'} if picture else {}))
    try:
        free = shutil.disk_usage(folder).free
    except OSError:
        free = None
    if free is not None and free < length + FREE_MARGIN:
        raise ProjectError(507, f'The disk the assets are on has {free / 1048576:.0f} MB free: not enough for this file.',
                           code='disk')
    token = secrets.token_hex(16)
    part, (path, meta) = folder / f'{token}.part', _paths(store, token, pile)
    got, digest = 0, hashlib.sha256()
    if started is not None:
        started()
    try:
        with open(part, 'wb') as out:
            while got < length:
                chunk = rfile.read(min(CHUNK, length - got))
                if not chunk:
                    break
                out.write(chunk)
                digest.update(chunk)
                got += len(chunk)
        if got != length:
            raise ProjectError(400, 'The file was cut short on the way: nothing was kept.', code='short')
        import atomic_files
        atomic_files.replace(part, path)
        name = _clean_name(file_name)
        meta.write_text(json.dumps(dict(fileName=name, bytes=got, sha256=digest.hexdigest(),
                                        at=time.strftime('%Y-%m-%dT%H:%M:%S'))) + '\n', encoding='utf-8', newline='\n')
    except OSError as error:
        _forget(part), _forget(path)
        raise ProjectError(500, f'The file could not be kept to be read: {os_reason(error)}.') from None
    except BaseException:
        _forget(part), _forget(path), _forget(meta)
        raise
    editor_log.write('asset', do='upload', assetKind='material' if picture else 'model', upload=token, bytes=got)
    return dict(upload=token, bytes=got, fileName=name)


def _refusal(error):
    out = error.as_dict()
    return {k: v for k, v in out.items() if v is not None}


def found_of(model, data, record, made=None):
    """What the import found in a model the reader took (the window's rows): its size in the game at the record's size
    (asset_model.facts' tiles, storeys and box), its triangles, parts and what was dropped, its slots with each
    picture they take (role, name, sides), its pictures, its notes, the limits table, the collision and light it
    starts with. `made`: the model's geometry as the Build makes it (asset_model.cached), whose collision (its mode,
    cell, pieces, leaks, closed spaces and notes: asset_model.collision_facts) the collision row says."""
    game = model_file.to_game(model, float(record.get('size', 1)))
    flat = game['positions'].reshape(-1, 3)
    geo = dict(box=[float(v) for v in flat.min(0)] + [float(v) for v in flat.max(0)], triangles=len(flat) // 3,
               parts=list(model['parts']), slots=list(model['slots']), dropped=int(model['dropped']))
    facts = model_file.facts(model)
    slots = []
    for slot in record['slots']:
        source = slot.get('source')
        material = facts['materials'][source] if source is not None and source < len(facts['materials']) else None
        named = model['materials'][source]['images'] if material else {}
        slots.append(dict(name=slot['name'], source=source,
                          pictures=[dict(role=role, name=model['images'][i]['name'], width=model['images'][i]['width'],
                                         height=model['images'][i]['height'], bytes=len(model['images'][i]['data']))
                                    for role, i in sorted(named.items())]))
    return dict(facts=asset_model.facts(geo), slots=slots, metres=facts['size'], mirrored=facts['mirrored'],
                islands=facts['islands'], pictures=len(model['images']),
                notes=[dict(code=n.get('code'), message=n.get('message'), where=n.get('where')) for n in facts['notes']],
                limits=asset_model.limit_table(record, model, len(data)),
                collision=(asset_model.facts(made)['collision'] if made and made.get('collision')
                           else dict(mode=record['collision']['mode'], pieces=len(model['parts']))),
                light=dict(density=record['light']['density']))


def check(store, cache, token, weigh=None):
    """What the reader makes of the file waiting as `token` (the module's notes). `weigh(record, data, digest)`: what
    one placement would add to a map (asset_weight.forecast's table), or None to leave it out."""
    path, meta = _staged(store, token)
    head = dict(upload=token, fileName=meta.get('fileName'), bytes=meta.get('bytes'), container=CONTAINERS)
    began = time.perf_counter()
    try:
        data = path.read_bytes()
        model = model_file.read(data)
        model_file.verify_pictures(model)
    except model_file.ModelError as error:
        discard(store, token, why=None)
        editor_log.write('job', job='asset import', state='failed', upload=token, code=error.code,
                         seconds=round(time.perf_counter() - began, 2))
        return dict(head, ok=False, refused=_refusal(error))
    except OSError as error:
        raise ProjectError(500, f'The file waiting to be imported can\'t be read: {os_reason(error)}.') from None
    preview = store.import_model(data, file_name=meta.get('fileName'), preview=True, model=model)
    record = preview['record']
    digest_record = dict(record, schema=asset_store.SCHEMAS['model'], schemaVersion=asset_store.SCHEMA_VERSION['model'],
                         files={'model.glb': dict(role='model', bytes=len(data), sha256=preview['sha256'])})
    digest = asset_store.content_digest('model', digest_record, {'model.glb': preview['sha256']})
    try:        # (its geometry as the Build makes it, kept in the cache for the weight, the save and the asset view)
        made, _ = asset_model.cached(cache, digest, dict(digest_record, id=preview['id']), data)
    except (ValueError, KeyError, OSError, model_file.ModelError):
        made = None
    out = dict(head, ok=True, id=preview['id'], name=record['name'], tags=record['tags'], exists=preview['exists'],
               found=found_of(model, data, record, made))
    import asset_pairs      # (a wreck in the same file: the window offers a model and its wreck, stage B3)
    pair = asset_pairs.check_pair(store, data, meta.get('fileName'), found_of)
    if pair:
        out['pair'] = pair
    if weigh is not None:
        try:
            out['weight'] = weigh(dict(digest_record, id=preview['id']), data, digest)
        except (ValueError, KeyError, OSError, model_file.ModelError) as error:
            out['weightError'] = str(error)
    editor_log.write('job', job='asset import', state='checked', upload=token, triangles=out['found']['facts']['triangles'],
                     seconds=round(time.perf_counter() - began, 2))
    return out


def _words(value, most, what):
    if not isinstance(value, str) or not value.strip():
        raise ProjectError(400, f'Give {what}.')
    return value.strip()[:most]


def _tags(value):
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(t, str) for t in value):
        raise ProjectError(400, 'The tags are a list of words.')
    return list(dict.fromkeys(t.strip() for t in value if t.strip()))


def import_upload(store, token, body):
    """The file waiting as `token` imported as a new model named `body.name`, tagged `body.tags` (with `body.as`
    'pair', as a model and its wreck: asset_pairs.py); let go either way."""
    if not isinstance(body, dict):
        raise ProjectError(400, 'Send {name, tags}.')
    import asset_pairs
    how = body.get('as') or 'one'
    if how not in asset_pairs.CHOICES:
        raise ProjectError(400, 'as is one of %s.' % ', '.join(asset_pairs.CHOICES))
    path, meta = _staged(store, token)
    name = _words(body.get('name') or Path(meta.get('fileName') or 'Model').stem, 120, 'a name')
    began = time.perf_counter()
    try:
        if how == 'pair':
            answer = asset_pairs.import_pair(store, path.read_bytes(), name=name, tags=_tags(body.get('tags')),
                                             file_name=meta.get('fileName'))
        else:
            answer = store.import_model(path.read_bytes(), name=name, tags=_tags(body.get('tags')),
                                        file_name=meta.get('fileName'))
    except OSError as error:
        raise ProjectError(500, f'The file waiting to be imported can\'t be read: {os_reason(error)}.') from None
    finally:
        discard(store, token, why=None)
    out = dict(kind='model', id=answer['id'], name=name, revision=answer['revision'], digest=answer.get('digest'))
    if how == 'pair':
        wreck = answer['pair']['wreck']
        _log('import', wreck['id'], name=wreck['name'], revision=wreck['revision'], wreckOf=answer['id'])
        out['pair'] = dict(wreck=dict(id=wreck['id'], name=wreck['name'], revision=wreck['revision']),
                           objects=answer['pair']['objects'])
    _log('import', answer['id'], name=name, revision=answer['revision'], bytes=meta.get('bytes'),
         seconds=round(time.perf_counter() - began, 2))
    return out


def merged_record(current, changes):
    """The saved record `current` with `changes` over it: only EDITABLE fields, a sub-record's fields over its own (so a
    newer tool's field in it is kept), flags none (null or {}) taken out."""
    if not isinstance(changes, dict):
        raise ProjectError(400, 'changes is a record of the fields changed.')
    unknown = sorted(set(changes) - set(EDITABLE))
    if unknown:
        raise ProjectError(400, f'This editor saves only {", ".join(EDITABLE)} of a model, not {", ".join(unknown)}.')
    record = {k: v for k, v in current.items() if k not in ('schema', 'schemaVersion', 'id', 'revision', 'savedAt',
                                                             'created', 'files')}
    for key, value in changes.items():
        if key in ('collision', 'light'):
            if not isinstance(value, dict):
                raise ProjectError(400, f'{key} is a record.')
            record[key] = dict(record.get(key) or {}, **value)
        elif key == 'flags' and not value:
            record.pop('flags', None)
        elif key == 'tags':
            record['tags'] = _tags(value)
        elif key == 'name':
            record['name'] = _words(value, 120, 'a name')
        elif key == 'slots':
            record['slots'] = _slot_glows(record.get('slots') or [], value)
        elif key == 'breaks':
            # (the asset view's Breaking fold sends the whole of it, null for a model that stays whole: a field it takes
            # away, the wreck of one that now leaves nothing, goes; asset_breaks.check judges the rest at the save)
            if value is None:
                record.pop('breaks', None)
            elif not isinstance(value, dict):
                raise ProjectError(400, 'breaks is a record, or null for a model that stays whole.')
            else:
                record['breaks'] = value
        else:
            record[key] = value
    return record


def _slot_of(slots, change):
    """The slot of `slots` a change names: by its `source`, the file's material it is (its place in the file, which no
    two slots share: null for the triangles with none), its `name` beside it checked; by its name alone only where no
    other slot has that name (two of a file's materials may be named alike, KB-176). A 400 for any other."""
    if 'source' in change:
        source = change['source']
        if isinstance(source, bool) or not (source is None or isinstance(source, int)):
            raise ProjectError(400, 'A slot\'s source is the number of the file\'s material it is, or null.')
        found = [s for s in slots if s.get('source') == source]
        if not found:
            raise ProjectError(400, f'The model has no slot of its file\'s material {source}.')
        if 'name' in change and found[0].get('name') != change['name']:
            raise ProjectError(400, f'The slot of its file\'s material {source} is {found[0].get("name")!r}, not '
                                    f'{change["name"]!r}.')
        return found[0]
    found = [s for s in slots if s.get('name') == change.get('name')]
    if not found:
        raise ProjectError(400, f'The model has no slot {change.get("name")!r}.')
    if len(found) > 1:
        raise ProjectError(400, f'{len(found)} of the model\'s slots are named {change.get("name")!r}: send the source of '
                                'the one meant (the file\'s material it is: %s).' % ', '.join(str(s.get('source')) for s in found))
    return found[0]


def _slot_glows(slots, changes):
    """The record's slots with the glow strength and the library material of each one `changes` names (a list of
    {source, name?, glow?, material?}, each slot named by its place in the file: _slot_of; what of a slot the asset view
    edits; a glow of 1, the EmsValue the game's control material has, taken out; a material {asset, revision} of the
    user's made from pictures, or null for the file's own back, stage L4b), every other field of a slot, and every slot
    not named, kept as read. The store's validator holds the range (asset_store.SLOT_GLOW) and that the material is one
    it holds (asset_store's slot-material)."""
    if not isinstance(changes, list):
        raise ProjectError(400, 'slots is a list of {source, glow?, material?}: a slot\'s glow strength and its material.')
    out = [dict(s) for s in slots]
    for change in changes:
        if (not isinstance(change, dict) or set(change) - {'name', 'source', 'glow', 'material'}
                or not {'glow', 'material'} & set(change) or not {'name', 'source'} & set(change)):
            raise ProjectError(400, 'This editor changes a slot\'s glow strength and its material: send {source, glow} '
                                    'or {source, material} for each, its source the file\'s material it is.')
        slot = _slot_of(out, change)
        if 'glow' in change:
            glow = change['glow']
            if isinstance(glow, bool) or not isinstance(glow, (int, float)):
                raise ProjectError(400, 'A slot\'s glow strength is a number.')
            if glow == 1:
                slot.pop('glow', None)
            else:
                slot['glow'] = glow
        if 'material' in change:
            ref = change['material']
            if ref is None:
                slot.pop('material', None)
            elif not isinstance(ref, dict) or set(ref) != {'asset', 'revision'}:
                # (a game material's path the record takes, but the Build makes a slot from the file's own or from
                # pictures alone: model_slots.slot_notes; so the page offers none)
                raise ProjectError(400, 'A slot takes one of your materials made from pictures: {asset, revision}, or '
                                        'null for the file\'s own.')
            else:
                slot['material'] = dict(asset=ref['asset'], revision=ref['revision'])
    return out


def _expected(value):
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ProjectError(400, 'Send expectedRevision: the revision the changes were made on.')
    return value


def save_edit(store, aid, body):
    """The model's edits saved (the module's notes): {kind, id, revision, savedAt, digest, asNew?}."""
    if not isinstance(body, dict):
        raise ProjectError(400, 'Send {expectedRevision, changes}.')
    expected = _expected(body.get('expectedRevision'))
    as_new = body.get('asNew')
    if as_new:
        record, files, _ = store.capture('model', aid)
        changes = dict(body.get('changes') or {})
        if isinstance(as_new, dict) and as_new.get('name'):
            changes['name'] = as_new['name']
        merged = merged_record(record, changes)
        with store.locked():
            new = store.new_id('model', merged['name'])
            answer = store.save('model', new, merged, files=files, expected=0)
        _log('save as new', new, name=merged['name'], revision=answer['revision'], source=aid)
        return dict(answer, asNew=True, source=aid)
    current = store.load('model', aid)
    merged = merged_record(current, body.get('changes') or {})
    answer = store.save('model', aid, merged, expected=expected)
    renamed = merged.get('name') != current.get('name')
    _log('rename' if renamed and set(body.get('changes') or {}) == {'name'} else 'save', aid, name=merged.get('name'),
         revision=answer['revision'], changed=sorted(body.get('changes') or {}))
    return answer


def duplicate(store, aid, body):
    """A copy of the model as a new model (its name `body.name`, else "<name> copy"), at revision 1."""
    record, files, _ = store.capture('model', aid)
    name = (body or {}).get('name') if isinstance(body, dict) else None
    name = _words(name, 120, 'a name') if name else f'{record["name"]} copy'[:120]
    merged = merged_record(record, dict(name=name))
    with store.locked():
        new = store.new_id('model', name)
        answer = store.save('model', new, merged, files=files, expected=0)
    _log('duplicate', new, name=name, revision=answer['revision'], source=aid)
    return dict(answer, name=name, source=aid)


def star(store, aid, body, kind='model'):
    on = bool((body or {}).get('on')) if isinstance(body, dict) else False
    store.load(kind, aid)
    starred = store.star(kind, aid, on)
    editor_log.write('asset', do='favourite' if on else 'unfavourite', assetKind=kind, id=aid)
    return dict(id=aid, on=on, favourites=starred)


def delete(store, aid, query, kind='model'):
    given = (query.get('expectedRevision') or [None])[0]
    expected = None
    if given is not None:
        try:
            expected = _expected(int(given))
        except ValueError:
            raise ProjectError(400, 'expectedRevision is a whole number.') from None
    record = store.load(kind, aid)
    # (its star is kept: a restore brings it back starred, and the listing names only the assets there)
    answer = store.delete(kind, aid, expected)
    editor_log.write('asset', do='delete', assetKind=kind, id=aid, name=record.get('name'), revision=record.get('revision'),
                     entry=answer['entry'])
    return dict(answer, name=record.get('name'), revision=record.get('revision'))


# (the deleted models, materials and saved looks, each row with its kind: the Assets side's Deleted chip lists them,
# stages L4b and M6)
DELETED_KINDS = ('model', 'material', 'look')


def deleted(store):
    rows = [r for kind in DELETED_KINDS for r in store.deleted(kind)] if store is not None else []
    rows.sort(key=lambda r: r['entry'], reverse=True)
    return dict(deleted=[dict(r, when=r['entry'].split(' ', 1)[0][:8]) for r in rows])


def restore(store, body):
    if not isinstance(body, dict) or body.get('kind', 'model') not in DELETED_KINDS:
        raise ProjectError(400, 'Send {kind: "model", "material" or "look", entry}.')
    kind = body.get('kind', 'model')
    answer = store.restore(kind, body.get('entry'))
    record = store.load(kind, answer['id'])
    editor_log.write('asset', do='restore', assetKind=kind, id=answer['id'], name=record.get('name'),
                     revision=answer['revision'], entry=body.get('entry'))
    return dict(answer, name=record.get('name'))


def model_part(parts):
    """The id of /assets/models/<id>.json (`parts` after `assets`), or None."""
    if len(parts) == 2 and parts[0] == 'models' and parts[1].endswith('.json'):
        return parts[1][:-5]
    return None


def reads(parts):
    """Whether a GET of `parts` (after `assets`) is this module's (the deleted list, an upload's check)."""
    return parts == ['deleted.json'] or (len(parts) == 2 and parts[0] == 'uploads' and parts[1].endswith('.json'))


def answer(method, parts, query, store, cache, json_body, raw_body, weigh=None):
    """(status, body) of a request under /assets/ this module answers (`parts` after `assets`): the module's notes.
    json_body(): the request's JSON; raw_body(): (rfile, length, started) of a file's upload; weigh: check's."""
    if store is None:
        raise ProjectError(404, 'No assets folder is set: Settings name one.', code='missing')
    aid = model_part(parts)
    if method == 'GET' and parts == ['deleted.json']:
        return 200, deleted(store)
    if method == 'GET' and len(parts) == 2 and parts[0] == 'uploads' and parts[1].endswith('.json'):
        return 200, check(store, cache, parts[1][:-5], weigh)
    if method == 'POST' and parts == ['uploads']:
        rfile, length, started = raw_body()
        # (?bundle=1: an agent's offer, a model and its kept sources in one stored zip: asset_offers.py)
        # (?bundle=import: a bundle of models and a prefab to import, asset_exchange.py)
        bundle = (query.get('bundle') or [''])[0]
        most = BUNDLE_BYTES if bundle == '1' else IMPORT_BYTES if bundle == 'import' else UPLOAD_BYTES
        return 201, receive(store, rfile, length, (query.get('name') or [''])[0], started, most)
    if method == 'POST' and len(parts) == 3 and parts[0] == 'uploads' and parts[2] == 'save':
        return 201, import_upload(store, parts[1], json_body())
    if method == 'DELETE' and len(parts) == 2 and parts[0] == 'uploads':
        return 200, discard(store, parts[1])
    if method == 'PUT' and aid:
        return 200, save_edit(store, aid, json_body())
    if method == 'DELETE' and aid:
        return 200, delete(store, aid, query)
    if method == 'POST' and len(parts) == 3 and parts[0] == 'models' and parts[2] in ('duplicate', 'favourite'):
        return (201, duplicate(store, parts[1], json_body())) if parts[2] == 'duplicate' else (200, star(store, parts[1], json_body()))
    if method == 'POST' and parts == ['restore']:
        return 200, restore(store, json_body())
    raise ProjectError(405 if parts and parts[0] in ('models', 'uploads', 'restore', 'deleted.json') else 404, 'Not allowed.')


__all__ = ['BUNDLE_BYTES', 'CHUNK', 'EDITABLE', 'IMPORT_BYTES', 'UPLOADS_MOST', 'UPLOAD_BYTES', 'UPLOAD_HOURS', 'answer', 'check', 'deleted', 'delete',
           'discard', 'duplicate', 'found_of', 'import_upload', 'merged_record', 'model_part', 'reads', 'receive', 'restore',
           'save_edit', 'star']
