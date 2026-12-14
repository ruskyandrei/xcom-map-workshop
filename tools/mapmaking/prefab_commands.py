"""Prefabs placed, taken out, checked and tested (the agent map making plan, sections 4 and 5.3): the commands of the
group `prefab` besides `from-building` and `list` (page_steps.py).

    mapmaker prefab paste <key> <prefab> <x> <y> [z] [--deg N] [--tile]    the page's own paste, recorded in a run
    mapmaker prefab unpaste <key> <prefab or run>                          exactly what that paste made, taken out
    mapmaker prefab delete <prefab>                                        out of the workspace's library
    mapmaker prefab check <prefab>                                         what a test would say, nothing built
    mapmaker prefab test <prefab> [--quick]                                built on the editor's test stage

A paste is the page's (page_steps.paste_prefabs): the prefab's pieces, links, groups and buildings as the editor makes
them, saved by the page. Its run (maps/<key>/runs/<run>/run.json) records `paste`: {prefab {id, name, revision}, target
(game units), deg, tile (when given in tiles), offset, actors, groups, buildings, before and revision (the project's
revisions around it)}, the actors as the page made them and the groups and buildings the save holds that the project
held not before it. `unpaste` takes out exactly those, by their names and ids, never by where they stand: a piece moved
since goes too, a piece the record does not name stays.

A test is the editor's Test in game without its Play: POST /prefab-tests with the saved prefab, followed to its end;
the game is never started. Its record is kept in the workspace as

    .mapmaker/prefab-tests/<prefab id>/<test id>.json
        {test, requestId, prefab {id, name, revision}, snapshotHash, quick, phase, buildId, variant, folder (the built
         package), testFolder, project (the stage's project: the prefab's pieces under the test's names), report (its
         compile report), names {the stage's name of a piece: the prefab's}, translation (prefab space to the stage
         map's space: add it), grid, tile, bounds, size, issues, leftOut, files {name: sha256}, started, seconds}
    .mapmaker/prefab-tests/<prefab id>/request-<request id>.json     a request sent and not yet answered

`test_build(ws, prefab)` gives another check the newest ready test's package, its manifest and its translation, and
refuses one that is not ready, whose package changed or was pruned, or whose prefab was saved again since.
"""
import copy
import datetime
import hashlib
import json
from pathlib import Path
import re
import time
import uuid

from command_results import CONFLICT, FAILED, UNAVAILABLE, USAGE, Result, Stop, progress
from editor_client import EditorError
import game_scene
import map_runs
import page_steps
from page_runner import PageSession
import prefab_doc
import workspace
import workspace_server

TESTS = 'prefab-tests'                      # under the workspace's .mapmaker
RUNNING = ('preparing', 'building')         # a test's phases before its end (prefab_tests.py)
SERVER_KEYS = ('revision', 'savedAt', 'file')
STAGE_SERVER_KEYS = ('file',)               # what a prefab's snapshot for a test leaves out of the saved file


def now():
    """The time a record is made, to the microsecond: two tests of one second still come in their order."""
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%fZ')


# ---- the library ---------------------------------------------------------------------------------------------------

def find_prefab(listed, prefab):
    """The library's entry for `prefab` (its id, else its exact name). Stop when there is none, or several of that
    name."""
    found = [p for p in listed if p.get('id') == prefab] or [p for p in listed if p.get('name') == prefab]
    if not found:
        raise Stop(UNAVAILABLE, 'the workspace\'s prefab library has no prefab %r (it has: %s)'
                   % (prefab, ', '.join(sorted(str(p.get('name')) for p in listed)) or 'none'), code='no-prefab',
                   next='mapmaker prefab list')
    if len(found) > 1:
        raise Stop(CONFLICT, '%d prefabs are called %r: name one by its id (%s)' % (len(found), prefab, ', '.join(p['id'] for p in found)),
                   code='prefab-name')
    return found[0]


def saved_prefab(client, prefab):
    """(library entry, the saved document) of a prefab."""
    entry = find_prefab(prefab_doc.library(client), prefab)
    return entry, client.get(prefab_doc.prefab_path(entry['id']))


def snapshot_of(document):
    """The saved prefab as a test takes it: the whole document as saved, with its revision."""
    return {k: v for k, v in document.items() if k not in STAGE_SERVER_KEYS}


def digest(value):
    """A document's hash as the editor's prefab tests take it (prefab_tests.sha)."""
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode('utf-8')).hexdigest()


# ---- paste ---------------------------------------------------------------------------------------------------------

def target_of(scene, x, y, z, tile):
    """The place a paste goes to in game units: (x, y, z) as given, or tile coordinates and a level from the map's
    grid origin with --tile. A missing z is the grid's floor (level 0). Fractions are kept."""
    origin = scene.origin
    if tile:
        return [origin[0] + game_scene.TILE * x, origin[1] + game_scene.TILE * y, origin[2] + game_scene.LEVEL * (z or 0)]
    return [x, y, origin[2] if z is None else z]


def paste(ws, client, key, prefab, x, y, z=None, deg=0, tile=False, session=PageSession):
    """`mapmaker prefab paste`: one prefab pasted into the workspace's copy of the map by the page, recorded in a new
    run. Gives a Result."""
    folder = map_runs.map_of(ws, key)
    record = folder.record()
    import map_ownership
    map_ownership.require_no_draft(ws, record["id"], key)
    entry = find_prefab(prefab_doc.library(client), prefab)
    before = client.project(record['id'])
    scene = game_scene.scene_of(ws, before)
    target = target_of(scene, x, y, z, tile)
    result = Result('prefab paste', key)
    with session(client) as page:
        done, = page_steps.paste_prefabs(page, record['map'], record['id'],
                                         [dict(prefab=entry['id'], target=target, deg=deg, corner=True, tag=entry.get('name'))])
    after, data = map_runs.saved_file(ws, client, record['id'])
    had = {a['actor'] for a in before.get('added') or []}
    made = sorted(a['actor'] for a in after.get('added') or [] if a['actor'] not in had)
    groups = sorted(g['id'] for g in after.get('groups') or [] if g['id'] not in {g['id'] for g in before.get('groups') or []})
    buildings = sorted(b['id'] for b in after.get('buildings') or []
                       if b.get('id') not in {b.get('id') for b in before.get('buildings') or []})
    if after.get('revision') != (before.get('revision') or 0) + 1:
        result.warn('saved-meanwhile', 'the project went from revision %s to %s over the paste: it was saved by something else '
                    'too, and what the record names as this paste\'s groups and buildings may hold that' % (before.get('revision'), after.get('revision')))
    if set(made) != set(done['actors']):
        result.warn('paste-other-pieces', 'the save after the paste holds %d new piece(s) and the page made %d: the record names '
                    'the page\'s' % (len(made), len(done['actors'])))
    if done['pasted'] < done['of']:
        result.warn('paste-left-out', '%d of the prefab\'s %d pieces were placed' % (done['pasted'], done['of']), entry['name'])
    listed = find_prefab(prefab_doc.library(client), entry['id'])
    if listed.get('revision') != entry.get('revision'):
        result.warn('prefab-moved', 'the prefab was saved again during the paste (revision %s, then %s): the record says the '
                    'first' % (entry.get('revision'), listed.get('revision')), entry['name'])
    run = folder.new_run()
    run.keep_json('before-paste.json', before)
    run.keep_project(after, data)
    run.record['paste'] = dict(prefab=dict(id=entry['id'], name=entry.get('name'), revision=entry.get('revision')), target=target,
                               deg=deg, tile=[x, y, z or 0] if tile else None, corner=True, offset=done.get('offset'),
                               actors=sorted(done['actors']), groups=groups, buildings=buildings, pasted=done['pasted'],
                               of=done['of'], before=before.get('revision'), revision=after.get('revision'), at=now())
    run.save()
    result.revision, result.run = after.get('revision'), run.name
    result.data.update(run.record['paste'])
    result.keep(run.folder / 'run.json', 'the paste\'s record')
    result.summary = '%s (revision %s) pasted at (%s) turned %g degrees: %d piece(s), %d building(s), %d group(s).' % (
        entry.get('name'), entry.get('revision'), ', '.join('%g' % v for v in target), deg, len(done['actors']), len(buildings), len(groups))
    result.next = 'mapmaker prefab unpaste %s %s takes it out again; mapmaker compile %s' % (key, run.name, key)
    return result


# ---- unpaste -------------------------------------------------------------------------------------------------------

def unpasted(document, record):
    """The document without what the paste `record` made: its pieces (by name), its groups and buildings (by id), and
    every membership of them in other groups; a group left with fewer than two members goes, as the editor's own
    reconcile has it, its last member to the group that held it. Gives (document, report): what was taken out, what
    the record names that the document no longer has, and the groups that lost members."""
    out = copy.deepcopy(document)
    actors, groups, buildings = set(record['actors']), set(record.get('groups') or []), set(record.get('buildings') or [])
    added = out.get('added') or []
    present = {a['actor'] for a in added}
    out['added'] = [a for a in added if a['actor'] not in actors]
    for a in out['added']:
        if a.get('partner') in actors: a['partner'] = None
    kept_buildings = [b for b in out.get('buildings') or [] if b.get('id') not in buildings]
    report = dict(pieces=sorted(actors & present), missing=sorted(actors - present),
                  buildings=sorted(buildings & {b.get('id') for b in out.get('buildings') or []}),
                  groups=sorted(groups & {g['id'] for g in out.get('groups') or []}), touched=[], dissolved=[])
    if 'buildings' in out: out['buildings'] = kept_buildings
    gone = {('added', a) for a in actors} | {('group', g) for g in groups} | {('building', b) for b in buildings}
    tree = {}
    for g in out.get('groups') or []:
        if g['id'] in groups: continue
        members = [m for m in g.get('members') or [] if next(iter(m.items()), (None, None)) not in gone]
        if len(members) != len(g.get('members') or []): report['touched'].append(g['id'])
        tree[g['id']] = dict(g, members=members)
    # (only a group that lost members is looked at again: one the paste did not touch stays as it is, whatever it holds)
    todo = list(report['touched'])
    while todo:
        gid = todo.pop(0)
        g = tree.get(gid)
        if g is None or len(g['members']) >= 2: continue
        del tree[gid]
        report['dissolved'].append(gid)
        for parent in tree.values():
            if any(m.get('group') == gid for m in parent['members']):
                parent['members'] = [x for m in parent['members'] for x in (g['members'] if m.get('group') == gid else [m])]
                todo.append(parent['id'])
    if 'groups' in out:
        out['groups'] = [tree[g['id']] for g in out['groups'] if g['id'] in tree]
    report['named'] = still_named(out, actors | groups | buildings)
    return out, report


def still_named(document, names):
    """Where the document still names one of `names` (a field's path), after an unpaste: nothing should."""
    found = []

    def walk(value, where):
        if isinstance(value, dict):
            for k, v in value.items(): walk(v, '%s.%s' % (where, k) if where else k)
        elif isinstance(value, list):
            for i, v in enumerate(value): walk(v, '%s[%d]' % (where, i))
        elif isinstance(value, str) and value in names:
            found.append(where)
    walk({k: v for k, v in document.items() if k not in SERVER_KEYS}, '')
    return found


def find_paste(folder, which):
    """The run of the paste `which` names: a run's name, else the newest paste of a prefab (by name or id) not taken out
    yet. Stop when none is recorded."""
    runs = sorted((p for p in folder.runs.glob('*/run.json')), key=lambda p: p.parent.name, reverse=True)
    pastes = []
    for path in runs:
        run = map_runs.Run(folder, path.parent.name).load()
        if run.record.get('paste'): pastes.append(run)
    for run in pastes:
        if run.name == which: return run
    for run in pastes:
        prefab = run.record['paste']['prefab']
        if which in (prefab.get('id'), prefab.get('name')) and not run.record['paste'].get('unpasted'):
            return run
    listed = ', '.join('%s (%s%s)' % (r.name, r.record['paste']['prefab'].get('name'), ', taken out' if r.record['paste'].get('unpasted') else '')
                       for r in pastes[:8])
    raise Stop(UNAVAILABLE, 'the map %r has no recorded paste %r%s' % (folder.key, which, ' (its pastes: %s)' % listed if listed else ''),
               code='no-paste', next='mapmaker prefab paste %s <prefab> <x> <y>' % folder.key)


def unpaste(ws, client, key, which):
    """`mapmaker prefab unpaste`: the recorded paste taken out of the saved project, saved with the revision it was
    read at, read back and kept in a new run. Gives a Result."""
    folder = map_runs.map_of(ws, key)
    record = folder.record()
    import map_ownership
    map_ownership.require_no_draft(ws, record["id"], key)
    run = find_paste(folder, which)
    paste_record = run.record['paste']
    if paste_record.get('unpasted'):
        raise Stop(CONFLICT, 'the paste of run %s was taken out already (in run %s)' % (run.name, paste_record['unpasted'].get('run')),
                   code='unpasted')
    result = Result('prefab unpaste', key)
    current = client.project(record['id'])
    document, report = unpasted(current, paste_record)
    if not report['pieces'] and not report['buildings'] and not report['groups']:
        raise Stop(FAILED, 'nothing the paste of run %s made is in the project any more: nothing to take out' % run.name,
                   code='nothing-left')
    body = {k: v for k, v in document.items() if k not in SERVER_KEYS}
    try:
        saved = client.save_project(record['id'], body, current['revision'], require=dict(drafts='none'))
        revision = saved.get('revision')
    except EditorError as error:
        if error.conflict:
            raise Stop(CONFLICT, 'the project was saved since it was read (revision %s): nothing was taken out' % current['revision'],
                       next='mapmaker prefab unpaste %s %s again' % (key, which), code='project-moved')
        if not error.unanswered:
            raise Stop(FAILED, 'the server refused the project without the paste: %s' % error.message)
        # the answer was lost, not necessarily the save: the server's copy decides, and nothing is sent again
        revision = None
    after, data = map_runs.saved_file(ws, client, record['id'])
    if revision is None:
        if after.get('revision') != current['revision'] + 1:
            raise Stop(FAILED, 'the answer to the save was lost and the server holds revision %s: whether the paste was taken out '
                       'is for the next read to say' % after.get('revision'), code='lost-answer',
                       next='mapmaker prefab unpaste %s %s again' % (key, which))
        result.note('lost-answer', 'the save\'s answer was lost; the server\'s copy was read back instead')
    elif after.get('revision') != revision:
        raise Stop(CONFLICT, 'the server holds revision %s, not the revision %s this save made' % (after.get('revision'), revision),
                   code='project-moved')
    if strip(after) != strip(body):
        raise Stop(FAILED, 'the saved project is not the one sent without the paste', code='saved-differs')
    new = folder.new_run()
    new.keep_project(after, data)
    new.record['unpaste'] = dict(run=run.name, prefab=paste_record['prefab'], pieces=report['pieces'], groups=report['groups'],
                                 buildings=report['buildings'], before=current['revision'], revision=after.get('revision'), at=now())
    new.save()
    paste_record['unpasted'] = dict(run=new.name, revision=after.get('revision'), at=now())
    run.save()
    for name in report['missing']:
        result.note('gone-already', 'a piece of the paste was no longer in the project', game_scene.short(name))
    for gid in report['touched']:
        result.warn('group-member', 'a group the paste did not make held its pieces: they left it', gid)
    for gid in report['dissolved']:
        result.warn('group-dissolved', 'a group left with fewer than two members went, its last member to the group that held it', gid)
    for where in report['named']:
        result.warn('still-named', 'the project still names a piece, group or building of the paste', where)
    result.revision, result.run = after.get('revision'), new.name
    result.data.update(new.record['unpaste'], missing=report['missing'])
    result.keep(new.folder / 'project.json', 'the saved project')
    result.summary = 'The paste of %s (run %s) taken out: %d piece(s), %d building(s), %d group(s).' % (
        paste_record['prefab'].get('name'), run.name, len(report['pieces']), len(report['buildings']), len(report['groups']))
    return result


def strip(document):
    return {k: v for k, v in document.items() if k not in SERVER_KEYS + ('created',)}


# ---- delete --------------------------------------------------------------------------------------------------------

def delete(client, prefab):
    """`mapmaker prefab delete`: one prefab taken out of the workspace's own library (the user's library is never
    touched: the workspace's server holds this one), by its id or its exact name; a name two prefabs have is refused.
    The server keeps the file in the library's .workshop/deleted folder."""
    entry = find_prefab(prefab_doc.library(client), prefab)
    try:
        answer = client.delete(prefab_doc.prefab_path(entry['id']))
    except EditorError as error:
        if error.unanswered: raise
        raise Stop(FAILED, 'the server did not delete the prefab %r: %s' % (entry.get('name'), error.message), code='not-deleted')
    if any(p.get('id') == entry['id'] for p in prefab_doc.library(client)):
        raise Stop(FAILED, 'the server still lists the prefab %r after deleting it' % entry.get('name'), code='not-deleted')
    result = Result('prefab delete', entry.get('name'))
    result.revision = entry.get('revision')
    result.data.update(id=entry['id'], name=entry.get('name'), revision=entry.get('revision'), kept=answer.get('kept'))
    result.summary = 'The prefab %s (revision %s, id %s) is out of the workspace\'s library; its file is kept in %s.' % (
        entry.get('name'), entry.get('revision'), entry['id'], answer.get('kept') or 'the library\'s .workshop\\deleted folder')
    result.next = 'mapmaker prefab list'
    return result


# ---- check ---------------------------------------------------------------------------------------------------------

def stage_map():
    import paths
    paths.use('editor')
    import prefab_stage
    return prefab_stage.MAP


STAGE_NAME = re.compile(r'PrefabTest_copy\d+')


def names_by_order(snapshot, issues):
    """The stage's names for the prefab's pieces where nothing is left out: the stage names the n-th piece it builds
    PrefabTest_copy<n> (prefab_stage.make_project). With a piece left out the order is the stage's own: no names."""
    if any(row.get('leftOut') for row in issues or []):
        return {}
    return {'PrefabTest_copy%d' % k: game_scene.short(p['actor']) for k, p in enumerate(snapshot.get('pieces') or [], 1)}


def names_by_id(project, test_id, snapshot):
    """The stage's names for the prefab's pieces, exactly, from the test's own project: each record's id is made from the
    test's id and the prefab piece's name (prefab_stage.make_project)."""
    space = uuid.UUID(test_id)
    ids = {str(uuid.uuid5(space, 'actor:' + p['actor'])): game_scene.short(p['actor']) for p in snapshot.get('pieces') or []}
    return {game_scene.short(a['actor']): ids[a['id']] for a in project.get('added') or [] if a.get('id') in ids}


def named_issues(issues, names):
    """The issues with the stage's names of pieces put back as the prefab's own, and a piece named where none was."""
    out = []
    for row in issues or []:
        row = dict(row)
        message = row.get('message') or ''
        if names:
            row['message'] = STAGE_NAME.sub(lambda m: names.get(m.group(0), m.group(0)), message)
            if not row.get('actor'):
                first = STAGE_NAME.search(message)
                if first and first.group(0) in names: row['actor'] = names[first.group(0)]
        out.append(row)
    return out


def issue_findings(result, issues):
    """A test's issues as findings: a piece left out is an error (it is not built); a piece of a changed map matched by
    its recipe is to judge (does it look the same); every other is the editor's warning (what the game may show or play
    wrong)."""
    for row in issues or []:
        where = game_scene.short(row.get('actor')) if row.get('actor') else None
        if row.get('leftOut'):
            result.error(row.get('code') or 'left-out', row.get('message') or '', where)
        elif row.get('code') == 'donor-changed':
            result.judge(row['code'], row.get('message') or '', where)
        else:
            result.warn(row.get('code') or 'warning', row.get('message') or '', where)


GRID_EDGE = 1.0         # a part reaching no more than this out of the grid's heights reaches none
FOOT = 17.0             # a piece reaching no more than this under the grid's bottom stands on it as the game's own do:
                        # its walls' feet go 16 under the floor they stand on, a crate's box a few units


def outside_heights(client, snapshot, names):
    """{name: (bottom, top)} of each piece or building the server's measure names as reaching out of the grid's
    heights: a piece measured on its own (the server's measure of a prefab holding it alone), a building by its boxes
    (its bottom, its top, and 'piece' or 'building')."""
    out = {}
    for name in names:
        piece = next((p for p in snapshot.get('pieces') or [] if p.get('actor') == name), None)
        if piece is not None:
            alone = dict(snapshot, pieces=[piece], buildings=[], groups=[])
            try:
                b = client.post('/prefabs/size', {'document': alone}, timeout=600).get('bounds')
            except EditorError as error:
                if error.unanswered: raise
                continue
            if isinstance(b, list) and len(b) == 6:
                out[name] = (b[2], b[5], 'piece')
            continue
        boxes = [box for bld in snapshot.get('buildings') or [] if name in (bld.get('name'), bld.get('id'))
                 for floor in bld.get('floors') or [] for box in floor.get('boxes') or []]
        if boxes:
            out[name] = (min(box[2] for box in boxes), max(box[5] for box in boxes), 'building')
    return out


def size_findings(result, size, heights=None):
    """What the server's measure of a prefab says: a piece that can't be measured stops a paste; one reaching out of
    the grid is to judge, but one that reaches no more than GRID_EDGE out, or a piece whose foot goes no more than
    FOOT under the grid's bottom (`heights`: outside_heights), which is noted in one line: the game's own walls,
    crates and deck plates stand that way on every map."""
    from prefab_bounds import GRID_TOP
    heights = heights or {}
    for actor in size.get('unknown') or []:
        result.error('unmeasured', 'its geometry can\'t be read: the page pastes no prefab with such a piece', game_scene.short(actor))
    edge = []
    for actor in size.get('outside') or []:
        z = heights.get(actor)
        under = FOOT if z is not None and z[2:] == ('piece',) else GRID_EDGE
        if z is not None and z[0] >= -under and z[1] <= GRID_TOP + GRID_EDGE:
            edge.append((actor, z))
            continue
        result.judge('outside-grid', 'it reaches out of the tile grid\'s heights, where there are no tiles%s'
                     % (' (from %.1f to %.1f; the grid is 0 to %d)' % (z[0], z[1], GRID_TOP) if z else ''), game_scene.short(actor))
    if edge:
        result.note('grid-edge', '%d part(s) reach a little out of the grid\'s heights, as the game\'s own pieces stand (a '
                    'piece\'s foot up to %g under the bottom, anything up to %g out): %s%s' % (
                        len(edge), FOOT, GRID_EDGE, ', '.join('%s from %.2f' % (game_scene.short(a), z[0]) for a, z in edge[:6]),
                        '' if len(edge) <= 6 else ', and %d more' % (len(edge) - 6)))
    for words in size.get('warnings') or []:
        result.warn('size', words)


def check(ws, client, prefab):
    """`mapmaker prefab check`: what a test of the saved prefab would say, without building it."""
    entry, document = saved_prefab(client, prefab)
    snapshot = snapshot_of(document)
    result = Result('prefab check', entry.get('name'))
    result.revision = document.get('revision')
    game_scene.ensure_library(client)       # (the stage reads the prefab's pieces through the library of the game's maps)
    size = client.post('/prefabs/size', {'document': snapshot}, timeout=600)
    size_findings(result, size, outside_heights(client, snapshot, size.get('outside') or []))
    answer = client.post('/prefab-tests/check', {'snapshot': snapshot}, timeout=600)
    if not answer.get('ready'):
        progress('preparing the test stage (%s) for the check' % stage_map())
        game_scene.ensure_export(client, stage_map())
        answer = client.post('/prefab-tests/check', {'snapshot': snapshot}, timeout=600)
    if not answer.get('ready'):
        result.skip('stage-unprepared', answer.get('message') or 'the test stage is not prepared', next='mapmaker prepare %s' % stage_map())
        result.summary = 'Not checked: the test stage could not be prepared.'
        return result
    if answer.get('refused'):
        result.error('refused', 'a test would not start: %s' % answer['refused'])
    issue_findings(result, named_issues(answer.get('issues'), names_by_order(snapshot, answer.get('issues'))))
    result.data.update(id=entry['id'], tiles=size.get('tiles'), bounds=size.get('bounds'), stage=answer.get('stage'),
                       leftOut=answer.get('leftOut'), issues=answer.get('issues'))
    result.summary = '%s by %s tiles; a test would %s%s.' % (
        *(size.get('tiles') or ['?', '?']), 'not start' if answer.get('refused') else 'build it',
        ', leaving %d piece(s) out' % answer['leftOut'] if answer.get('leftOut') else ' whole')
    result.next = 'mapmaker prefab test %s --quick' % page_steps.quoted(prefab)
    return result


# ---- test ----------------------------------------------------------------------------------------------------------

def tests_folder(ws, prefab_id):
    return ws.state / TESTS / prefab_id


def pending(ws, prefab_id, snapshot_hash, quick):
    """A request for a test of this very snapshot sent before and never answered, or None."""
    for path in sorted(tests_folder(ws, prefab_id).glob('request-*.json')):
        kept = map_runs.read_json(path)
        if kept.get('snapshotHash') == snapshot_hash and kept.get('quick') == quick:
            return path, kept
    return None


def start_test(ws, client, prefab_id, snapshot, quick):
    """The test asked for, once: (the server's answer, the request's file, its id). A request whose answer was lost is sent
    again as it was (the same request id and contents): the server then answers with the test that request started,
    if it got there, and starts none twice."""
    snapshot_hash = digest(snapshot)
    found = pending(ws, prefab_id, snapshot_hash, quick)
    if found:
        path, kept = found
        progress('a request for this test was sent before without an answer: asking again with the same request')
    else:
        kept = dict(requestId=str(uuid.uuid4()), quick=quick, snapshotHash=snapshot_hash, revision=snapshot.get('revision'), sent=now())
        path = map_runs.write_json(tests_folder(ws, prefab_id) / ('request-%s.json' % kept['requestId']), kept)
    request = dict(snapshot=snapshot, requestId=kept['requestId'], quick=quick)
    for attempt in range(2):
        try:
            return client.post('/prefab-tests', request, timeout=120), path, kept['requestId']
        except EditorError as error:
            if error.conflict:
                body = error.body if isinstance(error.body, dict) else {}
                path.unlink(missing_ok=True)
                raise Stop(CONFLICT, 'the server is busy: %s' % error.message, code=body.get('code') or 'busy',
                           next='wait for it to end, then mapmaker prefab test again')
            if not error.unanswered:
                path.unlink(missing_ok=True)
                raise Stop(FAILED, 'the server refused the test: %s' % error.message, code='test-refused')
            if attempt:
                raise Stop(UNAVAILABLE, 'no answer to the test\'s request (%s); it is kept and sent again as it was by the next '
                           'mapmaker prefab test, so no second test starts' % error.message, code='lost-answer',
                           next='mapmaker prefab test %s%s' % (prefab_id, ' --quick' if quick else ''))
            progress('no answer to the test\'s request: reading what the server did with it')


def test(ws, client, prefab, quick=True, wait=None):
    """`mapmaker prefab test`: the saved prefab built on the editor's test stage, followed to its end (never played),
    its record kept. Gives a Result."""
    import installs
    entry, document = saved_prefab(client, prefab)
    snapshot = snapshot_of(document)
    result = Result('prefab test', entry.get('name'))
    result.revision = document.get('revision')
    game_scene.ensure_library(client)       # (the stage reads the prefab's pieces through the library of the game's maps)
    began = time.monotonic()
    view, request_file, request_id = start_test(ws, client, entry['id'], snapshot, quick)
    test_id = view.get('id')
    if (view.get('source') or {}).get('revision') != document.get('revision') or (view.get('source') or {}).get('id') != entry['id']:
        raise Stop(CONFLICT, 'the server answered with a test of %s, not of revision %s of this prefab'
                   % (json.dumps(view.get('source')), document.get('revision')), code='other-test')
    progress('test %s: %s' % (test_id, view.get('phase')))
    wait = wait or (1800 if quick else 4 * 3600)
    seen = [view.get('phase')]

    def said(answer):
        if answer.get('phase') != seen[0]:
            seen[0] = answer.get('phase')
            progress('  %s' % seen[0])

    try:
        view, _ = client.follow('/prefab-tests/%s.json' % test_id, lambda a: a.get('phase') not in RUNNING and a, wait,
                                every=2, progress=said)
    except TimeoutError:
        raise Stop(FAILED, 'the test did not end in %d seconds; it goes on in the server' % wait, code='timeout',
                   next='mapmaker prefab test %s%s follows the same test' % (page_steps.quoted(prefab), ' --quick' if quick else ''))
    request_file.unlink(missing_ok=True)
    seconds = round(time.monotonic() - began, 1)
    folder = tests_folder(ws, entry['id'])
    test_folder = ws.builds / '.prefab-tests' / test_id.replace('-', '')[:12]
    try:
        names = names_by_id(map_runs.read_json(test_folder / 'project.json'), test_id, snapshot)
    except (OSError, ValueError):
        names = names_by_order(snapshot, view.get('issues'))     # (a test that failed before its project was written)
    issue_findings(result, named_issues(view.get('issues'), names))
    record = dict(test=test_id, requestId=request_id, prefab=dict(id=entry['id'], name=entry.get('name'), revision=document.get('revision')),
                  snapshotHash=view.get('snapshotHash'), quick=quick, phase=view.get('phase'), buildId=view.get('buildId'),
                  variant=view.get('variant'), testFolder=str(test_folder), translation=(view.get('placement') or {}).get('translation'),
                  grid=(view.get('placement') or {}).get('grid'), tile=(view.get('placement') or {}).get('tile'),
                  bounds=(view.get('placement') or {}).get('bounds'), size=view.get('size'), issues=view.get('issues'),
                  leftOut=view.get('leftOut'), names=names, started=view.get('createdAt'), seconds=seconds, at=now())
    if view.get('phase') != 'ready':
        map_runs.write_json(folder / ('%s.json' % test_id), record)
        raise Stop(FAILED, 'the test %s: %s' % (view.get('phase'), '; '.join(i.get('message') or '' for i in view.get('issues') or [])[:600]
                                                 or 'no reason given'), code='test-' + str(view.get('phase')),
                   next='mapmaker prefab check %s names what the stage refuses' % page_steps.quoted(prefab), test=test_id)
    package = test_folder / 'artifacts' / view['variant']
    try:
        manifest, files = installs.read_package(package)
    except (OSError, ValueError, installs.InstallError) as error:
        raise Stop(FAILED, 'the test is ready but its package can\'t be read (%s)' % error, code='no-package')
    if (manifest.get('buildId') != view.get('buildId') or (manifest.get('project') or {}).get('id') != test_id
            or bool(manifest.get('quick')) != bool(quick) or (manifest.get('prefabTest') or {}).get('snapshotHash') != view.get('snapshotHash')):
        raise Stop(CONFLICT, 'the package in the test\'s folder is not that test\'s build', code='stale-build')
    record.update(folder=str(package), project=str(test_folder / 'project.json'), report=str(test_folder / 'compile-report.json'),
                  files={src.name: sha for src, _, sha in files})
    kept = map_runs.write_json(folder / ('%s.json' % test_id), record)
    megabytes = round(sum(f.stat().st_size for f in package.rglob('*') if f.is_file()) / 1e6, 1)
    result.data.update(record, megabytes=megabytes)
    result.keep(kept, 'the test\'s record')
    result.keep(package, 'the built package')
    result.summary = ('A %s test build of %s (revision %s) in %.0f seconds: %s, %.1f MB, on a %s by %s tile stage, the prefab\'s '
                      'origin at (%s) of the stage map.' % (
                          'quick' if quick else 'full (lit)', entry.get('name'), document.get('revision'), seconds, view['variant'],
                          megabytes, *(record['grid'] or ['?', '?']), ', '.join('%g' % v for v in record['translation'] or [])))
    result.note('stage', stage_words(record['translation'], record.get('tile')))
    name = page_steps.quoted(entry.get('name') or entry['id'])
    result.next = ('mapmaker check build --prefab %s, then mapmaker check cover --prefab %s (they read this build); Play in '
                   'game stays the user\'s' % (name, name))
    return result


def stage_words(translation, tile=None):
    """How a prefab test's places and tiles turn into the prefab's own, in words: the stage map's places are the
    prefab's plus the translation (game units, added), and its tiles count from the stage's corner, the prefab's tile
    (0, 0) being the stage's `tile`."""
    t = [round(v, 2) + 0.0 for v in translation or [0, 0, 0]]
    words = ('a prefab test: places are the stage map\'s, a prefab place plus the translation (%g, %g, %g) in game units '
             '(x and y across, z up), so take %g from x, %g from y and %g from z for the prefab\'s own' % (*t, *t))
    if tile:
        words += ('; tiles count from the stage\'s corner, the prefab\'s tile (0, 0) being the stage\'s (%d, %d), so take %d '
                  'from i and %d from j for the prefab\'s own tile' % (tile[0], tile[1], tile[0], tile[1]))
    return words


def test_records(ws, prefab_id):
    """The prefab's kept test records, newest first."""
    out = []
    for path in tests_folder(ws, prefab_id).glob('*.json'):
        if path.name.startswith('request-'): continue
        try: out.append(map_runs.read_json(path))
        except (OSError, ValueError): continue
    return sorted(out, key=lambda r: r.get('at') or '', reverse=True)


def test_build(ws, prefab, client=None):
    """The newest ready test of a prefab, for a check that reads its build: (the package's folder, its manifest, the
    translation from prefab space to the stage map's: [dx, dy, dz], added). `prefab`: its name or id. Stop
    (unavailable) when it has no ready test or its package is gone; (conflict, code `stale-test`) when the prefab was
    saved again since or the package is no longer that test's. Reads the workspace's prefab library from its folder
    when no `client` is given. The record itself (the stage's project, which names the prefab's pieces under the
    test's names) is `test_records(ws, id)[0]`."""
    import installs
    if client is not None:
        entry = find_prefab(prefab_doc.library(client), prefab)
    else:
        import prefabs
        entry = find_prefab(prefabs.PrefabStore(ws.prefabs).list(), prefab)
    records = [r for r in test_records(ws, entry['id']) if r.get('phase') == 'ready']
    if not records:
        raise Stop(UNAVAILABLE, 'the prefab %r has no ready test build' % entry.get('name'), code='no-test',
                   next='mapmaker prefab test %s --quick' % page_steps.quoted(prefab))
    record = records[0]
    if record['prefab'].get('revision') != entry.get('revision'):
        raise Stop(CONFLICT, 'the prefab %r was saved again since its test (tested revision %s, saved revision %s): what that test '
                   'built is stale' % (entry.get('name'), record['prefab'].get('revision'), entry.get('revision')), code='stale-test',
                   next='mapmaker prefab test %s --quick' % page_steps.quoted(prefab))
    folder = Path(record['folder'])
    try:
        manifest, files = installs.read_package(folder)
    except (OSError, ValueError, installs.InstallError) as error:
        raise Stop(UNAVAILABLE, 'the test %s\'s package is gone (%s): the editor keeps tests seven days, the newest 20'
                   % (record['test'], error), code='no-package', next='mapmaker prefab test %s --quick' % page_steps.quoted(prefab))
    # (a test is told by its own identity, never a map build's: the test's id as the stage project's, its snapshot, quick
    # or full, its build's id and files)
    if (manifest.get('buildId') != record.get('buildId') or {src.name: sha for src, _, sha in files} != record.get('files')
            or (manifest.get('project') or {}).get('id') != record['test'] or bool(manifest.get('quick')) != bool(record.get('quick'))
            or (manifest.get('prefabTest') or {}).get('snapshotHash') != record.get('snapshotHash')):
        raise Stop(CONFLICT, 'the package of test %s is no longer the one it built' % record['test'], code='stale-test',
                   next='mapmaker prefab test %s --quick' % page_steps.quoted(prefab))
    return folder, manifest, list(record['translation'])


# ---- commands ------------------------------------------------------------------------------------------------------

def run_paste(args):
    ws = workspace.current(args)
    with workspace_server.session(ws, timeout=600) as client:
        return paste(ws, client, args.key, args.prefab, args.x, args.y, args.z, args.deg, args.tile)


def run_unpaste(args):
    ws = workspace.current(args)
    with workspace_server.session(ws) as client:
        return unpaste(ws, client, args.key, args.which)


def run_check(args):
    ws = workspace.current(args)
    with workspace_server.session(ws, timeout=600) as client:
        return check(ws, client, args.prefab)


def run_delete(args):
    ws = workspace.current(args)
    with workspace_server.session(ws) as client:
        return delete(client, args.prefab)


def run_test(args):
    ws = workspace.current(args)
    if args.wait is not None and args.wait <= 0:
        raise Stop(USAGE, '--wait is a number of seconds over 0')
    with workspace_server.session(ws, timeout=600) as client:
        return test(ws, client, args.prefab, quick=args.quick, wait=args.wait)


def add_commands(commands):
    commands.group('prefab', 'Prefabs: a building saved as one, pasted, checked and tested')
    p = commands.leaf('paste', run_paste, 'Paste a prefab into the workspace\'s copy of a map with the page\'s own paste',
                      group='prefab', description='Open the map\'s project headless, paste one prefab of the workspace\'s library '
                      'with the editor\'s own paste (its pieces, links, groups and buildings as the editor makes them) and '
                      'save. The prefab\'s own corner (its footprint\'s low corner at its ground) goes to the place given; '
                      'turned a whole number of quarter turns, the turned footprint\'s low corner goes there. The paste is '
                      'recorded in a new run: mapmaker prefab unpaste takes exactly it out again.')
    p.add_argument('key', help='the map\'s key')
    p.add_argument('prefab', help='the prefab\'s name or id (mapmaker prefab list)')
    p.add_argument('x', type=float, help='where its corner goes across: game units, or a tile with --tile (fractions kept)')
    p.add_argument('y', type=float, help='the same along y')
    p.add_argument('z', type=float, nargs='?', help='its ground: game units, or a level with --tile (default: the grid\'s floor)')
    p.add_argument('--deg', type=float, default=0, help='its turn about the vertical, from x toward y, in degrees (any; default 0)')
    p.add_argument('--tile', action='store_true', help='x and y are tiles of the map\'s grid and z a level (64 units)')
    p = commands.leaf('unpaste', run_unpaste, 'Take a recorded paste out of the workspace\'s copy of a map',
                      group='prefab', description='Take out of the saved project exactly what one recorded paste made: its '
                      'pieces by their names, its groups and buildings by their ids, wherever they stand now; a piece the '
                      'record does not name stays. Saved with the revision the project was read at, so a save made meanwhile '
                      'is a conflict, not lost.')
    p.add_argument('key', help='the map\'s key')
    p.add_argument('which', metavar='prefab-or-run', help='the run of the paste (mapmaker runs <key>), or the prefab\'s name or id: '
                   'its newest paste not taken out')
    p = commands.leaf('delete', run_delete, 'Take a prefab out of the workspace\'s library',
                      group='prefab', description='Take one prefab out of the workspace\'s own prefab library (the user\'s '
                      'library is never touched), by its id or its exact name; a name two prefabs have is refused, so name '
                      'one by its id (mapmaker prefab list). The workspace\'s server keeps the file in the library\'s '
                      '.workshop\\deleted folder. A map that pasted it keeps what was pasted.')
    p.add_argument('prefab', help='the prefab\'s name or id')
    p = commands.leaf('check', run_check, 'Say what a test of a prefab would say, without building it',
                      group='prefab', description='Ask the workspace\'s server what Test in game would say of the saved prefab, '
                      'nothing built: the pieces it would leave out (errors), what the game may show or play wrong '
                      '(warnings), pieces of a changed map matched by their recipes and parts reaching out of the grid (to '
                      'judge). Prepares the test stage map the first time.')
    p.add_argument('prefab', help='the prefab\'s name or id')
    p = commands.leaf('test', run_test, 'Build a prefab on the editor\'s test stage and keep where the build lies',
                      group='prefab', description='Build the saved prefab on the editor\'s blank test stage, as Test in game does, '
                      'and follow it to its end; the game is never started. The test\'s id, the stage\'s translation (prefab '
                      'space to the stage map\'s) and its built package are kept in .mapmaker/prefab-tests/<prefab id>/, '
                      'where the cover and shape checks read them. A request whose answer was lost is sent again as it was, '
                      'so no second test starts; a server that is building is a conflict.')
    p.add_argument('prefab', help='the prefab\'s name or id')
    p.add_argument('--quick', action='store_true', help='without baking the lighting (seconds, not minutes)')
    p.add_argument('--wait', type=int, metavar='<seconds>', help='how long to follow it (default: 1800 quick, 14400 full)')
