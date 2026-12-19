"""The user's asset library for an agent (the asset library plan, 22.2 and 22.4; contracts sections 23 and 27c): read
through the user's running editor and copied into the workspace, and a model of the workspace offered to it and written
there only on the user's yes, through the editor's own route and checks (tools/viewer/asset_offers.py).

    mapmaker asset list --editor [<url>] [<words>]        the user's models, read only
    mapmaker asset fetch <id> --editor [<url>] [--as <id>]
                                                          one of them copied whole into the workspace's assets
    mapmaker asset import <id> --editor [<url>] [--as <id>] [--proposal [<reference>]] [--apply]
                                                          a model of the workspace offered to the user's library
    mapmaker asset recover [<id>] [--editor [<url>]] [--apply]
                                                          an offer or a fetch cut short, settled

What ties a workspace's model to one of the user's is kept beside the workspace's stores, under .mapmaker:

    asset-links/model-<id>.json     {kind, id, theirs {id, revision, digest, savedAt, name}, how (fetched, offered,
                                    same), library (the user's assets folder), editor {url, name, version, game,
                                    projects}, at, workspace {revision, digest}, history [the links before, newest last]}
    asset-transfers/model-<id>/     proposals/<reference>.json (each preview's review), pending.json (an offer or a fetch
                                    under way: written before its first request, taken away when it ends), <operation>/
                                    (what it sent, the bundle, or what a fetch downloaded), done/<operation>.json

A fetch keeps the user's revision whole: its revision number, its dates and its origin are the workspace's copy's too
(asset_store.AssetStore.adopt), so its content digest is the same on both sides and a later offer of it is known for
the same model, or a newer revision of it. Everything is judged by content digest, never by revision numbers alone
(two libraries' revision 3 may be other bytes): an offer adds a model the library lacks, writes a new revision over
the user's revision N where the workspace's copy came from that very revision, and is refused, with nothing written,
where the user's library holds another model of that id or saved theirs since (`--as <id>` offers it under another id).

An offer is written only as it was reviewed: the preview names its proposal (what would be written and what the user's
library held) by a reference, and `--apply` sends it only with that reference while the library still holds what was
reviewed, the editor checking the revision and that no page keeps unsaved changes of it (`require`) in its store's
lock as it writes. Without `--apply` nothing reaches the user's library.
"""
import json
import shutil
import uuid

import paths
paths.use('viewer', 'bake')
import asset_refs  # noqa: E402
import asset_store  # noqa: E402
from projects import ProjectError  # noqa: E402

from command_results import CONFLICT, FAILED, UNAVAILABLE, USAGE, Result, Stop, progress
from editor_client import EditorError
from map_runs import now, read_json, sha256, write_json
import project_patch
from project_patch import _canonical, _checked, _editor_record, _q, answering, connect, editor_arg
import workspace

LINKS, TRANSFERS = 'asset-links', 'asset-transfers'
CONDITIONS = ('revision', 'drafts')         # what an offer requires of the user's model as it is written
FIELDS = ('name', 'tags', 'size', 'pivot', 'slots', 'collision', 'light', 'detail', 'flags', 'licence', 'credits')
HISTORY = 20


# ---- the user's library --------------------------------------------------------------------------------------------

def old_editor(client):
    return Stop(UNAVAILABLE, 'the editor at %s serves no asset library to agents (it is older than this map maker): '
                'nothing was read or written there' % client.base, code='old-editor',
                next='ask the user to start the editor of this installation (xcom_editor.cmd restart), then run it again')


def connect_library(ws, url, result, writes=False, weight=False, words=()):
    """The user's editor (project_patch.connect's checks) and its library for an agent (GET /assets/library.json):
    (client, identity, listing). `writes`: one that takes an agent's offer and checks CONDITIONS as it writes it."""
    client, identity = connect(ws, url, result)
    try:
        query = {'weight': '1' if weight else '0'}
        if words:
            query['q'] = ' '.join(words)
        listing = client.get('/assets/library.json', query=query, timeout=900 if weight else 120)
    except EditorError as error:
        code = error.body.get('code') if isinstance(error.body, dict) else None
        if error.status in (404, 405) and code is None:
            raise old_editor(client)
        raise
    if not isinstance(listing, dict) or not isinstance(listing.get('models'), list):
        raise old_editor(client)
    if writes:
        missing = [c for c in CONDITIONS if c not in (listing.get('conditions') or [])]
        if missing or not isinstance(listing.get('offers'), int) or listing['offers'] < 1:
            raise Stop(UNAVAILABLE, 'the editor at %s does not take an agent\'s offer of an asset with its %s checked as it '
                       'writes (it is older than this map maker): nothing is written to it' % (
                           client.base, ', '.join(missing) or 'conditions'), code='old-editor',
                       next='ask the user to start the editor of this installation (xcom_editor.cmd restart), then run it again')
    if writes and not listing.get('folder'):
        raise Stop(UNAVAILABLE, 'the user\'s editor at %s has no assets folder set: nothing can be written to it'
                   % client.base, code='no-library', next='ask the user to set the assets folder in the editor\'s Settings')
    for row in listing.get('recovered') or []:
        result.note('their-recovered', 'the user\'s library settled a save that had stopped (%s)' % row.get('state'))
    return client, identity, listing


def theirs_of(client, aid):
    """One of the user's models as saved (GET /assets/models/<id>/files.json), or None when the library has none of that
    id; a model saved by a newer editor or one that can't be read is {state, error} (nothing of it is copied)."""
    try:
        found = client.get('/assets/models/%s/files.json' % _q(aid), timeout=600)
    except EditorError as error:
        code = error.body.get('code') if isinstance(error.body, dict) else None
        if error.missing and code == 'missing':
            return None
        if error.missing and code is None:
            raise old_editor(client)
        if error.conflict and code == 'newer':
            return dict(state='newer', error=error.message, schemaVersion=error.body.get('schemaVersion'))
        if error.status in (409, 422):
            return dict(state='unreadable', error=error.message)
        raise
    return dict(found, state='ok')


def store_of(ws):
    return asset_store.AssetStore(ws.settings()['assets'])


def ours_of(store, aid):
    """(record, {name: bytes}, digest) of the workspace's model, or None when it has none; a Stop when it can't be read."""
    try:
        return store.capture('model', aid)
    except ProjectError as error:
        if error.extra.get('code') == 'missing':
            return None
        raise Stop(FAILED, 'the workspace\'s model %s can\'t be read: %s' % (aid, error.message), code='unreadable',
                   next='mapmaker asset check %s' % aid)


# ---- what ties a workspace's model to the user's ---------------------------------------------------------------------

def link_path(ws, aid):
    return ws.state / LINKS / ('model-%s.json' % aid)


def read_link(ws, aid):
    try:
        return read_json(link_path(ws, aid)) if link_path(ws, aid).is_file() else None
    except (OSError, ValueError):
        return None


def write_link(ws, aid, how, theirs, listing, client, identity, ours):
    """The workspace's model `aid` tied to the user's `theirs` ({id, revision, digest, ...}), the link before kept in its
    history."""
    old = read_link(ws, aid)
    history = (old.get('history') or [])[-(HISTORY - 1):] + [{k: v for k, v in old.items() if k != 'history'}] if old else []
    record = dict(kind='model', id=aid, how=how, at=now(), library=listing.get('folder'), editor=_editor_record(client, identity),
                  theirs=dict({k: theirs.get(k) for k in ('id', 'revision', 'digest', 'savedAt')},
                              name=theirs.get('name') or (theirs.get('record') or {}).get('name')),
                  workspace=dict(revision=ours[0]['revision'], digest=ours[2]) if ours else None, history=history)
    return write_json(link_path(ws, aid), record)


def tied(link, theirs_id, folder):
    """The link's record of the user's model `theirs_id` in the library at `folder`, or None (another library's, or of
    another of the user's models)."""
    if not link or (link.get('theirs') or {}).get('id') != theirs_id:
        return None
    if folder and link.get('library') and not project_patch._same(link.get('library'), folder):
        return None
    return link['theirs']


def here_words(ours, link, theirs_id, folder, digest):
    """What the workspace holds of the user's model `theirs_id` (of content `digest`) under the same id, in words."""
    if ours is None:
        return None
    if ours[2] == digest:
        return 'the same model (revision %s here)' % ours[0]['revision']
    was = tied(link, theirs_id, folder)
    if was is None:
        return 'another model of its id'
    if was.get('digest') == ours[2]:
        return 'an older copy of it (revision %s, %s)' % (was.get('revision'), link.get('how'))
    return 'a copy of its revision %s, changed here since' % was.get('revision')


# ---- the transfers -----------------------------------------------------------------------------------------------------

def home_of(ws, aid):
    return ws.state / TRANSFERS / ('model-%s' % aid)


def pending_of(ws, aid):
    path = home_of(ws, aid) / 'pending.json'
    try:
        return read_json(path) if path.is_file() else None
    except (OSError, ValueError):
        return dict(kind='unreadable', id=aid, operation=None)


def begin(ws, aid, kind, **fields):
    """A transfer under way, kept before its first request: its record."""
    operation = '%s-%s' % (now().replace(':', '').replace('-', ''), uuid.uuid4().hex[:6])
    record = dict(kind=kind, id=aid, operation=operation, phase='prepared', at=now(), **fields)
    (home_of(ws, aid) / operation).mkdir(parents=True, exist_ok=True)
    write_json(home_of(ws, aid) / 'pending.json', record)
    return record


def mark(ws, record, phase, **fields):
    record.update(phase=phase, **fields)
    write_json(home_of(ws, record['id']) / 'pending.json', record)


def close(ws, record, outcome, **fields):
    """The transfer ended (`outcome`: made, not-made, abandoned): its record kept under done/, what a fetch downloaded
    taken away."""
    home = home_of(ws, record['id'])
    write_json(home / 'done' / ('%s.json' % record['operation']), dict(record, outcome=outcome, ended=now(), **fields))
    # (what a fetch downloaded, and the bundle an offer sent: the workspace's own files, named in the record by hash)
    shutil.rmtree(home / record['operation'], ignore_errors=True)
    (home / 'pending.json').unlink(missing_ok=True)


def refuse_pending(ws, aid, url):
    found = pending_of(ws, aid)
    if found is not None:
        raise Stop(CONFLICT, 'an %s of the model %s may have been cut short (%s): it is settled first, and nothing was done'
                   % ('offer' if found.get('kind') == 'offer' else 'fetch', aid, found.get('operation')), code='pending',
                   next='mapmaker asset recover %s %s (it says what it finds; nothing is written without --apply)'
                        % (aid, editor_arg(url)))


# ---- asset list --editor ------------------------------------------------------------------------------------------------

@answering('asset list')
def run_editor_list(args, result):
    ws = workspace.current(args)
    client, identity, listing = connect_library(ws, args.editor, result, weight=True, words=args.words)
    store, folder = store_of(ws), listing.get('folder')
    rows = []
    for row in listing['models']:
        if row.get('state') != 'ok':
            result.warn(row.get('state') or 'unreadable', 'the user\'s model %s %s: %s' % (
                row['id'], 'was saved by a newer editor' if row.get('state') == 'newer' else 'can\'t be read', row.get('error')),
                where=row['id'])
            rows.append(dict(row, here=None))
            continue
        ours = ours_of(store, row['id'])
        here = here_words(ours, read_link(ws, row['id']), row['id'], folder, row.get('digest'))
        rows.append(dict(row, here=here))
        facts, weight = row.get('facts') or {}, row.get('weight') or {}
        tiles = facts.get('tiles') or ['?', '?']
        result.note('model', '%s  %r  revision %s, %s by %s tiles and %s storeys, %s triangles%s%s%s' % (
            row['id'], row.get('name'), row.get('revision'), tiles[0], tiles[1], facts.get('storeys', '?'),
            facts.get('triangles', '?'),
            ', a placement about %s on disk and %s in memory' % (_mb(weight['disk']), _mb(weight['memory'])) if weight else '',
            ', unsaved changes kept' if row.get('drafts') else '', ', in this workspace: %s' % here if here else ''),
            where=row['id'])
    result.data.update(editor=client.base, library=folder, models=rows, deleted=listing.get('deleted') or [])
    result.summary = ('The user\'s asset library at %s has %d model%s%s. Nothing was written or copied.' % (
        client.base, len(rows), '' if len(rows) == 1 else 's', ' holding %s' % ' '.join(args.words) if args.words else '')
        if folder else 'The user\'s editor at %s has no assets folder set. Nothing was written or copied.' % client.base)
    result.next = ('mapmaker asset fetch <id> %s copies one into this workspace (mapmaker asset list, without --editor, lists '
                   'the workspace\'s own)' % editor_arg(client.base))
    return result


def _mb(n):
    return '%.2f MB' % (n / 1048576) if n >= 104858 else '%.1f KB' % (n / 1024)


# ---- asset fetch ---------------------------------------------------------------------------------------------------------

@answering('asset fetch')
def run_fetch(args, result):
    ws = workspace.current(args)
    theirs_id, aid = args.id, args.as_id or args.id
    for word in (theirs_id, aid):
        problem = asset_refs.id_problem(word)
        if problem:
            raise Stop(USAGE, '%r is not an asset id: %s' % (word, problem[1]), code='id')
    refuse_pending(ws, aid, args.editor)
    client, identity, listing = connect_library(ws, args.editor, result)
    result.target = aid
    theirs = theirs_of(client, theirs_id)
    if theirs is None:
        raise Stop(UNAVAILABLE, 'the user\'s asset library has no model %s: nothing was copied' % theirs_id, code='no-asset',
                   next='mapmaker asset list %s lists them by id' % editor_arg(client.base))
    if theirs['state'] != 'ok':
        raise Stop(UNAVAILABLE, 'the user\'s model %s %s: nothing was copied (%s)' % (
            theirs_id, 'was saved by a newer editor' if theirs['state'] == 'newer' else 'can\'t be read', theirs.get('error')),
            code='newer-schema' if theirs['state'] == 'newer' else 'unreadable',
            next='install the editor\'s own version, then run mapmaker init on this workspace again'
            if theirs['state'] == 'newer' else 'ask the user to open it in the editor\'s asset view, which says what is wrong')
    store = store_of(ws)
    ours, link = ours_of(store, aid), read_link(ws, aid)
    result.data.update(id=aid, source=theirs_id, revision=theirs['revision'], digest=theirs['digest'], editor=client.base,
                       library=listing.get('folder'), files=theirs['files'])
    if theirs.get('drafts'):
        result.warn('draft', 'a page of the editor keeps unsaved changes of this model: the copy is its saved revision %s, '
                    'without them' % theirs['revision'])
    expected = 0
    if ours is not None:
        was = tied(link, theirs_id, listing.get('folder'))
        if ours[2] == theirs['digest']:
            write_link(ws, aid, (link or {}).get('how') or 'same', dict(theirs, id=theirs_id), listing, client, identity, ours)
            result.revision = ours[0]['revision']
            result.summary = ('The workspace holds the user\'s model %s as %s already (the same content, %s): nothing was '
                              'copied.' % (theirs_id, aid, theirs['digest'][:12]))
            result.next = 'mapmaker asset show %s' % aid
            return result
        if was is None or was.get('digest') != ours[2]:
            raise Stop(CONFLICT, 'the workspace has its own model %s (%s): it is never written over, and nothing was copied'
                       % (aid, 'changed here since it was taken from the user\'s library' if was else 'not one taken from the '
                          'user\'s library'), code='id-taken',
                       next='mapmaker asset fetch %s %s --as <another id> copies the user\'s beside it'
                            % (theirs_id, editor_arg(client.base)))
        expected = ours[0]['revision']
        result.note('replaces', 'the workspace\'s copy of the user\'s revision %s, unchanged here, is replaced by their '
                    'revision %s (the one before is kept as the store\'s previous revision)' % (was.get('revision'), theirs['revision']))
    transfer = begin(ws, aid, 'fetch', source=theirs_id, revision=theirs['revision'], digest=theirs['digest'],
                     expected=expected, editor=client.base, library=listing.get('folder'))
    folder = home_of(ws, aid) / transfer['operation']
    files = {}
    for row in theirs['files']:
        progress('reading %s of the user\'s model %s (%s)' % (row['name'], theirs_id, _mb(row['bytes'])))
        target = folder / row['name'].replace('/', '__')
        try:
            client.download('/assets/models/%s/file' % _q(theirs_id), target, row['sha256'],
                            query={'name': row['name'], 'sha256': row['sha256']}, timeout=900)
        except (EditorError, ValueError) as error:
            close(ws, transfer, 'not-made', why=str(error))
            raise Stop(CONFLICT, 'the user\'s model %s was saved or changed while it was read (%s): nothing was copied'
                       % (theirs_id, getattr(error, 'message', error)), code='moved-while-read',
                       next='mapmaker asset fetch %s %s' % (theirs_id, editor_arg(client.base)))
        files[row['name']] = target.read_bytes()
    again = theirs_of(client, theirs_id)
    if not again or again.get('digest') != theirs['digest'] or again.get('revision') != theirs['revision']:
        close(ws, transfer, 'not-made', why='saved while it was read')
        raise Stop(CONFLICT, 'the user\'s model %s was saved again while it was read: nothing was copied' % theirs_id,
                   code='moved-while-read', next='mapmaker asset fetch %s %s' % (theirs_id, editor_arg(client.base)))
    mark(ws, transfer, 'read')
    try:
        answer = store.adopt('model', aid, theirs['record'], files, expected=expected)
    except ProjectError as error:
        close(ws, transfer, 'not-made', why=error.message)
        raise Stop(CONFLICT if error.status == 409 else FAILED, 'the user\'s model %s could not be kept in the workspace: %s. '
                   'Nothing was copied' % (theirs_id, error.message), code=error.extra.get('code') or 'not-kept')
    if answer['digest'] != theirs['digest']:
        close(ws, transfer, 'made', digest=answer['digest'])
        raise Stop(FAILED, 'the copy of %s reads back as another model than the user\'s (%s, not %s)' % (
            theirs_id, answer['digest'][:12], theirs['digest'][:12]), code='not-as-sent')
    ours = store.capture('model', aid)
    write_link(ws, aid, 'fetched', dict(theirs, id=theirs_id), listing, client, identity, ours)
    close(ws, transfer, 'made', revision=answer['revision'])
    result.revision = answer['revision']
    result.keep(store.place('model', aid), 'the workspace\'s copy')
    result.summary = ('Copied the user\'s model %s (revision %s, %s) into the workspace\'s assets%s, whole: %d file(s). Nothing '
                      'was written to the user\'s editor.' % (theirs_id, theirs['revision'], theirs['digest'][:12],
                                                              ' as %s' % aid if aid != theirs_id else '', len(files)))
    result.next = 'mapmaker asset show %s' % aid
    return result


# ---- asset import --editor: an offer -----------------------------------------------------------------------------------

def differs(theirs, ours_record, ours_pictures):
    """What the workspace's record changes of the user's ([{field, theirs, ours, words}]): its fields, its files and
    its file's pictures."""
    out = []
    record = theirs['record']
    for key in FIELDS:
        a, b = record.get(key), ours_record.get(key)
        if a != b:
            out.append(dict(field=key, theirs=a, ours=b, words='%s: %s -> %s' % (key, _short(a), _short(b))))
    files = {r['name']: r['sha256'] for r in theirs['files']}
    mine = {n: e['sha256'] for n, e in ours_record['files'].items()}
    for name in sorted(set(files) | set(mine)):
        if files.get(name) != mine.get(name):
            out.append(dict(field='file', name=name, theirs=files.get(name), ours=mine.get(name), words='its %s: %s -> %s' % (
                name, (files.get(name) or 'none')[:12], (mine.get(name) or 'none')[:12])))
    theirs_pictures = {p['name']: p for p in theirs.get('pictures') or []}
    mine_pictures = {p['name']: p for p in ours_pictures}
    for name in sorted(set(theirs_pictures) | set(mine_pictures)):
        a, b = theirs_pictures.get(name), mine_pictures.get(name)
        if (a or {}).get('sha256') != (b or {}).get('sha256'):
            out.append(dict(field='picture', name=name, theirs=a, ours=b, words='its picture %r: %s -> %s' % (
                name, _picture(a), _picture(b))))
    return out


def _short(value):
    text = json.dumps(value, ensure_ascii=False, sort_keys=True)
    return text if len(text) <= 80 else text[:77] + '...'


def _picture(p):
    return 'none' if not p else '%d by %d, %s' % (p['width'], p['height'], _mb(p['bytes']))


def pictures_of(data):
    import model_file
    model = model_file.read(data)
    return [dict(name=i['name'], width=i['width'], height=i['height'], bytes=len(i['data']), sha256=sha256(i['data']))
            for i in model['images']]


def judge_offer(ours, theirs, link, target, folder):
    """(action, words) of an offer of the workspace's model `ours` as the user's `target`: add, revise or same; or a Stop
    with its choices, nothing written (the module's notes)."""
    if theirs is None:
        was = tied(link, target, folder)
        return 'add', ('a new model of the user\'s library%s' % (
            ' (their model %s, revision %s, is no longer there: deleted?)' % (target, was.get('revision')) if was else ''))
    if theirs['state'] != 'ok':
        raise Stop(CONFLICT, 'the user\'s library has a model %s that %s: it is never written over, and nothing was written'
                   % (target, 'was saved by a newer editor' if theirs['state'] == 'newer' else 'can\'t be read'),
                   code='theirs-%s' % theirs['state'], next='offer it under another id: --as <new id>')
    if theirs['digest'] == ours[2]:
        return 'same', 'the user\'s library holds this very model (revision %s)' % theirs['revision']
    was = tied(link, target, folder)
    if was is not None and was.get('digest') == theirs['digest']:
        return 'revise', 'a new revision over the user\'s revision %s, which the workspace\'s copy came from (%s)' % (
            theirs['revision'], link.get('how'))
    if was is not None:
        raise Stop(CONFLICT, 'the user saved their model %s since the workspace took it (their revision %s now, the '
                   'workspace\'s copy came from revision %s): theirs is never written over, and nothing was written' % (
                       target, theirs['revision'], was.get('revision')), code='theirs-changed',
                   next='mapmaker asset fetch %s --editor --as <id> copies theirs beside it to compare; or offer the '
                        'workspace\'s under another id: --as <new id>' % target)
    raise Stop(CONFLICT, 'the user\'s library has another model %s (revision %s, %r): it is never written over, and nothing '
               'was written' % (target, theirs['revision'], theirs['record'].get('name')), code='id-taken',
               next='offer it under another id: --as <new id> (then point the map\'s placements at that id)')


def review_of(ours, theirs, action, target, aid, listing, client):
    """The review an --apply is bound to, and its reference."""
    review = dict(action=action, id=target, source=aid, library=listing.get('folder'),
                  workspace=dict(revision=ours[0]['revision'], digest=ours[2],
                                 files={n: e['sha256'] for n, e in sorted(ours[0]['files'].items())}),
                  theirs=None if theirs is None else dict(revision=theirs['revision'], digest=theirs['digest'],
                                                          drafts=theirs.get('drafts', 0)),
                  expected=theirs['revision'] if theirs else 0)
    return review, sha256(_canonical(review))[:16]


def changed_since(reviewed, review):
    """What differs between the review an --apply names and the one now, in words."""
    if reviewed is None:
        return 'the proposal named is not one this workspace made for this model'
    words = []
    if reviewed.get('workspace') != review['workspace']:
        words.append('the workspace\'s model was changed (revision %s now)' % review['workspace']['revision'])
    if reviewed.get('library') != review['library']:
        words.append('this is another editor\'s library')
    if reviewed.get('id') != review['id']:
        words.append('it is offered as another id')
    was, now_ = reviewed.get('theirs') or {}, review['theirs'] or {}
    if was.get('revision') != now_.get('revision') or was.get('digest') != now_.get('digest'):
        words.append('the user\'s library changed: %s' % (
            'their model %s is gone' % review['id'] if not now_ else 'a model %s appeared there' % review['id'] if not was
            else 'their model was saved again (revision %s, reviewed %s)' % (now_.get('revision'), was.get('revision'))))
    if was.get('drafts') != now_.get('drafts'):
        words.append('a page keeps unsaved changes of their model')
    return '; '.join(words) or 'the proposal is another'


def bundle_of(record, files):
    """The stored zip an offer sends: every file the record names, nothing else (written by the one writer of the
    editor's bundles, asset_bundles.stored_zip: the same files make the same bytes)."""
    import asset_bundles
    return asset_bundles.stored_zip([(name, files[name]) for name in record['files']])


def _hint(aid, url, target, *more):
    return ' '.join(['mapmaker asset import %s %s' % (aid, editor_arg(url))] + (['--as %s' % target] if target != aid else [])
                    + [m for m in more if m])


@answering('asset import')
def run_offer(args, result):
    ws = workspace.current(args)
    aid, target = str(args.file), args.as_id or str(args.file)
    if args.more:
        raise Stop(USAGE, 'with --editor, asset import offers one model of the workspace by its id: give its id alone',
                   code='usage', next='mapmaker asset import <id> --editor --proposal')
    for word in (aid, target):
        problem = asset_refs.id_problem(word)
        if problem:
            raise Stop(USAGE, '%r is not an asset id: %s (with --editor, asset import offers a model of the workspace by '
                       'its id: mapmaker asset list gives them)' % (word, problem[1]), code='id')
    refuse_pending(ws, aid, args.editor)
    store = store_of(ws)
    ours = ours_of(store, aid)
    if ours is None:
        raise Stop(UNAVAILABLE, 'the workspace has no model %s: nothing was offered' % aid, code='no-asset',
                   next='mapmaker asset list gives the workspace\'s models; mapmaker asset import <file> brings one in')
    if target != aid:
        here = ours_of(store, target)
        if here is not None and here[2] != ours[2]:
            raise Stop(USAGE, 'the workspace has a model %s of its own: offered as %s, its maps could not name it. Choose an '
                       'id neither library has' % (target, target), code='as-taken-here',
                       next='mapmaker asset import %s --editor --as <another id> --proposal' % aid)
    client, identity, listing = connect_library(ws, args.editor, result, writes=args.apply)
    folder = listing.get('folder')
    if not folder:
        raise Stop(UNAVAILABLE, 'the user\'s editor at %s has no assets folder set: nothing can be offered to it' % client.base,
                   code='no-library', next='ask the user to set the assets folder in the editor\'s Settings')
    result.target = '%s%s' % (aid, ' as %s' % target if target != aid else '')
    theirs = theirs_of(client, target)
    link = read_link(ws, aid)
    action, words = judge_offer(ours, theirs, link, target, folder)
    record, files, digest = ours
    result.data.update(id=target, source=aid, action=action, revision=record['revision'], digest=digest, editor=client.base,
                       library=folder, theirs=None if theirs is None else dict(revision=theirs['revision'],
                                                                              digest=theirs['digest']))
    if theirs and theirs.get('drafts'):
        return result.stop(CONFLICT, 'a page of the user\'s editor keeps unsaved changes of their model %s: nothing was '
                           'written' % target, next='ask the user to save or discard them in the editor, then %s'
                           % _hint(aid, client.base, target, '--proposal'), code='draft')
    if action == 'same':
        write_link(ws, aid, (link or {}).get('how') or 'same', dict(theirs, id=target), listing, client, identity, ours)
        result.revision = theirs['revision']
        result.summary = ('The user\'s library holds this very model as %s (revision %s, %s): nothing to offer, and nothing '
                          'was written.' % (target, theirs['revision'], digest[:12]))
        result.next = 'publish or put the map that places it (mapmaker publish <key> --editor)'
        return result
    found = differs(theirs, record, pictures_of(files['model.glb'])) if theirs else []
    for row in found:
        result.note('differs-' + row['field'], row['words'], where=row.get('name'))
    weight = _weight(record, files, digest, ws, result)
    wreck = wreck_of_offer(store, client, record, result)
    review, reference = review_of(ours, theirs, action, target, aid, listing, client)
    home = home_of(ws, aid)
    proposal = dict(review, at=now(), editor=client.base, words=words, differs=found, weight=weight,
                    record={k: record.get(k) for k in FIELDS + ('origin',)})
    write_json(home / 'proposals' / ('%s.json' % reference), proposal)
    result.data.update(proposal=reference, review=review, differs=found, weight=weight, **({'wreck': wreck} if wreck else {}))
    result.keep(home / 'proposals' / ('%s.json' % reference), 'the proposal: what would be written')
    result.note('proposal', 'proposal %s: %s, model %s %r (the workspace\'s revision %s, %s) with %d file(s)%s%s' % (
        reference, words, target, record['name'], record['revision'], digest[:12], len(files),
        '; a placement adds about %s on disk and %s in the game\'s memory' % (_mb(weight['disk']), _mb(weight['memory']))
        if weight else '', '; %d change(s) to theirs' % len(found) if theirs else ''))
    if not args.apply:
        result.summary = ('Would write model %s to the user\'s asset library at %s: %s. Nothing was written. Only with the '
                          'user\'s yes for this model, run the next line.' % (target, client.base, words))
        result.next = _hint(aid, client.base, target, '--proposal %s --apply' % reference)
        return result
    if not args.proposal or args.proposal != reference:
        path = home / 'proposals' / ('%s.json' % args.proposal) if args.proposal else None
        reviewed = read_json(path) if path is not None and path.is_file() else None
        if not args.proposal:
            raise Stop(USAGE, 'an offer is written only as it was reviewed, on the user\'s yes: give the reference its preview '
                       'named (--proposal <reference> --apply). Nothing was written', code='no-proposal',
                       next=_hint(aid, client.base, target, '--proposal') + ' (the preview names it)')
        raise Stop(CONFLICT, 'the offer is no longer the one reviewed (%s): nothing was written' % changed_since(reviewed, review),
                   code='changed-since-review', next=_hint(aid, client.base, target, '--proposal') + ' (a new review)')
    return carry_out_offer(ws, client, identity, listing, review, reference, ours, result)


def wreck_of_offer(store, client, record, result):
    """What an offer of a breaking model says of its wreck (asset_breaks.wreck_of), which it does not carry (an offer
    is one model): {id, workspace: revision or None, theirs: {state, revision, digest} or None, same}, said as a note,
    or a warning where the user's library lacks it or holds another model of its id (the model then breaks leaving
    nothing there, until the wreck is offered: mapmaker asset import <wreck> --editor --proposal). None for one that
    leaves none."""
    import asset_breaks
    wid = asset_breaks.wreck_of(record)
    if not wid:
        return None
    mine = ours_of(store, wid)
    theirs = theirs_of(client, wid)
    same = bool(mine and theirs and theirs.get('state') == 'ok' and theirs.get('digest') == mine[2])
    named = record['breaks']['wreck'].get('revision')
    out = dict(id=wid, named=named, workspace=mine[0]['revision'] if mine else None, same=same,
               theirs=None if theirs is None else {k: theirs.get(k) for k in ('state', 'revision', 'digest')})
    offer = 'mapmaker asset import %s %s --proposal' % (wid, editor_arg(client.base))
    if same and isinstance(theirs.get('revision'), int) and isinstance(named, int) and named > theirs['revision']:
        result.warn('wreck-revision', 'it leaves the model %s as its wreck, revision %s, and the user\'s library holds it '
                    'at revision %s: their editor refuses a wreck named past its revision. Set it again on the workspace\'s '
                    'model (mapmaker asset set %s --breaks wreck=%s) or offer the wreck first (%s)'
                    % (wid, named, theirs['revision'], record['id'], wid, offer), wreck=wid)
    elif same:
        result.note('wreck', 'it leaves the model %s as its wreck, which the user\'s library holds as it is here '
                    '(revision %s)' % (wid, theirs.get('revision')), wreck=wid)
    else:
        result.warn('wreck-not-offered', 'it leaves the model %s as its wreck, which this offer does not carry (an offer is '
                    'one model) and the user\'s library %s: there it breaks and leaves nothing until the wreck is offered '
                    '(%s)' % (wid, 'lacks' if theirs is None else 'holds as another model' if theirs.get('state') == 'ok'
                              else 'can\'t read', offer), wreck=wid, next=offer)
    return out


def _weight(record, files, digest, ws, result):
    """What one placement of the model adds to a map (model_forecast.forecast), or None where it can't be worked out."""
    import made_model
    import model_forecast
    try:
        settings = ws.settings()
        table, _ = model_forecast.forecast(record, files, digest, settings['cache'],
                                           instance=model_forecast.instance_bytes(settings.get('game')))
        return dict(disk=table['disk'], memory=table['memory'])
    except (made_model.ModelBuildError, ValueError) as error:
        result.note('no-forecast', 'what a placement would add to a map can\'t be worked out before a build: %s' % error)
        return None


def send_offer(client, target, token, record, expected, reference, result):
    """The offer written while the user's model is at `expected` (0: none) and no page keeps unsaved changes of it, sent
    at most twice; an answer lost is read back first. Gives the editor's answer, or None when it was made and read back
    as such."""
    require = dict(revision=expected, drafts='none')
    body = dict(upload=token, record=record, expectedRevision=expected, require=require, proposal=reference)
    for attempt in (1, 2):
        try:
            answer = client.post('/assets/models/%s/offer' % _q(target), body, timeout=900)
        except EditorError as error:
            if not error.unanswered:
                code = (error.body or {}).get('code') if isinstance(error.body, dict) else None
                failed = (error.body or {}).get('failed') if isinstance(error.body, dict) else None
                raise Stop(CONFLICT if error.conflict else FAILED, 'the editor refused the offer: %s' % error.message,
                           code='moved' if failed and 'revision' in failed else 'draft' if failed else code or 'refused',
                           outcome='refused')
            result.warn('lost-answer', 'the offer had no answer: the user\'s library is read back before anything is sent again')
            there = theirs_of(client, target)
            if there and there.get('state') == 'ok' and there['revision'] == expected + 1:
                return None
            unchanged = there is None if not expected else bool(there and there.get('revision') == expected)
            if not unchanged or attempt == 2:
                raise Stop(UNAVAILABLE, 'whether the offer was written is not known (%s)' % error.message, code='unknown-outcome',
                           outcome='unknown')
            if not client.get('/assets/offers/%s.json' % token).get('waiting'):
                raise Stop(UNAVAILABLE, 'the offer was not written, and its files are no longer waiting in the editor',
                           code='not-made', outcome='not-made')
            result.note('resent', 'the offer was not written: sent once more')
            continue
        _checked(answer, require, 'offer')
        return answer


def carry_out_offer(ws, client, identity, listing, review, reference, ours, result):
    """The offer sent as reviewed: kept before the first request, the bundle uploaded, the offer written, read back,
    the link recorded, the transfer closed."""
    record, files, digest = ours
    aid, target, expected = review['source'], review['id'], review['expected']
    transfer = begin(ws, aid, 'offer', target=target, expected=expected, digest=digest, proposal=reference,
                     editor=client.base, library=listing.get('folder'), upload=None,
                     theirs=review['theirs'])
    data = bundle_of(record, files)
    bundle = home_of(ws, aid) / transfer['operation'] / 'bundle.zip'
    bundle.write_bytes(data)
    result.data['transfer'] = transfer['operation']
    try:
        progress('sending model %s to the user\'s library (%s)' % (aid, _mb(len(data))))
        sent = client.json('POST', '/assets/uploads', raw=data, kind='application/zip',
                           query={'name': '%s.zip' % aid, 'bundle': '1'}, timeout=900)
        mark(ws, transfer, 'uploaded', upload=sent['upload'])
        answer = send_offer(client, target, sent['upload'], record, expected, reference, result)
    except EditorError as error:
        close(ws, transfer, 'not-made', why=error.message)
        raise Stop(UNAVAILABLE if error.unanswered else FAILED, 'the offer was not written: %s. Nothing was written to the '
                   'user\'s library' % error.message, code='not-made',
                   next=_hint(aid, client.base, target, '--proposal') + ' (a new review)')
    except Stop as stop:
        outcome = stop.data.get('outcome')
        if outcome in ('refused', 'not-made'):
            close(ws, transfer, 'not-made', why=stop.message)
            raise Stop(stop.status, '%s. Nothing was written to the user\'s library' % stop.message, code=stop.code,
                       next=_hint(aid, client.base, target, '--proposal') + ' (a new review)')
        mark(ws, transfer, 'sent')
        raise Stop(stop.status, 'the offer of %s was cut short: %s. Nothing is sent again to finish it (the transfer %s is '
                   'kept)' % (aid, stop.message, transfer['operation']), code=stop.code,
                   next='mapmaker asset recover %s %s (it reads the user\'s library and says what is there; nothing is '
                        'written without --apply)' % (aid, editor_arg(client.base)))
    mark(ws, transfer, 'sent')
    there = theirs_of(client, target)
    if not there or there.get('state') != 'ok' or there.get('digest') != digest:
        raise Stop(FAILED, 'the user\'s library holds model %s, but not as it was sent (%s)' % (
            target, (there or {}).get('digest', 'none')[:12]), code='not-as-sent',
            next='mapmaker asset recover %s %s' % (aid, editor_arg(client.base)))
    finish_offer(ws, client, identity, listing, transfer, there, ours, result)
    result.revision = there['revision']
    result.summary = ('Wrote model %s to the user\'s asset library (revision %s, %s)%s. The user finds it on the Open '
                      'window\'s Assets side and in the Add panel\'s Models after a reload; a map that places it can be '
                      'published or put now.' % (target, there['revision'], digest[:12],
                                                 ' from the workspace\'s %s' % aid if target != aid else ''))
    result.next = ('point the map\'s placements of %s at %s (the generator\'s d.model, or a model-set change), then mapmaker '
                   'publish <key> --editor' % (aid, target) if target != aid else 'mapmaker publish <key> --editor')
    return result


def finish_offer(ws, client, identity, listing, transfer, there, ours, result):
    """An offer read back as made: the link recorded (and, offered under another id, the workspace's own copy under
    that id, so its maps can name it), the transfer closed."""
    aid, target = transfer['id'], transfer['target']
    write_link(ws, aid, 'offered', dict(there, id=target), listing, client, identity, ours)
    if target != aid:
        store = store_of(ws)
        if ours_of(store, target) is None:
            store.adopt('model', target, there['record'], ours[1])
            write_link(ws, target, 'offered', dict(there, id=target), listing, client, identity, store.capture('model', target))
            result.note('copied-as', 'the workspace keeps the model as %s too (the same content), so its maps can name it' % target)
    close(ws, transfer, 'made', revision=there['revision'])


# ---- asset recover --------------------------------------------------------------------------------------------------------

def pendings(ws, aid=None):
    root = ws.state / TRANSFERS
    if aid is not None:
        found = pending_of(ws, aid)
        return [found] if found else []
    out = []
    for home in sorted(root.iterdir()) if root.is_dir() else []:
        if home.name.startswith('model-'):
            found = pending_of(ws, home.name[6:])
            if found:
                out.append(found)
    return out


def recover_fetch(ws, store, transfer, apply, result):
    """A fetch cut short: kept whole (the store holds the model of the digest it read: its link written) or not at all
    (what it downloaded taken away). Gives the words."""
    held = ours_of(store, transfer['id'])
    folder = home_of(ws, transfer['id']) / transfer['operation']
    if held is not None and held[2] == transfer.get('digest'):
        words = 'the workspace holds the user\'s model %s whole (revision %s): the fetch was made' % (
            transfer.get('source'), held[0]['revision'])
        if apply:
            old = read_link(ws, transfer['id']) or {}
            link = dict(old, kind='model', id=transfer['id'], how='fetched', at=now(), library=transfer.get('library'),
                        editor=dict(url=transfer.get('editor')), workspace=dict(revision=held[0]['revision'], digest=held[2]),
                        theirs=dict(id=transfer.get('source'), revision=transfer.get('revision'), digest=transfer.get('digest')))
            write_json(link_path(ws, transfer['id']), link)
            close(ws, transfer, 'made', revision=held[0]['revision'])
        return 'finish', words
    downloaded = sorted(p.name for p in folder.iterdir()) if folder.is_dir() else []
    words = 'the workspace\'s assets hold no copy of it%s: the fetch was not made' % (
        ' (%d file(s) half copied are kept aside: %s)' % (len(downloaded), ', '.join(downloaded[:4])) if downloaded else '')
    if apply:
        close(ws, transfer, 'not-made', why='recovered')
    return 'not-made', words


def recover_offer(ws, transfer, url, apply, result):
    """An offer cut short, judged by what the user's library holds now: (action, words). Nothing is ever sent again."""
    if url is None:
        return 'ask', 'an offer of model %s to the user\'s library may have been cut short: --editor reads the library' % transfer['id']
    client, identity, listing = connect_library(ws, url, result)
    target, expected, digest = transfer['target'], transfer['expected'], transfer['digest']
    there = theirs_of(client, target)
    token = transfer.get('upload')
    waiting = False
    if token:
        try:
            waiting = bool(client.get('/assets/offers/%s.json' % token).get('waiting'))
        except EditorError:
            waiting = False
    let_go = ''
    if waiting:
        let_go = '; its files are still waiting in the editor (upload %s)%s' % (token, ', let go' if apply else ', to be let go')
        if apply:
            client.delete('/assets/uploads/%s' % token)
    elif transfer.get('phase') == 'prepared':
        let_go = '; whether its files reached the editor is not known (an upload left there is let go by the editor after six hours)'
    if there and there.get('state') == 'ok' and there.get('digest') == digest:
        if apply:
            store = store_of(ws)
            finish_offer(ws, client, identity, listing, transfer, there, store.capture('model', transfer['id']), result)
        return 'finish', 'the user\'s library holds model %s as it was offered (revision %s): the offer was made%s' % (
            target, there['revision'], let_go)
    before = transfer.get('theirs') or {}
    unchanged = there is None if not expected else bool(there and there.get('revision') == expected
                                                        and there.get('digest') == before.get('digest'))
    if unchanged:
        if apply:
            close(ws, transfer, 'not-made', why='recovered')
        return 'not-made', 'the user\'s library is as the offer found it (%s): the offer was not made%s' % (
            'no model %s' % target if there is None else 'their revision %s' % expected, let_go)
    if apply:
        result.keep(home_of(ws, transfer['id']) / transfer['operation'] / 'bundle.zip', 'what the offer sent')
    return 'moved', ('the user\'s library holds model %s otherwise than before and after the offer (%s): nothing there is '
                     'taken back or written over%s' % (target, 'none' if there is None else 'revision %s, %s' % (
                         there.get('revision'), (there.get('digest') or '')[:12]), let_go))


@answering('asset recover')
def run_recover(args, result):
    ws = workspace.current(args)
    store = store_of(ws)
    settled = store.recover()
    for row in settled:
        result.note('settled', 'the workspace\'s assets settled a save that had stopped (%s: %s)' % (row['state'], row.get('reason')))
    found = pendings(ws, args.id)
    result.target = args.id
    result.data.update(settled=settled, transfers=[], applied=bool(args.apply))
    if not found:
        result.summary = ('No offer or fetch of %s is under way: nothing to recover.' % ('the model %s' % args.id if args.id else
                                                                                    'a model')
                          + (' The workspace\'s assets settled %d save(s) that had stopped.' % len(settled) if settled else ''))
        return result
    moved = []
    for transfer in found:
        if transfer.get('kind') == 'fetch':
            action, words = recover_fetch(ws, store, transfer, args.apply, result)
        elif transfer.get('kind') == 'offer':
            action, words = recover_offer(ws, transfer, args.editor, args.apply, result)
        else:
            action, words = 'unreadable', 'its record can\'t be read (%s)' % (home_of(ws, transfer['id']) / 'pending.json')
        result.data['transfers'].append(dict(id=transfer['id'], kind=transfer.get('kind'), operation=transfer.get('operation'),
                                             action=action, words=words))
        (result.warn if action in ('moved', 'ask', 'unreadable') else result.note)(
            'recover-%s' % action, '%s %s: %s' % (transfer.get('kind'), transfer['id'], words), where=transfer['id'])
        if action in ('moved', 'ask', 'unreadable'):
            moved.append((transfer, action))
    done = [t for t in result.data['transfers'] if t['action'] in ('finish', 'not-made')]
    if not args.apply:
        result.summary = 'Found %d transfer(s) cut short; would settle %d. Nothing was written.' % (len(found), len(done))
        result.next = 'mapmaker asset recover%s%s --apply' % (' %s' % args.id if args.id else '',
                                                             ' %s' % editor_arg(args.editor) if args.editor else '')
        if any(a == 'ask' for _, a in moved):
            result.next = 'mapmaker asset recover%s --editor (reads the user\'s library, writing nothing)' % (
                ' %s' % args.id if args.id else '')
        return result
    result.summary = 'Settled %d of %d transfer(s) cut short; nothing was sent again.' % (len(done), len(found))
    if moved:
        transfer, action = moved[0]
        if action == 'moved':
            result.stop(CONFLICT, result.summary + ' The user\'s library changed under the offer of %s: it stays as the user '
                        'left it.' % transfer['id'], code='moved',
                        next='mapmaker asset import %s --editor --proposal (a new review), once the user says which to keep'
                             % transfer['id'])
        elif action == 'ask':
            result.next = 'mapmaker asset recover %s --editor --apply' % transfer['id']
    return result


# ---- what publish, put and prefab import send ------------------------------------------------------------------------------

def library_check(ws, client, document, theirs_doc=None, key=None):
    """The models `document` places judged against the user's library (by content digest) and the workspace's own:
    [(status, code, words, next)] of what keeps a write from naming them, empty when the user's library holds every one
    (or the user's own copy `theirs_doc` placed it); and notes [(code, words)]."""
    import project_needs
    rows = project_needs.asset_requirements(document)
    if not rows:
        return [], []
    url = client.base
    try:
        listing = client.get('/assets/library.json', query={'weight': '0'}, timeout=300)
    except EditorError as error:
        code = error.body.get('code') if isinstance(error.body, dict) else None
        if error.status in (404, 405) and code is None:
            stop = old_editor(client)
            return [(UNAVAILABLE, 'old-editor', stop.message + ': the models it places can\'t be checked against the user\'s '
                     'library', stop.next)], []
        raise
    folder = listing.get('folder')
    theirs = {r['id']: r for r in listing.get('models') or []}
    placed = {r['id'] for r in project_needs.asset_requirements(theirs_doc)} if theirs_doc else set()
    store = store_of(ws)
    problems, notes = [], []
    offer = lambda aid: 'mapmaker asset import %s %s --proposal' % (aid, editor_arg(url))
    for row in rows:
        aid = row['id']
        t, o, link = theirs.get(aid), ours_of(store, aid), read_link(ws, aid)
        if t is None:
            if o is not None:
                problems.append((UNAVAILABLE, 'assets-not-in-library', 'the user\'s asset library has no model %s, which %d '
                                 'placement(s) name' % (aid, row['records']), offer(aid)))
            elif aid in placed:
                notes.append(('asset-gone-there', 'the user\'s library no longer has model %s, which their own copy places: '
                              'its placements are kept as they are' % aid))
            else:
                problems.append((UNAVAILABLE, 'assets-not-in-library', 'neither the user\'s asset library nor the workspace has '
                                 'model %s, which %d placement(s) name' % (aid, row['records']),
                                 'take the placements out (mapmaker inspect%s lists them), or bring the model\'s file in with '
                                 'mapmaker asset import <file> --id %s and offer it' % (' %s' % key if key else '', aid)))
            continue
        if t.get('state') != 'ok':
            notes.append(('asset-unreadable-there', 'the user\'s model %s %s: their editor builds it as it reads it' % (
                aid, 'was saved by a newer editor' if t.get('state') == 'newer' else 'can\'t be read')))
            continue
        if o is None or o[2] == t.get('digest'):
            continue
        was = tied(link, aid, folder)
        offered_as = (link or {}).get('theirs', {}).get('id') if link and (link.get('theirs') or {}).get('id') != aid else None
        if offered_as:
            problems.append((CONFLICT, 'asset-offered-as', 'the workspace\'s model %s is in the user\'s library as %s, and '
                             'their %s is another model' % (aid, offered_as, aid),
                             'point the placements at %s (the generator\'s d.model, or a model-set change), then send again'
                             % offered_as))
        elif was is not None and was.get('digest') == t.get('digest'):
            problems.append((UNAVAILABLE, 'assets-older-in-library', 'the user\'s library holds model %s at revision %s, older '
                             'than the workspace\'s (revision %s)' % (aid, t.get('revision'), o[0]['revision']), offer(aid)))
        elif was is not None and was.get('digest') == o[2]:
            notes.append(('asset-newer-there', 'the user\'s library holds a newer revision of model %s (%s) than the '
                          'workspace\'s copy: their Build takes theirs' % (aid, t.get('revision'))))
        elif was is not None:
            problems.append((CONFLICT, 'asset-both-changed', 'the user saved model %s since the workspace took it, and the '
                             'workspace changed it too' % aid,
                             'mapmaker asset fetch %s %s --as <id> copies theirs to compare; or offer the workspace\'s under '
                             'another id: mapmaker asset import %s %s --as <new id> --proposal' % (aid, editor_arg(url), aid,
                                                                                                     editor_arg(url))))
        elif aid in placed:
            notes.append(('asset-theirs', 'the user\'s model %s is another than the workspace\'s of that id: their own copy '
                          'places theirs, and their Build takes theirs' % aid))
        else:
            problems.append((CONFLICT, 'asset-id-taken', 'the user\'s library has another model %s than the workspace\'s' % aid,
                             'offer the workspace\'s under another id (mapmaker asset import %s %s --as <new id> --proposal) '
                             'and point the placements at it' % (aid, editor_arg(url))))
    return problems, notes


def refusal(problems, what):
    """The Stop of a write that would name models the user's library lacks: every problem said, the first's step next."""
    status, code, words, step = problems[0]
    more = ['%s (%s)' % (w, c) for _, c, w, _ in problems[1:]]
    nexts = list(dict.fromkeys(p[3] for p in problems))
    return Stop(status, '%s: %s%s. Sent as it is, it would name models the user\'s editor can\'t find, and its Builds would '
                'leave them out' % (what, words, ''.join('; ' + m for m in more)), code=code,
                next='; then '.join(nexts) + '; then send it again', assets=[dict(code=c, words=w, next=n) for _, c, w, n in problems])


def needs_rows(ws, client, rows, url):
    """What the user's library holds of each asset requirement, for needs: {id: {state, revision, digest, offer, fetch,
    words}} (None where no editor was asked)."""
    if client is None:
        return None
    try:
        listing = client.get('/assets/library.json', query={'weight': '0'}, timeout=300)
    except EditorError:
        return {r['id']: dict(state='unknown') for r in rows}
    folder = listing.get('folder')
    theirs = {r['id']: r for r in listing.get('models') or []}
    store, out = store_of(ws), {}
    for row in rows:
        aid = row['id']
        t, o, link = theirs.get(aid), None, read_link(ws, aid)
        try:
            o = store.capture('model', aid)
        except ProjectError:
            o = None
        seen = dict(state='none' if t is None else t.get('state', 'ok'), revision=(t or {}).get('revision'),
                    digest=(t or {}).get('digest'))
        if t is not None and o is None:
            seen['fetch'] = 'mapmaker asset fetch %s %s' % (aid, editor_arg(url))
        elif t is None and o is not None:
            seen['offer'] = 'mapmaker asset import %s %s --proposal' % (aid, editor_arg(url))
        elif t is not None and o is not None and t.get('digest') != o[2]:
            was = tied(link, aid, folder)
            if was is not None and was.get('digest') == o[2]:
                seen['fetch'] = 'mapmaker asset fetch %s %s' % (aid, editor_arg(url))
                seen['newer'] = True
            elif was is not None and was.get('digest') == t.get('digest'):
                seen['offer'] = 'mapmaker asset import %s %s --proposal' % (aid, editor_arg(url))
                seen['older'] = True
            else:
                seen['other'] = True
        out[aid] = seen
    return out


# ---- the commands ------------------------------------------------------------------------------------------------------------

def add_commands(commands):
    p = commands.leaf('fetch', run_fetch, 'Copy one of the user\'s models into the workspace\'s assets (from the user\'s '
                      'editor to this workspace)', group='asset', description=(
                          'Copy one model of the user\'s asset library into this workspace\'s own assets, whole: its record '
                          'and every file it keeps (its model.glb, and the .gltf and files a model made from one keeps under '
                          'source/), only reading there. The copy keeps the user\'s revision, dates and origin, so its '
                          'content digest is theirs and a later offer of it back is known for the same model or a newer '
                          'revision of it (the tie is kept in .mapmaker/asset-links). Each file is read by its SHA-256 and '
                          'the model read again after: a save meanwhile stops it, with nothing copied. A model of that id in '
                          'the workspace is never written over, unless it is an unchanged copy of an earlier revision of the '
                          'same model of the user\'s (then replaced, the one before kept as its previous revision): --as '
                          '<id> copies it under another id. A fetch cut short is settled by mapmaker asset recover.'))
    p.add_argument('id', help='the model\'s id in the user\'s library (mapmaker asset list --editor gives them)')
    project_patch.editor_option(p)
    p.add_argument('--as', dest='as_id', metavar='<id>', help='the id the workspace keeps it as (default: the user\'s)')
    p = commands.leaf('recover', run_recover, 'Settle an offer or a fetch of a model that may have been cut short',
                      group='asset', description=(
                          'An offer (asset import <id> --editor) and a fetch (asset fetch) keep what they do in the '
                          'workspace before their first request. When one was cut short, recover says what it finds: a fetch '
                          'whose copy is whole in the workspace\'s assets (then recorded) or not there at all (what it half '
                          'copied taken away); an offer, with --editor, by what the user\'s library holds now: the model as '
                          'it was offered (recorded as made), the library as the offer found it (closed as not made), or '
                          'anything else (a stop: nothing there is taken back or written over). Files of an offer still '
                          'waiting in the editor are let go. The workspace\'s assets settle a save that stopped part way '
                          'first. Nothing is ever sent again, and without --apply nothing is written anywhere.'))
    p.add_argument('id', nargs='?', help='the workspace\'s model (default: every one with a transfer under way)')
    p.add_argument('--editor', nargs='?', const=project_patch.MAIN, metavar='<url>', help='the user\'s editor an offer was '
                   'made to, read to judge it (alone: %s)' % project_patch.MAIN)
    p.add_argument('--apply', action='store_true', help='settle what was found (without: only say it)')


__all__ = ['connect_library', 'library_check', 'needs_rows', 'refusal', 'run_editor_list', 'run_fetch', 'run_offer',
           'run_recover', 'theirs_of']
