"""A material made from pictures, written from the page (the asset library plan, 10.1, 10.6 and 10.7; mock 5B; stage
L4b): its pictures sent, their reading, the draft's page record the material view draws before anything is saved, Save
(a new material), an edit saved at the revision it was made on, Save as new, Duplicate, favourites and Delete. Restore
and the deleted list are asset_writes.py's (each row with its kind). viewer.py's handle_assets routes them, every write
behind the server's same-origin check; each names the material in the editor log (`asset` lines, assetKind
'material').

    POST   /assets/pictures?name=<file name>      a picture sent, its bytes the body: {upload, bytes, fileName}. Kept as
                                                  .workshop/pictures/<token>.pic until the draft that names it is saved
                                                  or let go (asset_writes.receive's pile PICTURES; 64 MiB at most, the
                                                  reader's limit: picture_file.BYTES)
    DELETE /assets/pictures/<token>               a picture let go
    POST   /assets/materials/reading.json {uploads: [token]}   the reading of pictures given together, READING_MOST at
                                                  most (more: 400 limit-pictures with the limit): material_reading.read,
                                                  each picture's role and why, the refusals with their remedies, what is
                                                  left out, the normal's green, a name
    POST   /assets/materials/draft.json {source?, pictures, fields, name?}   the draft's page record
                                                  (material_page.page_record: its samples' material, the Build's own
                                                  textures in the cache, its facts, uses and weight with each size's cost)
    POST   /assets/materials.json {name, tags, licence?, credits?, pictures, fields}   saved as a new material (201)
    PUT    /assets/materials/<id>.json {expectedRevision, changes, pictures?, fields?, asNew?}   an edit saved as its
                                                  next revision (409 code conflict with `revision`), or as a new one
    POST   /assets/materials/<id>/duplicate {name?}   a copy, "<name> copy", at revision 1
    POST   /assets/materials/<id>/favourite {on}
    DELETE /assets/materials/<id>.json?expectedRevision=<n>   moved to the deleted assets, with who names it

A draft's `pictures` {role: {upload: token} | {kept: true}}: a picture sent, or (with `source` {id, revision}, a saved
material being edited) the source's own; a role left out has none. A kept picture with nothing saved to keep is
refused (400 material-kept), and an upload no longer waiting is a 404 naming its role with what to do, never the saved
picture kept in its place (KB-168). Its `fields` {normal: {green, by}, repeat, mapping,
surface, sizes, values, roughness}: the record's, a green `by: 'given'` the user's choice (else its name's guess or the
default again), `sizes` {colour|normal|mask: [w, h]} where one is chosen (else the picture's own, fitted).
"""
import hashlib
import sys
import time
from pathlib import Path

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))     # tools/paths.py
import paths  # noqa: E402
import asset_store  # noqa: E402
import asset_writes  # noqa: E402
import editor_log  # noqa: E402
import material_assets  # noqa: E402
from projects import ProjectError, os_reason  # noqa: E402

paths.use('bake')
import picture_file  # noqa: E402

PILE = asset_writes.PICTURES
EDITABLE = ('name', 'tags', 'licence', 'credits')        # an edit's `changes`; the pictures and fields go whole
FIELD_KEYS = ('normal', 'repeat', 'mapping', 'surface', 'sizes', 'values', 'roughness')
DRAFT_ID = 'draft'
# the most pictures read together: the page refuses more dropped at once before it sends any (material_view_rules.js
# PICTURES_AT_ONCE, held equal by test_material_writes), and it is within what the pile keeps (asset_writes.PICTURES_MOST)
READING_MOST = 12


def _log(do, aid, **fields):
    editor_log.write('asset', do=do, assetKind='material', id=aid, **{k: v for k, v in fields.items() if v is not None})


def _picture(store, token, role=None):
    """(bytes, the name it was sent as) of a picture waiting; 404 when it is gone, naming `role`'s picture and what to
    do where a draft names it (KB-168: never the saved picture kept in its place)."""
    try:
        path, meta = asset_writes._staged(store, token, PILE)
    except ProjectError as error:
        if role is None or error.status != 404:
            raise
        raise ProjectError(404, f'Its {role} picture sent is no longer waiting on the editor\'s server: a picture sent '
                                f'is let go when its material closes, or {asset_writes.UPLOAD_HOURS:g} hours after it '
                                f'was sent.', code='missing', role=role,
                           remedy=f'Drop the picture on its {role} slot again, then save.') from None
    try:
        return path.read_bytes(), meta.get('fileName') or 'picture'
    except OSError as error:
        raise ProjectError(500, f'A picture waiting can\'t be read: {os_reason(error)}.') from None


def reading(store, body):
    """The reading of the pictures `body.uploads` (material_reading.read), keyed by their tokens."""
    import material_reading
    uploads = body.get('uploads') if isinstance(body, dict) else None
    if not isinstance(uploads, list) or not uploads:
        raise ProjectError(400, f'Send {{uploads: [token, ...]}}: the pictures sent, up to {READING_MOST}.')
    if len(uploads) > READING_MOST:
        raise ProjectError(400, f'{len(uploads)} pictures were sent to be read together: the editor reads at most '
                                f'{READING_MOST} at once.', code='limit-pictures', limit=READING_MOST, found=len(uploads),
                           remedy='Read one material\'s pictures together (it takes six at most), a few at a time.')
    pictures = []
    for token in uploads:
        data, name = _picture(store, token)
        pictures.append((token, name, data))
    began = time.perf_counter()
    out = material_reading.read(pictures)
    editor_log.write('job', job='material reading', state='read', pictures=len(pictures),
                     seconds=round(time.perf_counter() - began, 2))
    return out


def _fields(body):
    fields = body.get('fields') or {}
    if not isinstance(fields, dict) or set(fields) - set(FIELD_KEYS):
        raise ProjectError(400, f'A draft\'s fields are {", ".join(FIELD_KEYS)}.')
    return fields


def assemble(store, body):
    """(record fields, files {name: bytes}, notes, source record or None) of a draft (the module's notes): its pictures
    taken from what was sent and, editing a saved one, from it; its fields over them. Each picture held to the one
    reader (material_assets.made and changed)."""
    if not isinstance(body, dict):
        raise ProjectError(400, 'Send {pictures, fields}.')
    pictures = body.get('pictures') or {}
    if not isinstance(pictures, dict):
        raise ProjectError(400, 'pictures is a record of the roles: {colour: {upload}, ...}.')
    fields = _fields(body)
    given, kept = {}, set()
    for role, p in pictures.items():
        if role not in material_assets.ROLES:
            raise ProjectError(400, f'No picture role {str(role)[:40]}: they are {", ".join(material_assets.ROLES)}.',
                               code='material-role')
        if isinstance(p, dict) and p.get('upload'):
            given[role] = _picture(store, p['upload'], role)
        elif isinstance(p, dict) and p.get('kept') is True:
            kept.add(role)
        else:
            raise ProjectError(400, f'Its {role} picture is {{upload: token}} or {{kept: true}}.')
    source = body.get('source')
    if kept and not source:
        # (a new material has no picture of its own to keep: one named kept is a fault, never left out quietly)
        raise ProjectError(400, f'A new material keeps no picture: its {sorted(kept)[0]} picture is {{kept: true}}. '
                                f'Send the picture itself ({{upload: token}}).', code='material-kept')
    normal = fields.get('normal') or {}
    green = normal.get('green') if isinstance(normal, dict) and normal.get('by') == 'given' else None
    values = fields.get('values')
    if values is not None and not isinstance(values, dict):
        raise ProjectError(400, 'values is a record of shine, glow and tint.')
    if source:
        if not isinstance(source, dict) or not isinstance(source.get('id'), str):
            raise ProjectError(400, 'source is {id, revision}: the saved material the draft edits.')
        rec, files, _ = store.capture('material', source['id'])
        unknown = kept - set(rec['pictures'])
        if unknown:
            raise ProjectError(400, f'The material keeps no {sorted(unknown)[0]} picture to keep: send the picture '
                                    f'itself ({{upload: token}}).', code='material-kept')
        change = {role: None for role in rec['pictures'] if role not in kept and role not in given}
        change.update(given)
        out, new_files, notes = material_assets.changed(
            rec, files, pictures=change, green=green, repeat=fields.get('repeat'), mapping=fields.get('mapping'),
            surface=fields.get('surface'), roughness=fields.get('roughness', False),
            values={k: (values or {}).get(k) for k in material_assets.VALUES.keys() | {'tint'}} if values is not None else None)
        named = set(out['pictures'].values())
        files = {n: new_files.get(n, files.get(n)) for n in named}
        out = {k: v for k, v in out.items() if k in material_assets.FIELDS}
    else:
        if 'colour' not in given:
            raise ProjectError(400, 'A material needs its colour picture: drop one on the Colour slot.',
                               code='material-colour')
        out, files, notes = material_assets.made(
            given, repeat=fields.get('repeat'), mapping=fields.get('mapping'), surface=fields.get('surface'), green=green,
            values={k: v for k, v in (values or {}).items() if v is not None} or None,
            roughness=bool(fields.get('roughness')))
        rec = None
    sizes = fields.get('sizes')
    if sizes is not None:
        if not isinstance(sizes, dict):
            raise ProjectError(400, 'sizes is a record of colour, normal and mask.')
        have = dict(out.get('sizes') or {})
        for key, size in sizes.items():
            if key in have:         # (a role it has no picture for takes no size)
                have[key] = list(size) if isinstance(size, list) else size
        out['sizes'] = have
    return out, files, notes, rec


def _checked(out, files, aid, name, extra=None):
    """The full record the store would write, checked by its rule (a 422 saying what is wrong), and its digest."""
    digests = {n: hashlib.sha256(bytes(b)).hexdigest() for n, b in files.items()}
    doc = dict(schema=asset_store.SCHEMAS['material'], schemaVersion=asset_store.SCHEMA_VERSION['material'], id=aid,
               name=name, tags=[], revision=1, origin=dict(how='made'), licence=None, credits=None,
               **{k: v for k, v in out.items() if k in material_assets.FIELDS and k != 'files'},
               files={n: dict(role='picture', sha256=digests[n], bytes=len(b)) for n, b in files.items()})
    doc.update(extra or {})
    material_assets.validate(doc)
    return doc, asset_store.content_digest('material', doc, digests)


def draft(store, cache, body, control=None):
    """The draft's page record (the module's notes): what the material view draws and says before it is saved."""
    import material_page
    began = time.perf_counter()
    out, files, notes, _ = assemble(store, body)
    name = str((body.get('name') if isinstance(body, dict) else None) or 'New material')[:120]
    doc, digest = _checked(out, files, DRAFT_ID, name)
    page = material_page.page_record(doc, files, digest, DRAFT_ID, cache, control)
    editor_log.write('job', job='material draft', state='made', seconds=round(time.perf_counter() - began, 2))
    return dict(page, notes=notes, draft=True)


def _words(value, most, what):
    if not isinstance(value, str) or not value.strip():
        raise ProjectError(400, f'Give {what}.')
    return value.strip()[:most]


def _common(body, current=None):
    """The common fields an edit or a new material sets (name, tags, licence, credits), over `current`'s."""
    out = {k: v for k, v in (current or {}).items() if k in ('name', 'tags', 'licence', 'credits')}
    for key in EDITABLE:
        if key not in body:
            continue
        value = body[key]
        if key == 'name':
            out['name'] = _words(value, 120, 'a name')
        elif key == 'tags':
            out['tags'] = asset_writes._tags(value)
        else:
            out[key] = value.strip()[: 200 if key == 'licence' else 2000] or None if isinstance(value, str) else None
    return out


def _let_go(store, body):
    for p in (body.get('pictures') or {}).values():
        if isinstance(p, dict) and p.get('upload'):
            try:
                asset_writes.discard(store, p['upload'], why=None, pile=PILE)
            except ProjectError:
                pass


def save_new(store, body):
    """The draft saved as a new material (the module's notes): {kind, id, name, revision, digest}."""
    if not isinstance(body, dict):
        raise ProjectError(400, 'Send {name, tags, pictures, fields}.')
    out, files, notes, _ = assemble(store, dict(body, source=None))
    common = _common(body)
    if 'name' not in common:
        raise ProjectError(400, 'Give the material a name.')
    record = dict(common, tags=common.get('tags', []), origin=dict(how='made', at=time.strftime('%Y-%m-%dT%H:%M:%S')),
                  **{k: v for k, v in out.items() if k != 'files'})
    with store.locked():
        aid = store.new_id('material', common['name'])
        answer = store.save('material', aid, record, files, expected=0)
    _let_go(store, body)
    _log('save', aid, name=common['name'], revision=answer['revision'])
    return dict(answer, kind='material', name=common['name'], notes=notes)


def _expected(value):
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ProjectError(400, 'Send expectedRevision: the revision the changes were made on.')
    return value


def save_edit(store, aid, body):
    """A saved material's edit (the module's notes): {kind, id, revision, savedAt, digest, asNew?}. Without
    `pictures` and `fields` only its name, tags, licence and credits change (a rename)."""
    if not isinstance(body, dict):
        raise ProjectError(400, 'Send {expectedRevision, changes}.')
    expected = _expected(body.get('expectedRevision'))
    changes = body.get('changes') or {}
    if not isinstance(changes, dict) or set(changes) - set(EDITABLE):
        raise ProjectError(400, f'This editor saves {", ".join(EDITABLE)}, the pictures and the fields of a material.')
    current = store.load('material', aid)
    if 'pictures' in body or 'fields' in body:
        out, files, notes, _ = assemble(store, dict(body, source=dict(id=aid, revision=expected)))
    else:
        out = {k: v for k, v in current.items() if k in material_assets.FIELDS and k != 'files'}
        files, notes = None, []
    common = _common(changes, current)
    record = dict(common, tags=common.get('tags', []), origin=current.get('origin') or dict(how='made'),
                  **{k: v for k, v in out.items() if k != 'files'})
    as_new = body.get('asNew')
    if as_new:
        if isinstance(as_new, dict) and as_new.get('name'):
            record['name'] = _words(as_new['name'], 120, 'a name')
        if files is None:
            _, files, _ = store.capture('material', aid)
        with store.locked():
            new = store.new_id('material', record['name'])
            answer = store.save('material', new, record, files, expected=0)
        _let_go(store, body)
        _log('save as new', new, name=record['name'], revision=answer['revision'], source=aid)
        return dict(answer, kind='material', asNew=True, source=aid, notes=notes)
    answer = store.save('material', aid, record, files, expected=expected)
    _let_go(store, body)
    renamed = record.get('name') != current.get('name')
    _log('rename' if renamed and files is None and set(changes) == {'name'} else 'save', aid, name=record.get('name'),
         revision=answer['revision'])
    return dict(answer, kind='material', notes=notes)


def duplicate(store, aid, body):
    """A copy of the material as a new one (its name `body.name`, else "<name> copy"), at revision 1."""
    record, files, _ = store.capture('material', aid)
    name = (body or {}).get('name') if isinstance(body, dict) else None
    name = _words(name, 120, 'a name') if name else f'{record["name"]} copy'[:120]
    fields = {k: v for k, v in record.items() if k not in ('schema', 'schemaVersion', 'id', 'revision', 'savedAt',
                                                           'created', 'files')}
    fields['name'] = name
    with store.locked():
        new = store.new_id('material', name)
        answer = store.save('material', new, fields, files, expected=0)
    _log('duplicate', new, name=name, revision=answer['revision'], source=aid)
    return dict(answer, kind='material', name=name, source=aid)


def delete(store, aid, query, documents=()):
    """The material moved to the deleted assets (asset_writes.delete), with what names it (material_assets.users: it
    goes ahead, a Build then leaving their zones and slots to the look, saying so)."""
    users = material_assets.users(store, aid, documents)
    out = asset_writes.delete(store, aid, query, kind='material')
    if users:
        out['users'] = users
        out['words'] = material_assets.users_words(users)
    return out


def material_part(parts):
    """The id of /assets/materials/<id>.json (`parts` after `assets`), or None. `reading.json` and `draft.json` are
    routes of their own for a POST alone, which `answer` takes first: for a PUT or a DELETE they name the material whose
    id is `reading` or `draft`, as a name Reading or Draft gives (KB-192)."""
    if len(parts) == 2 and parts[0] == 'materials' and parts[1].endswith('.json') and len(parts[1]) > len('.json'):
        return parts[1][:-5]
    return None


def answer(method, parts, query, store, cache, json_body, raw_body, control=None, documents=lambda: ()):
    """(status, body) of a request this module answers (`parts` after `assets`), or None for another (the module's
    notes). json_body(): the request's JSON; raw_body(): (rfile, length, started) of a picture's upload; control(): the
    control material's base for the draft's page material (asset_page.control_material); documents(): the saved
    projects and prefabs a delete names ([(kind, id, name, document)])."""
    if parts[:1] == ['pictures']:
        if store is None:
            raise ProjectError(404, 'No assets folder is set: Settings name one.', code='missing')
        if method == 'POST' and parts == ['pictures']:
            rfile, length, started = raw_body()
            return 201, asset_writes.receive(store, rfile, length, (query.get('name') or [''])[0], started,
                                             most=picture_file.BYTES, pile=PILE)
        if method == 'DELETE' and len(parts) == 2:
            return 200, asset_writes.discard(store, parts[1], pile=PILE)
        raise ProjectError(405, 'Not allowed.')
    if parts[:1] not in (['materials'], ['materials.json']) or method == 'GET':
        return None
    if store is None:
        raise ProjectError(404, 'No assets folder is set: Settings name one.', code='missing')
    if method == 'POST' and parts == ['materials', 'reading.json']:
        return 200, reading(store, json_body())
    if method == 'POST' and parts == ['materials', 'draft.json']:
        return 200, draft(store, cache, json_body(), control)
    if method == 'POST' and parts == ['materials.json']:
        return 201, save_new(store, json_body())
    aid = material_part(parts)
    if method == 'PUT' and aid:
        return 200, save_edit(store, aid, json_body())
    if method == 'DELETE' and aid:
        return 200, delete(store, aid, query, documents())
    if method == 'POST' and len(parts) == 3 and parts[2] in ('duplicate', 'favourite'):
        if parts[2] == 'duplicate':
            return 201, duplicate(store, parts[1], json_body())
        return 200, asset_writes.star(store, parts[1], json_body(), kind='material')
    return None


__all__ = ['DRAFT_ID', 'EDITABLE', 'READING_MOST', 'answer', 'assemble', 'delete', 'draft', 'duplicate', 'material_part', 'reading',
           'save_edit', 'save_new']
