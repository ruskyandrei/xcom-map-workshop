"""What an agent reads of the user's assets, and what it offers to them (the asset library plan, 22.2 and 22.4;
contracts section 27c): the map maker's side of the assets folder, beside the page's reads (asset_page.py) and writes
(asset_writes.py). viewer.py handle_assets asks this module first; a write is behind the server's same-origin check.
Every read is a read: nothing of the assets folder is written by one (what it derives, a model's geometry and its
weight, lives in the cache under the asset's content digest).

    GET  /assets/library.json?q=<words>&weight=0|1   the library for an agent: {version, folder (its path, or null),
                                                     conditions (what a write may require: asset_store.CONDITIONS),
                                                     offers (OFFERS_VERSION), models: [row], deleted: [...]}; a row
                                                     {id, name, tags, revision, savedAt, state, schemaVersion, bytes,
                                                     drafts, digest, size, slots, facts, weight: {disk, memory}} (the
                                                     last five where it reads; weight left out with weight=0)
    GET  /assets/models/<id>/files.json              one model as saved: {version, kind, id, revision, savedAt,
                                                     schemaVersion, digest, name, record (as the store keeps it),
                                                     files: [{name, role, bytes, sha256}], pictures (its file's: [{name,
                                                     width, height, bytes, sha256}]), drafts}; 404 code missing (with
                                                     `deleted`, how many deleted copies of it are kept), 409 code newer
    GET  /assets/models/<id>/file?name=<file>&sha256=<digest>
                                                     one of its files as kept, its bytes checked against its record;
                                                     another digest than the record's now: 409 code changed (`found`)
    GET  /assets/offers/<upload>.json                whether an upload is still waiting ({upload, waiting, bytes?}):
                                                     nothing is read as a model and nothing is let go
    POST /assets/models/<id>/offer {upload, record, expectedRevision, require, proposal}
                                                     an agent's offer written as the model's next revision (its first
                                                     with expectedRevision 0): the bundle sent before as an upload
                                                     (POST /assets/uploads?bundle=1, a zip of stored files) holding
                                                     every file the record names and nothing else, each held to its
                                                     bytes and SHA-256, and the revision written of those alone (none
                                                     of the one before kept); then AssetStore.save, with the store's own
                                                     checks (the record whole, the model through the one checked
                                                     reader, expectedRevision and `require` in its lock). The upload
                                                     is let go either way. 201 {kind, id, revision, savedAt, digest,
                                                     files, required, by}
    GET  /assets/materials/<id>/files.json, GET /assets/materials/<id>/file?name=&sha256=,
    POST /assets/materials/<id>/offer               the same for a material made from pictures (stage L4a): its
                                                     `pictures` its own files as read ([{name, role, width, height,
                                                     bytes, sha256}]), each picture of an offer held to the one reader
                                                     (asset_store.check_picture) before the save's own checks; the
                                                     library's `materials` lists them ({id, name, tags, revision,
                                                     savedAt, state, digest, drafts, pictures, repeat, mapping, surface})
    GET  /assets/looks/<id>/files.json, POST /assets/looks/<id>/offer
                                                     the same for a saved look (stage M6): it keeps no file, so an offer
                                                     sends no upload ({record, expectedRevision, require, proposal}), the
                                                     record held to the store's own checks (saved_looks.py's rule); the
                                                     library's `looks` lists them ({id, name, tags, revision, savedAt,
                                                     state, digest, setting, materials: the materials from pictures it
                                                     names, {id: [revisions]}})

Each offer written is an `asset` line of the editor log, `do: offer`, `by: agent`, with the proposal the agent's
preview named.
"""
import hashlib
import re
import sys
from pathlib import Path

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))     # tools/paths.py
import paths  # noqa: E402
import asset_store  # noqa: E402
import asset_writes  # noqa: E402
import editor_log  # noqa: E402
from projects import ProjectError  # noqa: E402

paths.use('bake')
import model_file  # noqa: E402

OFFERS_VERSION = 1          # what this module answers; a map maker writes to no editor that names none
BUNDLE_BYTES = asset_writes.BUNDLE_BYTES        # an offer's bundle: a model and the sources it was made from
SHA = re.compile(r'[0-9a-f]{64}')


class File:
    """A route's answer that is a file's bytes, not JSON."""

    def __init__(self, data):
        self.data = data


KINDS = dict(models='model', materials='material', looks='look')     # a route's folder: the kind it reads and writes


def _drafts(store, aid, kind='model'):
    return len(store.drafts(kind, aid))


def _material_row(store, summary):
    """A material from pictures' row for an agent: its pictures' sizes as read, its repeat, mapping and surface."""
    row = {k: summary.get(k) for k in ('id', 'name', 'tags', 'revision', 'savedAt', 'state', 'error', 'schemaVersion',
                                       'bytes') if k in summary}
    if summary.get('state') != 'ok':
        return row
    row['drafts'] = _drafts(store, summary['id'], 'material')
    try:
        record, files, digest = store.capture('material', summary['id'])
    except ProjectError as error:
        return dict(row, state='unreadable' if error.extra.get('code') != 'newer' else 'newer', error=error.message)
    row.update(digest=digest, pictures=_pictures('material', record, files),
               **{k: record.get(k) for k in ('repeat', 'mapping', 'surface')})
    return row


def _look_row(store, summary):
    """A saved look's row for an agent: its content digest, setting and the materials from pictures it names."""
    import saved_looks
    row = dict(summary)
    if summary.get('state') != 'ok':
        return row
    try:
        record = store.load('look', summary['id'])
    except ProjectError as error:
        return dict(row, state='unreadable', error=error.message)
    return dict(row, digest=asset_store.content_digest('look', record, {}), setting=record.get('setting'),
                materials=saved_looks.assets_of(record['choices']))


def _pictures(kind, record, files):
    """The pictures an offer's review compares: a model's file's own, a material's own files ([{name, width, height,
    bytes, sha256}], or None where they do not read)."""
    if kind == 'look':
        return []               # (a saved look keeps no file)
    try:
        if kind == 'material':
            import picture_file
            out = []
            for role, name in sorted((record.get('pictures') or {}).items()):
                h = picture_file.header(files[name])
                out.append(dict(name=name, role=role, width=h['width'], height=h['height'], bytes=len(files[name]),
                                sha256=hashlib.sha256(files[name]).hexdigest()))
            return out
        model = model_file.read(files['model.glb'])
        return [dict(name=i['name'], width=i['width'], height=i['height'], bytes=len(i['data']),
                     sha256=hashlib.sha256(i['data']).hexdigest()) for i in model['images']]
    except (model_file.ModelError, ValueError, KeyError):
        return None


def _row(store, cache, summary, weigh):
    row = {k: summary.get(k) for k in ('id', 'name', 'tags', 'revision', 'savedAt', 'state', 'error', 'schemaVersion',
                                       'bytes') if k in summary}
    if summary.get('state') != 'ok':
        return row
    row['drafts'] = _drafts(store, summary['id'])
    try:
        record, files, digest = store.capture('model', summary['id'])
    except ProjectError as error:
        return dict(row, state='unreadable' if error.extra.get('code') != 'newer' else 'newer', error=error.message)
    row.update(digest=digest, size=record['size'], slots=len(record['slots']), collision=record['collision'].get('mode'))
    import asset_model
    try:
        geo, _ = asset_model.cached(cache, digest, record, files['model.glb'])
        facts = asset_model.facts(geo)
        row['facts'] = {k: facts[k] for k in ('box', 'tiles', 'levels', 'storeys', 'triangles', 'parts') if k in facts}
    except (model_file.ModelError, ValueError, KeyError, OSError) as error:
        return dict(row, state='unreadable', error='Its model does not read: %s' % error)
    if weigh is not None:
        try:
            table = weigh(record, files, digest)
            row['weight'] = dict(disk=table['disk'], memory=table['memory'])
        except Exception as error:      # noqa: BLE001 (a forecast that can't be made is said, the row kept)
            row['weightError'] = str(error)
    return row


def library(store, cache, words=(), weigh=None):
    """The library for an agent (the module's notes)."""
    if store is None:
        return dict(version=OFFERS_VERSION, offers=OFFERS_VERSION, folder=None, conditions=list(asset_store.CONDITIONS),
                    models=[], materials=[], looks=[], deleted=[])
    # (what each listing settled of a save that had stopped, said once however many listings this read takes)
    rows = store.list('model', words)
    settled = list(store.recovered)
    materials = store.list('material', words)
    settled += store.recovered
    looks = store.list('look', words)
    settled += store.recovered
    return dict(version=OFFERS_VERSION, offers=OFFERS_VERSION, folder=str(store.root),
                conditions=list(asset_store.CONDITIONS), models=[_row(store, cache, r, weigh) for r in rows],
                materials=[_material_row(store, r) for r in materials],
                looks=[_look_row(store, r) for r in looks],
                deleted=[dict(d, when=d['entry'].split(' ', 1)[0][:8]) for d in store.deleted('model')
                         + store.deleted('material') + store.deleted('look')],
                recovered=settled)


def files_of(store, aid, kind='model'):
    """One model or material as saved (the module's notes)."""
    try:
        record, files, digest = store.capture(kind, aid)
    except ProjectError as error:
        if error.extra.get('code') == 'missing':
            raise ProjectError(404, error.message, code='missing', id=aid,
                               deleted=sum(1 for d in store.deleted(kind) if d['id'] == aid)) from None
        raise
    # (the pictures its file holds, or a material's own: what an offer's review compares)
    return dict(version=OFFERS_VERSION, kind=kind, id=aid, revision=record['revision'], savedAt=record.get('savedAt'),
                schemaVersion=record.get('schemaVersion'), digest=digest, record=record, drafts=_drafts(store, aid, kind),
                name=record.get('name'), pictures=_pictures(kind, record, files),
                files=[dict(name=n, role=e['role'], bytes=e['bytes'], sha256=e['sha256'])
                       for n, e in sorted((record.get('files') or {}).items())])


def file_of(store, aid, query, kind='model'):
    """One of a model's or a material's files as kept (the module's notes)."""
    name, digest = (query.get('name') or [''])[0], (query.get('sha256') or [''])[0]
    if not SHA.fullmatch(digest):
        raise ProjectError(400, 'Name the file\'s SHA-256 (64 hex digits) as its record gives it.')
    record = store.load(kind, aid)
    entry = (record.get('files') or {}).get(name)
    if entry is None or not asset_store.FILE_NAME.fullmatch(name):
        raise ProjectError(404, f'The {kind} {aid} keeps no file {name!r}.', code='missing')
    if entry['sha256'] != digest:
        raise ProjectError(409, f'The {kind} {aid} was saved since: its {name} is another file now.', code='changed',
                           found=entry['sha256'], revision=record['revision'])
    return File(store.read_file(kind, aid, name, record))


def waiting(store, token):
    """Whether the upload `token` is still waiting to be read (the module's notes)."""
    path, meta = asset_writes._paths(store, token)
    if not path.is_file():
        return dict(upload=token, waiting=False)
    try:
        size = path.stat().st_size
    except OSError:
        size = None
    return dict(upload=token, waiting=True, bytes=size)


def _bundle(path, record):
    """{name: bytes} of the stored zip at `path`: every file the record names and nothing else, each its bytes and its
    SHA-256 (a ProjectError 422 code bundle saying what is not)."""
    import zipfile
    want = record.get('files')
    if not isinstance(want, dict) or not want or len(want) > asset_store.MAX_FILES:
        raise ProjectError(400, 'Send the record with its files ({name: {role, bytes, sha256}}).')
    for name, entry in want.items():
        if (not isinstance(name, str) or not asset_store.FILE_NAME.fullmatch(name) or not isinstance(entry, dict)
                or isinstance(entry.get('bytes'), bool) or not isinstance(entry.get('bytes'), int)
                or not 0 < entry['bytes'] <= model_file.FILE_BYTES or not SHA.fullmatch(str(entry.get('sha256')))):
            raise ProjectError(400, 'The record names a file this editor doesn\'t keep (%r).' % str(name)[:60])

    def refused(words):
        return ProjectError(422, 'The offer\'s files are not the ones its record names: %s. Nothing was written.' % words,
                            code='bundle')
    try:
        with zipfile.ZipFile(path) as z:
            infos = z.infolist()
            names = [i.filename for i in infos]
            if len(set(names)) != len(names) or sorted(names) != sorted(want):
                extra = sorted(set(names) - set(want))
                missing = sorted(set(want) - set(names))
                raise refused('%s%s' % ('it holds %s, which the record does not name' % ', '.join(extra[:4]) if extra else '',
                                        ('; ' if extra and missing else '') + ('it lacks %s' % ', '.join(missing[:4]) if missing else '')
                                        or 'a file is in it twice'))
            out = {}
            for info in infos:
                entry = want[info.filename]
                if info.compress_type != zipfile.ZIP_STORED:
                    raise refused('%s is compressed (a bundle\'s files are stored)' % info.filename)
                if info.file_size != entry['bytes']:
                    raise refused('%s is %d bytes, not %d' % (info.filename, info.file_size, entry['bytes']))
                data = z.read(info)
                if hashlib.sha256(data).hexdigest() != entry['sha256']:
                    raise refused('%s is other bytes than its SHA-256 says' % info.filename)
                out[info.filename] = data
            return out
    except (zipfile.BadZipFile, zipfile.LargeZipFile, OSError, EOFError, ValueError) as error:
        if isinstance(error, ProjectError):
            raise
        raise refused('it is not a zip of stored files (%s)' % error) from None


def offer(store, aid, body, kind='model'):
    """An agent's offer written (the module's notes)."""
    if not isinstance(body, dict):
        raise ProjectError(400, 'Send {upload, record, expectedRevision, require}.')
    token, record = body.get('upload'), body.get('record')
    expected = body.get('expectedRevision')
    if isinstance(expected, bool) or not isinstance(expected, int) or expected < 0:
        raise ProjectError(400, 'Send expectedRevision: the revision the offer was reviewed over (0: none).')
    if not isinstance(record, dict):
        raise ProjectError(400, 'Send the record the offer writes.')
    require = body.get('require')
    if kind == 'look':
        # (a saved look keeps no file: its record alone, held to the store's checks)
        answer = store.save('look', aid, record, expected=expected, require=require)
        editor_log.write('asset', do='offer', by='agent', assetKind=kind, id=aid, name=record.get('name'),
                         revision=answer['revision'], expected=expected, proposal=body.get('proposal'))
        return dict(answer, by='agent')
    path, _ = asset_writes._staged(store, token)
    try:
        files = _bundle(path, record)
        if kind == 'material':
            for name, data in sorted(files.items()):
                asset_store.check_picture(name, data)
        # (the bundle holds every file the record names: the revision is those and no other, none of the revision
        # before carried over, so its digest is the one the offer was reviewed by, KB-185)
        answer = store.save(kind, aid, record, files=files, expected=expected, require=require, keep=())
    finally:
        asset_writes.discard(store, token, why=None)
    editor_log.write('asset', do='offer', by='agent', assetKind=kind, id=aid, name=record.get('name'),
                     revision=answer['revision'], expected=expected, proposal=body.get('proposal'),
                     bytes=sum(len(d) for d in files.values()))
    return dict(answer, by='agent')


def answer(method, parts, query, store, cache, json_body, weigh=None):
    """(status, body) of a request under /assets/ this module answers (`parts` after `assets`), or None for one it does
    not. `weigh(record, files, digest)`: one placement's weight table (asset_weight.forecast's), or None."""
    if method == 'GET' and parts == ['library.json']:
        words = [w for w in ' '.join(query.get('q', [])).split() if w]
        want = (query.get('weight') or ['1'])[0] != '0'
        return 200, library(store, cache, words, weigh if want else None)
    if len(parts) == 3 and parts[0] in KINDS and parts[2] in ('files.json', 'file', 'offer'):
        kind = KINDS[parts[0]]
        if store is None:
            raise ProjectError(404, 'No assets folder is set: Settings name one.', code='missing', id=parts[1])
        if method == 'GET' and parts[2] == 'files.json':
            return 200, files_of(store, parts[1], kind)
        if method == 'GET' and parts[2] == 'file':
            return 200, file_of(store, parts[1], query, kind)
        if method == 'POST' and parts[2] == 'offer':
            return 201, offer(store, parts[1], json_body(), kind)
        raise ProjectError(405, 'Not allowed.')
    if len(parts) == 2 and parts[0] == 'offers' and parts[1].endswith('.json'):
        if method != 'GET':
            raise ProjectError(405, 'Not allowed.')
        if store is None:
            raise ProjectError(404, 'No assets folder is set: Settings name one.', code='missing')
        return 200, waiting(store, parts[1][:-5])
    return None


__all__ = ['BUNDLE_BYTES', 'File', 'OFFERS_VERSION', 'answer', 'file_of', 'files_of', 'library', 'offer', 'waiting']
