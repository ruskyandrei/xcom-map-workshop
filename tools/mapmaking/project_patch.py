"""A project of the user's editor taken into a workspace, changed there and handed back, without losing what the user
did meanwhile.

    mapmaker fetch <project> --editor [<url>] [--key <key>]    the user's project as a baseline and a working copy
    mapmaker fetch --from-key <key> --editor [<url>]           a map's own project again, by what the map is tied to
    mapmaker projects --editor [<url>]                         the editor's projects by id (read only)
    mapmaker diff <old> <new>                                  two documents compared whole
    mapmaker upgrade <key>                                     an older schema saved anew by the page (workspace only)
    mapmaker patch <operation> <key> ...                       a reviewable change of the working copy
    mapmaker publish <key> --editor [<url>] [--proposal <reference> --apply] [--name <name>] [--output <map name>]
                                                               the working copy made a new project in the editor
    mapmaker put <key> --editor [<url>] [--proposal <reference> --apply] [--picture]  an existing project updated from the working copy
    mapmaker recover <key> --editor [<url>] [--apply]          a publish or put cut short: finished, or settled
    mapmaker prefab import <prefab> --editor [<url>] [--replace] [--proposal <reference> --apply]
    mapmaker prefab recover <prefab> --editor [<url>] [--apply]   a prefab's import cut short: its preview alone

Only fetch, projects, publish, put, recover and prefab import and recover reach the user's editor (with editor_reads.py's
prefab list --editor and prefab fetch, which only read there), and only the address --editor gives (the main editor's port when none is given), on this computer: each first checks that it is XCOM Map
Workshop, reads the same game as the workspace and is not the workspace's own server. Nothing is written there without
--apply; without it a command says what it would do. No headless page is ever opened there. A next step a command
suggests names the same editor it worked on (`editor_arg`), so a retry never falls back on the main editor, and a
map's own project is fetched again by its key (--from-key), never by a name.

What a map folder keeps (map_runs.py):

    maps/<key>/map.json            the project's id, name and base map, and `copy`: the hash of the working copy's
                                   file as it was put there from a baseline (`sha256`: a copy changed here since no
                                   longer has it) and the editor's revision it derives from (`base`)
    maps/<key>/published/          the editor's project as last fetched or written, never changed afterwards:
      baseline.json                  the document exactly as the editor sent it, revision and all
      picture.png                    its map picture, the bytes the document names
      record.json                    which editor, the revision, the SHA-256 of the fetched bytes, when, the picture,
                                     and whether the editor kept an unsaved draft
      baseline-<revision>.json ...   the ones before, kept when the editor's revision moved
      pending.json                   a publish or put under way, until it is read back as made (`Transfer`)
      transfers/<operation>/         what each one sent, kept: its documents, its picture, the copy it began from
    maps/<key>/runs/<run>/         an upgrade's or a patch's before.json, the saved project.json and its diff

The working copy lives in the workspace's own projects folder. A fetch puts it there as a project file, its picture
beside it, as a project file sent from elsewhere is taken in: a save through the server would be refused for the
fixed output names of a project the user's game install holds or that was renamed, and a tool's save of an older
schema is refused outright. Patches and upgrades then save it through the workspace's server, with its revision.

An update keeps the user's work: put sends the baseline's own revision as expectedRevision, so a save made in the
editor since stops it; it reads the whole project again first, waits while the editor keeps an unsaved draft, and
keeps the project's id, creation time, output names and (unless --picture) picture. Every write to the user's editor
also requires, checked by the editor in its store's lock as it writes, that no page keeps unsaved changes of the
project and that its kept picture is the one read (an editor that does not check those is not written to). An answer
lost or refused on the way may hide a write that was made: the project is read back before anything is sent again,
after every such answer. What a transfer cut short made is left as it is, never taken back by a delete or a write
over it: the transfer stays under way, the command says what is known, and recover decides from what the editor
holds (transfer_decisions.py).
"""
import collections
import json
import os
from pathlib import Path
import re
import secrets
import time
from urllib.parse import quote

import paths
paths.use('viewer', 'editor')
import atomic_files  # noqa: E402
import pictures  # noqa: E402
from prefabs import PrefabStore  # noqa: E402
from projects import ID, READ_VERSIONS, SCHEMA_VERSION, ProjectError, ProjectStore, file_stem, valid_output  # noqa: E402
import settings as editor_settings  # noqa: E402
from version import NAME, VERSION  # noqa: E402

from command_results import CONFLICT, FAILED, UNAVAILABLE, USAGE, Result, Stop
from editor_client import MAIN, EditorClient, EditorError, check_loopback
from map_runs import MapFolder, map_of, now, read_json, sha256, write_json
import patch_ops
import map_ownership
from patch_ops import SERVER_KEYS
import transfer_decisions
from transfer_decisions import FIRST_SAVED, PICTURE_KEPT, PREPARED
import workspace
import workspace_server

# what a write to the user's editor asks it to check as it writes (projects.conditions): an editor whose project list
# does not name them all would write without checking, and is not written to
WRITE_CONDITIONS = ('revision', 'picture', 'drafts')

PREVIEW_CHANGES = 40        # the most changes a preview lists in words (--json gives them all)


def answering(command):
    """A command whose Result is made before its work (`work(args, result)`), so a Stop or an editor's refusal met on
    the way ends it with what it found so far still said: the diff that explains a conflict, the names an editor
    offered."""
    def wrap(work):
        def run(args):
            result = Result(command, getattr(args, 'key', None))
            try:
                return work(args, result) or result
            except Stop as stop:
                result.stop(stop.status, stop.message, stop.next, stop.code)
                result.data.update(stop.data)
                return result
            except EditorError as error:
                status = CONFLICT if error.conflict else UNAVAILABLE if error.unanswered else FAILED
                return result.stop(status, error.message if error.unanswered else 'the editor refused %s %s: %s'
                                   % (error.method, error.path, error.message), code='no-answer' if error.unanswered else 'editor-refused')
        run.__name__ = getattr(work, '__name__', command)
        return run
    return wrap


def _same(a, b):
    return a is not None and b is not None and os.path.normcase(os.path.abspath(str(a))) == os.path.normcase(os.path.abspath(str(b)))


def _q(text):
    return quote(text, safe='')


def _content(document):
    """A document as a write sends it: the server's own keys left out."""
    return {k: v for k, v in document.items() if k not in SERVER_KEYS}


# ---- the user's editor ----------------------------------------------------------------------------------------------

def editor_arg(url):
    """How a next step names the editor at `url`: `--editor` alone for the main editor, `--editor <url>` for any other,
    so a step suggested after working on a server named by hand never falls back on the main one."""
    try:
        base = check_loopback(url) if url else MAIN
    except ValueError:
        base = url
    return '--editor' if base == MAIN else '--editor %s' % base


def connect(ws, url, result, writes=False):
    """The editor at `url`, checked: XCOM Map Workshop, reading the workspace's game, not the workspace's own server;
    `writes`: one that checks a write's conditions as it makes it (WRITE_CONDITIONS). Gives (client, identity)."""
    try:
        client = EditorClient(url)
    except ValueError as error:
        raise Stop(USAGE, str(error))
    try:
        identity = client.identity()
    except EditorError as error:
        if error.unanswered:
            raise Stop(UNAVAILABLE, 'no editor answers at %s: start XCOM Map Workshop (xcom_editor.cmd), or give its address '
                       'with --editor' % client.base, code='no-editor')
        raise Stop(FAILED, 'the server at %s did not say what it is (%s)' % (client.base, error.message), code='not-editor')
    if identity.get('name') != NAME:
        raise Stop(UNAVAILABLE, 'the server at %s is not %s (it says %r)' % (client.base, NAME, identity.get('name')), code='not-editor')
    if _same(identity.get('projects'), ws.projects) or _same(identity.get('settingsFile'), ws.settings_file):
        raise Stop(USAGE, '%s is this workspace\'s own test server, not the user\'s editor' % client.base, code='own-server',
                   next='give the user\'s editor with --editor (by default %s)' % MAIN)
    game, _ = editor_settings.game_install(ws.settings())
    if not _same(identity.get('game'), game):
        raise Stop(CONFLICT, 'the editor at %s reads the game at %s; this workspace reads %s: its maps would not match'
                   % (client.base, identity.get('game'), game), code='other-game')
    if identity.get('version') != VERSION:
        result.warn('other-version', 'the editor at %s is %s %s; this mapmaker is %s: a document of a schema it does not '
                    'read is refused by it' % (client.base, NAME, identity.get('version'), VERSION))
    missing = [c for c in WRITE_CONDITIONS if c not in (identity.get('conditions') or [])]
    if writes and missing:
        raise Stop(UNAVAILABLE, 'the editor at %s does not check a write\'s %s as it makes it (it is older than this map '
                   'maker): nothing is written to it' % (client.base, ', '.join(missing)), code='old-editor',
                   next='start the editor of this installation (xcom_editor.cmd restart), then run the command again')
    return client, identity


def _editor_record(client, identity):
    return dict(url=client.base, name=identity.get('name'), version=identity.get('version'), game=identity.get('game'),
                projects=identity.get('projects'))


def read_project(client, project_id):
    """The editor's saved project: (the bytes it sent, the document)."""
    data, _ = client.request('GET', '/projects/%s/project.json' % _q(project_id))
    try:
        document = json.loads(data)
    except ValueError:
        raise Stop(FAILED, 'the editor sent something that is not a project for %s' % project_id)
    if not isinstance(document, dict) or document.get('id') != project_id:
        raise Stop(FAILED, 'the editor sent another project than %s' % project_id)
    return data, document


def read_project_or_none(client, project_id):
    """read_project, or None when the editor says it has no such project (only a 404 is absence: an editor that does
    not answer, or a project it cannot read, says nothing about it)."""
    try:
        return read_project(client, project_id)
    except EditorError as error:
        if error.missing: return None
        raise


def read_picture(client, document):
    """The picture the document names, by its hash: (bytes or None, status). Status: none, present, missing."""
    named = pictures.named(document)
    if not named: return None, 'none'
    try:
        data = client.bytes('/projects/%s/picture.png' % _q(document['id']), query={'sha256': named})
    except EditorError as error:
        if error.missing: return None, 'missing'
        raise
    if sha256(data) != named:
        raise Stop(FAILED, 'the picture the editor sent for %s is not the one the project names (%s, not %s)'
                   % (document['id'], sha256(data)[:12], named[:12]), code='picture-hash')
    return data, 'present'


def current_picture(client, project_id):
    """The SHA-256 of the picture the editor keeps as the project's current one (the one its document names, or one a
    page chose and has not saved yet), or None when it keeps none."""
    try:
        return sha256(client.bytes('/projects/%s/picture.png' % _q(project_id)))
    except EditorError as error:
        if error.missing: return None
        raise


def read_draft(client, project_id):
    """What the editor keeps unsaved for the project: a record of its draft (not the draft itself), or None."""
    draft = client.get('/projects/%s/recovery.json' % _q(project_id))
    if not isinstance(draft, dict): return None
    return dict(owner=draft.get('owner'), savedAt=draft.get('savedAt'), baseRevision=draft.get('baseRevision'),
                others=draft.get('others', 0))


def save_reconciled(client, project_id, document, expected, result):
    """A save of `document` on `expected` on the workspace's own server (a patch's candidate; a write to the user's
    editor is a Transfer's, below); an answer lost on the way is reconciled by reading the project back before
    anything is sent again: a save that was made is taken as made, one that was not is sent once more."""
    try:
        return client.save_project(project_id, document, expected, require=dict(drafts="none"))
    except EditorError as error:
        if not error.unanswered: raise
    result.warn('lost-answer', 'the editor did not answer the save on revision %d: the project is read back before anything '
                'is sent again' % expected)
    there = read_project_or_none(client, project_id)
    if there is not None and there[1].get('revision') == expected + 1 and patch_ops.same_content(there[1], document):
        result.note('reconciled', 'the save was made (revision %d)' % there[1]['revision'])
        return dict(revision=there[1]['revision'], savedAt=there[1].get('savedAt'), reconciled=True)
    if (there is None and expected == 0) or (there is not None and there[1].get('revision') == expected):
        result.note('resent', 'the save was not made: sent once more')
        return client.save_project(project_id, document, expected, require=dict(drafts="none"))
    raise Stop(CONFLICT, 'the project %s is at revision %s now, not %d nor the save sent: another save came between'
               % (project_id, there[1].get('revision') if there else 'none', expected), code='moved')


def upload_picture(client, project_id, data, result):
    """The picture kept with the project on the workspace's own server; the hash the server answers must be the
    file's. An answer lost on the way is reconciled by asking for the picture by its hash before it is sent again."""
    digest = sha256(data)
    path = '/projects/%s/picture.png' % _q(project_id)
    try:
        answer = client.put_bytes(path, data)
    except EditorError as error:
        if not error.unanswered: raise
        result.warn('lost-answer', 'the editor did not answer the picture\'s upload: asked for it by its hash first')
        try:
            kept = client.bytes(path, query={'sha256': digest})
            answer = dict(sha256=sha256(kept))
        except EditorError as again:
            if not again.missing: raise
            answer = client.put_bytes(path, data)
    if answer.get('sha256') != digest:
        raise Stop(FAILED, 'the editor keeps the picture as %s, not as the file sent (%s): a map picture is sent as an editor '
                   'wrote it' % (str(answer.get('sha256'))[:12], digest[:12]), code='picture-hash')
    return digest


# ---- the workspace's side -------------------------------------------------------------------------------------------

class Copy:
    """The working copy as the workspace's projects folder holds it: the document, the file's bytes and their hash,
    its file and its picture's bytes (None when it names none or the store lacks it)."""

    def __init__(self, ws, project_id):
        try:
            self.document, self.data, self.sha256, self.path = ProjectStore(ws.projects).capture(project_id)
        except ProjectError as error:
            if error.status == 404:
                raise Stop(UNAVAILABLE, 'the workspace holds no copy of the project %s' % project_id, code='no-copy')
            raise Stop(FAILED, 'the workspace\'s copy of %s can\'t be read: %s' % (project_id, error.message), code='copy-unreadable')
        self.receipts = ws.state / 'project-proposals'
        self.ws = ws
        found = pictures.project_picture(ws.projects, self.document)
        self.picture = found.read_bytes() if found is not None else None


def copy_or_none(ws, project_id):
    try:
        return Copy(ws, project_id)
    except Stop as stop:
        if stop.code == 'no-copy': return None
        raise


def place_copy(ws, data, picture=None):
    """The document's bytes put in the workspace's projects folder as the project's file, its picture beside it (as
    the editor takes in a project file sent with its picture), any other file of the project there taken away."""
    document = json.loads(data)
    root = ws.projects
    root.mkdir(parents=True, exist_ok=True)

    def id_of(path):
        try: return json.loads(path.read_text(encoding='utf-8')).get('id')
        except (OSError, ValueError, AttributeError): return None
    holders = [p for p in root.glob('*.json') if id_of(p) == document['id']]
    stem = file_stem(document.get('name'))
    for n in range(1, 1000):
        target = root / ('%s%s.json' % (stem, ' (%d)' % n if n > 1 else ''))
        if not target.exists() or any(_same(target, h) for h in holders): break
    if picture is not None:
        # (beside the file only when the store does not keep that picture already: a picture it keeps is never taken
        # in again, so one put beside it would stay there)
        kept = pictures.picture_file(root, document['id'], sha256(picture))
        if kept is None or kept.parent.name != document['id']:
            atomic_files.write_bytes(pictures.beside(target), picture)
    atomic_files.write_bytes(target, data)
    for path in holders:
        if not _same(path, target):
            path.unlink(missing_ok=True)
            if not _same(pictures.beside(path), pictures.beside(target)): pictures.beside(path).unlink(missing_ok=True)
    return target


def key_for(ws, given, project_id, name, result):
    """The map folder's key: the one given, the one that holds the project already, or one made of its name (said
    when that one holds another map, so a new key is never taken unnoticed)."""
    if given: return workspace.check_key(given)
    for record_file in sorted(ws.maps.glob('*/map.json')):
        try:
            if read_json(record_file).get('id') == project_id: return record_file.parent.name
        except (OSError, ValueError):
            continue
    stem = re.sub(r'[^a-z0-9]+', '-', str(name).lower()).strip('-')[:48] or 'project'
    for n in range(1, 1000):
        key = stem if n == 1 else '%s-%d' % (stem, n)
        if not MapFolder(ws, key).exists():
            if n > 1:
                result.warn('new-key', 'maps/%s holds another map: this project is kept as maps/%s (give --key to choose '
                            'another)' % (stem, key))
            return key
    raise Stop(CONFLICT, 'no free key for %r: give one with --key' % name)


def other_key(ws, project_id, key):
    """Another map folder of the workspace that holds the project, or None."""
    for record_file in sorted(ws.maps.glob('*/map.json')):
        if record_file.parent.name == key: continue
        try:
            if read_json(record_file).get('id') == project_id: return record_file.parent.name
        except (OSError, ValueError):
            continue
    return None


# ---- the baseline ---------------------------------------------------------------------------------------------------

def baseline_of(folder, revision=None):
    """(document, record, picture bytes or None) of the baseline (of `revision`, one kept from before), or None."""
    name = 'baseline.json' if revision is None else 'baseline-%s.json' % revision
    path = folder.published / name
    if not path.is_file(): return None
    document = read_json(path)
    record_file = folder.published / ('record.json' if revision is None else 'record-%s.json' % revision)
    record = read_json(record_file) if record_file.is_file() else {}
    picture_file = folder.published / ('picture.png' if revision is None else 'picture-%s.png' % revision)
    picture = picture_file.read_bytes() if picture_file.is_file() else None
    if revision is None and record.get('revision') is not None and document.get('revision') != record['revision']:
        raise Stop(FAILED, 'maps/%s/published is torn (its baseline is revision %s, its record %s)'
                   % (folder.key, document.get('revision'), record['revision']), code='torn-baseline')
    if record.get('sha256') and record['sha256'] != sha256(path.read_bytes()):
        raise Stop(CONFLICT, 'The baseline file differs from its record. Fetch in a fresh workspace.', code='torn-baseline')
    return document, record, picture


def base_hash(found):
    """Digest of the actual editor save, independent of any later workspace edits."""
    return found[1].get('sha256') or sha256(_canonical(found[0]))


def copy_behind(record, found):
    copy = record.get('copy') or {}
    return copy.get('base') != found[0].get('revision') or copy.get('baseSha256', base_hash(found)) != base_hash(found)


def keep_baseline(folder, data, document, picture, record):
    """A new baseline: the one before kept under its revision when the revision moved, then the picture, the document
    and its record written (the record last: a baseline cut short reads as torn, never as whole)."""
    published = folder.published
    published.mkdir(parents=True, exist_ok=True)
    before = baseline_of(folder)
    if before is not None and base_hash(before) != record['sha256']:
        # Preserve both branches of the same revision. A legacy workspace has only its revision number so
        # pin its ancestry before changing the baseline. The numbered copy still serves diff @baseline:N.
        meta = folder.record() if folder.exists() else {}
        copy = meta.get('copy') or {}
        if copy.get('base') == before[0].get('revision') and not copy.get('baseSha256'):
            folder.write_record(copy=dict(copy, baseSha256=base_hash(before)))
        tag = base_hash(before)
        for part in ('baseline.json', 'record.json', 'picture.png'):
            path = published / part
            if path.is_file():
                atomic_files.write_bytes(published / ('%s-%s%s' % (path.stem, tag, path.suffix)), path.read_bytes())
    if before is not None and before[0].get('revision') != document.get('revision'):
        old = before[0].get('revision')
        for name, kept in (('baseline.json', 'baseline-%s.json' % old), ('picture.png', 'picture-%s.png' % old),
                           ('record.json', 'record-%s.json' % old)):
            if (published / name).is_file() and not (published / kept).exists():
                atomic_files.replace(published / name, published / kept)
    if picture is not None: atomic_files.write_bytes(published / 'picture.png', picture)
    else: (published / 'picture.png').unlink(missing_ok=True)
    atomic_files.write_bytes(published / 'baseline.json', data)
    write_json(published / 'record.json', record)
    return published / 'baseline.json'


def _record(client, identity, data, document, picture_status, draft, how):
    return dict(how=how, editor=_editor_record(client, identity), id=document['id'], name=document.get('name'),
                revision=document.get('revision'), schemaVersion=document.get('schemaVersion'), sha256=sha256(data), at=now(),
                picture=dict(sha256=pictures.named(document), status=picture_status), draft=draft)


# ---- transfers: a write to the user's editor, kept until it is known to be made -------------------------------------

TRANSFER_FORMAT = 1


def _canonical(document):
    return json.dumps(document, indent=1, ensure_ascii=False, sort_keys=True).encode('utf-8') + b'\n'


class Transfer:
    """A write to the user's editor (a publish, a put or a prefab's import), kept from before its first request until
    what it wrote is read back as it was to be, in its home folder (a map's maps/<key>/published, beside the baseline;
    a prefab's .mapmaker/published-prefabs/<id>):

        pending.json                {format, operation, kind, phase, revision, at}: the transfer under way, replaced
                                    whole as each phase is read back as made (transfer_decisions.PHASES), taken away
                                    when it ends
        transfers/<operation>/      what it was to send, written once before anything is sent:
          transfer.json               {format, operation, kind, id, key, editor {url, projects, settingsFile, game},
                                      expected (the revision its first save is made on), candidate {sha256 of the
                                      working copy's file}, picture {sha256}, pictureBefore (the editor's kept current
                                      picture as it began), at; a prefab's: library (the editor's prefabs folder),
                                      target (what the review found there), proposal (its reference)}
          first.json, final.json      the saves it makes (first: a publish's, without the picture; a prefab's final
                                      is the prefab it imports), as sent
          before.json                 a put's baseline: the editor's project must still be it to send the put again
          picture.png                 the picture it sends (a prefab's: its preview)
          candidate.json              the working copy's file as the transfer began
          editor-<revision>.json      the editor's project or prefab as a later command found it, when it stopped on it
          working.json                a working copy changed since, when a fetch took the editor's project in its place
          outcome.json                how it ended: {outcome, revision, at}

    One home holds one project or prefab, so there is one transfer under way at most for a destination and a document.
    """

    def __init__(self, home, label, pointer, record):
        self.home, self.label, self.pointer, self.record = home, label, pointer, record
        self.operation, self.kind, self.id = record['operation'], record['kind'], record['id']
        self.root = home / 'transfers' / self.operation
        self.made_any = pointer.get('phase') != PREPARED     # (this command's: whether a write of it is known made)

    @property
    def phase(self): return self.pointer.get('phase')

    @property
    def revision(self): return self.pointer.get('revision')

    @property
    def editor(self): return self.record.get('editor') or {}

    @staticmethod
    def pending(home, label):
        """The transfer under way in the home folder (`label` names it in messages), or None. One whose record can't
        be read is a conflict: it is never taken as finished."""
        pointer_file = home / 'pending.json'
        if not pointer_file.is_file(): return None
        try:
            pointer = read_json(pointer_file)
            record = read_json(home / 'transfers' / pointer['operation'] / 'transfer.json')
            if pointer.get('format') != TRANSFER_FORMAT or record.get('format') != TRANSFER_FORMAT or pointer.get('phase') not in transfer_decisions.PHASES:
                raise ValueError('a record of another format')
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise Stop(CONFLICT, '%s: pending.json names a transfer whose record can\'t be read (%s): it is left as it is'
                       % (home, error), code='transfer-unreadable',
                       next='look at %s, and fetch what the editor holds into another workspace to compare' % (home / 'transfers'))
        return Transfer(home, label, pointer, record)

    @staticmethod
    def begin(home, label, kind, project_id, client, identity, expected, final, first=None, before=None, picture=None,
              picture_before=None, candidate=None, more=None):
        """A transfer's record written whole (`more`: fields of its own kind), then the pointer that makes it the one
        under way: nothing has been sent yet."""
        operation = '%s-%s-%s' % (time.strftime('%Y%m%d-%H%M%S'), kind, secrets.token_hex(3))
        root = home / 'transfers' / operation
        root.mkdir(parents=True)
        files = dict(final=final, first=first, before=before)
        for name, document in files.items():
            if document is not None: atomic_files.write_bytes(root / ('%s.json' % name), _canonical(document))
        if picture is not None: atomic_files.write_bytes(root / 'picture.png', picture)
        if candidate is not None: atomic_files.write_bytes(root / 'candidate.json', candidate)
        record = dict(format=TRANSFER_FORMAT, operation=operation, kind=kind, id=project_id, key=label,
                      editor=_editor_record(client, identity), expected=expected,
                      candidate=dict(sha256=sha256(candidate)) if candidate is not None else None,
                      documents={name: sha256(_canonical(d)) for name, d in files.items() if d is not None},
                      picture=dict(sha256=sha256(picture)) if picture is not None else None,
                      pictureBefore=picture_before, at=now(), **(more or {}))
        write_json(root / 'transfer.json', record)
        transfer = Transfer(home, label, dict(format=TRANSFER_FORMAT, operation=operation, kind=kind, phase=PREPARED,
                                              revision=None, at=now()), record)
        write_json(home / 'pending.json', transfer.pointer)
        return transfer

    def path(self, name):
        return self.root / name

    def doc(self, name):
        """The transfer's document `name` (first, final, before), or None when it has none."""
        path = self.path('%s.json' % name)
        return read_json(path) if path.is_file() else None

    def picture(self):
        path = self.path('picture.png')
        return path.read_bytes() if path.is_file() else None

    @property
    def picture_sha(self):
        return (self.record.get('picture') or {}).get('sha256')

    def mark(self, phase, revision):
        """A phase read back as made: the pointer replaced whole."""
        self.pointer = dict(self.pointer, phase=phase, revision=revision, at=now())
        write_json(self.home / 'pending.json', self.pointer)
        self.made_any = True

    def keep(self, name, data):
        if not self.path(name).exists(): atomic_files.write_bytes(self.path(name), data)
        return self.path(name)

    def close(self, outcome, **more):
        """The transfer ended: how, kept beside its record, and no longer under way."""
        write_json(self.path('outcome.json'), dict(outcome=outcome, phase=self.phase, revision=more.pop('revision', self.revision),
                                                   at=now(), **more))
        (self.home / 'pending.json').unlink(missing_ok=True)

    def view(self):
        """What transfer_decisions decides from."""
        if self.kind == 'prefab':
            return dict(id=self.id, target=self.record.get('target') or {}, phase=self.phase, revision=self.revision,
                        document=self.doc('final'), picture=self.picture_sha)
        return dict(kind=self.kind, id=self.id, expected=self.record.get('expected'), phase=self.phase, revision=self.revision,
                    first=self.doc('first'), final=self.doc('final'), before=self.doc('before'), picture=self.picture_sha,
                    pictureBefore=self.record.get('pictureBefore'))


def recover_hint(key, url):
    return 'mapmaker recover %s %s' % (key, editor_arg(url))


def refuse_pending(folder, record, url):
    """Stop (conflict) when the map has a transfer under way, or one an older map maker left with no record of what it
    sent: a new write would not know what the editor holds."""
    transfer = Transfer.pending(folder.published, folder.key)
    if transfer is not None:
        raise Stop(CONFLICT, 'maps/%s has a %s to the editor that may have been cut short (%s, %s): it is settled first'
                   % (folder.key, transfer.kind, transfer.operation, transfer.phase), code='pending',
                   next=recover_hint(folder.key, url) + ' (it reads the editor and says what is left; nothing is sent without --apply)')
    legacy = (record.get('publishing') or {}).get('id')
    if legacy:
        raise Stop(CONFLICT, 'an earlier publish of maps/%s was cut short by an older map maker, which kept no record of what it '
                   'sent: it is never taken as finished' % folder.key, code='legacy-pending',
                   next='%s (the editor\'s project becomes the baseline and the working copy; the copy here is kept in '
                        'maps/%s/published/transfers to compare)' % (fetch_hint(folder, url), folder.key))


def _unknown(what, error):
    return Stop(UNAVAILABLE, 'the editor did not answer (%s), and the project could not be read back: whether the %s was made '
                'is unknown' % (getattr(error, 'message', error), what), code='unknown-outcome', outcome='unknown')


def _readback(client, project_id, what):
    """The editor's project as it is now, (data, document), or None when it says it has none; a Stop (unknown) when it
    can't be asked."""
    try:
        return read_project_or_none(client, project_id)
    except EditorError as error:
        raise _unknown(what, error)


def _refusal_code(error):
    failed = (error.body or {}).get('failed') if isinstance(error.body, dict) else None
    if failed: return 'moved' if 'revision' in failed else 'draft' if 'drafts' in failed else 'picture-choice'
    if isinstance(error.body, dict) and 'revision' in error.body: return 'moved'
    return 'refused'


def _checked(answer, require, what):
    """A conditional write's answer: the editor says back what it checked, or it did not check it."""
    if not isinstance(answer, dict) or answer.get('required') != require:
        raise Stop(FAILED, 'the editor made the %s without saying it checked what the write required (%s): it is read '
                   'back before anything more is sent' % (what, ', '.join(sorted(require))), code='unchecked-write',
                   outcome='unchecked')


def send_save(client, project_id, document, expected, require, result):
    """A save on `expected` that the editor makes only while `require` holds (projects.conditions), sent at most
    twice. An answer lost or refused is read back before anything else is sent: a save that was made is taken as made;
    one that was not, after a lost answer, is sent once more; anything else is another's save. The second is read back
    the same way. Gives the revision made."""
    for attempt in (1, 2):
        try:
            answer = client.save_project(project_id, document, expected, require=require)
        except EditorError as error:
            if error.conflict:
                raise Stop(CONFLICT, 'the editor refused the save on revision %d: %s' % (expected, error.message),
                           code=_refusal_code(error), outcome='refused')
            lost, words = error.unanswered, error.message
        else:
            _checked(answer, require, 'save')
            return answer['revision']
        result.warn('lost-answer' if lost else 'refused', 'the save on revision %d %s: the project is read back before '
                    'anything is sent again' % (expected, 'had no answer' if lost else 'was refused (%s)' % words))
        there = _readback(client, project_id, 'save')
        if there is not None and there[1].get('revision') == expected + 1 and patch_ops.same_content(there[1], document):
            result.note('reconciled', 'the save was made (revision %d)' % (expected + 1))
            return expected + 1
        unchanged = there is None if expected == 0 else there is not None and there[1].get('revision') == expected
        if not unchanged:
            raise Stop(CONFLICT, 'the project %s is at revision %s now, not %d nor the save sent: another save came between'
                       % (project_id, there[1].get('revision') if there else 'none', expected), code='moved', outcome='refused')
        if not lost or attempt == 2:
            raise Stop(UNAVAILABLE if lost else FAILED, 'the save on revision %d was not made: %s' % (expected, words),
                       code='not-made', outcome='not-made')
        result.note('resent', 'the save was not made: sent once more')


def send_picture(client, project_id, data, require, result):
    """The picture kept with the project while `require` holds, its hash the file's, sent at most twice; an answer lost
    or refused is read back by the picture's hash before anything is sent again."""
    digest = sha256(data)
    path = '/projects/%s/picture.png' % _q(project_id)
    for attempt in (1, 2):
        try:
            answer = client.put_bytes(path, data, require=require)
        except EditorError as error:
            if error.conflict:
                raise Stop(CONFLICT, 'the editor refused the picture: %s' % error.message, code=_refusal_code(error), outcome='refused')
            lost, words = error.unanswered, error.message
        else:
            _checked(answer, require, 'picture\'s upload')
            if answer.get('sha256') != digest:
                raise Stop(FAILED, 'the editor keeps the picture as %s, not as the file sent (%s): a map picture is sent as an '
                           'editor wrote it' % (str(answer.get('sha256'))[:12], digest[:12]), code='picture-hash')
            return digest
        result.warn('lost-answer' if lost else 'refused', 'the picture\'s upload %s: it is asked for by its hash before '
                    'it is sent again' % ('had no answer' if lost else 'was refused (%s)' % words))
        try:
            kept = sha256(client.bytes(path, query={'sha256': digest})) == digest
        except EditorError as error:
            if not error.missing: raise _unknown('picture\'s upload', error)
            kept = False
        if kept:
            result.note('reconciled', 'the picture was kept')
            return digest
        if not lost or attempt == 2:
            raise Stop(UNAVAILABLE if lost else FAILED, 'the picture was not kept: %s' % words, code='not-made', outcome='not-made')
        result.note('resent', 'the picture was not kept: sent once more')


def drive(client, transfer, start, revision, result):
    """What a transfer has left, from `start` ('first', 'picture' or 'final') on `revision`, each step made only while
    the editor's project is as the transfer left it (its revision, its kept picture, no unsaved drafts) and each
    marked as its phase once read back. Gives the revision of its last save."""
    picture = transfer.picture()
    kept_before = transfer.record.get('pictureBefore')
    if start == 'first':
        first = transfer.doc('first') or transfer.doc('final')
        revision = send_save(client, transfer.id, first, 0, dict(picture=None, drafts='none'), result)
        if picture is None: return revision
        transfer.mark(FIRST_SAVED, revision)
        start = 'picture'
    if start == 'picture' and picture is not None:
        send_picture(client, transfer.id, picture, dict(revision=revision, picture=kept_before, drafts='none'), result)
        transfer.mark(PICTURE_KEPT, revision)
    kept = transfer.picture_sha if picture is not None else kept_before
    return send_save(client, transfer.id, transfer.doc('final'), revision, dict(picture=kept, drafts='none'), result)


def verify(client, transfer, result):
    """The editor's project read back after a transfer's last save: (data, document, picture, its status). Stop when
    it is not what was sent (failed) or can't be read (unknown)."""
    try:
        data, saved = read_project(client, transfer.id)
        picture, status = read_picture(client, saved)
    except EditorError as error:
        raise _unknown('last save', error)
    final = transfer.doc('final')
    if not patch_ops.same_content(final, saved) or (transfer.picture_sha and (picture is None or sha256(picture) != transfer.picture_sha)):
        found = patch_ops.diff(final, saved)
        report_diff(result, found, prefix='saved-')
        raise Stop(FAILED, 'the editor saved revision %s, but not as it was sent: %s' % (saved.get('revision'), patch_ops.summary(found)),
                   code='not-as-sent', outcome='not-as-sent')
    return data, saved, picture, status


def complete(ws, folder, client, identity, transfer, data, saved, picture, status, result):
    """A transfer read back as made: the editor's project kept as the baseline; the working copy replaced by it only
    while it is still the copy the transfer sent (one changed since is kept, and said); the transfer closed."""
    keep_baseline(folder, data, saved, picture, _record(client, identity, data, saved, status, None, transfer.kind))
    work = copy_or_none(ws, transfer.id)
    candidate = (transfer.record.get('candidate') or {}).get('sha256')
    if work is None or work.sha256 == candidate:
        place_copy(ws, data, picture)
        copy = dict(sha256=Copy(ws, transfer.id).sha256, base=saved.get('revision'), at=now())
    else:
        # (what was sent is the baseline now, so the copy changed since derives from it: its changes are a diff away)
        copy = dict(sha256=candidate, base=saved.get('revision'), at=now())
        result.warn('copy-diverged', 'the working copy was changed while the %s was under way: it is kept as it is, on '
                    'revision %s (what was sent); mapmaker diff %s@baseline %s shows what it adds'
                    % (transfer.kind, saved.get('revision'), folder.key, folder.key))
    copy["baseSha256"] = sha256(data)
    folder.write_record(id=saved['id'], name=saved.get('name'), map=(saved.get('source') or {}).get('map'),
                        sha256=(saved.get('source') or {}).get('sha256'), editor=client.base, copy=copy, publishing=None)
    transfer.close('made', revision=saved.get('revision'))
    result.keep(folder.published / 'baseline.json', 'baseline (the editor\'s saved project)')


def carry_out(ws, folder, client, identity, transfer, start, revision, result, url):
    """A transfer sent from `start` on, read back and completed. Cut short, what is known is said: a transfer of which
    nothing was made (read back) is closed; any other stays under way for `mapmaker recover`. Gives the saved
    document."""
    result.data['transfer'] = transfer.operation
    try:
        drive(client, transfer, start, revision, result)
        data, saved, picture, status = verify(client, transfer, result)
    except Stop as stop:
        outcome = stop.data.get('outcome')
        stop.data['transfer'] = transfer.operation
        if not transfer.made_any and outcome in ('not-made', 'refused'):
            # (read back, or refused by the editor before it wrote: nothing of it is there)
            transfer.close(outcome)
            stop.data['outcome'] = 'not-made'
            code = stop.code if transfer.kind == 'put' or stop.status == CONFLICT else 'not-published'
            raise Stop(stop.status, 'nothing was %s: %s' % ('published' if transfer.kind == 'publish' else 'written', stop.message),
                       next=stop.next, code=code, **stop.data)
        stop.data.update(outcome='unknown' if outcome == 'unknown' else 'partial', phase=transfer.phase, revision=transfer.revision)
        raise Stop(stop.status, '%s %s: %s. Nothing there is taken back, and nothing is sent again until the editor is read '
                   '(the transfer %s is kept).' % ('the publish of' if transfer.kind == 'publish' else 'the update of',
                                                     transfer.id, _held(transfer, outcome), transfer.operation) + ' ' + stop.message,
                   next=recover_hint(folder.key, url) + ' (it reads the editor and says what is left; with --apply it finishes it)',
                   code='unknown-outcome' if outcome == 'unknown' else 'partial', **stop.data)
    complete(ws, folder, client, identity, transfer, data, saved, picture, status, result)
    return saved


def _held(transfer, outcome):
    """What the editor is known to hold of a transfer cut short."""
    if transfer.phase == FIRST_SAVED:
        return 'was cut short: the editor holds the project at revision %s, without its picture' % transfer.revision
    if transfer.phase == PICTURE_KEPT:
        return ('was cut short: the editor holds the project at revision %s and keeps its picture, which no save names yet'
                % transfer.revision)
    if outcome == 'unknown':
        return 'may or may not have been made: its outcome is unknown'
    return 'was cut short, and whether its first write was made is not known'


# ---- findings -------------------------------------------------------------------------------------------------------

def report_diff(result, found, prefix='', limit=None):
    """A diff's changes as notes (code: the part), and the server's own keys apart."""
    for k, change in enumerate(found['changes']):
        if limit is not None and k >= limit:
            result.note(prefix + 'more', '%d more changes (--json lists them all)' % (len(found['changes']) - limit))
            break
        result.note(prefix + change['part'], change['text'], where=change['id'])
    written = patch_ops.server_keys(found)
    if written:
        result.note(prefix + 'server-keys', 'written by the server alone, not a difference: %s' % ', '.join(written))


def project_proposal(args, result, client, identity, work, sent, baseline=None, kept=None, upload=None):
    """Only the exact project, destination and picture decision the agent reviewed can be sent."""
    review = dict(action=args.command_name, editor=_editor_record(client, identity), key=args.key, source=work.sha256,
                  proposed=sha256(_canonical(sent)), baseline=base_hash(baseline) if baseline else None,
                  keptPicture=kept, upload=sha256(upload) if upload is not None else None,
                  replacePicture=bool(getattr(args, 'picture', False)))
    if any(k in sent or (baseline and k in baseline[0]) for k in ('mapIdentity', 'blankBase', 'loadoutArea')):
        import identity_settings
        review['identity'] = identity_settings.transfer_preview(work.ws, client, sent, result)
    reference = sha256(_canonical(review))
    home = work.receipts
    # Store only a receipt. A failed apply must never authorize a different proposal.
    if args.apply:
        if not args.proposal or args.proposal != reference or not (home / (reference + '.json')).is_file():
            raise Stop(CONFLICT if args.proposal else USAGE,
                       'The proposed project, picture or destination changed, or its preview is missing. Nothing was written.',
                       code='proposal-changed' if args.proposal else 'no-proposal',
                       next='preview again with mapmaker %s %s %s and use its --proposal reference' %
                            (args.command_name, args.key, editor_arg(client.base)))
        if 'blankBase' in sent and not result.data['blankRequirements']['ready']:
            import blank_maps
            ready = client.post(blank_maps.ROUTE, dict(prepare=True, blankBase=sent['blankBase'], source=sent['source']),
                                timeout=600)
            if ready['source']['sha256'] != sent['source']['sha256'] or ready['map'] != sent['source']['map']:
                raise Stop(CONFLICT, 'The prepared map differs from the reviewed source.', code='blank-changed')
            result.data['blankRequirements'] = ready['requirements']
    else:
        write_json(home / (reference + '.json'), review)
        result.data.update(proposal=reference, review=review)
    return 'mapmaker %s %s %s --proposal %s --apply' % (args.command_name, args.key, editor_arg(client.base), reference)


# ---- fetch ----------------------------------------------------------------------------------------------------------

# A project is named by its id or its exact name, and a map of the workspace by its key with --from-key, which takes
# the id and the editor's store the map was fetched from or published to: a key is never looked up as a name, so a
# project the user named like a key, renamed, or deleted is never taken in its place.

def binding_or_none(folder):
    """What ties a map of the workspace to a project in the user's editor: {id, editor {url, projects, game, ...},
    how}, from its baseline's record, else a transfer under way, else an older map maker's publishing record (which
    kept the address alone); None when it has none of them."""
    found = baseline_of(folder)
    if found is not None and (found[1].get('editor') or {}).get('url'):
        return dict(id=found[1].get('id') or found[0].get('id'), editor=found[1]['editor'], how='fetched or published')
    transfer = Transfer.pending(folder.published, folder.key)
    if transfer is not None:
        return dict(id=transfer.id, editor=transfer.editor, how='being sent (%s)' % transfer.kind)
    legacy = folder.record().get('publishing') or {}
    if legacy.get('id'):
        return dict(id=legacy['id'], editor=dict(url=legacy.get('editor')), how='published by an older map maker')
    return None


def bound_to(bound, client, identity):
    """Whether the editor answering is the one the binding names: the same projects folder and game (an older record
    that kept the address alone: the same address)."""
    editor = bound['editor']
    if editor.get('projects'):
        return _same(identity.get('projects'), editor['projects']) and (not editor.get('game') or _same(identity.get('game'), editor['game']))
    return client.base == editor.get('url')


def bound_url(folder):
    """The address of the editor the map is tied to, for a next step; None (the main editor) when it is tied to none."""
    try:
        bound = binding_or_none(folder)
    except Stop:
        return None
    return bound['editor'].get('url') if bound else None


def binding_of(ws, key, client, identity):
    """The id of the project the map `key` is tied to in this editor; a Stop when it is tied to none, or to another
    editor's store."""
    folder = map_of(ws, key)
    bound = binding_or_none(folder)
    if bound is None:
        raise Stop(UNAVAILABLE, 'maps/%s was never fetched from or published to the user\'s editor: it names no project '
                   'there' % key, code='not-bound',
                   next='mapmaker publish %s %s makes it one; mapmaker projects %s lists the editor\'s projects, to fetch one '
                        'by its id under another key' % (key, editor_arg(client.base), editor_arg(client.base)))
    if bound['id'] != folder.record().get('id'):
        raise Stop(FAILED, 'maps/%s holds the project %s, but its record of the editor names %s: it is left as it is'
                   % (key, folder.record().get('id'), bound['id']), code='torn-record')
    if not bound_to(bound, client, identity):
        raise Stop(CONFLICT, 'maps/%s was %s the editor at %s (projects in %s); the one at %s keeps its projects in %s: '
                   'nothing was fetched' % (key, 'taken from or sent to', bound['editor'].get('url'),
                                            bound['editor'].get('projects') or 'a folder it did not say', client.base,
                                            identity.get('projects')),
                   code='other-editor', next='mapmaker fetch --from-key %s %s' % (key, editor_arg(bound['editor'].get('url'))))
    return bound['id']


def keys_here(ws, client, identity):
    """{project id: key} of the maps of the workspace tied to this editor."""
    keys = {}
    for record_file in sorted(ws.maps.glob('*/map.json')):
        try:
            bound = binding_or_none(MapFolder(ws, record_file.parent.name))
        except (Stop, OSError, ValueError):
            continue
        if bound is not None and bound_to(bound, client, identity):
            keys[bound['id']] = record_file.parent.name
    return keys


def find_project(ws, client, wanted):
    """The id of the editor's project `wanted` names: an id, or a name exactly as the project has it. A word that is
    the key of a map of the workspace tied to another project is refused: which of the two is meant is not guessed."""
    if ID.fullmatch(wanted): return wanted
    listing = client.get('/projects.json').get('projects') or []
    hits = [p for p in listing if not p.get('error') and p.get('name') == wanted]
    unreadable = sum(1 for p in listing if p.get('error'))
    keyed = MapFolder(ws, wanted) if workspace_key(wanted) and MapFolder(ws, wanted).exists() else None
    listed = 'mapmaker projects %s lists the editor\'s projects by id' % editor_arg(client.base)
    if not hits:
        raise Stop(UNAVAILABLE, 'the editor has no project named %r (names are matched exactly%s)' % (
            wanted, '; %d of its project files can\'t be read' % unreadable if unreadable else ''), code='no-project',
            next=('maps/%s is a map of this workspace: mapmaker fetch --from-key %s %s' % (wanted, wanted, editor_arg(client.base))
                  if keyed is not None else listed + ': fetch one by its id'))
    if len(hits) > 1:
        raise Stop(USAGE, '%d projects are named %r: give the id of one (%s)' % (len(hits), wanted, ', '.join(p['id'] for p in hits)),
                   code='ambiguous', next=listed + ', then mapmaker fetch <id> %s --key <key>' % editor_arg(client.base))
    if keyed is not None and keyed.record().get('id') != hits[0]['id']:
        raise Stop(CONFLICT, '%r is the key of a map of this workspace (maps/%s, the project %s) and the name of another project '
                   'in the editor (%s): which is meant is not guessed. Nothing was fetched' % (
                       wanted, wanted, keyed.record().get('id'), hits[0]['id']), code='key-not-name',
                   next='mapmaker fetch --from-key %s %s for the map; mapmaker fetch %s %s --key <another key> for the editor\'s '
                        'project of that name' % (wanted, editor_arg(client.base), hits[0]['id'], editor_arg(client.base)))
    return hits[0]['id']


def workspace_key(word):
    try:
        workspace.check_key(word)
        return True
    except Stop:
        return False


@answering('fetch')
def run_fetch(args, result):
    ws = workspace.current(args)
    if args.from_key is None and args.project is None:
        raise Stop(USAGE, 'give the editor\'s project (its id, or its exact name), or --from-key <key> for a map of this workspace')
    if args.from_key is not None and args.key is not None:
        raise Stop(USAGE, '--from-key fetches into that map\'s own folder: --key is not given with it')
    client, identity = connect(ws, args.editor, result)
    if args.from_key is not None:
        key_given = workspace.check_key(args.from_key)
        project_id = binding_of(ws, key_given, client, identity)
    else:
        key_given = args.key
        project_id = find_project(ws, client, args.project)
    there = read_project_or_none(client, project_id)
    if there is None:
        unreadable = sum(1 for p in client.get('/projects.json').get('projects') or [] if p.get('error'))
        maybe = ' (%d of its project files can\'t be read: one may be it)' % unreadable if unreadable else ''
        if args.from_key is not None:
            raise Stop(UNAVAILABLE, 'the editor no longer has the project %s that maps/%s is tied to%s. It is never looked for by '
                       'name; the map\'s copy and baseline are left as they are' % (project_id, key_given, maybe), code='no-project',
                       next='ask the user whether it was deleted or renamed into another project; mapmaker projects %s lists what '
                            'the editor holds' % editor_arg(client.base))
        raise Stop(UNAVAILABLE, 'the editor has no project %s%s' % (project_id, maybe), code='no-project',
                   next='mapmaker projects %s lists the editor\'s projects by id' % editor_arg(client.base))
    data, document = there
    version = document.get('schemaVersion')
    if version not in READ_VERSIONS:
        raise Stop(UNAVAILABLE, 'the project is of schema %s; this mapmaker reads %d to %d: the editor is newer than it'
                   % (version, READ_VERSIONS[0], READ_VERSIONS[-1]), code='newer-schema',
                   next='install the editor\'s own version, then run mapmaker init on this workspace again')
    picture, picture_status = read_picture(client, document)
    draft = read_draft(client, project_id)
    key = key_for(ws, key_given, project_id, document.get('name'), result)
    folder = MapFolder(ws, key)
    record = folder.record() if folder.exists() else {}
    if record and record.get('id') != project_id:
        raise Stop(CONFLICT, 'maps/%s holds another project (%s)' % (key, record.get('id')), code='key-taken',
                   next='give another --key')
    elsewhere = other_key(ws, project_id, key)
    if elsewhere:
        raise Stop(CONFLICT, 'maps/%s holds this project already' % elsewhere, code='key-taken',
                   next='mapmaker fetch --from-key %s %s' % (elsewhere, editor_arg(client.base)))
    result.target, result.revision = key, document.get('revision')
    result.data.update(id=project_id, name=document.get('name'), key=key, revision=document.get('revision'),
                       schemaVersion=version, picture=picture_status, draft=draft, editor=client.base)
    if picture_status == 'missing':
        result.warn('picture-missing', 'the project names a map picture (%s) the editor does not keep: it is fetched without one'
                    % pictures.named(document)[:12])
    if draft:
        result.warn('draft', 'the editor keeps unsaved changes of this project (a draft of %s, on revision %s): the user saves '
                    'or discards them there; put waits while one is kept' % (draft.get('savedAt'), draft.get('baseRevision')))
    map_ownership.require_no_draft(ws, project_id, key)
    entry = dict(record=_record(client, identity, data, document, picture_status, draft, 'fetch'))
    fresh = take_over(ws, folder, client, identity, record, project_id, result) if folder.exists() else False
    before = baseline_of(folder)
    current = copy_or_none(ws, project_id)
    placed = (record.get('copy') or {}).get('sha256')
    untouched = current is None or current.sha256 == placed or fresh
    if before is not None and before[0].get('revision') == document.get('revision') and before[1].get('sha256') == sha256(data):
        if current is None:
            place_copy(ws, data, picture)
            _note_copy(ws, folder, document, project_id, client)
            result.summary = 'The baseline was current (revision %s); the working copy was gone and is put back.' % document.get('revision')
        else:
            result.summary = 'The baseline is current (revision %s)%s.' % (document.get('revision'), '' if untouched else
                                                                         '; the working copy holds changes made here since')
        return _fetched(result, folder, key, version, _needs(ws, client, document, result))
    if before is not None:
        moved = patch_ops.diff(before[0], document)
        result.note('moved', 'the editor\'s project moved from revision %s to %s: %s' % (before[0].get('revision'), document.get('revision'),
                                                                                        patch_ops.summary(moved)))
        report_diff(result, moved, prefix='editor-')
    elif current is not None and not fresh:
        raise Stop(CONFLICT, 'the workspace holds a copy of this project that no fetch or publish of maps/%s made: it is left '
                   'as it is' % key, code='untracked-copy', next='look at it with mapmaker diff, or fetch into another workspace')
    keep_baseline(folder, data, document, picture, entry['record'])
    result.keep(folder.published / 'baseline.json', 'baseline')
    if untouched:
        place_copy(ws, data, picture)
        _note_copy(ws, folder, document, project_id, client)
        result.summary = ('Fetched %r, revision %s, as maps/%s: a baseline and a working copy in the workspace.'
                          % (document.get('name'), document.get('revision'), key))
        return _fetched(result, folder, key, version, _needs(ws, client, document, result))
    result.summary = ('The baseline is now revision %s; the working copy holds changes made here on revision %s and is kept.'
                      % (document.get('revision'), (record.get('copy') or {}).get('base')))
    _needs(ws, client, document, result)
    return result.stop(CONFLICT, result.summary + ' The user\'s edits are carried onto it by patch carry-edits.',
                       next='mapmaker patch carry-edits %s, then mapmaker diff %s@baseline %s' % (key, key, key), code='copy-changed')


def _note_copy(ws, folder, document, project_id, client):
    placed = Copy(ws, project_id)
    folder.write_record(id=project_id, name=document.get('name'), map=(document.get('source') or {}).get('map'),
                        sha256=(document.get('source') or {}).get('sha256'), editor=client.base,
                        copy=dict(sha256=placed.sha256, base=document.get('revision'), baseSha256=base_hash(baseline_of(folder)), at=now()), publishing=None)


def _needs(ws, client, document, result):
    """What the saved project needs of the maps it is made of, said in the fetch's answer (editor_reads.py, read only):
    the steps that make what the workspace lacks."""
    import editor_reads
    return editor_reads.needs_after_fetch(ws, client, document, result)


def _fetched(result, folder, key, version, nexts=()):
    if version != SCHEMA_VERSION:
        result.warn('older-schema', 'the project is of schema %s; the editor writes %d: the page saves it anew in the workspace '
                    'before it is changed' % (version, SCHEMA_VERSION))
        result.next = result.next or 'mapmaker upgrade %s' % key
    result.next = result.next or 'change it (mapmaker patch ... %s), then mapmaker diff %s@baseline %s' % (key, key, key)
    if nexts:
        result.next = 'make what it needs first: %s; then %s' % ('; '.join(nexts), result.next)
    return result


@answering('projects')
def run_projects(args, result):
    ws = workspace.current(args)
    client, identity = connect(ws, args.editor, result)
    library = client.get('/projects.json')
    listing = library.get('projects') or []
    readable = [p for p in listing if not p.get('error')]
    names = collections.Counter(p.get('name') for p in readable)
    keys = keys_here(ws, client, identity)
    if args.filter:
        word = args.filter.casefold()
        readable = [p for p in readable if any(word in (p.get(k) or '').casefold() for k in ('id', 'name', 'path'))]
    rows = [dict(id=p['id'], name=p.get('name'), source=p.get('map'), revision=p.get('revision'), savedAt=p.get('savedAt'),
                 path=p.get('path', p.get('file')), folder=p.get('folder', ''),
                 draft=bool(p.get('recovery')), sameName=names[p.get('name')], key=keys.get(p['id'])) for p in readable]
    # (an entry the editor lists but can't read names its file, not a project: it is said apart, never as a project)
    unreadable = [dict(file=p.get('path', p.get('file')), error=p.get('error')) for p in listing if p.get('error')]
    for folder in library.get('folders', []): result.note('folder', folder)
    for warning in library.get('folderWarnings', []): result.warn('folder', warning)
    for row in rows:
        result.note('project', '%s  %r  [%s] on %s, revision %s%s%s%s' % (
            row['id'], row['name'], row['path'], row['source'], row['revision'], ', unsaved changes kept' if row['draft'] else '',
            ', %d projects of this name' % row['sameName'] if row['sameName'] > 1 else '',
            ', maps/%s here' % row['key'] if row['key'] else ''))
    for entry in unreadable:
        result.warn('unreadable', 'the editor can\'t read %s: %s' % (entry['file'], entry['error']))
    result.data.update(editor=client.base, projects=rows, unreadable=unreadable, folders=library.get('folders', []))
    result.summary = 'The editor at %s has %d project%s%s. Nothing was written.' % (
        client.base, len(rows), '' if len(rows) == 1 else 's',
        ', and %d file%s it can\'t read' % (len(unreadable), '' if len(unreadable) == 1 else 's') if unreadable else '')
    if args.filter:
        result.summary = '%d matching project(s) for %r at %s. Nothing was written.' % (len(rows), args.filter, client.base)
    result.next = ('mapmaker fetch <id> %s --key <key> takes a project by its id; mapmaker fetch --from-key <key> %s takes a '
                   'map of this workspace again' % (editor_arg(client.base), editor_arg(client.base)))
    return result


@answering('project-folder')
def run_project_folder(args, result):
    client, _ = connect(workspace.current(args), args.editor, result, writes=args.apply)
    library = client.get('/projects.json')
    if 'folders' not in library:
        raise Stop(UNAVAILABLE, 'This editor does not support project folders. Update or restart the editor.')
    action, items = args.operation, args.items
    if action != 'move' and len(items) != 1:
        raise Stop(USAGE, 'Give one folder name or relative path.')
    if (action in ('move', 'rename')) != bool(args.to):
        raise Stop(USAGE, 'Give --to for move or rename only. Use --to . to move files back to the root.')
    body = dict(action=action, apply=args.apply)
    if action == 'create': body['name'] = items[0]
    if action in ('rename', 'remove'): body['folder'] = items[0]
    if action == 'rename': body['name'] = args.to
    if action in ('move', 'remove'):
        rows = {p['id']: p for p in library['projects'] if not p.get('error')}
        ids = items if action == 'move' else [k for k, p in rows.items() if p['folder'] == items[0]]
        for key in ids:
            if key not in rows: raise Stop(USAGE, f'No readable project with id {key}. Use mapmaker projects to list IDs.')
        body['moves'] = [dict(id=k, path=rows[k]['path'], revision=rows[k]['revision'],
                              to='' if args.to in (None, '.') else args.to) for k in ids]
    answer = client.post('/projects/folders', body)
    result.data.update(editor=client.base, request=body, result=answer)
    for move in body.get('moves', []):
        result.note('move', '%s → %s' % (move['path'], move['to'] or 'Projects (root)'))
    result.summary = ('Applied' if args.apply else 'Previewed') + ' project folder operation ' + action + '.'
    result.next = ('mapmaker projects %s shows the current paths.' % editor_arg(client.base) if args.apply else
                   'Nothing was written. Only with permission, repeat with --apply.')
    return result


# ---- diff -----------------------------------------------------------------------------------------------------------

def load_side(ws, text):
    """A document a diff compares: a file, `<key>` (the working copy as saved now), `<key>@baseline`,
    `<key>@baseline:<revision>`, `<key>@run:<run>` (the project a run saved) or `<key>@run:<run>:<name>` (its
    <name>.json, such as before). Gives (label, document)."""
    key, at, what = text.partition('@')
    if not at:
        path = Path(text)
        if path.suffix.lower() == '.json' or path.is_file():
            if not path.is_file(): raise Stop(UNAVAILABLE, 'no file %s' % path, code='no-input')
            try: return str(path), read_json(path)
            except ValueError as error: raise Stop(FAILED, '%s is not JSON (%s)' % (path, error), code='not-json')
        folder = map_of(ws, text)
        return '%s (working copy)' % text, Copy(ws, folder.record()['id']).document
    folder = map_of(ws, key)
    if what == 'parent':
        path = folder.folder / 'parent.json'
        if not path.is_file():
            raise Stop(UNAVAILABLE, 'This project has no saved variant parent.', code='no-parent')
        return text, read_json(path)
    if what == 'baseline' or what.startswith('baseline:'):
        found = baseline_of(folder, what.split(':', 1)[1] if ':' in what else None)
        if found is None:
            raise Stop(UNAVAILABLE, 'maps/%s has no baseline%s' % (key, ' of revision ' + what.split(':', 1)[1] if ':' in what else ''),
                       code='no-baseline', next='mapmaker fetch <project> --editor --key %s' % key)
        return text, found[0]
    if what.startswith('run:'):
        name, _, part = what[4:].partition(':')
        run = folder.run(name)
        if not part: return text, run.project()
        path = run.path(part + '.json')
        if not path.is_file(): raise Stop(UNAVAILABLE, 'the run %s keeps no %s.json' % (name, part), code='no-input')
        return text, read_json(path)
    raise Stop(USAGE, 'a side is a file, <key>, <key>@baseline, <key>@baseline:<revision>, <key>@run:<run> or '
               '<key>@run:<run>:<name>, not %r' % text)


@answering('diff')
def run_diff(args, result):
    ws = workspace.current(args)
    (old_label, old), (new_label, new) = load_side(ws, args.old), load_side(ws, args.new)
    for label, document in ((old_label, old), (new_label, new)):
        if not isinstance(document, dict):
            raise Stop(FAILED, '%s is not a project document' % label, code='not-project')
    found = patch_ops.diff(old, new)
    result.target = '%s -> %s' % (old_label, new_label)
    report_diff(result, found)
    result.summary = patch_ops.summary(found)
    result.data.update(diff=found, counts=patch_ops.counts(found))
    return result


# ---- upgrade --------------------------------------------------------------------------------------------------------

def save_on_page(client, map_id, project_id):
    """The workspace's copy opened and saved by the editor's page, headless, on the workspace's server."""
    import page_runner
    import page_steps
    with page_runner.PageSession(client) as page:
        return page_steps.save_in_current_schema(page, map_id, project_id)


def upgrade_base(ws, folder, owner, run):
    """Resave the generator's starter separately. Its working copy may include an entire generated layout."""
    import tempfile
    base = owner.base
    if not base or owner.kind != map_ownership.GENERATOR or base.get('schemaVersion') == SCHEMA_VERSION:
        return
    game, why = editor_settings.game_install(ws.settings())
    if not game:
        raise Stop(UNAVAILABLE, why, code='no-game')
    run.keep_json('base-before.json', base)
    with tempfile.TemporaryDirectory(prefix='upgrade-base-') as root:
        isolated = workspace.Workspace(root)
        workspace.init(isolated.root, game=game)
        # The page needs the same map and donors. Only the projects and server state are temporary.
        isolated.cache, isolated.imported = ws.cache, ws.imported
        write_json(isolated.projects / 'Base.json', base)
        with workspace_server.session(isolated) as client:
            save_on_page(client, base['source']['map'], base['id'])
        updated = Copy(isolated, base['id']).document
    if (updated.get('schemaVersion') != SCHEMA_VERSION or updated.get('output') != base.get('output')
            or updated['source']['sha256'] != base['source']['sha256']):
        raise Stop(CONFLICT, 'The upgraded starter changed its source or output. The old base is kept.',
                   code='base-changed')
    if folder.record() != owner.record or folder.base() != base:
        raise Stop(CONFLICT, 'The generator base changed during upgrade. Check the workspace before retrying.',
                   code='base-changed')
    run.keep_json('base-after.json', updated)
    write_json(folder.base_file, updated)


@answering('upgrade')
def run_upgrade(args, result):
    ws = workspace.current(args)
    folder = map_of(ws, args.key)
    record = folder.record()
    map_ownership.require_no_draft(ws, record['id'], args.key)
    before = Copy(ws, record['id'])
    version = before.document.get('schemaVersion')
    owner = map_ownership.classify(folder)
    generator = owner.kind == map_ownership.GENERATOR
    old_base = generator and owner.base.get('schemaVersion') != SCHEMA_VERSION
    known = generator and map_ownership.saved_state(folder, owner, before.document, before.sha256)
    if version == SCHEMA_VERSION and not old_base:
        result.summary = 'The working copy is of schema %d already: nothing to do.' % SCHEMA_VERSION
        return result
    run = folder.new_run()
    run.record.update(command='upgrade', schemaVersion=[version, None])
    atomic_files.write_bytes(run.path('before.json'), before.data)
    if old_base:
        upgrade_base(ws, folder, owner, run)
        result.note('base-upgrade', 'The starter was upgraded separately. The run keeps both versions of base.json.')
    if version == SCHEMA_VERSION:
        run.record['schemaVersion'][1] = SCHEMA_VERSION
        run.keep_project(before.document, before.data)
        result.revision, result.run = before.document['revision'], run.name
        result.summary = 'Upgraded the generator base. The working project was already current.'
        return result
    map_id = (before.document.get('source') or {}).get('map')
    with workspace_server.session(ws) as client:
        saved = save_on_page(client, map_id, record['id'])
    after = Copy(ws, record['id'])
    if after.document.get('revision') != saved.get('revision'):
        raise Stop(CONFLICT, 'The working project changed after the upgrade. Inspect it before generating.',
                   code='project-moved')
    if after.document.get('schemaVersion') != SCHEMA_VERSION:
        raise Stop(FAILED, 'the page saved schema %s, not %d' % (after.document.get('schemaVersion'), SCHEMA_VERSION), code='not-upgraded')
    run.record['schemaVersion'][1] = SCHEMA_VERSION
    run.keep_project(after.document, after.data)
    if known and saved.get('before') == before.document.get('revision') and folder.record() == record:
        folder.write_record(settingsSaved=dict(revision=after.document['revision'], fields=['schemaVersion'], sha256=after.sha256))
    found = patch_ops.diff(before.document, after.document)
    run.keep_json('migration.json', found)
    report_diff(result, found, prefix='migration-')
    result.revision, result.run = after.document.get('revision'), run.name
    result.summary = ('The page saved the working copy in schema %d (from %s), revision %s. What the migration changed is '
                      'listed apart from any edit: %s.' % (SCHEMA_VERSION, version, saved.get('revision'), patch_ops.summary(found)))
    result.keep(run.path('before.json'), 'the copy before'); result.keep(run.path('project.json'), 'the copy after')
    result.keep(run.path('migration.json'), 'what the migration changed')
    result.next = 'look at the migration\'s changes, then change the copy (mapmaker patch ...) or compile it'
    return result


# ---- publish --------------------------------------------------------------------------------------------------------

def picture_words(document, data):
    named = pictures.named(document)
    if not named: return 'none'
    if data is None: return 'named (%s) but not in the workspace' % named[:12]
    return '%s, %d bytes' % (named[:12], len(data))


def new_assets(document, theirs=None):
    """The assets `document` places (its `added`, a prefab's `pieces`) that the user's library is not known to hold:
    those the editor's own copy `theirs` (a put's baseline, the library's prefab an import replaces; None for none)
    does not place: [ids]. The editor answers no question about its assets yet, and an asset the user's own copy places
    is the user's."""
    import project_needs
    mine = {r['id'] for r in project_needs.asset_requirements(document)}
    held = {r['id'] for r in project_needs.asset_requirements(theirs)} if theirs else set()
    return sorted(mine - held)


def assets_refusal(ids, what, key=None):
    """(code, words, next) of the refusal of a write that would send models the user's library lacks."""
    return ('assets-not-in-library',
            '%s places the model(s) %s, which the user\'s asset library is not known to hold: sent as it is, it would name '
            'assets the user\'s editor can\'t find, and its Builds would leave those models out. Bringing an asset into the '
            'user\'s library is not available from mapmaker yet. Nothing was written' % (what, ', '.join(ids)),
            'take the models out of it (mapmaker inspect%s lists them; a delete change for each), or ask the user to import '
            'the models\' files into their editor\'s assets, then try again' % (' %s' % key if key else ''))


@answering('publish')
def run_publish(args, result):
    ws = workspace.current(args)
    folder = map_of(ws, args.key)
    record = folder.record()
    if baseline_of(folder) is not None:
        raise Stop(CONFLICT, 'maps/%s is in the editor already (it has a baseline): an update is a put' % args.key,
                   code='published', next='mapmaker put %s %s' % (args.key, editor_arg(args.editor)))
    refuse_pending(folder, record, args.editor)
    map_ownership.require_no_draft(ws, record["id"], args.key)
    work = Copy(ws, record['id'])
    doc = work.document
    if doc.get('schemaVersion') != SCHEMA_VERSION:
        raise Stop(UNAVAILABLE, 'the working copy is of schema %s: the editor takes %d' % (doc.get('schemaVersion'), SCHEMA_VERSION),
                   code='older-schema', next='mapmaker upgrade %s' % args.key)
    lacking = new_assets(doc)
    if lacking:
        code, words, next_step = assets_refusal(lacking, 'maps/%s' % args.key, args.key)
        raise Stop(UNAVAILABLE, words, code=code, next=next_step)
    if pictures.named(doc) and work.picture is None:
        raise Stop(UNAVAILABLE, 'the working copy names a map picture (%s) the workspace does not keep' % pictures.named(doc)[:12],
                   code='picture-missing', next='set the picture again on the workspace\'s server')
    client, identity = connect(ws, args.editor, result, writes=args.apply)
    name = args.name or doc.get('name')
    offer = client.post('/projects/output-names', dict(name=name, map=(doc.get('source') or {}).get('map'), target=None))
    offered = offer.get('output')
    result.data.update(id=doc['id'], name=name, output=doc.get('output'), offered=offered, reason=offer.get('reason'),
                       picture=picture_words(doc, work.picture), editor=client.base)
    if offer.get('conflicts') or not valid_output(offered):
        raise Stop(CONFLICT, 'the editor has no map name for %r: %s' % (name, '; '.join(offer.get('conflicts') or []) or offer.get('reason')),
                   code='names', next='publish it under another name: --name "<name>"')
    output = doc.get('output')
    if offered != output:
        if args.output != offered['shipAs']:
            raise Stop(CONFLICT, 'in the editor %r would build as %s (%s), not as %s as the working copy does'
                       % (name, offered['shipAs'], offer.get('reason') or 'its own name', (output or {}).get('shipAs')), code='names',
                       next='take that name with --output %s, or choose another with --name "<name>"' % offered['shipAs'])
        output = offered
    if client.project_or_none(doc['id']) is not None:
        raise Stop(CONFLICT, 'the editor has a project %s already' % doc['id'], code='present',
                   next='mapmaker fetch %s %s --key %s' % (doc['id'], editor_arg(client.base), args.key))  # (tied to none yet: by id)
    intended = dict(_content(doc), name=name, output=output)
    result.target = '%s (%s)' % (args.key, doc['id'])
    result.note('id', 'project %s, %r, builds as %s (%s)' % (doc['id'], name, output['shipAs'], output['patch']))
    result.note('picture', 'map picture: %s' % picture_words(doc, work.picture))
    if not args.apply:
        result.note('prefabs', 'Pasted pieces are stored in the project. Their workspace prefabs need no separate import.')
        if not pictures.named(doc):
            result.note('add-picture', 'For a mission picture before publishing, open this workspace copy with '
                        'mapmaker open %s, choose Map > Map picture > Take from the view, save, then preview again.' % args.key)
    hint = project_proposal(args, result, client, identity, work, intended, upload=work.picture)
    if not args.apply:
        result.summary = 'Would make a new project in the editor at %s. Nothing was written.' % client.base
        result.next = hint + (' --name "%s"' % name if args.name else '') + \
            (' --output %s' % output['shipAs'] if output != doc.get('output') else '')
        return result
    # the first save makes the project (its picture's folder is its id's), the picture goes in, and a second save on the
    # revision just made names it; all of it is kept before the first request, so a later command can tell what was made
    first = {k: v for k, v in intended.items() if k != 'picture'} if work.picture is not None else None
    transfer = Transfer.begin(folder.published, folder.key, 'publish', doc['id'], client, identity, 0, intended, first=first,
                              picture=work.picture, candidate=work.data)
    saved = carry_out(ws, folder, client, identity, transfer, 'first', 0, result, client.base)
    result.revision = saved.get('revision')
    result.summary = ('Published %r to the editor as a new project (revision %s), building as %s. In the editor: open it from '
                      'the project list; no Build was started.' % (name, saved.get('revision'), output['shipAs']))
    return result


# ---- put ------------------------------------------------------------------------------------------------------------

def conflict_evidence(folder, result, baseline, there, why, url):
    """The editor's project as it is now, kept beside a diff from the baseline, and a conflict that says so."""
    run = folder.new_run()
    run.record.update(command='put', conflict=why)
    run.keep_json('editor.json', there)
    found = patch_ops.diff(baseline, there)
    run.keep_json('diff.json', found)
    run.save()
    report_diff(result, found, prefix='editor-')
    result.keep(run.path('editor.json'), 'the editor\'s project now')
    return Stop(CONFLICT, '%s: %s. Nothing was written.' % (why, patch_ops.summary(found)), code='moved',
                next='%s (the baseline moves on), then make the change again on the fresh copy (mapmaker patch carry-edits %s '
                     'when the copy has changes)' % (fetch_hint(folder, url), folder.key))


def fetch_hint(folder, url):
    """The fetch that takes the map's own project from the editor at `url` again into its folder: by the key, which
    names the project and the editor the map is tied to, never by a name."""
    return 'mapmaker fetch --from-key %s %s' % (folder.key, editor_arg(url))


@answering('put')
def run_put(args, result):
    ws = workspace.current(args)
    folder = map_of(ws, args.key)
    record = folder.record()
    refuse_pending(folder, record, args.editor)
    found = baseline_of(folder)
    if found is None:
        raise Stop(UNAVAILABLE, 'maps/%s has no baseline: the project was never fetched from or published to the editor' % args.key,
                   code='no-baseline', next='mapmaker fetch <project> %s --key %s, or mapmaker publish %s %s'
                   % (editor_arg(args.editor), args.key, args.key, editor_arg(args.editor)))
    baseline, base_record, base_picture = found
    map_ownership.require_no_draft(ws, record["id"], args.key)
    work = Copy(ws, record['id'])
    doc = work.document
    blockers = []
    based = (record.get('copy') or {}).get('base')
    if copy_behind(record, found):
        blockers.append((CONFLICT, 'copy-behind', 'the working copy derives from revision %s, the baseline is revision %s: the '
                         'user\'s edits since are not in it' % (based, baseline.get('revision')),
                         'mapmaker patch carry-edits %s' % args.key))
    if doc.get('schemaVersion') != SCHEMA_VERSION:
        blockers.append((UNAVAILABLE, 'older-schema', 'the working copy is of schema %s' % doc.get('schemaVersion'),
                         'mapmaker upgrade %s' % args.key))
    lacking = new_assets(doc, baseline)
    if lacking:
        code, words, next_step = assets_refusal(lacking, 'maps/%s' % args.key, args.key)
        blockers.append((UNAVAILABLE, code, words, next_step))
    client, identity = connect(ws, args.editor, result, writes=args.apply)
    if not _same(identity.get('projects'), (base_record.get('editor') or {}).get('projects')):
        raise Stop(CONFLICT, 'the baseline was taken from the editor whose projects are in %s; this one keeps them in %s'
                   % ((base_record.get('editor') or {}).get('projects'), identity.get('projects')), code='other-editor',
                   next='give the editor the baseline was taken from: %s' % editor_arg((base_record.get('editor') or {}).get('url')))
    there = read_project_or_none(client, record['id'])
    if there is None:
        raise Stop(UNAVAILABLE, 'the editor no longer has the project %s' % record['id'], code='no-project',
                   next='ask the user whether it was deleted on purpose; a new project of it would be another id')
    if there[1] != baseline:
        raise conflict_evidence(folder, result, baseline, there[1], 'the editor\'s project changed since the baseline (revision %s '
                                '-> %s)' % (baseline.get('revision'), there[1].get('revision')), client.base)
    draft = read_draft(client, record['id'])
    if draft:
        blockers.append((CONFLICT, 'draft', 'the editor keeps unsaved changes of the project (a draft of %s): the write waits '
                         'until the user saves or discards them there' % draft.get('savedAt'),
                         'ask the user to save or discard them in the editor, then mapmaker put %s %s' % (args.key, editor_arg(client.base))))
    sent = dict(_content(doc), id=baseline['id'])
    if 'created' in baseline: sent['created'] = baseline['created']
    if valid_output(baseline.get('output')): sent['output'] = baseline['output']
    theirs, ours = pictures.named(baseline), pictures.named(doc)
    if theirs and read_picture(client, there[1])[0] != base_picture:
        result.warn('picture-gone', 'the editor no longer keeps the map picture its project names (%s), or keeps another: '
                    'the user sets it again there, or --picture sends the working copy\'s' % theirs[:12])
    upload = None
    if ours != theirs and args.picture:
        # the copy's picture (or none) in place of the editor's: sent before the save, which then names it
        if ours and work.picture is None:
            blockers.append((UNAVAILABLE, 'picture-missing', 'the working copy names a picture the workspace does not keep',
                             'set the picture again on the workspace\'s server'))
        upload = work.picture if ours else None
        picture_note = 'the picture replaced: %s -> %s' % ((theirs or 'none')[:12], (ours or 'none')[:12])
    else:
        # the editor's picture kept, whatever the copy names
        if 'picture' in baseline: sent['picture'] = baseline['picture']
        else: sent.pop('picture', None)
        picture_note = 'the editor\'s picture kept (%s)' % (theirs or 'none')[:12]
        if ours != theirs:
            result.note('picture-kept', 'the working copy names another map picture (%s): the editor\'s is kept; --picture '
                        'replaces it' % (ours or 'none')[:12])
    proposed = patch_ops.diff(baseline, sent)
    result.target, result.revision = '%s (%s)' % (args.key, record['id']), baseline.get('revision')
    result.data.update(id=record['id'], name=sent.get('name'), baseline=baseline.get('revision'), diff=proposed,
                       picture=picture_note, editor=client.base)
    result.note('id', 'project %s, %r, on the editor\'s revision %s' % (record['id'], sent.get('name'), baseline.get('revision')))
    result.note('picture', picture_note)
    report_diff(result, proposed, prefix='', limit=PREVIEW_CHANGES)
    if blockers:
        status, code, message, next_step = blockers[0]
        for _, other, words, _ in blockers[1:]: result.error(other, words)
        return result.stop(status, message + '. Nothing was written.', next=next_step, code=code)
    if not proposed['changes']:
        result.summary = 'The working copy holds nothing the editor\'s project lacks: nothing to send.'
        return result
    kept = current_picture(client, record['id'])
    hint = project_proposal(args, result, client, identity, work, sent, found, kept, upload)
    if not args.apply:
        result.summary = 'Would update the project in the editor at %s: %s. Nothing was written.' % (client.base, patch_ops.summary(proposed))
        result.next = hint + (' --picture' if args.picture else '')
        return result
    # what the save requires of the editor's kept picture: the one it keeps now (a picture a page chose and has not
    # saved is the user's), and what it sends, kept before the first request
    transfer = Transfer.begin(folder.published, folder.key, 'put', record['id'], client, identity, baseline['revision'], sent,
                              before=baseline, picture=upload, picture_before=kept,
                              candidate=work.data)
    try:
        saved = carry_out(ws, folder, client, identity, transfer, 'picture' if upload is not None else 'final',
                          baseline['revision'], result, client.base)
    except Stop as stop:
        if stop.code in ('moved', 'picture-choice') and stop.data.get('outcome') == 'not-made':
            now_there = read_project_or_none(client, record['id'])
            raise conflict_evidence(folder, result, baseline, now_there[1] if now_there else {}, 'the editor refused the save '
                                    '(%s)' % stop.message, client.base)
        raise
    build = [c for c in proposed['changes'] if c['part'] not in ('view', 'name')]
    result.revision = saved.get('revision')
    result.summary = ('Updated the project in the editor to revision %s. The user reloads it there (after saving any work in '
                      'its tab) to see it.%s No build was started.' % (saved.get('revision'), ' Its map changed: Build it again '
                                                                       'before playing.' if build else ''))
    result.data['needsBuild'] = bool(build)
    return result


# ---- recover: a transfer that may have been cut short ---------------------------------------------------------------

def observe(client, identity, transfer):
    """What transfer_decisions.decide_project needs of the editor now, read only (`data`: the project file's bytes as
    sent, when there is one)."""
    out = dict(store='same' if _same(identity.get('projects'), transfer.editor.get('projects')) else 'other')
    if out['store'] == 'other': return out
    try:
        there = read_project_or_none(client, transfer.id)
        out['project'] = there[1] if there else None
        if there is None: return out
        out['data'] = there[0]
        draft = read_draft(client, transfer.id)
        out['drafts'] = (1 + (draft.get('others') or 0)) if draft else 0
        if transfer.picture_sha:
            try:
                out['kept'] = sha256(client.bytes('/projects/%s/picture.png' % _q(transfer.id), query={'sha256': transfer.picture_sha})) == transfer.picture_sha
            except EditorError as error:
                if not error.missing: raise
                out['kept'] = False
        out['current'] = current_picture(client, transfer.id)
    except (EditorError, Stop):
        out['project'] = 'unreadable'
    return out


def _stopped_on(transfer, observed, result):
    """A recovery stopped by what the editor holds: that project kept beside the transfer (the user's save and the
    transfer's own candidate stay apart), and how it differs from what the transfer was to save."""
    doc = observed.get('project')
    if not isinstance(doc, dict): return
    kept = transfer.keep('editor-%s.json' % doc.get('revision'), observed['data'])
    result.keep(kept, 'the editor\'s project as it is now (the user\'s)')
    result.keep(transfer.path('final.json'), 'what the transfer was to save')
    result.keep(transfer.path('candidate.json'), 'the working copy the transfer began from')
    report_diff(result, patch_ops.diff(transfer.doc('final'), doc), prefix='editor-', limit=PREVIEW_CHANGES)


def take_over(ws, folder, client, identity, record, project_id, result):
    """Before a fetch into a map folder with a transfer under way (or a publish an older map maker cut short): when
    recover can still finish it, the fetch stops and says so. Otherwise the transfer ends there: a publish's copy is
    kept in the transfer's folder (and a working copy changed since it, beside it) and the fetch puts the editor's
    project in its place (True); a put's working copy is left to the fetch's own rules (False). A copy is never given
    a newer revision than the one it was made from."""
    transfer = Transfer.pending(folder.published, folder.key)
    legacy = transfer is None and (record.get('publishing') or {}).get('id') == project_id and baseline_of(folder) is None
    if transfer is None and not legacy: return False
    work = copy_or_none(ws, project_id)
    if legacy:
        root = folder.published / 'transfers' / ('%s-publish-%s' % (time.strftime('%Y%m%d-%H%M%S'), secrets.token_hex(3)))
        root.mkdir(parents=True)
        if work is not None:
            atomic_files.write_bytes(root / 'candidate.json', work.data)
            if work.picture is not None: atomic_files.write_bytes(root / 'picture.png', work.picture)
        write_json(root / 'outcome.json', dict(outcome='superseded', at=now(), why='a publish cut short by an older map '
                                               'maker, with no record of what it sent', record=record.get('publishing')))
        kept = root / 'candidate.json'
    else:
        decision = transfer_decisions.decide_project(transfer.view(), observe(client, identity, transfer))
        if decision.action != 'stop' or decision.code not in ('moved', 'picture-choice'):
            raise Stop(CONFLICT, 'maps/%s has a %s to the editor that may have been cut short (%s): %s' % (
                folder.key, transfer.kind, transfer.operation, decision.message), code='pending',
                next=recover_hint(folder.key, client.base) + ' (it says what is left; nothing is sent without --apply)')
        if work is not None and work.sha256 != (transfer.record.get('candidate') or {}).get('sha256'):
            transfer.keep('working.json', work.data)
        transfer.close('superseded', why=decision.message)
        kept = transfer.path('candidate.json')
        if transfer.kind == 'put':
            result.warn('transfer-superseded', 'the update %s was not finished, and the editor\'s project has moved on since: '
                        'the working copy is kept, and what it was to send is kept at %s' % (transfer.operation, transfer.path('final.json')))
            return False
    result.warn('transfer-superseded', 'the publish of this project was cut short and the editor\'s project has moved on since: '
                'the copy it was published from is kept at %s, and the working copy is now the editor\'s project' % kept)
    result.next = 'mapmaker diff "%s" %s@baseline (what the user\'s project lacks of it), then make the change again on the ' \
                  'working copy' % (kept, folder.key)
    return True


@answering('recover')
def run_recover(args, result):
    ws = workspace.current(args)
    folder = map_of(ws, args.key)
    record = folder.record()
    transfer = Transfer.pending(folder.published, folder.key)
    if transfer is None:
        legacy = (record.get('publishing') or {}).get('id')
        if legacy:
            raise Stop(CONFLICT, 'an earlier publish of maps/%s was cut short by an older map maker, which kept no record of '
                       'what it sent: nothing can be finished from it' % args.key, code='legacy-pending',
                       next='%s (the copy here is kept to compare)' % fetch_hint(folder, args.editor))
        result.summary = 'maps/%s has no transfer to the editor under way: nothing to recover.' % args.key
        return result
    result.target = '%s (%s)' % (args.key, transfer.id)
    result.data.update(transfer=transfer.operation, kind=transfer.kind, id=transfer.id, phase=transfer.phase,
                       revision=transfer.revision, editor=transfer.editor.get('url'))
    if args.abandon:
        transfer.close('abandoned')
        result.summary = ('The %s %s is no longer under way; nothing was sent, and its record stays in %s. What the editor holds '
                          'is as it was.' % (transfer.kind, transfer.operation, transfer.root))
        return result
    client, identity = connect(ws, args.editor, result, writes=args.apply)
    if client.base != transfer.editor.get('url'):
        result.note('other-address', 'the transfer was made to %s; this editor answers at %s' % (transfer.editor.get('url'), client.base))
    observed = observe(client, identity, transfer)
    decision = transfer_decisions.decide_project(transfer.view(), observed)
    result.data['decision'] = decision.as_dict()
    result.note(decision.code, decision.message)
    if decision.action == 'stop':
        _stopped_on(transfer, observed, result)
        nexts = {'draft': 'ask the user to save or discard their unsaved changes in the editor, then %s' % recover_hint(args.key, client.base),
                 'gone': 'ask the user whether the project was deleted on purpose; to leave it so, mapmaker recover %s %s --abandon'
                         % (args.key, editor_arg(client.base)),
                 'other-editor': 'give the editor the transfer was made to: %s' % recover_hint(args.key, transfer.editor.get('url'))}
        raise Stop(decision.status, decision.message + '. Nothing was written.', code=decision.code, outcome='stopped',
                   next=nexts.get(decision.code, '%s (the user\'s project becomes the baseline and the working copy; the '
                                  'transfer\'s copy is kept to compare), then make the change again on it'
                                  % fetch_hint(folder, client.base)))
    words = {'create': 'make the project with the same first save (revision 0)%s' % (', then its picture' if transfer.picture_sha else ''),
             'resume': 'send %s on revision %s' % ('its picture and a save naming it' if decision.start == 'picture' else
                                                  'the save%s' % (' naming its picture' if transfer.picture_sha else ''), decision.revision),
             'finalize': 'take the editor\'s project as the baseline: nothing is sent'}[decision.action]
    if not args.apply:
        result.summary = 'Would %s. Nothing was written.' % words
        result.next = 'mapmaker recover %s %s --apply' % (args.key, editor_arg(client.base))
        return result
    if decision.action == 'finalize':
        data, saved, picture, status = verify(client, transfer, result)
        complete(ws, folder, client, identity, transfer, data, saved, picture, status, result)
    else:
        saved = carry_out(ws, folder, client, identity, transfer, decision.start, decision.revision, result, client.base)
    result.revision = saved.get('revision')
    result.summary = ('The %s is finished: the editor holds the project at revision %s, read back as it was to be, and it is '
                      'the baseline. No build was started.' % (transfer.kind, saved.get('revision')))
    return result


# ---- prefab import --------------------------------------------------------------------------------------------------
# An import is written only as it was reviewed: the preview names its proposal (what would be written, and what the
# editor's library held: the prefab of that id, its revision, its preview, its drafts, the prefabs of that name) by a
# reference, and --apply sends it only with that reference while the library still holds what was reviewed, the editor
# checking the same as it stores the file. An import cut short leaves its transfer in .mapmaker/published-prefabs/<id>,
# and what is left of it (the preview picture) is sent by prefab recover alone, which never sends the prefab again.

def workspace_prefab(ws, wanted):
    """The workspace's prefab `wanted` names (its id, or its exact name): (document, its preview's bytes or None)."""
    store = PrefabStore(ws.prefabs)
    listing = [p for p in store.list() if not p.get('error')]
    hits = [p for p in listing if p.get('id') == wanted] or [p for p in listing if p.get('name') == wanted]
    if len(hits) != 1:
        raise Stop(UNAVAILABLE if not hits else USAGE, 'the workspace\'s prefab library has %s %r' % (
            'no prefab' if not hits else '%d prefabs named' % len(hits), wanted), code='no-prefab' if not hits else 'ambiguous')
    try:
        document = store.load(hits[0]['id'])
    except ProjectError as error:
        raise Stop(FAILED, 'the prefab %s can\'t be sent: %s' % (wanted, error.message), code='prefab-unreadable')
    picture_file = store.picture_path(document['id'])
    return document, picture_file.read_bytes() if picture_file.is_file() else None


def prefab_home(ws, prefab_id):
    return ws.state / 'published-prefabs' / prefab_id


def _sha_or_none(client, path):
    """The SHA-256 of what the editor serves at `path`, or None on a 404."""
    try:
        return sha256(client.bytes(path))
    except EditorError as error:
        if error.missing: return None
        raise


def _prefab_drafts(client, prefab_id):
    draft = client.get('/prefabs/%s/recovery.json' % _q(prefab_id))
    return (1 + (draft.get('others') or 0)) if isinstance(draft, dict) else 0


def library_now(client, prefab_id, name):
    """What the editor's library holds that an import of the prefab reviews: (its folder, the listing, {revision (0:
    no prefab of that id), name, picture (its preview's SHA-256, or None), drafts, nameClash (the ids of other prefabs of
    that name, any case)})."""
    listing = client.get('/prefabs.json')
    theirs = [p for p in listing.get('prefabs') or [] if not p.get('error')]
    same = next((p for p in theirs if p.get('id') == prefab_id), None)
    target = dict(revision=same.get('revision') if same else 0, name=same.get('name') if same else None, picture=None,
                  drafts=0, nameClash=sorted(p['id'] for p in theirs if str(p.get('name')).lower() == name.lower()
                                             and p.get('id') != prefab_id))
    if same:
        target['picture'] = _sha_or_none(client, '/prefabs/%s/picture.png' % _q(prefab_id))
        target['drafts'] = _prefab_drafts(client, prefab_id)
    return listing.get('folder'), theirs, target


def proposal_of(library, document, picture, target):
    """An import's proposal, and its reference: what binds an --apply to the review."""
    proposal = dict(action='replace' if target['revision'] else 'add', id=document['id'], library=library,
                    document=sha256(_canonical(document)), picture=sha256(picture) if picture else None, target=target)
    return proposal, sha256(_canonical(proposal))[:16]


def _changed_since(reviewed, proposal):
    """What differs between the proposal reviewed and the one now, in words."""
    if reviewed is None: return 'the proposal named is not one this workspace made'
    words = []
    if reviewed.get('document') != proposal['document']: words.append('the workspace\'s prefab was changed')
    if reviewed.get('picture') != proposal['picture']: words.append('its preview in the workspace was changed')
    if reviewed.get('library') != proposal['library']: words.append('this is another editor\'s library')
    was, now_ = reviewed.get('target') or {}, proposal['target']
    if was.get('revision') != now_['revision']:
        if not now_['revision']: words.append('the library\'s prefab was deleted')
        elif not was.get('revision'): words.append('a prefab of its id appeared in the library')
        else: words.append('the library\'s prefab was saved again (revision %s, reviewed %s)%s' % (
            now_['revision'], was['revision'], ' and renamed' if was.get('name') != now_['name'] else ''))
    elif was.get('name') != now_['name']: words.append('the library\'s prefab was renamed')
    if was.get('picture') != now_['picture'] and was.get('revision') == now_['revision']:
        words.append('the library\'s preview of it was changed')
    if was.get('drafts') != now_['drafts']: words.append('a page keeps unsaved changes of it')
    if was.get('nameClash') != now_['nameClash']: words.append('another prefab of its name %s' % (
        'appeared' if len(now_['nameClash']) > len(was.get('nameClash') or []) else 'went'))
    return '; '.join(words) or 'the proposal is another'


def record_prefab(ws, client, identity, prefab_id, name, revision, picture):
    """The verified state of the prefab in the editor's library: the workspace's record of the last import."""
    write_json(ws.state / 'published-prefabs' / ('%s.json' % prefab_id), dict(
        id=prefab_id, name=name, revision=revision, editor=_editor_record(client, identity), at=now(), picture=picture))


def _prefab_hint(prefab_id, url, *more):
    return ' '.join(['mapmaker prefab import %s %s' % (prefab_id, editor_arg(url))] + [m for m in more if m])


def _prefab_recover_hint(prefab_id, url):
    return 'mapmaker prefab recover %s %s' % (prefab_id, editor_arg(url))


@answering('prefab import')
def run_prefab_import(args, result):
    ws = workspace.current(args)
    document, picture = workspace_prefab(ws, args.prefab)
    prefab_id, name = document['id'], document['name']
    home = prefab_home(ws, prefab_id)
    if Transfer.pending(home, 'prefab %s' % prefab_id) is not None:
        raise Stop(CONFLICT, 'an import of this prefab may have been cut short: it is settled first', code='pending',
                   next=_prefab_recover_hint(prefab_id, args.editor) + ' (it reads the library and says what is left; nothing '
                                                                       'is sent without --apply)')
    client, identity = connect(ws, args.editor, result, writes=args.apply)
    library, theirs, target = library_now(client, prefab_id, name)
    same_id = target['revision'] > 0
    lacking = new_assets(document, _read_prefab(client, prefab_id, 'the library\'s prefab') if same_id else None)
    if lacking:
        code, words, next_step = assets_refusal(lacking, 'the prefab %r' % name)
        raise Stop(UNAVAILABLE, words, code=code, next=next_step.replace('mapmaker inspect lists them; a delete change for '
                                                                          'each', 'its generator places them'))
    result.target = '%s (%s)' % (name, prefab_id)
    result.data.update(id=prefab_id, name=name, picture=bool(picture), editor=client.base,
                       idClash=same_id and dict(name=target['name'], revision=target['revision']),
                       nameClash=[dict(id=p['id'], revision=p.get('revision')) for p in theirs if p['id'] in target['nameClash']])
    if same_id:
        (result.note if args.replace else result.warn)('id-clash', 'the editor\'s library has this prefab already, as %r '
                                                       '(revision %s)%s' % (target['name'], target['revision'],
                                                                            ': --replace replaces it' if not args.replace else ''))
    for p in theirs:
        if p['id'] in target['nameClash']:
            result.warn('name-clash', 'the editor\'s library has another prefab named %r (%s): the two are told apart by their '
                        'files\' names' % (p.get('name'), p['id']))
    result.note('picture', 'its preview picture: %s' % ('%d bytes' % len(picture) if picture else 'none in the workspace'))
    if same_id and not args.replace:
        return result.stop(CONFLICT, 'the editor\'s library has this prefab (revision %s): nothing was written' % target['revision'],
                           next=_prefab_hint(prefab_id, client.base, '--replace'), code='id-clash')
    if target['drafts']:
        return result.stop(CONFLICT, 'a page of the editor keeps unsaved changes of the library\'s prefab: nothing was written',
                           next='ask the user to save or discard them in the editor, then %s' % _prefab_hint(prefab_id, client.base, '--replace'),
                           code='draft')
    proposal, reference = proposal_of(library, document, picture, target)
    write_json(home / 'proposals' / ('%s.json' % reference), dict(proposal, at=now()))
    result.data.update(proposal=reference, review=proposal)
    result.note('proposal', 'proposal %s: %s %r%s, its preview %s' % (
        reference, proposal['action'], name, ' over revision %s' % target['revision'] if same_id else '',
        'sent' if picture else 'none'))
    replace = ' --replace' if same_id else ''
    if not args.apply:
        result.summary = 'Would %s %r in the editor\'s library at %s. Nothing was written.' % (proposal['action'], name, client.base)
        result.next = _prefab_hint(prefab_id, client.base, (replace + ' --proposal %s --apply' % reference).strip())
        return result
    if args.proposal != reference:
        path = home / 'proposals' / ('%s.json' % args.proposal) if args.proposal else None
        reviewed = read_json(path) if path is not None and path.is_file() else None
        if not args.proposal:
            raise Stop(USAGE, 'an import is written only as it was reviewed: give the proposal its preview named (--proposal)',
                       code='no-proposal', next=_prefab_hint(prefab_id, client.base, replace.strip()) + ' (the preview names it)')
        raise Stop(CONFLICT, 'the import is no longer the one reviewed (%s): nothing was written' % _changed_since(reviewed, proposal),
                   code='changed-since-review', next=_prefab_hint(prefab_id, client.base, replace.strip()) + ' (a new review)')
    transfer = Transfer.begin(home, 'prefab %s' % prefab_id, 'prefab', prefab_id, client, identity, target['revision'], document,
                              picture=picture, picture_before=target['picture'],
                              more=dict(library=library, target=target, proposal=reference, name=name))
    revision = carry_out_prefab(ws, client, identity, transfer, 'import', None, result)
    result.revision = revision
    result.summary = ('%s %r in the editor\'s library (revision %s)%s. The user finds it in the Add panel\'s prefabs after '
                      'a reload.' % ('Replaced' if same_id else 'Added', name, revision, ' with its preview picture' if picture else ''))
    return result


def _read_prefab(client, prefab_id, what):
    """The library's prefab now, or None when it has none; a Stop (unknown) when it can't be asked."""
    try:
        return client.get('/prefabs/%s/prefab.json' % _q(prefab_id))
    except EditorError as error:
        if error.missing: return None
        raise _unknown(what, error)


def send_import(client, document, target, result):
    """The prefab stored in the library only while its prefab of that id is what was reviewed (`target`: its revision,
    0 for none, its preview, no drafts), sent at most twice; an answer lost or refused is read back first."""
    require = dict(revision=target['revision'], picture=target['picture'], drafts='none')
    request = dict(document=document, clash='replace' if target['revision'] else None,
                   expectedRevision=target['revision'] or None, require=require)
    for attempt in (1, 2):
        try:
            answer = client.post('/prefabs/import', request)
        except EditorError as error:
            if error.conflict:
                code = _refusal_code(error)
                raise Stop(CONFLICT, 'the editor refused the import: %s' % error.message,
                           code='preview-changed' if code == 'picture-choice' else code, outcome='refused')
            lost, words = error.unanswered, error.message
        else:
            _checked(answer, require, 'import')
            if answer.get('id') != document['id']:
                raise Stop(FAILED, 'the editor stored the prefab as %s, not %s' % (answer.get('id'), document['id']), code='not-as-sent')
            return answer['revision']
        result.warn('lost-answer' if lost else 'refused', 'the import %s: the prefab is read back before anything is sent '
                    'again' % ('had no answer' if lost else 'was refused (%s)' % words))
        there = _read_prefab(client, document['id'], 'import')
        if there is not None and transfer_decisions.same_prefab(there, document) and there.get('revision') == target['revision'] + 1:
            result.note('reconciled', 'the import was made (revision %s)' % there.get('revision'))
            return there['revision']
        unchanged = there is None if not target['revision'] else there is not None and there.get('revision') == target['revision']
        if not unchanged:
            raise Stop(CONFLICT, 'the editor\'s library changed while the import was under way (revision %s)'
                       % (there.get('revision') if there else 'none'), code='moved', outcome='refused')
        if not lost or attempt == 2:
            raise Stop(UNAVAILABLE if lost else FAILED, 'the import was not made: %s' % words, code='not-made', outcome='not-made')
        result.note('resent', 'the import was not made: sent once more')


def send_preview(client, prefab_id, picture, revision, before, result):
    """The preview kept while the library's prefab is at `revision`, its preview still `before` and no drafts, sent at
    most twice, then read back byte for byte. No prefab document is written."""
    require = dict(revision=revision, picture=before, drafts='none')
    path = '/prefabs/%s/picture.png' % _q(prefab_id)
    digest = sha256(picture)
    for attempt in (1, 2):
        try:
            answer = client.put_bytes(path, picture, require=require)
        except EditorError as error:
            if error.conflict:
                code = _refusal_code(error)
                raise Stop(CONFLICT, 'the editor refused the preview: %s' % error.message,
                           code='preview-changed' if code == 'picture-choice' else code, outcome='refused')
            lost, words = error.unanswered, error.message
        else:
            _checked(answer, require, 'preview\'s upload')
            break
        result.warn('lost-answer' if lost else 'refused', 'the preview\'s upload %s: it is read back before it is sent again'
                    % ('had no answer' if lost else 'was refused (%s)' % words))
        try:
            kept = _sha_or_none(client, path)
        except EditorError as error:
            raise _unknown('preview\'s upload', error)
        if kept == digest:
            result.note('reconciled', 'the preview was kept')
            break
        if not lost or attempt == 2:
            raise Stop(UNAVAILABLE if lost else FAILED, 'the preview was not kept: %s' % words, code='not-made', outcome='not-made')
        result.note('resent', 'the preview was not kept: sent once more')
    try:
        kept = _sha_or_none(client, path)
    except EditorError as error:
        raise _unknown('preview\'s upload', error)
    if kept != digest:
        raise Stop(FAILED, 'the editor keeps another preview picture than the one sent', code='picture-hash')


def carry_out_prefab(ws, client, identity, transfer, start, revision, result):
    """A prefab's transfer from `start` ('import' or 'preview'): the prefab stored and read back, its verified revision
    recorded before the preview is sent, the preview sent and read back, the transfer closed. Cut short, what is known
    is said, and a transfer of which nothing was made is closed. Gives the revision."""
    name = transfer.record.get('name')
    result.data['transfer'] = transfer.operation
    try:
        if start == 'import':
            revision = send_import(client, transfer.doc('final'), transfer.record['target'], result)
            there = _read_prefab(client, transfer.id, 'import')
            if not transfer_decisions.same_prefab(there, transfer.doc('final')):
                raise Stop(FAILED, 'the editor\'s library holds the prefab, but not as it was sent', code='not-as-sent')
            transfer.mark(transfer_decisions.IMPORTED, revision)
            record_prefab(ws, client, identity, transfer.id, name, revision, None)
        picture = transfer.picture()
        if picture is not None:
            send_preview(client, transfer.id, picture, revision, transfer.record['target'].get('picture'), result)
    except Stop as stop:
        outcome = stop.data.get('outcome')
        stop.data['transfer'] = transfer.operation
        if not transfer.made_any and outcome in ('not-made', 'refused'):
            transfer.close(outcome)
            stop.data['outcome'] = 'not-made'
            raise Stop(stop.status, 'nothing was written: %s' % stop.message, next=stop.next, code=stop.code, **stop.data)
        stop.data.update(outcome='unknown' if outcome == 'unknown' else 'partial', phase=transfer.phase, revision=transfer.revision)
        held = ('the library holds the prefab at revision %s, without its preview' % transfer.revision if transfer.made_any
                else 'whether the import was made is not known')
        raise Stop(stop.status, 'the import of %s was cut short: %s. Nothing there is taken back, and the prefab is never sent '
                   'again to finish it (the transfer %s is kept). %s' % (transfer.id, held, transfer.operation, stop.message),
                   next=_prefab_recover_hint(transfer.id, client.base) + ' (it reads the library and says what is left; with '
                                                                         '--apply it sends the preview alone)',
                   code='unknown-outcome' if outcome == 'unknown' else 'partial', **stop.data)
    record_prefab(ws, client, identity, transfer.id, name, revision, transfer.picture_sha)
    transfer.close('made', revision=revision)
    return revision


def observe_prefab(client, transfer):
    """What transfer_decisions.decide_prefab needs of the editor's library now, read only (`data`: the prefab)."""
    try:
        library = client.get('/prefabs.json').get('folder')
    except EditorError:
        return dict(store='none')
    out = dict(store='same' if _same(library, transfer.record.get('library')) else 'other')
    if out['store'] == 'other': return out
    try:
        doc = _read_prefab(client, transfer.id, 'recovery')
        out['prefab'] = doc
        if doc is None: return out
        out['drafts'] = _prefab_drafts(client, transfer.id)
        out['current'] = _sha_or_none(client, '/prefabs/%s/picture.png' % _q(transfer.id))
    except (EditorError, Stop):
        out['prefab'] = 'unreadable'
    return out


@answering('prefab recover')
def run_prefab_recover(args, result):
    ws = workspace.current(args)
    prefab_id = args.prefab if ID.fullmatch(args.prefab) else workspace_prefab(ws, args.prefab)[0]['id']
    transfer = Transfer.pending(prefab_home(ws, prefab_id), 'prefab %s' % prefab_id)
    result.target = prefab_id
    if transfer is None:
        result.summary = 'No import of the prefab %s is under way: nothing to recover.' % prefab_id
        return result
    result.data.update(transfer=transfer.operation, id=prefab_id, phase=transfer.phase, revision=transfer.revision,
                       editor=transfer.editor.get('url'))
    client, identity = connect(ws, args.editor, result, writes=args.apply)
    observed = observe_prefab(client, transfer)
    decision = transfer_decisions.decide_prefab(transfer.view(), observed)
    result.data['decision'] = decision.as_dict()
    result.note(decision.code, decision.message)
    review = _prefab_hint(prefab_id, client.base, '--replace' if isinstance(observed.get('prefab'), dict) else '')
    if decision.action == 'stop':
        if isinstance(observed.get('prefab'), dict):
            kept = transfer.keep('editor-%s.json' % observed['prefab'].get('revision'), _canonical(observed['prefab']))
            result.keep(kept, 'the library\'s prefab as it is now (the user\'s)')
        result.keep(transfer.path('final.json'), 'the prefab the import sent')
        nexts = {'draft': 'ask the user to save or discard their unsaved changes in the editor, then %s'
                          % _prefab_recover_hint(prefab_id, client.base),
                 'other-editor': 'give the editor the import was made to: %s' % _prefab_recover_hint(prefab_id, transfer.editor.get('url'))}
        raise Stop(decision.status, decision.message + '. Nothing was written.', code=decision.code, outcome='stopped',
                   next=nexts.get(decision.code, '%s (a new review: the library\'s prefab stays as the user left it until '
                                  'they say otherwise)' % review.strip()))
    words = {'resume': 'send the preview alone (the prefab is not sent again) on revision %s' % decision.revision,
             'finalize': 'record the library\'s prefab as imported: nothing is sent',
             'not-made': 'close the import as not made: nothing is sent'}[decision.action]
    if not args.apply:
        result.summary = 'Would %s. Nothing was written.' % words
        result.next = 'mapmaker prefab recover %s %s --apply' % (prefab_id, editor_arg(client.base))
        return result
    if decision.action == 'not-made':
        transfer.close('not-made')
        result.summary = 'The import was not made, and nothing of it is in the editor\'s library; it is closed. Nothing was written.'
        result.next = review.strip() + ' (a new review)'
        return result
    if decision.action == 'finalize':
        record_prefab(ws, client, identity, prefab_id, transfer.record.get('name'), decision.revision, transfer.picture_sha)
        transfer.close('made', revision=decision.revision)
        revision = decision.revision
    else:
        revision = carry_out_prefab(ws, client, identity, transfer, 'preview', decision.revision, result)
    result.revision = revision
    result.summary = ('The import is finished: the editor\'s library holds the prefab at revision %s with its preview, read '
                      'back as it was to be. No prefab was sent again.' % revision)
    return result


# ---- patches --------------------------------------------------------------------------------------------------------

def run_patch(args, result, make):
    """A patch: `make(document)` gives an Outcome (patch_ops); the candidate is saved on the workspace's server with
    the copy's own revision, the copy before it kept in a new run with the diff. Gives the Outcome."""
    ws = workspace.current(args)
    folder = map_of(ws, args.key)
    record = folder.record()
    map_ownership.require_no_draft(ws, record['id'], args.key)
    work = Copy(ws, record['id'])
    if work.document.get('schemaVersion') != SCHEMA_VERSION:
        raise Stop(UNAVAILABLE, 'the working copy is of schema %s: the page saves it anew first' % work.document.get('schemaVersion'),
                   code='older-schema', next='mapmaker upgrade %s' % args.key)
    try:
        outcome = make(work.document)
    except patch_ops.PatchError as error:
        raise Stop(USAGE if error.code == 'usage' else FAILED, str(error), code=error.code)
    for line in outcome.done: result.note('done', line)
    for line in outcome.warnings: result.warn('check', line)
    for line in outcome.left: result.warn('left', line)
    found = patch_ops.diff(work.document, outcome.doc)
    result.data.update(diff=found, left=outcome.left)
    if not found['changes']:
        result.summary = result.summary or 'Nothing to change: the working copy is as asked already.'
        return outcome
    run = folder.new_run()
    run.record.update(command=result.command, before=dict(revision=work.document.get('revision'), sha256=work.sha256))
    run.save()
    atomic_files.write_bytes(run.path('before.json'), work.data)
    result.run = run.name
    result.keep(run.path('before.json'), 'the copy before')
    intended = _content(outcome.doc)
    if work.document.get('created'):
        # (sent, the server keeps it: a save without it would date the project's making from this save)
        intended['created'] = work.document['created']
    with workspace_server.session(ws) as client:
        if outcome.picture:
            data = _published_picture(folder, outcome.picture)
            if data is None:
                raise Stop(UNAVAILABLE, 'the picture chosen by hand (%s) is not kept in maps/%s/published' % (outcome.picture[:12], args.key),
                           code='picture-missing', next=fetch_hint(folder, bound_url(folder)))
            upload_picture(client, record['id'], data, result)
        save_reconciled(client, record['id'], intended, work.document['revision'], result)
    after = Copy(ws, record['id'])
    if not patch_ops.same_content(intended, after.document):
        raise Stop(FAILED, 'the workspace\'s server saved the candidate otherwise: %s' % patch_ops.summary(patch_ops.diff(intended, after.document)),
                   code='not-as-sent')
    run.keep_project(after.document, after.data)
    run.keep_json('diff.json', found)
    report_diff(result, found)
    result.revision = after.document.get('revision')
    result.summary = 'A candidate saved in the workspace (revision %s): %s.' % (after.document.get('revision'), patch_ops.summary(found))
    result.keep(run.path('project.json'), 'the candidate')
    result.next = ('review it (mapmaker diff %s@baseline %s), check it, then mapmaker put %s %s'
                   % (args.key, args.key, args.key, editor_arg(bound_url(folder)))
                   if baseline_of(folder) else 'review it (mapmaker diff %s@run:%s:before %s) and check it' % (args.key, run.name, args.key))
    return outcome


def _published_picture(folder, digest):
    """The bytes of a picture kept with a baseline (the newest or one before) that has that SHA-256, or None."""
    for path in sorted(folder.published.glob('picture*.png')):
        data = path.read_bytes()
        if sha256(data) == digest: return data
    return None


@answering('patch pair-cover')
def run_pair_cover(args, result):
    run_patch(args, result, lambda d: patch_ops.pair_cover(d, args.block, args.pieces))


@answering('patch faces')
def run_faces(args, result):
    run_patch(args, result, lambda d: patch_ops.faces(d, args.walls, args.look, args.a, args.b))


@answering('patch move')
def run_move(args, result):
    moves = {}
    for spec in args.moves:
        name, eq, delta = spec.partition('=')
        if not eq or not name:
            raise Stop(USAGE, 'a move is <piece>=<dx>,<dy>,<dz>: %r' % spec)
        try:
            moves[name] = patch_ops.parse_delta(delta)
        except patch_ops.PatchError as error:
            raise Stop(USAGE, str(error))
    run_patch(args, result, lambda d: patch_ops.move(d, moves))


@answering('patch delete-base')
def run_delete_base(args, result):
    run_patch(args, result, lambda d: patch_ops.delete_base(d, args.actors))


@answering('patch merge-buildings')
def run_merge_buildings(args, result):
    run_patch(args, result, lambda d: patch_ops.merge_buildings(d, args.keep, args.fold, args.name))


def grid_origin(ws, document, given):
    """The tile grid's origin: the one given (x,y[,z]), else the export's of the copy's base map in the workspace's
    cache (`tileGrid.origin`, the corner the editor places by)."""
    if given:
        try:
            values = [float(v) for v in given.split(',')]
        except ValueError:
            values = []
        if len(values) not in (2, 3):
            raise Stop(USAGE, 'an origin is x,y or x,y,z in units: %r' % given)
        return values
    import compiler
    try:
        _, scene = compiler.find_export(ws.cache, document)
    except compiler.ExportMissing as error:
        raise Stop(UNAVAILABLE, 'the base map\'s export is not in the workspace\'s cache (%s)' % str(error).split(': prepare')[0],
                   code='no-export', next='prepare the map on the workspace\'s server, or give the grid\'s corner with --origin x,y')
    origin = (scene.get('tileGrid') or {}).get('origin')
    if not (isinstance(origin, list) and len(origin) >= 3):
        raise Stop(UNAVAILABLE, 'the base map\'s export names no tile grid', code='no-grid', next='give --origin x,y')
    return [float(v) for v in origin[:3]]


@answering('patch to-grid')
def run_to_grid(args, result):
    ws = workspace.current(args)

    def make(document):
        origin = grid_origin(ws, document, args.origin)
        result.note('grid', 'the grid\'s corner: (%s)' % ', '.join('%g' % v for v in origin))
        return patch_ops.to_grid(document, args.pieces, origin, step=args.step, offset=args.offset, z_step=args.z_step,
                                 yaw_step=args.yaw_step)
    run_patch(args, result, make)


@answering('patch carry-edits')
def run_carry_edits(args, result):
    ws = workspace.current(args)
    folder = map_of(ws, args.key)
    record = folder.record()
    current = baseline_of(folder)
    based = (record.get('copy') or {}).get('base')
    if args.base:
        base_label, base = load_side(ws, args.base)
    elif current is not None and based is not None and copy_behind(record, current):
        digest = record['copy'].get('baseSha256')
        found = baseline_of(folder, digest or based)
        if found is not None and digest and base_hash(found) != digest:
            raise Stop(CONFLICT, 'The saved baseline differs from the one this copy was based on.', code='base-changed')
        if found is None:
            raise Stop(UNAVAILABLE, 'maps/%s keeps no baseline of revision %s, the one the copy derives from' % (args.key, based),
                       code='no-baseline', next='give the document the copy was made from with --base')
        base_label, base = '%s@baseline:%s' % (args.key, based), found[0]
    else:
        result.summary = ('The working copy derives from the newest baseline already: no edit to carry.' if current is not None else
                          'maps/%s has no baseline: say what to carry with --base and --edited.' % args.key)
        return result
    if args.edited:
        edited_label, edited = load_side(ws, args.edited)
    elif current is not None:
        edited_label, edited = '%s@baseline' % args.key, current[0]
    else:
        raise Stop(USAGE, 'say whose edits to carry with --edited <side>')
    result.data.update(base=base_label, edited=edited_label)
    outcome = run_patch(args, result, lambda d: patch_ops.carry_edits(base, edited, d))
    newest = current is not None and edited == current[0]
    if newest and (not outcome.left or args.resolved):
        folder.write_record(copy=dict(folder.record().get('copy') or {}, base=current[0].get('revision'), baseSha256=base_hash(current), at=now()))
        result.note('based', 'the working copy now derives from revision %s, the newest baseline' % current[0].get('revision'))
    elif newest:
        result.next = ('settle what was left in the working copy, then mapmaker patch carry-edits %s again (with --resolved when the '
                       'copy keeps its own on purpose)' % args.key)
    return result


# ---- the commands ---------------------------------------------------------------------------------------------------

def editor_option(parser):
    parser.add_argument('--editor', nargs='?', const=MAIN, required=True, metavar='<url>',
                        help='the user\'s editor, on this computer (alone: %s, the editor the user keeps open)' % MAIN)


def add_commands(commands):
    p = commands.leaf('fetch', run_fetch, 'Take a project from the user\'s editor as a baseline and a working copy', description=(
        'Read a project from the user\'s editor (only reading there): the whole saved document, its map picture by the hash '
        'the document names, and whether the editor keeps an unsaved draft of it. It is kept as maps/<key>/published '
        '(the baseline a later put is checked against) and put into the workspace as the working copy. Fetched again after '
        'the user saved in the editor, the older baseline is kept under its revision, and a working copy changed here is '
        'kept: patch carry-edits then brings the user\'s edits onto it. A project is named by its id or its exact name '
        '(mapmaker projects lists them); a map of the workspace is fetched again with --from-key <key>, which takes the '
        'project id and the editor the map is tied to and never looks a project up by name. The answer lists what the saved '
        'project needs of the maps it is made of (its base map, and every map its pieces come from, by the hashes the '
        'prefabs it pasted name in the user\'s library), each matched by its SHA-256 against this workspace: present, '
        'missing (with the step that makes it), changed (another file: a changed base map or donor) or unavailable.'))
    which = p.add_mutually_exclusive_group()
    which.add_argument('project', nargs='?', help='the project\'s id, or its name exactly as the editor\'s project list shows it')
    which.add_argument('--from-key', metavar='<key>', help='a map of this workspace: its own project, from the editor it was '
                                                           'fetched from or published to (into its own folder)')
    editor_option(p)
    p.add_argument('--key', metavar='<key>', help='the map folder to keep a project named by id or name in (default: the one '
                                                  'holding it, else one made of its name, said when that one is taken)')

    p = commands.leaf('projects', run_projects, 'List the user\'s editor\'s projects by id (read only)', description=(
        'List every project of the user\'s editor (only reading there): its id, its exact name, the base map it is made '
        'on, its saved revision, whether a page keeps unsaved changes of it, how many projects share its name, and the key '
        'of the map of this workspace tied to it. A file the editor lists but can\'t read is said apart, by its file name.'))
    editor_option(p)
    p.add_argument('--filter', help='part of a project name, relative path or id. Use project-folder to organise files.')

    p = commands.leaf('project-folder', run_project_folder, 'Preview or apply changes to project folders on disk',
                      description='List paths and IDs with projects --editor. Create a top-level folder, rename a folder '
                      'in place, move project IDs to an existing folder or remove a folder by moving its projects to '
                      'the root. Use relative paths with /. Changes require permission and --apply.')
    p.add_argument('operation', choices=['create', 'rename', 'move', 'remove'])
    p.add_argument('items', nargs='+', help='one folder name or relative path, or one or more project IDs for move')
    p.add_argument('--to', help='new leaf name for rename, destination folder for move (. for the root)')
    editor_option(p)
    p.add_argument('--apply', action='store_true', help='make this change on disk with the user’s permission')

    p = commands.leaf('diff', run_diff, 'Compare two project documents whole', description=(
        'Say every difference between two project documents: added pieces, overrides, groups, buildings, lights, effects '
        'and sounds, landing zones, spawns, missions, the map settings field by field, the picture, and any other key. What '
        'only the server writes as it saves (revision, savedAt, created) is said apart. A side is a file, <key> (the '
        'working copy as saved now), <key>@baseline, <key>@baseline:<revision>, <key>@run:<run> or <key>@run:<run>:before. '
        'It always ends with 0 when both sides can be read.'))
    p.add_argument('old', help='the side before')
    p.add_argument('new', help='the side after')

    p = commands.leaf('upgrade', run_upgrade, 'Save an older workspace project in the current schema', description=(
        'Let the editor\'s page, headless on the workspace\'s own server, open the working copy and save it, so a project '
        'of an older schema is written in the one the editor writes now. Its changes are listed apart, and the copy before '
        'and after are kept in a new run. A generator-owned starter is migrated separately through the same page. '
        'The schema number is never changed by hand.'))
    p.add_argument('key', help='the map folder')

    p = commands.leaf('publish', run_publish, 'Make the working copy a new project in the user\'s editor', description=(
        'Make the working copy a new project in the user\'s editor. Without --apply it only checks and says what it would '
        'do: the id, the name, the map name the editor would build it as, and the picture. The editor\'s map name must be the '
        'working copy\'s, or one taken on purpose with --output; the id must be absent there. The picture is sent after the '
        'first save and checked by its hash, and the result is read back and kept as the baseline.'))
    p.add_argument('key', help='the map folder')
    editor_option(p)
    p.add_argument('--proposal', help='reference from this exact preview (data.proposal), required with --apply')
    p.add_argument('--apply', action='store_true', help='write it (without: only say what would be done)')
    p.add_argument('--name', metavar='<name>', help='publish it under this name (checked again in the editor)')
    p.add_argument('--output', metavar='<map name>', help='take the map name the editor gives, when it is not the copy\'s')

    p = commands.leaf('put', run_put, 'Update the user\'s project from the working copy', description=(
        'Update a project in the user\'s editor from the working copy, on the revision it was fetched at. Without --apply '
        'it only says what it would send: the id, the name, the baseline\'s revision, every change and the picture. The '
        'editor\'s project must still be the baseline, whole, with no unsaved draft; a save made there since stops it (no '
        'force). The id, creation time and map name stay the editor\'s, and so does its picture unless --picture. No build '
        'is started.'))
    p.add_argument('key', help='the map folder')
    editor_option(p)
    p.add_argument('--proposal', help='reference from this exact preview (data.proposal), required with --apply')
    p.add_argument('--apply', action='store_true', help='write it (without: only say what would be sent)')
    p.add_argument('--picture', action='store_true', help='send the working copy\'s map picture in place of the editor\'s')

    p = commands.leaf('recover', run_recover, 'Finish or settle a publish or put that may have been cut short', description=(
        'A publish or put keeps what it sends in maps/<key>/published before its first request, and the last step it read '
        'back as made. When one was cut short (an answer lost, a refusal, the outcome unknown), recover reads the editor '
        'and says what it holds: nothing of the transfer (it is sent again, with the same id), exactly what the transfer '
        'made so far (the rest is sent on that very revision: a first save\'s picture is set on that save alone), exactly '
        'what it was to make (taken as the baseline, nothing sent), or anything else (another save, an unsaved draft, '
        'another picture chosen, the project gone), where it stops with the difference and sends nothing. Without --apply '
        'it only says so. Each write is made only while the editor finds the project as it was read.'))
    p.add_argument('key', help='the map folder')
    editor_option(p)
    p.add_argument('--apply', action='store_true', help='send what is missing, or take the editor\'s project as the baseline')
    p.add_argument('--abandon', action='store_true', help='end the transfer without sending anything (its record is kept)')

    commands.group('prefab', 'Prefabs')
    p = commands.leaf('import', run_prefab_import, 'Send a prefab of the workspace\'s library to the user\'s (from this workspace '
                      'to the user\'s editor)', group='prefab',
                      description=('Put a prefab of the workspace\'s library into the user\'s editor\'s library, and its preview '
                                   'picture after it: the workspace to the editor (prefab fetch goes the other way, prefab list '
                                   '--editor only reads). Without --apply it only says what it would do, and names that proposal '
                                   '(what is sent, and the library\'s prefab of that id: its revision, its preview, its unsaved '
                                   'drafts, the other prefabs of its name) by a reference. --apply writes only with that '
                                   'reference, and only while the library is still as reviewed; the editor checks the same as '
                                   'it stores it. A prefab of that id there is replaced only with --replace. An import cut '
                                   'short is finished by prefab recover, never by importing again.'))
    p.add_argument('prefab', help='the prefab\'s id, or its exact name, in the workspace\'s library')
    editor_option(p)
    p.add_argument('--proposal', help='reference from this exact preview (data.proposal), required with --apply')
    p.add_argument('--apply', action='store_true', help='write it (without: only say what would be done)')
    p.add_argument('--replace', action='store_true', help='replace the editor\'s prefab of the same id')
    p = commands.leaf('recover', run_prefab_recover, 'Finish or settle a prefab import that may have been cut short',
                      group='prefab', description=(
                          'An import keeps what it sends in the workspace before its first request. When one was cut short, '
                          'this reads the user\'s library and says what is left: the preview picture alone, sent on the very '
                          'revision the import made (the prefab itself is never sent again), nothing (taken as made), or, when '
                          'the library\'s prefab was saved, deleted, drafted or given another preview since, a stop that asks '
                          'for a new review. Without --apply it only says so.'))
    p.add_argument('prefab', help='the prefab\'s id, or its exact name, in the workspace\'s library')
    editor_option(p)
    p.add_argument('--apply', action='store_true', help='send what is missing, or record what is there')

    commands.group('patch', 'Reviewable changes of a working copy, saved in the workspace only')
    words = ' The candidate is saved on the workspace\'s own server with the copy\'s revision; the copy before it and the diff are kept in a new run. Nothing reaches the user\'s editor.'
    p = commands.leaf('pair-cover', run_pair_cover, 'Make a cover block break together with the pieces it stands for',
                      group='patch', description='Make a cover block and the breakable piece or pieces it gives cover for a group '
                      'of their own that breaks together, so the block goes when they break. Each leaves the group it was in.' + words)
    p.add_argument('key', help='the map folder')
    p.add_argument('block', help='the cover block (its added name, or the last part of it)')
    p.add_argument('pieces', nargs='+', help='the breakable pieces: added names, or base:<actor> for the map\'s own')
    p = commands.leaf('faces', run_faces, 'Set what each face of made walls shows', group='patch',
                      description='Set which side of its own look each face of made walls shows (A or B). Name the walls, or '
                      'pick every made wall whose look\'s mesh holds a text.' + words)
    p.add_argument('key', help='the map folder')
    p.add_argument('walls', nargs='*', help='the made walls (added names)')
    p.add_argument('--look', metavar='<text>', help='every made wall whose look\'s mesh holds this text')
    p.add_argument('--a', choices=('A', 'B'), help='what face A shows')
    p.add_argument('--b', choices=('A', 'B'), help='what face B shows')
    p = commands.leaf('move', run_move, 'Move added pieces by exact amounts', group='patch',
                      description='Move added pieces by the amounts given, in units, kept exactly (never put on a tile or a '
                      'step: to-grid does that on purpose). The parts of one copied assembly move together.' + words)
    p.add_argument('key', help='the map folder')
    p.add_argument('moves', nargs='+', metavar='<piece>=<dx>,<dy>,<dz>', help='a piece and how far it moves')
    p = commands.leaf('delete-base', run_delete_base, 'Delete pieces, effects or sounds of the base map', group='patch',
                      description='Delete pieces, effects, sounds or lights of the base map by their actor\'s name, as the '
                      'editor deletes them; they leave their groups.' + words)
    p.add_argument('key', help='the map folder')
    p.add_argument('actors', nargs='+', help='the actors (Emitter_77, or their whole path)')
    p = commands.leaf('merge-buildings', run_merge_buildings, 'Make two of the project\'s buildings one', group='patch',
                      description='Make two of the project\'s own buildings one: each floor of the kept one takes the boxes of '
                      'the same floor of the other, and a group naming the other names the kept one.' + words)
    p.add_argument('key', help='the map folder')
    p.add_argument('keep', help='the building kept (its name or id)')
    p.add_argument('fold', help='the building folded into it')
    p.add_argument('--name', metavar='<name>', help='the merged building\'s name')
    p = commands.leaf('to-grid', run_to_grid, 'Put named pieces on the tile grid, on purpose', group='patch',
                      description='Move named added pieces so their places stand on the tile grid (or a step of it), each move '
                      'said. The grid is the base map\'s, from its export in the workspace\'s cache, or --origin.' + words)
    p.add_argument('key', help='the map folder')
    p.add_argument('pieces', nargs='+', help='the pieces (added names)')
    p.add_argument('--step', type=float, default=96.0, metavar='<units>', help='the step across (default 96, a tile)')
    p.add_argument('--offset', type=float, default=0.0, metavar='<units>', help='from the grid\'s corner (48: a tile\'s middle)')
    p.add_argument('--origin', metavar='<x,y[,z]>', help='the grid\'s corner, when the map\'s export is not in the cache')
    p.add_argument('--z-step', type=float, metavar='<units>', help='also put heights on this step (64: a level)')
    p.add_argument('--yaw-step', type=float, metavar='<degrees>', help='also turn to a whole number of this step (90: a quarter turn)')
    p = commands.leaf('carry-edits', run_carry_edits, 'Carry the user\'s edits onto the working copy', group='patch',
                      description='Make again on the working copy the edits the user saved in the editor since the copy\'s '
                      'baseline (by default: from the baseline the copy derives from to the newest one fetched), so a copy '
                      'made or regenerated here keeps them. Pieces are matched by id, else by source and place. An edit the '
                      'copy has otherwise is left and said.' + words)
    p.add_argument('key', help='the map folder')
    p.add_argument('--base', metavar='<side>', help='the document the edits start from (a diff side)')
    p.add_argument('--edited', metavar='<side>', help='the document with the edits (a diff side)')
    p.add_argument('--resolved', action='store_true', help='take what was left as settled: the copy then derives from the newest baseline')
