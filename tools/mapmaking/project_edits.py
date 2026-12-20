"""A project's working copy read as things an agent can name, changed by a change list, and reviewed against what it
was fetched as.

    mapmaker inspect <key> [--kind <kind>] [--text <words>] [--tiles i0,j0,i1,j1] [--level n] [--box x0,y0,z0,x1,y1,z1]
                           [--target <target>] [--all] [--limit n]
    mapmaker patch apply <key> <changes.json>
    mapmaker review <key> [--against <side>]

`inspect` only reads: the working copy as the workspace's store keeps it, and the base map's export when the map is
prepared here (project_view.py). `patch apply` makes a change list (change_lists.py, change_ops.py) on a candidate of
the copy, checks the whole candidate and saves it on the workspace's own server with the copy's revision, or keeps
nothing; `review` compiles the side the copy is compared with (the baseline fetched from the user's editor) and the copy
with the editor's own compiler and tells the warnings the change brought from those that were there before.

An applied list is kept by its operation's name in maps/<key>/edits/<operation>.json:

    {operation, digest (the list's SHA-256), state: pending | done, run, before {revision, sha256},
     candidate {revision}, after {revision, sha256}, summary, refs, made, changed, at}

`pending` is written before the save is sent, `done` once the saved file is read back as the candidate: the same list
given again finds `done` and answers what it did, changing nothing; a `pending` one finds whether the save was made (the
copy at the next revision, holding the candidate) and finishes it, or that it was not (the copy as the list expects)
and applies it, or that the copy moved otherwise, a conflict. The run (maps/<key>/runs/<run>/) keeps the copy before
(before.json, its bytes), the list (changes.json), the candidate as sent (candidate.json), the saved file (project.json,
its bytes) and the whole diff (diff.json).
"""
import copy
import json
from pathlib import Path
import uuid

import paths
paths.use('viewer', 'editor')
import atomic_files  # noqa: E402
from projects import SCHEMA_VERSION, ProjectError, validate  # noqa: E402

import change_lists
import change_ops
from command_results import CONFLICT, FAILED, UNAVAILABLE, USAGE, Result, Stop
from editor_client import EditorError
import game_scene
import map_ownership
import map_runs
import patch_ops
import project_view
import workspace
import workspace_server

SHOWN = 60                      # the most things inspect says in words (--json gives them all)
SAVED_KEYS = ('revision', 'savedAt', 'file')     # what a save sends without: the server's own ('created' is sent, so it stays)
STATUS = {'usage': USAGE, 'no-export': UNAVAILABLE, 'no-server': UNAVAILABLE, 'target-changed': CONFLICT}


def status_of(code):
    return STATUS.get(code, FAILED)


def scene_or_none(ws, document):
    """The base map's export in the workspace's cache, by the SHA-256 the project names, or (None, why)."""
    try:
        return game_scene.scene_of(ws, document), None
    except Stop as stop:
        return None, stop.message


def prepared(ws):
    """scenes(map): another map's export when it is prepared in the workspace, else None (read once a map)."""
    kept = {}

    def scenes(name):
        key = str(name).lower()
        if key not in kept:
            try:
                kept[key] = game_scene.open_scene(ws, name)
            except Stop:
                kept[key] = None
        return kept[key]
    return scenes


def sources_known(folder):
    """known(map, actor): the name the map's sources.json found a copied piece by (its library name, or the source's
    own key), or None; read once."""
    found = {}
    try:
        kept = map_runs.read_json(folder.sources_file) if folder.sources_file.is_file() else {}
    except (OSError, ValueError):
        kept = {}
    for key, source in sorted((kept.get('sources') or {}).items()) if isinstance(kept, dict) else []:
        if not isinstance(source, dict):
            continue
        name = (source.get('library') or {}).get('name') if isinstance(source.get('library'), dict) else None
        for part in source.get('parts') or []:
            if isinstance(part, dict) and part.get('package') and part.get('actor'):
                found.setdefault((str(part['package']).lower(), patch_ops.short(part['actor']).lower()), name or key)
    return lambda package, actor: found.get((str(package).lower(), str(actor).lower()))


def generator_tags(folder, project_id):
    """{actor: tag} the generator gave the pieces of the map's newest save (map_runs.generator_file), or None: a map
    fetched from the user's editor has none."""
    try:
        run = folder.newest_save()
    except (OSError, ValueError, Stop):
        return None
    if run is None or not run.of_project(project_id):
        return None
    try:
        tags, _ = map_runs.generator_file(run, 'tags.json')
    except (OSError, ValueError):
        return None
    return tags if isinstance(tags, dict) else None


def copy_record(folder, owner, document, digest):
    baseline = folder.published / 'baseline.json'
    out = dict(key=folder.key, project=document.get('id'), name=document.get('name'), map=(document.get('source') or {}).get('map'),
               revision=document.get('revision'), sha256=digest, schemaVersion=document.get('schemaVersion'), owner=owner.kind)
    if baseline.is_file():
        try:
            out['baseline'] = map_runs.read_json(baseline).get('revision')
        except (OSError, ValueError):
            out['baseline'] = None
    return out


# ---- inspect ------------------------------------------------------------------------------------------------------

def numbers(text, count, what):
    try:
        values = [float(v) for v in text.split(',')]
    except ValueError:
        values = []
    if len(values) not in count:
        raise Stop(USAGE, '%s is %s numbers split by commas, not %r' % (what, ' or '.join(str(c) for c in count), text))
    return values


RECORD_SHOWN = 1600             # the most characters of a record inspect --target says in words (--json gives it whole)
# what a base thing's export record holds that says nothing an agent reads it for (its drawing's numbers)
EXPORT_UNSAID = ('id', 'component', 'matrix', 'componentTransform', 'lightmap', 'materials', 'tint', 'editorLayers')


def bounded(value, most=RECORD_SHOWN):
    """A record as JSON, cut at `most` characters with how many more there are."""
    text = json.dumps(value, ensure_ascii=False)
    return text if len(text) <= most else '%s ... (%d characters more: --json gives it whole)' % (text[:most], len(text) - most)


def said_whole(result, e, scene):
    """One thing whole in words (inspect --target): the project's record of it, a base thing's record in the map's
    export (its mesh by name), and why it has no box where it has none."""
    if e.record is not None:
        result.note('record', 'the project\'s record of it: %s' % bounded(e.record), where=e.target)
    if e.export is not None:
        shown = {k: v for k, v in e.export.items() if k not in EXPORT_UNSAID}
        if 'mesh' in shown and scene is not None:
            shown['mesh'] = project_view.mesh_path(scene, e.export) or shown['mesh']
        result.note('export', '%s\'s export of it%s: %s' % (
            scene.map if scene is not None else 'the map', '' if e.record is not None else
            ' (the project keeps no record of it: it stands as the map has it)', bounded(shown)), where=e.target)
        # (the material each section shows, slot by slot: what the page's eyedropper takes from a section clicked;
        # mapmaker looks material <path> --on wall|floor|ground says whether a made piece's zone takes it)
        slots = project_view.slot_materials(scene, e.export) if scene is not None else []
        if any(s['material'] for s in slots):
            result.note('slots', 'its sections\' materials, slot by slot: %s' % '; '.join(
                '%d %s' % (s['slot'], s['material'] or '(none)') for s in slots), where=e.target)
    if e.box is None and e.box_why:
        result.note('no-box', 'no box in the world: %s' % e.box_why, where=e.target)


def unprepared_copies(result, entries):
    """--text matches a copy by the piece it copies only where that piece's map is prepared here (or its sources.json
    names it): the copies it could match by their own names alone are said, with the step that prepares their maps."""
    maps = {}
    for e in entries:
        if e.unprepared and not e.mesh:
            maps[e.unprepared] = maps.get(e.unprepared, 0) + 1
    if maps:
        names = sorted(maps, key=str.lower)
        steps = ', '.join('mapmaker prepare %s' % m for m in names[:6]) + (', ...' if len(names) > 6 else '')
        result.skip('donor-unprepared', '%d copied piece(s) come from map(s) not prepared here (%s): --text matched them by their '
                    'own names alone (the map and actor they copy), not by their meshes or archetypes; %s lets it'
                    % (sum(maps.values()), ', '.join('%s: %d' % (m, maps[m]) for m in names), steps), next=steps)


def run_inspect(args):
    ws = workspace.current(args)
    folder = map_runs.map_of(ws, args.key)
    owner = map_ownership.classify(folder)
    record = owner.record or folder.record()
    document, _, digest = map_ownership.saved_file(ws, record['id'])
    scene, why = scene_or_none(ws, document)
    import model_assets
    view = project_view.View(document, scene, prepared(ws), known=sources_known(folder), tags=generator_tags(folder, document.get('id')),
                             assets=model_assets.Assets.of(ws))
    result = Result('inspect', args.key)
    result.revision = document.get('revision')
    copy_now = copy_record(folder, owner, document, digest)
    result.data['copy'] = copy_now
    if 'blankBase' in document:
        result.data['starterGround'] = dict(target='starter:ground', assigned='starterSurface' in document)
        result.note('starter-ground', 'Inspect the original starter ground in world XY with mapmaker paint inspect %s starter:ground.'
                    % args.key)
    if 'mapIdentity' in document or 'blankBase' in document or 'loadoutArea' in document:
        import identity_settings
        identity_settings.show(result, ws, document)
    if scene is None:
        prepare = ('mapmaker prepare --blank %s --no-library' % args.key if 'blankBase' in document else
                   'mapmaker prepare %s' % copy_now['map'])
        result.skip('no-export', 'the base map\'s own things are not listed and can\'t be targeted: %s' % why,
                    next=prepare)
        result.next = '%s, then mapmaker inspect %s again' % (prepare, args.key)
    else:
        result.data['grid'] = dict(origin=scene.origin, dimensions=scene.dimensions, tile=game_scene.TILE, level=game_scene.LEVEL)
    area = None
    if args.tiles:
        if scene is None:
            raise Stop(UNAVAILABLE, '--tiles counts the base map\'s grid: the map is not prepared here (%s)' % why, code='no-export',
                       next='mapmaker prepare %s' % copy_now['map'])
        i0, j0, i1, j1 = numbers(args.tiles, (4,), '--tiles')
        area = project_view.tile_area(scene.origin, i0, j0, i1, j1, args.level)
    elif args.box:
        area = numbers(args.box, (6,), '--box')
    if args.target:
        try:
            found = [view.resolve(t) for t in args.target]
        except patch_ops.PatchError as error:
            raise Stop(status_of(error.code), str(error), code=error.code)
    else:
        unknown = [k for k in args.kind or [] if k not in project_view.KIND_WORDS]
        if unknown:
            raise Stop(USAGE, 'no kind %s (kinds: %s)' % (', '.join(unknown), ', '.join(project_view.KIND_WORDS)))
        everything = view.entries(deleted=args.all)
        if 'mission' in (args.kind or []):
            everything.extend(view.stream_entries(deleted=args.all))
        found = project_view.filtered(everything, args.kind or (), ' '.join(args.text or []) or None, area)
        if args.text:
            unprepared_copies(result, everything)
            if not found:
                query = ' '.join(args.text).casefold()
                related = 'fence' if query.replace('-', ' ') in ('chain link', 'chainlink') else None
                if related:
                    result.note('search-hint', 'No literal match. Try the broader mesh term %r.' % related)
                result.next = ('mapmaker inspect %s --text %s' % (args.key, related) if related else
                               'Try part of a mesh name or list candidates with mapmaker inspect %s --kind piece' % args.key)
    origin = scene.origin if scene is not None else None
    for e in found[:args.limit]:
        result.note('thing', e.line(origin), where=e.target)
        if args.target:
            said_whole(result, e, scene)
    if len(found) > args.limit:
        result.note('more', '%d more (--json lists them all, or narrow it with --kind, --text, --tiles)' % (len(found) - args.limit))
    counts = {}
    for e in found:
        counts[e.kind] = counts.get(e.kind, 0) + 1
    result.data.update(counts=counts, entries=[e.as_dict(origin) for e in found])
    if args.target:
        # (each thing whole: the project's own record of it, and a base thing's record in the map's export)
        for entry, e in zip(result.data['entries'], found):
            entry.update(record=e.record, export=e.export,
                         slots=project_view.slot_materials(scene, e.export) if scene is not None and e.export is not None else [])
        result.data['records'] = [e.record for e in found]
    result.summary = ('%s, revision %s (sha256 %s), on %s: %d thing(s) listed (%s). Nothing was written.' % (
        document.get('name'), document.get('revision'), digest[:12], copy_now['map'], len(found),
        ', '.join('%d %s' % (n, k) for k, n in sorted(counts.items(), key=lambda kv: -kv[1])[:8]) or 'none'))
    result.next = result.next or ('write a change list against revision %s, sha256 %s (mapmaker patch apply --help), then '
                                  'mapmaker patch apply %s <changes.json>' % (document.get('revision'), digest, args.key))
    return result


# ---- the operations' ledger ---------------------------------------------------------------------------------------

class Ledger:
    """An operation's record in maps/<key>/edits/<operation>.json (the module's notes)."""

    def __init__(self, folder, operation):
        self.folder, self.operation = folder, operation
        self.path = folder.folder / 'edits' / ('%s.json' % operation)

    def read(self):
        if not self.path.is_file():
            return None
        try:
            kept = map_runs.read_json(self.path)
        except (OSError, ValueError) as error:
            raise Stop(CONFLICT, 'the record of operation %s can\'t be read (%s): whether it was applied is not known, so nothing '
                       'is done' % (self.operation, error), code='operation-unreadable',
                       next='look at maps/%s/edits/%s.json and the copy (mapmaker inspect %s)' % (self.folder.key, self.operation, self.folder.key))
        if kept.get('operation') != self.operation:
            # (a name that differs only in case: one file on this computer's disk)
            raise Stop(CONFLICT, 'operation %s shares its record with operation %s: give it another name'
                       % (self.operation, kept.get('operation')), code='operation-reused')
        return kept

    def write(self, **fields):
        map_runs.write_json(self.path, dict(operation=self.operation, at=map_runs.now(), **fields))


# ---- saving -------------------------------------------------------------------------------------------------------

def body_of(document):
    return {k: v for k, v in document.items() if k not in SAVED_KEYS}


def same_as_sent(saved, sent):
    return body_of(saved) == body_of(sent)


def save(client, ws, project_id, candidate, expected, result):
    """The candidate saved on the workspace's server on revision `expected`. An answer lost on the way is reconciled by
    reading the store's file before anything is sent again: made (the next revision holding the candidate), not made
    (still `expected`: sent once more) or moved otherwise (a conflict)."""
    try:
        return client.save_project(project_id, body_of(candidate), expected, require=dict(drafts='none'))['revision']
    except EditorError as error:
        if error.conflict:
            raise Stop(CONFLICT, 'the working copy was saved since it was read (revision %d): nothing was changed' % expected,
                       code='copy-moved')
        if not error.unanswered:
            raise Stop(FAILED, 'the workspace\'s server refused the candidate: %s' % error.message, code='refused')
    result.warn('lost-answer', 'the server did not answer the save: the copy is read back before anything is sent again')
    there, _, _ = map_ownership.saved_file(ws, project_id)
    if there.get('revision') == expected + 1 and same_as_sent(there, candidate):
        return there['revision']
    if there.get('revision') == expected:
        result.note('resent', 'the save was not made: sent once more')
        return client.save_project(project_id, body_of(candidate), expected, require=dict(drafts='none'))['revision']
    raise Stop(CONFLICT, 'the copy is at revision %s, neither the one read (%d) nor the save sent' % (there.get('revision'), expected),
               code='copy-moved')


# ---- the compiler's word on both sides ------------------------------------------------------------------------------

def compile_document(ws, document):
    """The editor's compile of a document as a Build would take it (the export of its map, the game, the library):
    the report, or Stop (unavailable) when the export or the game is not at hand."""
    import compiler
    import settings as editor_settings
    scene = game_scene.scene_of(ws, document)
    game, note = editor_settings.game_install(ws.settings())
    if game is None:
        raise Stop(UNAVAILABLE, 'the game install: %s' % note, code='no-game')
    import model_assets
    spec, report = model_assets.compile_with(ws, document, None, lambda assets: compiler.compile_project(
        document, scene.s, [], compiler.Library(ws.cache, game, ws.imported), [], assets=assets))
    report['compiled'] = spec is not None
    return report


def report_items(report):
    """{key: (level, code, message, where)} of a compile report's errors, warnings and records left out."""
    out = {}
    for level, items in (('error', report.get('errors') or []), ('warning', report.get('warnings') or []),
                         ('left-out', report.get('leftOut') or [])):
        for item in items:
            where = item.get('entity') or item.get('target') or item.get('record')
            where = json.dumps(where, sort_keys=True) if isinstance(where, (dict, list)) else where
            key = '%s|%s|%s' % (level, item.get('code'), where if where is not None else item.get('message'))
            n = 2
            while key in out:
                key, n = '%s#%d' % (key.split('#')[0], n), n + 1
            out[key] = (level, item.get('code') or level, item.get('message') or '', where)
    return out


def compare_reports(before, after):
    """(new, old, gone): the items of the second compile not in the first, those in both, those the first had only."""
    a, b = report_items(before), report_items(after)
    return [b[k] for k in b if k not in a], [b[k] for k in b if k in a], [a[k] for k in a if k not in b]


# ---- patch apply --------------------------------------------------------------------------------------------------

def load_changes(path):
    path = Path(path)
    if not path.is_file():
        raise Stop(UNAVAILABLE, 'no change list at %s' % path, code='no-input')
    try:
        return change_lists.load(path.read_text(encoding='utf-8'))
    except patch_ops.PatchError as error:
        raise Stop(USAGE, 'the change list: %s' % error, code='usage', next='mapmaker patch apply --help says its form')


def answer_done(result, kept, retried):
    result.run, result.revision = kept.get('run'), (kept.get('after') or {}).get('revision')
    result.data.update({k: kept.get(k) for k in ('operation', 'run', 'before', 'after', 'refs', 'made', 'changed', 'counts')})
    result.data['retried'] = retried
    if retried:
        result.note('retried', 'operation %s was applied already (run %s): its result is given again and nothing was changed'
                    % (kept['operation'], kept.get('run')))
    result.summary = kept.get('summary')
    return result


def keeping(command):
    """A command whose Result is made before its work (`work(args, result)`), so a Stop met on the way ends it with
    what it found so far still said (the change that refused, the compile's new errors)."""
    def wrap(work):
        def run(args):
            result = Result(command, getattr(args, 'key', None))
            try:
                return work(args, result) or result
            except Stop as stop:
                result.stop(stop.status, stop.message, stop.next, stop.code)
                result.data.update(stop.data)
                return result
        run.__name__ = work.__name__
        return run
    return wrap


@keeping('patch apply')
def run_apply(args, result):
    dry_run = getattr(args, 'dry_run', False)
    if dry_run:
        result.data.update(dryRun=True, saved=False)
    ws = workspace.current(args)
    folder = map_runs.map_of(ws, args.key)
    owner = map_ownership.classify(folder)
    if owner.kind == map_ownership.UNKNOWN:
        raise map_ownership.refusal(owner, folder, 'patch apply')
    record = owner.record
    changes = load_changes(args.changes)
    result.data['operation'] = changes.operation
    if changes.project != record['id']:
        raise Stop(CONFLICT, 'the change list is for project %s; maps/%s holds %s' % (changes.project, args.key, record['id']),
                   code='other-project')
    ledger = Ledger(folder, changes.operation)
    kept = ledger.read()
    if kept is not None and kept.get('digest') != changes.digest:
        raise Stop(CONFLICT, 'operation %s was given already with other contents (run %s): an operation\'s name stands for one '
                   'list' % (changes.operation, kept.get('run')), code='operation-reused',
                   next='give the new list a name of its own ("operation")')
    if kept is not None and kept.get('state') == 'done':
        return answer_done(result, kept, retried=True)
    document, data, digest = map_ownership.saved_file(ws, record['id'])
    if kept is not None and kept.get('state') == 'pending':
        if dry_run:
            raise Stop(CONFLICT, 'The operation is pending. Retry the original list without --dry-run to reconcile it.',
                       code='operation-pending')
        finished = resume(ws, folder, ledger, kept, document, data, digest, changes, result)
        if finished is not None:
            return finished
    if document.get('schemaVersion') != SCHEMA_VERSION:
        raise Stop(UNAVAILABLE, 'the working copy is of schema %s: the page saves it anew first' % document.get('schemaVersion'),
                   code='older-schema', next='mapmaker upgrade %s' % args.key)
    if digest != changes.sha256 or (changes.revision is not None and changes.revision != document.get('revision')):
        raise Stop(CONFLICT, 'the change list was written against the copy at sha256 %s%s; the copy is revision %s, sha256 %s now: '
                   'nothing was changed' % (changes.sha256[:12], ' (revision %s)' % changes.revision if changes.revision is not None else '',
                                             document.get('revision'), digest[:12]), code='copy-moved',
                   next='mapmaker inspect %s (the copy as it is now), then write the list against it' % args.key)
    draft = map_ownership.draft(ws, record['id'])
    if draft:
        raise Stop(CONFLICT, 'the workspace\'s page keeps unsaved changes of this project (a draft of %s): they are kept, and '
                   'nothing was changed' % draft.get('savedAt'), code='draft',
                   next='save or discard the draft in the workspace\'s page (mapmaker open %s), then apply again' % args.key)
    scene, why = scene_or_none(ws, document)
    with workspace_server.session(ws, timeout=600) as client:
        return apply(ws, folder, owner, ledger, changes, document, data, digest, scene, why, client, result, dry_run)


def apply(ws, folder, owner, ledger, changes, document, data, digest, scene, why, client, result, dry_run=False):
    import piece_sources
    kept_sources = []

    def sources():
        if not kept_sources:
            kept_sources.append(piece_sources.Sources(folder.sources_file, client))
        return kept_sources[0]
    import model_assets
    edit = change_ops.Edit(document, changes, scene, sources=sources, scenes=prepared(ws),
                           paste=scratch_paste(ws, client, folder, changes), assets=model_assets.Assets.of(ws))
    try:
        edit.run()
    except patch_ops.PatchError as error:
        if error.code == 'no-export':
            raise Stop(UNAVAILABLE, '%s (%s)' % (error, why), code='no-export', next='mapmaker prepare %s' % (document.get('source') or {}).get('map'))
        raise Stop(status_of(error.code), '%s. Nothing was changed.' % error, code=error.code)
    candidate = edit.doc
    try:
        validate(body_of(candidate), document['id'])
    except ProjectError as error:
        raise Stop(FAILED, 'the candidate breaks a rule of the editor\'s server: %s Nothing was changed.' % error.message, code='server-rule')
    found = patch_ops.diff(document, candidate)
    for line in edit.done:
        result.note('done', line)
    for line in edit.snapped:
        result.note('snapped', line)
    for line in edit.warnings:
        result.warn('check', line)
    result.data.update(diff=found, counts=patch_ops.counts(found), refs=edit.refs, made=edit.made)
    if edit.paint:
        result.data['paint'] = [dict(row, dryRun=dry_run) for row in edit.paint]
    if dry_run:
        if found['changes']:
            check_compile(ws, document, candidate, result)
        result.revision = document['revision']
        result.data.update(changed=bool(found['changes']), before=dict(revision=result.revision, sha256=digest))
        result.summary = 'Dry run of %s against revision %d. %s. No changes saved.' % (
            changes.operation, result.revision, patch_ops.summary(found) if found['changes'] else 'No changes')
        return result
    if not found['changes']:
        ledger.write(digest=changes.digest, state='done', run=None, before=dict(revision=document.get('revision'), sha256=digest),
                     after=dict(revision=document.get('revision'), sha256=digest), summary='Nothing to change: the working copy is '
                     'as the list asks already.', refs=edit.refs, made=edit.made, changed=False, counts={})
        result.revision = document.get('revision')
        result.data['changed'] = False
        result.summary = 'Nothing to change: the working copy is as the list asks already (no save, no run).'
        return result
    check_compile(ws, document, candidate, result)
    run = folder.new_run()
    run.record.update(command='patch apply', operation=changes.operation, digest=changes.digest,
                      before=dict(revision=document.get('revision'), sha256=digest))
    run.save()
    atomic_files.write_bytes(run.path('before.json'), data)
    run.keep_json('changes.json', changes.value)
    run.keep_json('candidate.json', candidate)
    ledger.write(digest=changes.digest, state='pending', run=run.name, before=dict(revision=document.get('revision'), sha256=digest),
                 candidate=dict(revision=document.get('revision') + 1))
    save(client, ws, document['id'], candidate, document['revision'], result)
    if kept_sources:
        kept_sources[0].save()
    return finish(ws, folder, ledger, run, changes, document, candidate, found, edit.refs, edit.made, owner, result)


def scratch_id(project_id, operation, n):
    """The id of the disposable copy the n-th paste of an operation is made on: the same for a retry, so one an
    interrupted apply left is found and taken away."""
    return str(uuid.uuid5(change_ops.NAMESPACE, '%s:%s:scratch:%d' % (project_id, operation, n)))


def drop_scratch(ws, project_id):
    """A disposable copy taken out of the workspace's projects folder: its file and what the store keeps of it."""
    import shutil
    from projects import ProjectStore
    store = ProjectStore(ws.projects)
    try:
        store.path(project_id).unlink(missing_ok=True)
    except ProjectError:
        pass
    shutil.rmtree(store.state(project_id), ignore_errors=True)


def page_session(client):
    """The editor's page on the workspace's server (a headless browser), for a paste."""
    import page_runner
    return page_runner.PageSession(client)


def scratch_paste(ws, client, folder, changes):
    """paste(candidate, asked): the prefab `asked` names ({prefab, target, deg, corner, tag}) pasted by the editor's own
    page into a disposable copy of the candidate on the workspace's server (its own id, a name and map names of its
    own, no picture), read back, and the copy taken away whatever happened. Gives {done (the page's answer), document
    (the copy after the paste), prefab {id, name, revision, pieces, buildings}}."""
    count = [0]

    def paste(candidate, asked):
        import page_steps
        import prefab_commands
        import prefab_doc
        entry = prefab_commands.find_prefab(prefab_doc.library(client), asked['prefab'])
        prefab = client.get(prefab_doc.prefab_path(entry['id']))
        count[0] += 1
        copy_id = scratch_id(candidate['id'], changes.operation, count[0])
        map_id = (candidate.get('source') or {}).get('map')
        name = ('%s (scratch %s %d)' % (candidate.get('name'), changes.operation, count[0]))[:120]
        drop_scratch(ws, copy_id)
        offer = client.post('/projects/output-names', dict(name=name, map=map_id, target=None))
        if offer.get('conflicts') or not offer.get('output'):
            raise Stop(CONFLICT, 'the workspace\'s server has no map name for the disposable copy %r' % name, code='names')
        body = {k: copy.deepcopy(v) for k, v in candidate.items() if k not in SAVED_KEYS + ('picture', 'created')}
        body.update(id=copy_id, name=name, output=offer['output'])
        try:
            client.save_project(copy_id, body, 0)
            with page_session(client) as page:
                done, = page_steps.paste_prefabs(page, map_id, copy_id, [dict(prefab=entry['id'], target=asked['target'], deg=asked['deg'],
                                                                              corner=asked['corner'], tag=asked['tag'])])
            after = client.project(copy_id)
        finally:
            drop_scratch(ws, copy_id)
        return dict(done=done, document=after, prefab=dict(id=entry['id'], name=entry.get('name'), revision=prefab.get('revision'),
                                                           pieces=len(prefab.get('pieces') or []), buildings=len(prefab.get('buildings') or [])))
    return paste


def finish(ws, folder, ledger, run, changes, document, candidate, found, refs, made, owner, result):
    """After the save: the file read back and held to the candidate, kept in the run, the operation recorded done."""
    after, after_data, after_sha = map_ownership.saved_file(ws, document['id'])
    if not same_as_sent(after, candidate):
        missed = patch_ops.diff(candidate, after)
        raise Stop(FAILED, 'the copy was saved (revision %s), but not as the candidate: %s' % (after.get('revision'), patch_ops.summary(missed)),
                   code='not-as-sent', next='mapmaker diff %s@run:%s:candidate %s' % (folder.key, run.name, folder.key))
    run.keep_saved(after_data)
    run.keep_json('diff.json', found)
    summary = 'Operation %s saved in the working copy as revision %s: %s.' % (changes.operation, after.get('revision'), patch_ops.summary(found))
    ledger.write(digest=changes.digest, state='done', run=run.name, before=dict(revision=document.get('revision'), sha256=run.record['before']['sha256']),
                 after=dict(revision=after.get('revision'), sha256=after_sha), summary=summary, refs=refs, made=made, changed=True,
                 counts=patch_ops.counts(found))
    result.run, result.revision = run.name, after.get('revision')
    result.data.update(run=run.name, before=run.record['before'], after=dict(revision=after.get('revision'), sha256=after_sha), changed=True,
                       retried=False)
    result.summary = summary
    result.keep(run.path('before.json'), 'the copy before')
    result.keep(run.path('project.json'), 'the copy saved')
    result.keep(run.path('diff.json'), 'the whole diff')
    if owner.kind == map_ownership.GENERATOR:
        result.warn('not-generated-state', 'maps/%s is made by its generator: this change is not in it, so mapmaker generate %s now '
                    'stops before it runs (a change by hand); carry it into the generator, or keep patching' % (folder.key, folder.key))
    result.next = review_steps(folder)
    return result


def resume(ws, folder, ledger, kept, document, data, digest, changes, result):
    """An apply cut short after its pending record: finished when its save was made, None when it was not (the list is
    applied afresh), a conflict when the copy moved otherwise."""
    run = map_runs.Run(folder, kept.get('run'))
    candidate_file = run.path('candidate.json')
    if candidate_file.is_file() and run.file.is_file():
        run.load()
        candidate = map_runs.read_json(candidate_file)
        before = kept.get('before') or {}
        if document.get('revision') == (before.get('revision') or 0) + 1 and same_as_sent(document, candidate):
            result.note('resumed', 'operation %s was cut short after its save was made (revision %s): it is finished now, nothing '
                        'sent again' % (changes.operation, document.get('revision')))
            before_doc = map_runs.read_json(run.path('before.json'))
            found = patch_ops.diff(before_doc, candidate)
            result.data.update(diff=found, counts=patch_ops.counts(found))
            owner = map_ownership.classify(folder)
            return finish(ws, folder, ledger, run, changes, before_doc, candidate, found, {}, [], owner, result)
    if digest == changes.sha256:
        result.note('resumed', 'operation %s was cut short before its save: it is applied now' % changes.operation)
        return None
    raise Stop(CONFLICT, 'operation %s was cut short, and the copy is neither as it was nor as the operation saves it (revision %s now): '
               'nothing was changed' % (changes.operation, document.get('revision')), code='interrupted-moved',
               next='mapmaker diff %s@run:%s:before %s shows what changed' % (folder.key, kept.get('run'), folder.key))


def check_compile(ws, document, candidate, result):
    """The editor's compiler on the copy before and the candidate: an error or a record left out that the candidate
    brings stops the list (the Build would refuse it or leave the change out); a new warning is said. Skipped, and
    said, when the export or the game is not at hand."""
    try:
        before, after = compile_document(ws, document), compile_document(ws, candidate)
    except Stop as stop:
        result.skip('compile', 'the candidate was not compiled: %s' % stop.message)
        return
    new, _, gone = compare_reports(before, after)
    blocking = [i for i in new if i[0] in ('error', 'left-out')]
    for level, code, message, where in new:
        if level == 'warning':
            result.warn(code, 'new with this change: %s' % message, where=where)
    if blocking:
        for level, code, message, where in blocking:
            result.error(code, '%s new with this change: %s' % ('left out of a Build' if level == 'left-out' else 'a compile error', message), where=where)
        raise Stop(FAILED, 'the editor\'s compiler %s the candidate: %d new error(s) or record(s) left out. Nothing was changed.'
                   % ('refuses' if any(i[0] == 'error' for i in blocking) else 'leaves part of', len(blocking)), code='compile')
    for level, code, message, where in gone:
        result.note('gone-' + code, 'no longer with this change: %s' % message, where=where)


def editor_of(folder):
    """How a next step names the editor the map is tied to (`--editor`, with its address when it is not the main
    one), so a put suggested after a change never asks another editor than the one the map was fetched from."""
    import project_patch
    url = project_patch.bound_url(folder)
    if not url:
        try:
            url = folder.record().get('editor')
        except Stop:
            url = None
        url = url.get('url') if isinstance(url, dict) else url
    return project_patch.editor_arg(url)


def review_steps(folder):
    published = (folder.published / 'baseline.json').is_file()
    steps = ['mapmaker review %s (the compile of both sides, old warnings told from new)' % folder.key,
             'mapmaker shots top %s' % folder.key,
             'mapmaker build %s --quick, then mapmaker check build %s, mapmaker check cover %s and mapmaker check play %s'
             % (folder.key, folder.key, folder.key, folder.key)]
    if published:
        steps += ['mapmaker diff %s@baseline %s' % (folder.key, folder.key),
                  'mapmaker put %s %s (a preview; --apply only on the user\'s word)' % (folder.key, editor_of(folder))]
    return '; '.join(steps)


# ---- review -------------------------------------------------------------------------------------------------------

@keeping('review')
def run_review(args, result):
    import project_patch
    ws = workspace.current(args)
    folder = map_runs.map_of(ws, args.key)
    record = folder.record()
    document, data, digest = map_ownership.saved_file(ws, record['id'])
    against = args.against or ('%s@baseline' % args.key if (folder.published / 'baseline.json').is_file() else None)
    if against is None:
        raise Stop(USAGE, 'maps/%s has no baseline: say what the copy is compared with (--against <side>, a mapmaker diff side)' % args.key,
                   code='no-baseline')
    label, old = project_patch.load_side(ws, against)
    result.revision = document.get('revision')
    if any('mapIdentity' in d or 'blankBase' in d or 'loadoutArea' in d for d in (document, old)):
        import identity_settings
        result.data['previousIdentity'] = identity_settings.preview(ws, old)
        identity_settings.show(result, ws, document)
    found = patch_ops.diff(old, document)
    before, after = compile_document(ws, old), compile_document(ws, document)
    new, kept, gone = compare_reports(before, after)
    run = map_runs.run_for(folder, document, data)
    run.keep_json('review-%s.json' % ('baseline' if against.endswith('@baseline') else 'against'),
                  dict(against=label, before=before, after=after))
    for level, code, message, where in new:
        result.find('error' if level in ('error', 'left-out') else 'warning', code, 'new with the change: %s%s' % (
            'left out of a Build: ' if level == 'left-out' else '', message), where=where)
    for level, code, message, where in kept:
        result.note('old-' + code, 'in %s too: %s' % (label, message), where=where)
    for level, code, message, where in gone:
        result.note('gone-' + code, 'in %s, no longer: %s' % (label, message), where=where)
    result.run = run.name
    result.data.update(against=label, diff=found, counts=patch_ops.counts(found), compiled=after.get('compiled'),
                       new=[dict(level=i[0], code=i[1], message=i[2], where=i[3]) for i in new],
                       old=len(kept), gone=len(gone))
    result.summary = ('%s against the copy (revision %s): %s. The compile: %d new error(s) or warning(s), %d there before, %d gone.'
                      % (label, document.get('revision'), patch_ops.summary(found), len(new), len(kept), len(gone)))
    result.keep(run.path(('review-%s.json' % ('baseline' if against.endswith('@baseline') else 'against'))), 'both compiles')
    result.next = ('look at the copy (mapmaker shots top %s, eye, sides), quick-build it (mapmaker build %s --quick) and run the checks '
                   'the change touches (mapmaker check build, cover, play %s); the baked build (mapmaker build %s) for the light. '
                   'Then the whole difference, mapmaker diff %s %s, and mapmaker put %s %s shows what would be sent.'
                   % (args.key, args.key, args.key, args.key, against, args.key, args.key, editor_of(folder)))
    if not (folder.published / 'baseline.json').is_file():
        result.next = 'mapmaker validate %s, then review the diff before publishing a new project.' % args.key
    if not args.no_pictures:
        import visual_review
        try:
            visual_review.compare(ws, run, old, document, against, result)
        except Stop as stop:
            if stop.status != UNAVAILABLE:
                raise
            result.skip('comparison-pictures', stop.message)
    return result


# ---- the commands -------------------------------------------------------------------------------------------------

def add_commands(commands):
    p = commands.leaf('inspect', run_inspect, 'List targets in the working copy with their positions, flags and durability',
                      description=(
                          'List what the working copy of a map holds, as things a change list (mapmaker patch apply) can name: '
                          'each with its target (added:<id> for what the project added, base:<actor> for one of the base '
                          'map\'s own, group:<id>, building:<id>, zone:<id>, mission:<n>, or stream:<level>:<actor> with --kind mission), what it is, its names (a piece\'s '
                          'mesh and archetype, a copy\'s those of the piece it copies), its place, '
                          'turn and tile, its box in the world where it is known (or why not), the group holding it (and the outermost), '
                          'the assembly it is part of, its flags, state, size and durability in battle, a made piece\'s game '
                          'materials by zone (materials), and whether the project keeps, moves or '
                          'deletes a base thing. The answer\'s data.copy gives the project\'s id and the copy\'s revision and '
                          'sha256, which a change list is tied to. The base map\'s things need its export in the workspace '
                          '(mapmaker prepare <map>). For a destructible piece, durability gives the setting, '
                          'defaultDurability its original HP or indestructible, and effectiveDurability the result. '
                          'A null default is unknown. Prepare the donor map for a copy. It writes nothing.'))
    p.add_argument('key', help='the map\'s key')
    p.add_argument('--kind', action='append', metavar='<kind>',
                   help='only things of this kind (again for more): %s' % ', '.join(project_view.KIND_WORDS))
    p.add_argument('--text', nargs='+', metavar='<word>', help='only things whose words hold every word, in any case: the target, '
                   'kind, names, the mesh and archetype of a piece (of a copy: of the piece it copies, where its map is '
                   'prepared here), the generator\'s tag, the assembly; a plural or -e ending may be left off (fence finds '
                   'Urb_PG_FencingD)')
    p.add_argument('--tiles', metavar='<i0,j0,i1,j1>', help='only things standing on these tiles (both ends in), or whose box meets them')
    p.add_argument('--level', type=int, metavar='<n>', help='with --tiles: on this level only')
    p.add_argument('--box', metavar='<x0,y0,z0,x1,y1,z1>', help='only things whose box (or place) meets this box of the world')
    p.add_argument('--target', action='append', metavar='<target>', help='these things, each whole (again for more): the '
                   'project\'s record of it and a base thing\'s record in the map\'s export, said as JSON (bounded) and '
                   'whole in data.entries (record, export), its sections\' materials slot by slot (slots: what the '
                   'editor\'s eyedropper takes from a section clicked), and why it has no box where it has none')
    p.add_argument('--all', action='store_true', help='the base map\'s things the project deletes too')
    p.add_argument('--limit', type=int, default=SHOWN, metavar='<n>', help='say at most this many in words (default %d)' % SHOWN)

    commands.group('patch', 'Reviewable changes of a working copy, saved in the workspace only')
    p = commands.leaf('apply', run_apply, 'Make a change list on the working copy, whole or not at all', group='patch',
                      description=(
                          'Make a change list (a JSON file) on the working copy of a map: every change on one candidate, the '
                          'whole candidate checked (each change\'s rules, the server\'s, and the editor\'s compiler where the '
                          'map\'s export and the game are at hand), then saved on the workspace\'s own server with the copy\'s '
                          'revision, or nothing kept. The list is tied to the project and to the copy\'s sha256: a copy changed '
                          'since is a conflict. Its operation\'s name makes it safe to give again: a list applied already '
                          'answers what it did, a list cut short is finished or applied once, and the name given with other '
                          'contents is a conflict. The copy before, the list, the saved file and the whole diff are kept in a new '
                          'run. A paste is the page\'s: it is made on a disposable copy of the project on the same server (a '
                          'headless browser), which is taken away after. Nothing reaches the user\'s editor.\n\n'
                          + change_lists.help_text()))
    p.add_argument('key', help='the map\'s key')
    p.add_argument('changes', help='the change list, a JSON file')
    p.add_argument('--dry-run', action='store_true',
                   help='check the candidate and report its diff without saving the working copy or consuming the operation')

    p = commands.leaf('review', run_review, 'Compile the copy and what it is compared with; tell new warnings from old',
                      description=(
                          'Compile the working copy and the side it is compared with (by default the baseline fetched from the '
                          'user\'s editor, <key>@baseline; --against takes any mapmaker diff side) with the editor\'s own '
                          'compiler, as a Build takes them, and say each error, warning and record left out as new with the '
                          'change, there before, or gone; with the whole diff and the steps of a review (pictures, quick build '
                          'and its checks, the put preview). Both compiles are kept in the copy\'s run.'))
    p.add_argument('key', help='the map\'s key')
    p.add_argument('--no-pictures', action='store_true', help='compile and diff only, omitting the automatic side-by-side editor views and measured play differences')
    p.add_argument('--against', metavar='<side>', help='what the copy is compared with (default: <key>@baseline)')
