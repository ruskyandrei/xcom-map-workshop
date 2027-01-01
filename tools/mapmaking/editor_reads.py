"""What the map maker reads of the user's editor beside its projects (project_patch.py's): its prefab library, listed
and copied into the workspace, and what a project or prefab taken from it needs of the maps it is made of, matched
against the workspace's own stores.

    mapmaker prefab list --editor [<url>]             the user's prefab library, read only
    mapmaker prefab fetch <prefab> --editor [<url>]   one of its prefabs copied into the workspace's library
    mapmaker fetch ...                                its answer lists the saved project's needs (needs_after_fetch):
                                                      its base map and every map its pieces come from, the hashes the
                                                      prefabs it pasted name read from the user's library
    mapmaker needs <key> [--editor [<url>]]          the same needs of a map's working copy asked again, fetching
                                                      nothing (after the steps a fetch named)
    mapmaker fetch-map <map> --sha256 <digest> --editor [<url>]
                                                      a map the user imported into the editor copied, whole, into the
                                                      workspace's imported maps
    mapmaker pack-info <path> [--map <name>]          read the map builds recorded in a pack, offline

Every request these send to the user's editor is a read (GET): its prefab list, a prefab, its preview, whether a page
keeps unsaved changes of it, an imported map's list of files and each of those files by its hash. What they write is the workspace's own: a fetched prefab goes into the workspace's prefab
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
from pathlib import Path
import re
import shutil
import uuid
import zipfile
import zlib

import paths
paths.use('viewer', 'editor', 'upk')
import atomic_files  # noqa: E402
import catalogue  # noqa: E402
import maplist  # noqa: E402
import map_sources  # noqa: E402
import pack_lines  # noqa: E402
import prefabs as prefab_store  # noqa: E402
from projects import ID, ProjectError, file_stem, hide  # noqa: E402
import settings as editor_settings  # noqa: E402

from command_results import CONFLICT, FAILED, UNAVAILABLE, USAGE, Stop
from editor_client import MAIN, EditorError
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
            if entry and entry.get('licensee') == 59:
                import library
                seen['unconverted'] = not library.lends(entry)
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
        compiler.find_export(ws.cache, dict(source=dict(map=package, sha256=digest)),
                             game=editor_settings.game_install(ws.settings())[0], imported=ws.imported)
        return True
    except (compiler.ExportMissing, OSError, ValueError):
        return False


def _held_key(row):
    """A requirement's key in observe_assets' answer: a model's id, a material's 'material:<id>'."""
    return row['id'] if row.get('kind', 'model') == 'model' else '%s:%s' % (row['kind'], row['id'])


def observe_assets(ws, rows):
    """What the workspace's assets hold of each asset requirement: {id (a material's 'material:<id>'): {state,
    revision, digest, reason}}."""
    import asset_store
    store = asset_store.AssetStore(ws.settings()['assets'])
    out = {}
    for row in rows:
        key = _held_key(row)
        try:
            record, _, digest = store.capture(row['kind'], row['id'])
            out[key] = dict(state='ok', revision=record.get('revision'), digest=digest)
        except ProjectError as error:
            code = error.extra.get('code')
            out[key] = dict(state='missing' if code == 'missing' else 'newer' if code == 'newer' else 'unreadable',
                            reason=error.message)
        except OSError as error:
            out[key] = dict(state='unreadable', reason=str(error))
    return out


def needs(ws, client, document, url, prefabs=(), key=None):
    """The judged requirements of a document (project_needs.requirements and judge) against the workspace: its maps,
    then the assets it places."""
    rows = project_needs.requirements(document, prefabs)
    assets = [r for r in rows if r['role'] == 'asset']
    materials = [r for r in rows if r['role'] == 'material']
    rows = [r for r in rows if r['role'] not in ('asset', 'material')]
    judged = []
    if rows and 'blankBase' in rows[0]:
        import new_map
        blank = rows.pop(0)
        game, why = editor_settings.game_install(ws.settings())
        requirements, error = None, why if not game else None
        if game:
            try:
                requirements = new_map.requirements(game, ws.imported, ws.cache, blank['blankBase'], document['source'])
            except ProjectError as issue:
                error = issue.message
        judged.append(project_needs.blank_status(blank, requirements, error, key))
    if rows:
        seen = observe(ws, rows, client)
        judged += [project_needs.judge(row, seen[row['package'].casefold()], editor_arg(url)) for row in rows]
    if assets:
        import asset_transfers
        held = observe_assets(ws, assets)
        theirs = asset_transfers.needs_rows(ws, client, assets, url) if client is not None else None
        # (a material from pictures: the workspace's own and the user's, its blocked words the zones it leaves to their
        # look)
        judged += [project_needs.judge_asset(row, held.get(_held_key(row)),
                                             theirs.get(asset_transfers.needs_key(row)) if theirs is not None else None)
                   for row in assets]
    if materials:
        # (the game materials its made pieces name: held by the install's maps, as the workspace's index says)
        import project_checks
        table = project_checks.workspace_materials(ws, document)
        judged += [project_needs.judge_material(row, table) for row in materials]
    return judged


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
        judged = needs(ws, client, document, client.base, pasted_prefabs(client, document, result),
                       key=result.data.get('key') or result.target)
    except (EditorError, OSError, ValueError) as error:
        result.data['needs'] = None
        result.warn('needs-unknown', 'what the project needs of the maps it is made of could not be worked out (%s): none '
                    'of it is taken as present here' % getattr(error, 'message', error))
        return []
    words, nexts = report_needs(result, judged, 'The project')
    result.summary = ('%s %s' % (result.summary or '', words)).strip()
    if nexts and result.data.get('key'):
        # (once those steps are run, the needs are asked again without fetching)
        nexts.append('mapmaker needs %s (asks again, fetching nothing)' % result.data['key'])
    return nexts


def workspace_prefabs(ws, document, result):
    """The documents of the prefabs the project's groups name as pasted, as the workspace's own library holds them (a
    fetched prefab is there as the user saved it); one it does not hold is said, the project's pieces of it then
    matched by their maps alone."""
    store, out, seen = prefab_store.PrefabStore(ws.prefabs), [], set()
    for group in document.get('groups') or []:
        label = group.get('prefab') if isinstance(group, dict) else None
        if not isinstance(label, dict) or not isinstance(label.get('id'), str) or label['id'] in seen or not ID.fullmatch(label['id']):
            continue
        seen.add(label['id'])
        try:
            out.append(store.load(label['id']))
        except (ProjectError, OSError, ValueError):
            result.note('prefab-not-here', 'the workspace\'s library does not hold the prefab %r (%s) the project pasted: the '
                        'project\'s pieces of it are matched by their maps alone (--editor reads it from the user\'s library)'
                        % (label.get('name'), label['id']))
    return out


@answering('needs')
def run_needs(args, result):
    """What a map of the workspace needs of the maps it is made of, asked again without fetching anything."""
    import map_ownership
    import map_runs
    ws = workspace.current(args)
    folder = map_runs.map_of(ws, args.key)
    record = folder.record()
    document, _, digest = map_ownership.saved_file(ws, record['id'])
    result.target, result.revision = args.key, document.get('revision')
    client = None
    if args.editor is not None:
        client, _ = connect(ws, args.editor, result)
        prefabs = pasted_prefabs(client, document, result)
    else:
        prefabs = workspace_prefabs(ws, document, result)
    # (a step that copies an imported map names the editor the map is tied to, or the one asked)
    url = client.base if client is not None else record.get('editor')
    judged = needs(ws, client, document, url, prefabs, key=args.key)
    words, nexts = report_needs(result, judged, 'maps/%s' % args.key)
    settled = all(r['state'] == project_needs.PRESENT for r in judged)
    result.data.update(key=args.key, id=record['id'], revision=document.get('revision'), sha256=digest, settled=settled,
                       editor=client.base if client is not None else None)
    result.summary = '%s (the working copy, revision %s): %s %s Nothing was written.' % (
        document.get('name'), document.get('revision'), words,
        'All of it is here: compile, build and the checks can run.' if settled else
        'What is not present keeps what it names from running (each finding says what).')
    unasked = [r['package'] for r in judged if r['state'] == project_needs.UNAVAILABLE and client is None
               and r['origin'] != 'generated']
    if unasked:
        # (a map neither the game nor the workspace has may be one the user imported into their editor: only it can say)
        ask = 'mapmaker needs %s %s' % (args.key, editor_arg(url))
        result.note('editor-not-asked', 'the user\'s editor was not asked whether it has %s as a map the user imported: %s asks it, '
                    'only reading there' % (', '.join(unasked), ask))
        nexts.append(ask)
    if nexts:
        result.next = '%s; then mapmaker needs %s again' % ('; '.join(nexts), args.key)
    elif not settled:
        result.next = 'report what is changed or unavailable to the user: no step here makes it'
    return result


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
    for row in judged:
        if row.get('offer'):
            result.warn('need-offer', 'asset %s: the user\'s library %s: publish and put wait for its offer: %s' % (
                row['id'], 'holds an older revision than the workspace\'s' if (row.get('library') or {}).get('older') else
                'has none of it', row['offer']), row['id'])
    nexts = list(dict.fromkeys([r['next'] for r in judged if r['next']] + [r['offer'] for r in judged if r.get('offer')]))
    if not judged:
        return '%s needs no map of the game.' % what, nexts
    maps = [r for r in judged if r['role'] not in ('asset', 'material')]
    models = [r for r in judged if r['role'] == 'asset']
    materials = [r for r in judged if r['role'] == 'material']
    words = ', '.join('%d %s' % (n, state) for state, n in counts.items() if n)
    return '%s needs %d map(s)%s%s: %s.' % (what, len(maps), ' and %d asset(s)' % len(models) if models else '',
                                             ' and %d game material(s)' % len(materials) if materials else '', words), nexts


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
                         maps=p.get('maps'), missingMaps=p.get('missingMaps'), preview=bool(p.get('picture')),
                         drafts=_prefab_drafts(client, p['id']),
                         sameName=names[str(p.get('name')).casefold()], here=_here(ws, p['id'])))
    for row in rows:
        result.note('prefab', '%s  %r  revision %s, %s tiles%s%s%s' % (
            row['id'], row['name'], row['revision'], ' x '.join(str(t) for t in row['tiles'] or ['?', '?']),
            ', unsaved changes kept' if row['drafts'] else '',
            ', %d prefabs of this name (any case)' % row['sameName'] if row['sameName'] > 1 else '',
            ', in this workspace: %s' % row['here'] if row['here'] else ''))
        if row['missingMaps']:
            result.note('missing-maps', '%s lacks a source for pieces from %s.' % (row['name'], ', '.join(row['missingMaps'])))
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
    import page_steps
    paste = 'mapmaker prefab check %s; then %s' % (prefab_id, page_steps.paste_words(name))
    result.next = '%s; then %s' % ('; '.join(nexts), paste) if nexts else paste
    return result


# ---- an imported map of the user's editor ----------------------------------------------------------------------------
# A map the user imported into the editor (not one of the game's) is read by its name and the SHA-256 of its package
# (the editor's GET /maps/<name>/imported.json and GET /maps/<name>/imported/<file>, map_import.shared): only the files
# its record names, each checked by its hash as the editor serves it and again as it is written here. It goes into the
# workspace's own library of imported maps as the editor keeps it (its package's name and its companion files' names
# and bytes, its map.json), whole or not at all.

FETCHED_MAPS = 'fetched-maps'       # under the workspace's .mapmaker: <name>.json, what a fetch-map copied
DIGEST_WORDS = 'a SHA-256 is 64 hex digits (the project\'s source.sha256, as mapmaker fetch names it)'


def ask_imported(client, package, digest=None):
    """What the user's editor says of its imported map `package`: ('found', its manifest), ('none', None) when it has
    none of that name, ('changed', the package's SHA-256 now) when it is another file than `digest`, ('old', words)
    when the editor serves no imported map (one older than this map maker), or ('no-answer', words)."""
    try:
        return 'found', client.get('/maps/%s/imported.json' % _q(package), query={'sha256': digest} if digest else None)
    except EditorError as error:
        code = error.body.get('code') if isinstance(error.body, dict) else None
        if error.unanswered:
            return 'no-answer', error.message
        if error.missing and code == 'import-missing':
            return 'none', None
        if error.conflict and code == 'import-changed':
            return 'changed', error.body.get('found')
        if code is None and error.status in (404, 405):
            return 'old', 'the editor at %s serves no imported map (an editor older than this map maker)' % client.base
        return 'no-answer', 'the editor refused to say (%s)' % error.message


def imported_there(client, package):
    """The user's editor's imported map of that name for project_needs (its manifest, 'none' or 'unknown')."""
    state, answer = ask_imported(client, package)
    return answer if state == 'found' else 'none' if state == 'none' else 'unknown'


def _plain(name):
    """Whether a name the editor gives is a file name alone (no folder, no drive, no `..`): nothing else is written."""
    return (isinstance(name, str) and name not in ('', '.', '..') and not any(c in name for c in '/\\:')
            and name == name.strip())


def _blocked(name):
    return ('mapmaker prepare %s, and compile, build, the checks and the pictures of every map of this workspace on %s; '
            'the project\'s document is still fetched, compared, patched and put back' % (name, name))


def _same_files(folder, manifest):
    """Whether a folder holds every file of the manifest with its bytes."""
    for f in manifest['files']:
        path = folder / f['file']
        if not path.is_file() or sha256(path.read_bytes()) != f['sha256']:
            return False
    return True


@answering('fetch-map')
def run_fetch_map(args, result):
    ws = workspace.current(args)
    name, digest = args.map, args.sha256
    if not map_sources.NAME.fullmatch(name or ''):
        raise Stop(USAGE, '%r is not a map\'s name (letters, digits, _ and -)' % name, code='not-a-map')
    if not re.fullmatch(r'[0-9a-f]{64}', digest or ''):
        raise Stop(USAGE, '--sha256 %r: %s' % (digest, DIGEST_WORDS), code='not-a-hash')
    client, identity = connect(ws, args.editor, result)
    game, _ = editor_settings.game_install(ws.settings())
    if game is not None and maplist.package_of(game, name) is not None:
        raise Stop(USAGE, '%s is a map of the game: the workspace reads it from the game install, never from the user\'s '
                   'editor' % name, code='game-map', next='mapmaker prepare %s' % name)
    state, manifest = ask_imported(client, name, digest)
    result.target = name
    result.data.update(map=name, sha256=digest, editor=client.base)
    provide = ('the user imports %s into the editor again (the Open window\'s Imported maps) from the file they have, '
               'or gives you that .upk with its companion files' % name)
    if state == 'none':
        raise Stop(UNAVAILABLE, 'the user\'s editor has no imported map %s: nothing was copied, and nothing is taken for an '
                   'empty map. Until it is there, these can\'t run: %s' % (name, _blocked(name)), code='no-import',
                   next=provide, missing=[dict(file='%s.upk' % name, sha256=digest)], provide=provide, blocked=_blocked(name))
    if state == 'changed':
        raise Stop(CONFLICT, 'the user\'s imported %s is another file now (%s), not the one asked for (%s): nothing was '
                   'copied' % (name, (manifest or 'none')[:12], digest[:12]), code='import-changed',
                   next='ask the user which file the project is meant to be on; mapmaker fetch names the hash it needs',
                   found=manifest, blocked=_blocked(name))
    if state in ('old', 'no-answer'):
        raise Stop(UNAVAILABLE, '%s: nothing was copied. These can\'t run until the map is here: %s' % (manifest, _blocked(name)),
                   code='old-editor' if state == 'old' else 'no-answer',
                   next=('ask the user to restart their editor from this installation (xcom_editor.cmd restart), then run this '
                         'again' if state == 'old' else 'run it again when the user\'s editor answers'),
                   missing=[dict(file='%s.upk' % name, sha256=digest)], provide=provide, blocked=_blocked(name))
    # (what the editor answers is held to what was asked: the map's own name in another case at most, its package the
    # hash asked for; a name it gives becomes a folder here)
    package = next((f for f in manifest.get('files') or [] if f.get('role') == 'package'), None)
    if (not isinstance(manifest.get('name'), str) or not map_sources.NAME.fullmatch(manifest['name'])
            or manifest['name'].casefold() != name.casefold() or (package is not None and package.get('sha256') != digest)):
        raise Stop(FAILED, 'the user\'s editor answered for %s with another map (%r, %s): nothing was copied'
                   % (name, manifest.get('name'), (package or {}).get('sha256')), code='not-as-asked')
    name = manifest['name']
    result.target = name
    result.data.update(map=name, files=[dict(file=f['file'], role=f['role'], sha256=f['sha256']) for f in manifest['files']],
                       label=manifest.get('label'))
    if manifest.get('missing'):
        gone = ', '.join(f['file'] for f in manifest['missing'])
        provide = ('the user puts %s back into the folder of %s in the editor\'s imported maps, or imports %s again in the '
                   'editor (the Open window\'s Imported maps) from the file they have' % (gone, name, name))
        raise Stop(UNAVAILABLE, 'the user\'s editor has %s, but without %s, which its record names: it is never copied in '
                   'part, and nothing was copied. These can\'t run until it is whole: %s' % (name, gone, _blocked(name)),
                   code='import-incomplete', next=provide, missing=manifest['missing'], provide=provide, blocked=_blocked(name))
    here = ws.imported / name
    local = map_sources.library_entry(ws.imported, name)
    taken = next((c for c in (ws.imported.iterdir() if ws.imported.is_dir() else []) if c.name.casefold() == name.casefold()), None)
    if local is not None or taken is not None:
        if local is not None and _same_files(local['folder'], manifest):
            result.summary = ('The workspace holds the imported map %s as the user\'s editor does (%s): nothing was copied.'
                              % (name, digest[:12]))
            result.next = _prepare_next(ws, name)
            return result
        raise Stop(CONFLICT, 'the workspace\'s imported maps have %s already, as other files than the user\'s (%s): it is '
                   'never written over, and nothing was copied' % ((taken or here).name, (taken or here)), code='import-taken',
                   next='compare the two; the workspace\'s is the one its maps on %s were made with' % name)
    shell = ws.imported / ('.fetch-%s' % uuid.uuid4().hex[:12])
    folder = shell / name
    try:
        folder.mkdir(parents=True)
        for f in manifest['files']:
            if not _plain(f['file']):
                raise Stop(FAILED, 'the editor names %r among the files of %s: not a file name, so nothing was copied'
                           % (f['file'], name), code='not-a-file')
            client.download('/maps/%s/imported/%s' % (_q(name), _q(f['file'])), folder / f['file'], f['sha256'],
                            query={'sha256': f['sha256']}, timeout=600)
        entry = map_sources.read_entry(folder)
        if entry is None or entry['name'] != name:
            raise Stop(FAILED, 'the files copied of %s do not read as an imported map: nothing was kept' % name, code='not-a-map')
        atomic_files.replace(folder, here)
    except ValueError as error:
        raise Stop(CONFLICT, 'a file of %s changed while it was copied (%s): nothing was kept' % (name, error), code='import-changed')
    except EditorError as error:
        code = error.body.get('code') if isinstance(error.body, dict) else None
        if code == 'import-changed':
            raise Stop(CONFLICT, 'a file of %s changed while it was copied (%s): nothing was kept' % (name, error.message),
                       code='import-changed')
        raise
    finally:
        shutil.rmtree(shell, ignore_errors=True)
    write_json(ws.state / FETCHED_MAPS / ('%s.json' % name), dict(
        name=name, sha256=manifest['sha256'], label=manifest.get('label'), files={f['file']: f['sha256'] for f in manifest['files']},
        editor=_editor_record(client, identity), at=now()))
    result.keep(here, 'the workspace\'s copy, in its own imported maps')
    result.summary = ('Copied the imported map %s (%s) from the user\'s editor into the workspace\'s imported maps, under its '
                      'own names: %s. Nothing was written to the user\'s editor.' % (
                          name, digest[:12], ', '.join(f['file'] for f in manifest['files'])))
    result.next = _prepare_next(ws, name)
    return result


def _prepare_next(ws, name):
    """The step that prepares the map: the workspace's server reads its imported maps as it starts, so one running now
    is stopped first."""
    import workspace_server
    running = workspace_server.status(ws).get('state') == 'running'
    return '%smapmaker prepare %s' % ('mapmaker server stop (the running test server lists imported maps as it starts), '
                                      'then ' if running else '', name)


def _pack_ini(path):
    """Read only the pack's INI, with the same size limit as the editor's map import."""
    limit = 4 << 20
    if path.is_dir():
        path = path / pack_lines.INI_FILE
    if path.suffix.lower() == '.zip':
        with zipfile.ZipFile(path) as archive:
            hits = [item for item in archive.infolist() if not item.is_dir() and
                    Path(item.filename.replace('\\', '/')).name.casefold() == pack_lines.INI_FILE.casefold()]
            if len(hits) != 1:
                raise Stop(FAILED, f'Found {len(hits)} copies of {pack_lines.INI_FILE} in the ZIP.',
                           'Choose a single map pack or point to its INI file.', code='pack-ini-count')
            with archive.open(hits[0]) as stream:
                data = stream.read(limit + 1)
    else:
        with path.open('rb') as stream:
            data = stream.read(limit + 1)
    if len(data) > limit:
        raise Stop(FAILED, 'The map pack INI exceeds 4 MiB.', 'Check the selected file.', code='pack-ini-size')
    return data


@answering('pack-info')
def run_pack_info(args, result):
    result.target = str(args.path)
    try:
        held = pack_lines.read_ini(_pack_ini(args.path))
        if held['problems']:
            raise pack_lines.LineError(' '.join(held['problems']))
        rows = pack_lines.workshop_info(held)
        if not rows:
            raise pack_lines.LineError('No +Maps line gives a map file name.')
    except (OSError, ValueError, RuntimeError, EOFError, zipfile.BadZipFile, zlib.error) as error:
        raise Stop(UNAVAILABLE if isinstance(error, FileNotFoundError) else FAILED, f'Cannot read the map pack. {error}',
                   f'Check the export or point to its {pack_lines.INI_FILE}.', code='pack-unreadable') from None
    if args.map is not None:
        name = re.sub(r'\.upk$', '', args.map, flags=re.I)
        rows = [row for row in rows if row['map'].casefold() == name.casefold()]
        if not rows:
            raise Stop(USAGE, f'No map file named {args.map!r} in this pack.',
                       'Omit --map to list the file names.', code='pack-map-missing')
    result.data['maps'] = rows
    count = '1 matching map' if len(rows) == 1 else f'{len(rows)} matching maps'
    result.summary = f'The pack INI lists {count}. A save may have used a different build.'
    for row in rows:
        result.note('pack-map', 'Pack %s, version %s, map revision %s, built with Workshop %s' %
                    tuple(row[k] or 'unknown' for k in ('packName', 'packVersion', 'mapRevision', 'buildVersion')), row['map'])


def add_commands(commands):
    p = commands.leaf('pack-info', run_pack_info, 'Read the pack version and build of each map from a map pack',
                      description='Read XComLWRMapPacks.ini without extracting files or starting an editor or game.\n'
                      'With --json, data.maps lists each map file, pack name and version, built project revision\n'
                      'and Workshop build version. Missing values in older exports are null. These describe the\n'
                      'supplied pack. A save may have used a different build.')
    p.add_argument('path', type=Path, help='exported map pack ZIP, folder containing XComLWRMapPacks.ini or the INI itself')
    p.add_argument('--map', metavar='<name>', help='filter by map file name, ignoring case and an optional .upk extension')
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
                          'the user has saved again since stops it. A generator then pastes it by its name (ctx.paste); on a '
                          'map fetched from or published to the user\'s editor, a change list\'s paste operation does '
                          '(mapmaker patch apply).'))
    p.add_argument('prefab', help='the prefab\'s id, or its name exactly as the user\'s library lists it (mapmaker prefab list '
                                  '--editor)')
    editor_option(p)
    p = commands.leaf('fetch-map', run_fetch_map, 'Copy a map the user imported into the editor into the workspace\'s imported '
                      'maps (from the user\'s editor to this workspace)', description=(
                          'Copy one map of the user\'s imported maps (one they brought into the editor, not a map of the '
                          'game) into this workspace\'s own imported maps, by its name and the SHA-256 of its package, '
                          'only reading there. It is copied whole or not at all, under its own names: its package, the '
                          'landing copies and texture caches its record keeps beside it, and its record, each file checked '
                          'by its hash. A file its record names that is gone, another file than the hash asked for, or a '
                          'map of that name the workspace already has as other files stops it, with nothing copied and '
                          'the answer saying what is missing, how the user provides it and what can\'t run without it. '
                          'mapmaker fetch names the hash a project needs; mapmaker prepare <map> then exports it.'))
    p.add_argument('map', help='the imported map\'s name, as the project names it (its source map, or a donor\'s package)')
    p.add_argument('--sha256', required=True, metavar='<digest>', help='the SHA-256 of its package the project names (mapmaker '
                                                                    'fetch gives it)')
    editor_option(p)
    p = commands.leaf('needs', run_needs, 'Say what a map of the workspace needs of the maps it is made of, fetching nothing',
                      description=(
                          'Read only: what the map\'s working copy needs of the maps it is made of (its base map, and every '
                          'map its pieces come from), each matched by its SHA-256 against this workspace as mapmaker fetch '
                          'matches them: present, missing (with the step that makes it), changed (another file) or '
                          'unavailable; then the models it places and the game materials its made pieces name on their '
                          'zones (present where a map of the install holds one). Ask it after running the steps a fetch named, to see that they are settled '
                          '(data.settled), without fetching the project again. The donors of the prefabs the project pasted '
                          'are read from the workspace\'s own library; --editor reads them from the user\'s library instead, '
                          'and asks it of a map the user imported there. Nothing is written, here or in the editor.'))
    p.add_argument('key', help='a map of this workspace (its folder under maps/), fetched, published or made here')
    p.add_argument('--editor', nargs='?', const=MAIN, metavar='<url>', help='also ask the user\'s editor, only reading there '
                   '(alone: %s): the prefabs the project pasted as its library has them, and the maps the user imported' % MAIN)

