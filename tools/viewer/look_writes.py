"""Saved looks, read and written from the page (the asset library plan, 12.4 and 10.1; mock 8A; stage M6; contracts
section 27j): what a look saved from a wall would keep, Save as look, the listing the Assets side and the picker show,
one look, a look given to walls, Rename, Duplicate, favourites and Delete. Restore and the deleted list are
asset_writes.py's (each row with its kind). viewer.py's handle_assets routes them, every write behind the server's
same-origin check; each write names the look in the editor log (`asset` lines, assetKind 'look'). The rule of what a
look keeps is saved_looks.py's: the page keeps none of it.

    GET    /assets/looks.json?q=<words>             {version, looks: [row], left, folder, deleted}: a row is the store's
                                                    summary with its `choices`, `base` (saved_looks.base_of), its
                                                    materials' rows (each zone's material and whether the library holds
                                                    it), `keeps` (the words), `favourite` and `drawn` (what its sample
                                                    shows: its digest and the content of each material from pictures
                                                    it names, asset_page.drawn_of), which its picture is kept by;
                                                    `left` the fields of a
                                                    wall's numbers a look leaves to each wall (saved_looks.LEFT), which
                                                    the page's In this map compares by
    GET    /assets/looks/<id>.json                  one look: the row, its `record` and its `leaves`
    POST   /assets/looks/draft.json {generated}     what a look saved from this wall would keep ({choices, base,
                                                    materials, keeps, leaves, notes}): nothing is written
    POST   /assets/looks.json {name, tags?, setting?, licence?, credits?, generated}
                                                    the wall's look saved as a new look (201 {kind, id, name, revision,
                                                    digest, notes}); a material from pictures the library does not hold is
                                                    a note, never a refusal
    POST   /assets/looks/applied.json {look: <id>, targets: [generated]}
                                                    the look given to each wall's request (saved_looks.applied): {look
                                                    {id, revision, name, base, choices}, applied [{generated, notes}]};
                                                    a target that can't take it is {problem {code, words}} in its place
    PUT    /assets/looks/<id>.json {expectedRevision, changes {name?, tags?, setting?, licence?, credits?}}
                                                    its next revision (a rename); 409 code conflict with `revision`
    POST   /assets/looks/<id>/duplicate {name?}     a copy, "<name> copy", at revision 1 (201)
    POST   /assets/looks/<id>/favourite {on}
    DELETE /assets/looks/<id>.json?expectedRevision=<n>   moved to the deleted assets: the walls given it keep their own
                                                    copy of its choices
"""
import sys
import time
from pathlib import Path

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))     # tools/paths.py
import asset_store  # noqa: E402
import asset_writes  # noqa: E402
import editor_log  # noqa: E402
import saved_looks  # noqa: E402
from projects import ProjectError  # noqa: E402

VERSION = 1
EDITABLE = ('name', 'tags', 'setting', 'licence', 'credits')
TARGETS_MOST = 256          # walls one request gives a look to (a room's, a selection's)


def _log(do, aid, **fields):
    editor_log.write('asset', do=do, assetKind='look', id=aid, **{k: v for k, v in fields.items() if v is not None})


def _names(store):
    """{material id: name} of the library's materials from pictures, and {id: revision}."""
    names, revisions = {}, {}
    for row in store.list('material') if store is not None else []:
        if row.get('state') == 'ok':
            names[row['id']], revisions[row['id']] = row.get('name') or row['id'], row.get('revision')
    return names, revisions


def material_rows(store, choices, held=None):
    """Each material the look names: {zone, game} or {zone, asset, revision, name, state}, a material from pictures'
    state `held` (the library holds it at that revision or a later one) or `missing`."""
    names, revisions = held or _names(store)
    out = []
    for zone, m in saved_looks.references(choices):
        if 'game' in m:
            out.append(dict(zone=zone, game=m['game']))
            continue
        have = revisions.get(m.get('asset'))
        out.append(dict(zone=zone, asset=m.get('asset'), revision=m.get('revision'), name=names.get(m.get('asset')),
                        state='held' if have is not None and have >= (m.get('revision') or 0) else 'missing'))
    return out


def missing_notes(rows):
    """A note for each material from pictures the library does not hold (a warning: the look keeps the reference)."""
    return [dict(code='look-material-missing', zone=r['zone'], asset=r['asset'],
                 words='%s names the material %s, which your library does not hold: the look keeps it by reference, and '
                       'a wall given the look draws its look\'s own material there until it is in your library'
                       % (zone_words(r['zone']), r['asset']))
            for r in rows if r.get('state') == 'missing']


def zone_words(zone):
    """A zone's key in words: "Face 1's surface", "Its trim"."""
    X, _, part = zone.partition('.')
    return ('Face %d\'s %s' % (1 if X == 'A' else 2, part)) if part else 'Its %s' % zone


def _row(store, summary, held=None, starred=(), memo=None):
    row = dict(summary)
    if summary.get('state') != 'ok':
        return row
    try:
        record = store.load('look', summary['id'])
    except ProjectError as error:
        return dict(row, state='unreadable', error=error.message)
    choices = record['choices']
    held = held or _names(store)
    import asset_page
    rows = material_rows(store, choices, held)
    digest = asset_store.content_digest('look', record, {})
    row.update(choices=choices, base=saved_looks.base_of(choices), materials=rows,
               keeps=saved_looks.words(choices, held[0])['keeps'], licence=record.get('licence'),
               credits=record.get('credits'), digest=digest,
               drawn=asset_page.drawn_of(store, digest, [r['asset'] for r in rows if r.get('asset')], memo))
    if 'look/' + summary['id'] in starred:
        row['favourite'] = True
    return row


def listing(store, words=()):
    """The Assets side's Looks and the picker's (the module's notes)."""
    left = sorted(saved_looks.LEFT)
    if store is None:
        return dict(version=VERSION, looks=[], left=left, folder=False, deleted=0)
    held, starred, memo = _names(store), set(store.favourites()), {}
    rows = [_row(store, r, held, starred, memo) for r in store.list('look', words)]
    return dict(version=VERSION, looks=rows, left=left, folder=store.root.is_dir(), deleted=len(store.deleted('look')))


def one(store, aid):
    """One look (the module's notes)."""
    if store is None:
        raise ProjectError(404, 'No assets folder is set: Settings name one.', code='missing')
    record = store.load('look', aid)
    summary = store._summary('look', aid, record)
    row = _row(store, summary, starred=set(store.favourites()))
    return dict(row, version=VERSION, kind='look', record=record, leaves=list(saved_looks.LEAVES))


def _generated(body):
    g = body.get('generated') if isinstance(body, dict) else None
    try:
        return g, saved_looks.choices_of(g)
    except saved_looks.LookError as error:
        raise ProjectError(400, 'A look is saved from a made wall: %s.' % error, code=error.code) from None


def draft(store, body):
    """What a look saved from the wall `body.generated` would keep (the module's notes): nothing is written."""
    _, choices = _generated(body)
    try:
        saved_looks.check_choices(choices)
    except ProjectError as error:
        raise ProjectError(422, 'This wall\'s look can\'t be saved: %s' % error.message.split(': ', 1)[-1],
                           code='look-choices') from None
    held = _names(store)
    rows = material_rows(store, choices, held)
    said = saved_looks.words(choices, held[0])
    return dict(version=VERSION, choices=choices, base=saved_looks.base_of(choices), materials=rows, keeps=said['keeps'],
                leaves=said['leaves'], notes=missing_notes(rows))


def _words(value, most, what):
    if not isinstance(value, str) or not value.strip():
        raise ProjectError(400, f'Give {what}.')
    return value.strip()[:most]


def _common(body, current=None):
    """The fields a save or an edit sets (EDITABLE), over `current`'s."""
    out = {k: v for k, v in (current or {}).items() if k in EDITABLE}
    for key in EDITABLE:
        if key not in body:
            continue
        value = body[key]
        if key == 'name':
            out['name'] = _words(value, 120, 'a name')
        elif key == 'tags':
            out['tags'] = asset_writes._tags(value)
        elif key == 'setting':
            text = value.strip()[:40] if isinstance(value, str) else ''
            if text:
                out['setting'] = text
            else:
                out.pop('setting', None)
        else:
            out[key] = (value.strip()[: 200 if key == 'licence' else 2000] or None) if isinstance(value, str) else None
    return out


def save_new(store, body):
    """The wall's look saved as a new look (the module's notes)."""
    if store is None:
        raise ProjectError(404, 'No assets folder is set: Settings name one.', code='missing')
    if not isinstance(body, dict):
        raise ProjectError(400, 'Send {name, generated}.')
    _, choices = _generated(body)
    common = _common(body)
    if 'name' not in common:
        raise ProjectError(400, 'Give the look a name.')
    record = dict(name=common['name'], tags=common.get('tags', []), origin=dict(how='made', at=time.strftime('%Y-%m-%dT%H:%M:%S')),
                  licence=common.get('licence'), credits=common.get('credits'), piece='wall', choices=choices,
                  **({'setting': common['setting']} if common.get('setting') else {}))
    with store.locked():
        aid = store.new_id('look', common['name'])
        answer = store.save('look', aid, record, expected=0)
    notes = missing_notes(material_rows(store, choices))
    _log('save', aid, name=common['name'], revision=answer['revision'], missing=len(notes) or None)
    return dict(answer, kind='look', name=common['name'], notes=notes)


def _expected(value):
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ProjectError(400, 'Send expectedRevision: the revision the changes were made on.')
    return value


def save_edit(store, aid, body):
    """A look's name, tags, setting, licence or credits saved as its next revision."""
    if not isinstance(body, dict):
        raise ProjectError(400, 'Send {expectedRevision, changes}.')
    expected = _expected(body.get('expectedRevision'))
    changes = body.get('changes') or {}
    if not isinstance(changes, dict) or set(changes) - set(EDITABLE):
        raise ProjectError(400, f'This editor saves {", ".join(EDITABLE)} of a look; its choices are saved from a wall.')
    current = store.load('look', aid)
    record = {k: v for k, v in current.items() if k not in ('schema', 'schemaVersion', 'id', 'revision', 'savedAt', 'created')}
    for key in EDITABLE:
        record.pop(key, None)
    record.update(_common(changes, current))
    record.setdefault('tags', [])
    answer = store.save('look', aid, record, expected=expected)
    _log('rename' if set(changes) == {'name'} else 'save', aid, name=record.get('name'), revision=answer['revision'])
    return dict(answer, kind='look', name=record.get('name'))


def duplicate(store, aid, body):
    """A copy of the look as a new one (its name `body.name`, else "<name> copy"), at revision 1."""
    record = store.load('look', aid)
    name = (body or {}).get('name') if isinstance(body, dict) else None
    name = _words(name, 120, 'a name') if name else f'{record["name"]} copy'[:120]
    fields = {k: v for k, v in record.items() if k not in ('schema', 'schemaVersion', 'id', 'revision', 'savedAt', 'created')}
    fields['name'] = name
    with store.locked():
        new = store.new_id('look', name)
        answer = store.save('look', new, fields, expected=0)
    _log('duplicate', new, name=name, revision=answer['revision'], source=aid)
    return dict(answer, kind='look', name=name, source=aid)


def delete(store, aid, query):
    """The look moved to the deleted assets (asset_writes.delete): the walls given it keep their own copy."""
    out = asset_writes.delete(store, aid, query, kind='look')
    return dict(out, words='walls given it keep it: each holds its own copy of what the look set')


def given(store, body):
    """The look given to each wall (the module's notes)."""
    if store is None:
        raise ProjectError(404, 'No assets folder is set: Settings name one.', code='missing')
    if not isinstance(body, dict) or not isinstance(body.get('look'), str):
        raise ProjectError(400, 'Send {look: <id>, targets: [a wall\'s request]}.')
    targets = body.get('targets')
    if not isinstance(targets, list) or not 1 <= len(targets) <= TARGETS_MOST:
        raise ProjectError(400, f'Send 1 to {TARGETS_MOST} walls\' requests as targets.')
    record = store.load('look', body['look'])
    out = []
    for g in targets:
        try:
            made, notes = saved_looks.applied(g, record['choices'])
            out.append(dict(generated=made, notes=[dict(code=c, words=w) for c, w in notes]))
        except saved_looks.LookError as error:
            out.append(dict(problem=dict(code=error.code, words=str(error))))
    return dict(version=VERSION, look=dict(id=record['id'], revision=record['revision'], name=record['name'],
                                           base=saved_looks.base_of(record['choices']), choices=record['choices']),
                applied=out)


def look_part(parts):
    """The id of /assets/looks/<id>.json (`parts` after `assets`), or None. `draft.json` and `applied.json` are routes
    of their own for a POST alone, which `answer` takes first: for a GET, a PUT or a DELETE they name the look whose id
    is `draft` or `applied`, as a name Draft or Applied gives (KB-203)."""
    if len(parts) == 2 and parts[0] == 'looks' and parts[1].endswith('.json') and len(parts[1]) > len('.json'):
        return parts[1][:-5]
    return None


def answer(method, parts, query, store, json_body):
    """(status, body) of a request this module answers (`parts` after `assets`), or None for another."""
    if parts[:1] not in (['looks'], ['looks.json']):
        return None
    if method == 'GET' and parts == ['looks.json']:
        return 200, listing(store, [w for w in ' '.join(query.get('q', [])).split() if w])
    if store is None:
        raise ProjectError(404, 'No assets folder is set: Settings name one.', code='missing')
    if method == 'POST' and parts == ['looks', 'draft.json']:
        return 200, draft(store, json_body())
    if method == 'POST' and parts == ['looks', 'applied.json']:
        return 200, given(store, json_body())
    aid = look_part(parts)
    if method == 'GET' and aid:
        return 200, one(store, aid)
    if method == 'POST' and parts == ['looks.json']:
        return 201, save_new(store, json_body())
    if method == 'PUT' and aid:
        return 200, save_edit(store, aid, json_body())
    if method == 'DELETE' and aid:
        return 200, delete(store, aid, query)
    if method == 'POST' and len(parts) == 3 and parts[0] == 'looks' and parts[2] in ('duplicate', 'favourite'):
        if parts[2] == 'duplicate':
            return 201, duplicate(store, parts[1], json_body())
        return 200, asset_writes.star(store, parts[1], json_body(), kind='look')
    raise ProjectError(405 if method != 'GET' else 404, 'Not allowed.')


__all__ = ['EDITABLE', 'VERSION', 'answer', 'delete', 'draft', 'duplicate', 'given', 'listing', 'look_part',
           'material_rows', 'missing_notes', 'one', 'save_edit', 'save_new']
