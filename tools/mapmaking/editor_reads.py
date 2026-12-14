"""What the map maker reads of the user's editor beside its projects (project_patch.py's): its prefab library, listed
and copied into the workspace, and what a project or prefab taken from it needs of the maps it is made of, matched
against the workspace's own stores.

    mapmaker prefab list --editor [<url>]             the user's prefab library, read only
    mapmaker prefab fetch <prefab> --editor [<url>]   one of its prefabs copied into the workspace's library
    mapmaker fetch ...                                its answer lists the saved project's needs (needs_after_fetch):
                                                      its base map and every map its pieces come from, the hashes the
                                                      prefabs it pasted name read from the user's library

Every request these send to the user's editor is a read (GET): its prefab list, a prefab, its preview, whether a page
keeps unsaved changes of it. What they write is the workspace's own: a fetched prefab goes into the workspace's prefab
library exactly as the editor sends it (its id, name, revision and schema as the user's), its preview beside it, and a
record of where it came from:

    .mapmaker/fetched-prefabs/<id>/
      baseline.json     the prefab exactly as the editor sent it
      preview.png       its preview picture, when the library keeps one
      record.json       {id, name, revision, schemaVersion, sha256 (of baseline.json), preview (its SHA-256 or None),
                         drafts, editor {url, name, version, game, projects}, library (the editor's prefab folder),
                         file (the workspace's file of it), at}
      baseline-<revision>.json, record-<revision>.json, preview-<revision>.png    an earlier fetch's

A fetch never writes over anything of the workspace's: a prefab of that id there that is not an unchanged earlier
fetch of it, or another prefab of its name (in any case: a paste by name could take either), stops it with nothing
written; an earlier fetch the user has saved again since stops it too, and the old copy is taken out by `prefab
delete` first. A prefab is copied whole and read twice: a save made while it was read stops the fetch.

What a document needs (project_needs.py decides): its base map and the maps its pieces come from, each matched by its
SHA-256 against the workspace: the base map's export in its cache, a donor in its piece library, the game install's
file or the workspace's imported map that a step can prepare it from.
"""
import collections
import json

import paths
paths.use('viewer', 'editor')
import atomic_files  # noqa: E402
import catalogue  # noqa: E402
import maplist  # noqa: E402
import map_sources  # noqa: E402
import prefabs as prefab_store  # noqa: E402
from projects import ID, ProjectError, file_stem, hide  # noqa: E402
import settings as editor_settings  # noqa: E402

from command_results import CONFLICT, FAILED, UNAVAILABLE, USAGE, Stop
from editor_client import EditorError
from map_runs import now, read_json, sha256, write_json
import project_needs
from project_patch import _editor_record, _prefab_drafts, _q, answering, connect, editor_arg, editor_option
import workspace

FETCHED = 'fetched-prefabs'         # under the workspace's .mapmaker


# ---- what the workspace holds of a map -------------------------------------------------------------------------------

def observe(ws, rows, client=None):
    """What the workspace (and the game it reads) holds of each requirement's package: {package folded: seen}, as
    project_needs.py's notes say. `client`: the user's editor, asked of a package the game lacks (imported_there)."""
    game, _ = editor_settings.game_install(ws.settings())
    digests = catalogue.PackageDigests(ws.cache)
    try:
        maps = catalogue.load_catalogue(ws.cache, allow_empty=True)['maps']
    except (OSError, ValueError):
        maps = {}
    index = _library_index(ws)
    out = {}
    for row in rows:
        package, seen = row['package'], {}
        path = maplist.package_of(game, package) if game is not None else None
        seen['game'] = _digest(digests, path)
        if path is None:
            entry = map_sources.library_entry(ws.imported, package)
            seen['local'] = _digest(digests, entry['package']) if entry else None
            seen['editor'] = imported_there(client, package) if client is not None else None
        if row['role'] == 'base':
            entry = next((e for name, e in maps.items() if name.casefold() == package.casefold()), None)
            seen['exports'] = sorted(d for d in ((entry or {}).get('candidates') or {}) if d)
            seen['usable'] = [row['want']] if row['want'] and _usable(ws, package, row['want']) else []
        else:
            seen['library'] = 'none' if index is None else index.get(package.casefold())
        out[package.casefold()] = seen
    digests.save()
    return out


def _digest(digests, path):
    try:
        return digests.digest(path)[0] if path is not None else None
    except OSError:
        return None


def _library_index(ws):
    """{donor folded: the SHA-256 it was read at} of the workspace's piece library, or None when it was never read."""
    import library
    try:
        index = library.load_index(ws.cache)
    except (OSError, ValueError):
        return None
    if index is None: return None
    return {d['package'].casefold(): d.get('sha256') for d in index.get('donors') or [] if isinstance(d, dict) and d.get('package')}


def _usable(ws, package, digest):
    """Whether the workspace's cache has an export of that file of the map that the Build takes."""
    import compiler
    try:
        compiler.find_export(ws.cache, dict(source=dict(map=package, sha256=digest)))
        return True
    except (compiler.ExportMissing, OSError, ValueError):
        return False


def imported_there(client, package):
    """What the user's editor says of an imported map of that name: None here (an editor that serves imported maps is
    asked from the next step on)."""
    return None


def needs(ws, client, document, url, prefabs=()):
    """The judged requirements of a document (project_needs.requirements and judge) against the workspace."""
    rows = project_needs.requirements(document, prefabs)
    seen = observe(ws, rows, client)
    return [project_needs.judge(row, seen[row['package'].casefold()], editor_arg(url)) for row in rows]


def pasted_prefabs(client, document, result):
    """The documents of the prefabs the project's groups name as pasted (their `prefab` label), as the user's library
    holds them now; one it no longer has is said, the project's pieces of it then matched by their maps alone."""
    out, seen = [], set()
    for group in document.get('groups') or []:
        label = group.get('prefab') if isinstance(group, dict) else None
        if not isinstance(label, dict) or not isinstance(label.get('id'), str) or label['id'] in seen or not ID.fullmatch(label['id']):
            continue
        seen.add(label['id'])
        try:
            out.append(client.get('/prefabs/%s/prefab.json' % _q(label['id'])))
        except EditorError as error:
            if not error.missing: raise
            result.note('prefab-gone', 'the user\'s library no longer has the prefab %r (%s) the project pasted: the project\'s '
                        'pieces of it are matched by their maps alone' % (label.get('name'), label['id']))
    return out


def needs_after_fetch(ws, client, document, result):
    """A fetch's answer given what the saved project needs (data.needs, a finding each, the summary's last words).
    Gives the next steps that make what is missing, in order. What could not be worked out is said, and none of it
    is taken as there."""
    try:
        judged = needs(ws, client, document, client.base, pasted_prefabs(client, document, result))
    except (EditorError, OSError, ValueError) as error:
        result.data['needs'] = None
        result.warn('needs-unknown', 'what the project needs of the maps it is made of could not be worked out (%s): none '
                    'of it is taken as present here' % getattr(error, 'message', error))
        return []
    words, nexts = report_needs(result, judged, 'The project')
    result.summary = ('%s %s' % (result.summary or '', words)).strip()
    return nexts


def report_needs(result, judged, what):
    """The judged needs said in the answer (data.needs, a finding each) and in the summary's words: gives the words,
    and the next steps that make what is missing, in order."""
    result.data['needs'] = judged
    counts = project_needs.summary(judged)
    for row in judged:
        line = '%s %s: %s' % (row['role'], row['package'], row['why'])
        if row['state'] == project_needs.PRESENT:
            result.note('need-present', line, row['package'])
        else:
            result.warn('need-%s' % row['state'], '%s%s. Until then it can\'t run: %s' % (
                line, '. Next: %s' % row['next'] if row['next'] else '', row['blocked']), row['package'])
    nexts = list(dict.fromkeys(r['next'] for r in judged if r['next']))
    if not judged:
        return '%s needs no map of the game.' % what, nexts
    words = ', '.join('%d %s' % (n, state) for state, n in counts.items() if n)
    return '%s needs %d map(s): %s.' % (what, len(judged), words), nexts


# ---- the user's prefab library -------------------------------------------------------------------------------------------

def library_listing(client):
    """The user's prefab library: (its folder, the prefabs it reads, the entries it lists but can't read)."""
    listing = client.get('/prefabs.json')
    entries = listing.get('prefabs') or []
    return listing.get('folder'), [p for p in entries if not p.get('error')], [p for p in entries if p.get('error')]


def fetched_record(ws, prefab_id):
    path = ws.state / FETCHED / prefab_id / 'record.json'
    try:
        return read_json(path) if path.is_file() else None
    except (OSError, ValueError):
        return None


def local_files(ws, prefab_id):
    """The files of the workspace's prefab library that hold the id, whatever else they hold (a copy, or one of a schema
    this editor can't read)."""
    out = []
    for path in sorted(ws.prefabs.glob('*.json')) if ws.prefabs.is_dir() else []:
        try:
            if json.loads(path.read_text(encoding='utf-8')).get('id') == prefab_id: out.append(path)
        except (OSError, ValueError, AttributeError):
            continue
    return out


def _here(ws, prefab_id):
    """What the workspace's library holds of a prefab of the user's: 'fetched (revision r)', 'another of its id', or
    None."""
    files = local_files(ws, prefab_id)
    if not files: return None
    record = fetched_record(ws, prefab_id)
    if record and len(files) == 1 and sha256(files[0].read_bytes()) == record.get('sha256'):
        return 'fetched at revision %s' % record.get('revision')
    return 'a prefab of its id, not an unchanged fetch of it'


@answering('prefab list')
def run_editor_prefab_list(args, result):
    ws = workspace.current(args)
    client, _ = connect(ws, args.editor, result)
    folder, readable, unreadable = library_listing(client)
    names = collections.Counter(str(p.get('name')).casefold() for p in readable)
    rows = []
    for p in readable:
        rows.append(dict(id=p['id'], name=p.get('name'), revision=p.get('revision'), savedAt=p.get('savedAt'),
                         tiles=p.get('tiles'), pieces=p.get('pieces'), lights=p.get('lights'), buildings=p.get('buildings'),
                         maps=p.get('maps'), preview=bool(p.get('picture')), drafts=_prefab_drafts(client, p['id']),
                         sameName=names[str(p.get('name')).casefold()], here=_here(ws, p['id'])))
    for row in rows:
        result.note('prefab', '%s  %r  revision %s, %s tiles%s%s%s' % (
            row['id'], row['name'], row['revision'], ' x '.join(str(t) for t in row['tiles'] or ['?', '?']),
            ', unsaved changes kept' if row['drafts'] else '',
            ', %d prefabs of this name (any case)' % row['sameName'] if row['sameName'] > 1 else '',
            ', in this workspace: %s' % row['here'] if row['here'] else ''))
    # (a file the editor lists but can't read names its file, never a prefab: said apart)
    gone = [dict(file=p.get('file'), error=p.get('error')) for p in unreadable]
    for entry in gone:
        result.warn('unreadable', 'the editor can\'t read %s: %s' % (entry['file'], entry['error']))
    result.data.update(editor=client.base, library=folder, prefabs=rows, unreadable=gone)
    result.summary = 'The user\'s prefab library at %s has %d prefab%s%s. Nothing was written or copied.' % (
        client.base, len(rows), '' if len(rows) == 1 else 's',
        ', and %d file%s it can\'t read' % (len(gone), '' if len(gone) == 1 else 's') if gone else '')
    result.next = ('mapmaker prefab fetch <id> %s copies one into this workspace\'s library (mapmaker prefab list, without '
                   '--editor, lists the workspace\'s own)' % editor_arg(client.base))
    return result


def find_prefab(client, readable, unreadable, wanted):
    """The user's prefab `wanted` names: its id, or a name exactly as the library lists it that one prefab has."""
    if ID.fullmatch(wanted):
        return wanted
    hits = [p for p in readable if p.get('name') == wanted]
    listed = 'mapmaker prefab list %s lists them by id' % editor_arg(client.base)
    if len(hits) > 1:
        raise Stop(USAGE, '%d prefabs of the user\'s library are named %r: give the id of one (%s)' % (
            len(hits), wanted, ', '.join(p['id'] for p in hits)), code='ambiguous', next=listed)
    if not hits:
        raise Stop(UNAVAILABLE, 'the user\'s prefab library has no prefab named %r (names are matched exactly%s)' % (
            wanted, '; %d of its files can\'t be read' % len(unreadable) if unreadable else ''), code='no-prefab', next=listed)
    return hits[0]['id']


def read_prefab(client, prefab_id, unreadable):
    """(the bytes the editor sent, the document) of the user's prefab; a Stop when it has none of that id."""
    try:
        data, _ = client.request('GET', '/prefabs/%s/prefab.json' % _q(prefab_id))
    except EditorError as error:
        if not error.missing: raise
        raise Stop(UNAVAILABLE, 'the user\'s prefab library has no prefab %s%s' % (
            prefab_id, ' (%d of its files can\'t be read: one may be it)' % len(unreadable) if unreadable else ''),
            code='no-prefab', next='mapmaker prefab list %s lists them by id' % editor_arg(client.base))
    try:
        document = json.loads(data)
    except ValueError:
        raise Stop(FAILED, 'the editor sent something that is not a prefab for %s' % prefab_id, code='prefab-unreadable')
    if not isinstance(document, dict) or document.get('id') != prefab_id:
        raise Stop(FAILED, 'the editor sent another prefab than %s' % prefab_id, code='prefab-unreadable')
    return data, document


def read_preview(client, prefab_id):
    """The preview the user's library keeps of the prefab, or None."""
    try:
        return client.bytes('/prefabs/%s/picture.png' % _q(prefab_id))
    except EditorError as error:
        if error.missing: return None
        raise


def snapshot(client, prefab_id, unreadable):
    """The prefab, its preview and its drafts, read twice: (bytes, document, preview bytes or None, drafts). A save or a
    new preview between the two reads stops it: what is copied is one saved state."""
    data, document = read_prefab(client, prefab_id, unreadable)
    preview = read_preview(client, prefab_id)
    drafts = _prefab_drafts(client, prefab_id)
    again, _ = read_prefab(client, prefab_id, unreadable)
    if again != data or read_preview(client, prefab_id) != preview:
        raise Stop(CONFLICT, 'the user\'s prefab %s was saved or drawn again while it was read: nothing was copied' % prefab_id,
                   code='moved-while-read', next='mapmaker prefab fetch %s %s' % (prefab_id, editor_arg(client.base)))
    return data, document, preview, drafts


def checked(document, prefab_id):
    """The prefab held to the editor's own checks of a prefab read from elsewhere (prefabs.py): a schema this editor
    reads, and a valid document."""
    try:
        prefab_store.check_schema(document)
    except ProjectError as error:
        raise Stop(UNAVAILABLE, 'the user\'s prefab %s is of a schema this map maker does not read: %s' % (prefab_id, error.message),
                   code='newer-schema', next='install the editor\'s own version, then run mapmaker init on this workspace again')
    try:
        prefab_store.validate(document, prefab_id)
    except ProjectError as error:
        raise Stop(FAILED, 'the user\'s prefab %s can\'t be read as a prefab: %s' % (prefab_id, error.message), code='prefab-unreadable')


def clashes(ws, prefab_id, name, data, preview, url):
    """None when the prefab can be copied into the workspace's library; 'current' when the workspace holds an unchanged
    earlier fetch of exactly this; a Stop otherwise (nothing of the workspace's is ever written over)."""
    files = local_files(ws, prefab_id)
    record = fetched_record(ws, prefab_id)
    if files:
        unchanged = record is not None and len(files) == 1 and sha256(files[0].read_bytes()) == record.get('sha256')
        if not unchanged:
            raise Stop(CONFLICT, 'the workspace\'s prefab library has a prefab of this id (%s) that is not an unchanged fetch of '
                       'it (made here, or changed since): nothing was copied, and it is left as it is'
                       % ', '.join(p.name for p in files), code='id-taken',
                       next='compare them, or take the workspace\'s out with mapmaker prefab delete %s (its file is kept in '
                            'the library\'s deleted folder) and fetch again' % prefab_id)
        if record.get('sha256') == sha256(data) and record.get('preview') == (sha256(preview) if preview else None):
            return 'current'
        raise Stop(CONFLICT, 'the workspace holds an earlier fetch of this prefab (revision %s); the user\'s library holds it at '
                   'revision %s now: the copy here is never written over' % (record.get('revision'), json.loads(data).get('revision')),
                   code='fetched-before', next='mapmaker prefab delete %s takes the earlier copy out (kept in the library\'s '
                   'deleted folder), then mapmaker prefab fetch %s %s' % (prefab_id, prefab_id, editor_arg(url)))
    store = prefab_store.PrefabStore(ws.prefabs)
    same = [p for p in store.list() if not p.get('error') and str(p.get('name')).casefold() == str(name).casefold()]
    if same:
        raise Stop(CONFLICT, 'the workspace\'s prefab library has another prefab named %r (%s): a paste by name could take '
                   'either, so nothing was copied' % (same[0].get('name'), ', '.join(p['id'] for p in same)), code='name-taken',
                   next='mapmaker prefab delete %s takes the workspace\'s one out (its file is kept), then fetch again'
                        % same[0]['id'])
    return None


def _free_file(root, name):
    stem = file_stem(name)
    for n in range(1, 1000):
        target = root / ('%s%s.json' % (stem, ' (%d)' % n if n > 1 else ''))
        if not target.exists(): return target
    raise Stop(CONFLICT, 'no free file name for %r in the workspace\'s prefab library' % name)


def place_prefab(ws, prefab_id, name, data, preview):
    """The prefab's bytes put in the workspace's library as a file of its own, its preview kept where the store keeps
    it, then read back through the store: the file written, or a Stop with what was written taken away."""
    store = prefab_store.PrefabStore(ws.prefabs)
    ws.prefabs.mkdir(parents=True, exist_ok=True)
    target = _free_file(ws.prefabs, name)
    picture = store.picture_path(prefab_id)
    if preview is not None:
        made = not picture.parent.parent.is_dir()
        picture.parent.mkdir(parents=True, exist_ok=True)
        if made: hide(picture.parent.parent)
        atomic_files.write_bytes(picture, preview)
    atomic_files.write_bytes(target, data)
    try:
        _, kept, _, path = prefab_store.PrefabStore(ws.prefabs).capture(prefab_id)
        prefab_store.PrefabStore(ws.prefabs).load(prefab_id)
        if kept != data or path.resolve() != target.resolve():
            raise ProjectError(409, 'the library reads another file for it')
        if preview is not None and picture.read_bytes() != preview:
            raise ProjectError(409, 'its preview reads back otherwise')
    except (ProjectError, OSError) as error:
        target.unlink(missing_ok=True)
        if preview is not None: picture.unlink(missing_ok=True)
        raise Stop(FAILED, 'the prefab was copied but does not read back from the workspace\'s library (%s): it was taken '
                   'away again' % getattr(error, 'message', error), code='not-as-sent')
    return target


def keep_fetch(ws, prefab_id, data, preview, record):
    """The fetch's record: the bytes as sent, the preview and what they are, the earlier fetch's kept under its
    revision."""
    home = ws.state / FETCHED / prefab_id
    home.mkdir(parents=True, exist_ok=True)
    old = fetched_record(ws, prefab_id)
    if old is not None and old.get('revision') is not None:
        for name, kept in (('baseline.json', 'baseline-%s.json'), ('preview.png', 'preview-%s.png'), ('record.json', 'record-%s.json')):
            if (home / name).is_file() and not (home / (kept % old['revision'])).exists():
                atomic_files.replace(home / name, home / (kept % old['revision']))
    (home / 'preview.png').unlink(missing_ok=True)
    atomic_files.write_bytes(home / 'baseline.json', data)
    if preview is not None: atomic_files.write_bytes(home / 'preview.png', preview)
    write_json(home / 'record.json', record)
    return home


@answering('prefab fetch')
def run_prefab_fetch(args, result):
    ws = workspace.current(args)
    client, identity = connect(ws, args.editor, result)
    folder, readable, unreadable = library_listing(client)
    prefab_id = find_prefab(client, readable, unreadable, args.prefab)
    data, document, preview, drafts = snapshot(client, prefab_id, unreadable)
    checked(document, prefab_id)
    name, revision = document.get('name'), document.get('revision')
    result.target, result.revision = '%s (%s)' % (name, prefab_id), revision
    result.data.update(id=prefab_id, name=name, revision=revision, schemaVersion=document.get('schemaVersion'),
                       sha256=sha256(data), preview=sha256(preview) if preview else None, drafts=drafts, editor=client.base,
                       library=folder)
    if drafts:
        result.warn('draft', 'a page of the editor keeps unsaved changes of this prefab: the copy is its saved revision %s, '
                    'without them' % revision)
    state = clashes(ws, prefab_id, name, data, preview, client.base)
    if state == 'current':
        result.note('current', 'the workspace holds this very prefab already (revision %s, fetched before): nothing was '
                    'written' % revision)
        target = local_files(ws, prefab_id)[0]
    else:
        target = place_prefab(ws, prefab_id, name, data, preview)
        record = dict(id=prefab_id, name=name, revision=revision, schemaVersion=document.get('schemaVersion'),
                      sha256=sha256(data), preview=sha256(preview) if preview else None, drafts=drafts,
                      editor=_editor_record(client, identity), library=folder, file=target.name, at=now())
        home = keep_fetch(ws, prefab_id, data, preview, record)
        result.keep(home / 'baseline.json', 'the prefab as the user\'s library sent it')
    result.keep(target, 'the workspace\'s copy')
    result.data['file'] = target.name
    judged = needs(ws, client, document, client.base)
    words, nexts = report_needs(result, judged, 'It')
    result.summary = ('%s %r (revision %s, %s) %s the workspace\'s prefab library, with %s. %s Nothing was written to the '
                      'user\'s editor.' % ('The workspace holds' if state == 'current' else 'Copied', name, revision,
                                           prefab_id, 'in' if state == 'current' else 'into',
                                           'its preview' if preview else 'no preview (the user\'s library keeps none)', words))
    paste = 'in a generator: ctx.paste(%r, d.x(i), d.y(j), z); mapmaker prefab check %s' % (name, prefab_id)
    result.next = '%s; then %s' % ('; '.join(nexts), paste) if nexts else paste
    return result


def add_commands(commands):
    p = commands.leaf('fetch', run_prefab_fetch, 'Copy a prefab of the user\'s editor\'s library into the workspace\'s (from '
                      'the user\'s editor to this workspace)', group='prefab', description=(
                          'Copy one prefab of the user\'s editor\'s library into this workspace\'s own library: the editor to '
                          'the workspace, only reading there (prefab import goes the other way). The prefab is copied exactly '
                          'as the editor sends it (its id, name, revision and schema), with its preview picture, read '
                          'twice so a save made meanwhile stops it, and recorded in .mapmaker/fetched-prefabs/<id> (the bytes '
                          'sent and their hash, the revision, the editor). The answer lists the maps its pieces come from, '
                          'each matched by its hash against the workspace (present, missing with the step that makes it, or '
                          'another file: a changed donor). Nothing of the workspace\'s is written over: a prefab of that id '
                          'that is not an unchanged earlier fetch of it, another of its name (any case) or an earlier fetch '
                          'the user has saved again since stops it. A generator then pastes it by its name (ctx.paste).'))
    p.add_argument('prefab', help='the prefab\'s id, or its name exactly as the user\'s library lists it (mapmaker prefab list '
                                  '--editor)')
    editor_option(p)

