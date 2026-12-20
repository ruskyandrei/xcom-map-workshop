"""A project document compared and changed as data: the whole-document diff the map maker shows before anything is
handed over, and the patch operations that make a reviewable candidate of a workspace's copy (project_patch.py runs
them, saves the candidate on the workspace's own server and keeps the copy before it).

Nothing here reads a file, asks a server or opens a page. Every operation takes a document and gives a changed copy
with what it did, or refuses with a PatchError that says why; a refused operation changes nothing.

The diff covers every top-level key of the two documents. The parts an agent and its user read most have summaries
of their own (added records, overrides, groups, buildings, landing zones, missions, diagonal cover, the picture, and
the settings records such as the sun, the atmosphere, the camera and Long War's map info, field by field); any other
key that differs is listed as a key, so nothing is passed over in silence. What only the server writes as it saves
(SERVER_KEYS) is said apart: it is expected to change and is no difference of content.

Records follow the editor's document (research/editor-contracts.md, section 4): an added record is known by its
output name (`actor`), an override by its target, a group, a building and a landing zone by their `id`.
"""
import copy
import json
import math
import re
import uuid

import paths
paths.use('editor')
# which pieces break and which cover blocks go with them: the compiler's group family's own tables
from group_edits import BREAKABLE, BREAKING_COVERS  # noqa: E402

SERVER_KEYS = ('revision', 'savedAt', 'created')     # written by the server's save, never by a page or a tool
LEVEL = 'TheWorld.PersistentLevel.'
# the namespace of the ids the operations make, so the same operation on the same document makes the same ids
NAMESPACE = uuid.UUID('3d5e8c1a-6b2f-4f0e-9a7c-2c8d4e1f6a90')
# a place matched across two documents (carry-edits): within this many units, and rotator units, on every axis
PLACE_SLACK = 0.01
PRECISION = 4           # the document keeps locations to 1/10,000 unit (editor contracts, section 3)
SHOWN = 160             # the most characters of a value said in a line


class PatchError(ValueError):
    """An operation refused: nothing was changed. `code` names the reason for the command's finding."""

    def __init__(self, message, code='refused'):
        super().__init__(message)
        self.code = code


# ---- reading a document ---------------------------------------------------------------------------------------------

def short(actor):
    return str(actor).rsplit('.', 1)[-1]


def target_key(target):
    if not isinstance(target, dict): return json.dumps(target, sort_keys=True)
    return '%s|%s|%s' % (target.get('package'), target.get('level'), target.get('actor'))


def member_key(member):
    """The page's key for a group member (project.js memberKey)."""
    if not isinstance(member, dict): return json.dumps(member, sort_keys=True)
    if isinstance(member.get('group'), str): return 'group|' + member['group']
    if isinstance(member.get('building'), str): return 'building|' + member['building']
    if isinstance(member.get('added'), str): return 'added|' + member['added']
    return 'orig|' + target_key(member)


def actor_class(actor):
    """The class an actor's name says (`XComDestructibleActor_20` is an XComDestructibleActor): the game's maps name
    each placed actor after its class and a number."""
    return re.sub(r'_\d+$', '', re.sub(r'(_copy\d+)+$', '', short(actor)))


def kind_of(record, override=False):
    """What a record of `added` or `overrides` is, in a word or two."""
    if not isinstance(record, dict): return 'record'
    template = record.get('template') if isinstance(record.get('template'), dict) else {}
    if template.get('kind') == 'cover': return 'cover block'
    if template.get('kind') in ('spot', 'point'): return 'light'
    if template.get('kind') == 'ladder': return 'invisible ladder'
    if record.get('kind') in ('effect', 'sound', 'flare'): return record['kind']
    if record.get('kind') in ('pod', 'meld', 'noSpawn', 'dropIn'): return 'spawn (%s)' % record['kind']
    if isinstance(record.get('generated'), dict): return 'made %s' % record['generated'].get('kind')
    for key, word in (('light', 'light'), ('effect', 'effect'), ('sound', 'sound'), ('spawn', 'spawn'), ('area', 'patch area')):
        if key in record: return word
    if override:
        name = actor_class((record.get('target') or {}).get('actor', ''))
        if name == 'Emitter': return 'effect'
        if name.startswith('AmbientSound'): return 'sound'
        if name == 'LensFlareSource': return 'flare'
        if name.endswith('Light'): return 'light'
    return 'piece'


def model_of(record):
    """A placed model's request (its `generated` of kind model), or None."""
    g = record.get('generated') if isinstance(record, dict) else None
    return g if isinstance(g, dict) and g.get('kind') == 'model' else None


def model_words(g):
    """A placed model said by its asset: its id, the revision it names and its scale (whether it breaks is its asset's:
    mapmaker asset show says it)."""
    ref = g.get('model') if isinstance(g.get('model'), dict) else {}
    scale = g.get('scale') if isinstance(g.get('scale'), list) else [1, 1, 1]
    return 'the model %s, revision %s, scale %s' % (
        ref.get('asset'), ref.get('revision'), '/'.join('%g' % v if isinstance(v, (int, float)) else str(v) for v in scale))


def _number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _triple(v):
    return isinstance(v, list) and len(v) == 3 and all(_number(x) for x in v)


def _shown(value, most=SHOWN):
    text = json.dumps(value, ensure_ascii=False, sort_keys=True)
    return text if len(text) <= most else text[:most - 3] + '...'


def _place(record):
    loc = record.get('location') if isinstance(record, dict) else None
    return '(%s)' % ', '.join('%g' % v for v in loc) if _triple(loc) else 'no place'


# ---- the diff -------------------------------------------------------------------------------------------------------

def _change(part, change, ident, text, **more):
    out = dict(part=part, change=change, id=ident, text=text)
    out.update({k: v for k, v in more.items() if v is not None})
    return out


def _keyed(records, ident):
    """{key: record} of a list of records; a second record of one key is kept as `<key>#2`."""
    out = {}
    for k, r in enumerate(records):
        key = ident(r, k)
        while key in out: key = '%s#%d' % (key.split('#')[0], k + 1)
        out[key] = r
    return out


def _fields(a, b, skip=()):
    return sorted(k for k in set(a) | set(b) if k not in skip and a.get(k, ...) != b.get(k, ...))


def _small(value):
    return value if len(json.dumps(value)) <= 400 else _shown(value, 400)


def _override_words(r):
    """What a new override does to the map's own piece."""
    if r.get('deleted'): return 'deleted'
    words = ['moved to %s' % _place(r)] if _triple(r.get('location')) else []
    words += ['%s %s' % (k, _shown(v, 60)) for k, v in sorted(r.items()) if k not in ('target', 'location')]
    return '; '.join(words) or 'listed with no change'


# how a line names a record of a list whose name is itself a verb: the project's `added` list holds the things the
# project added to the map, so one taken out is "the project's piece X removed", never "added piece X removed"
RECORD_WORDS = {'added': dict(removed='the project\'s', added='a new', changed='the project\'s')}


def _record_changes(part, a, b, ident, word, override=False):
    """Added, removed, moved and changed records of one list (`ident` gives a record's key); each line says once what
    happened to it (RECORD_WORDS)."""
    A, B = _keyed(a, ident), _keyed(b, ident)
    said = RECORD_WORDS.get(part) or dict(removed=word, added=word, changed=word)
    out = []
    for key in A:
        if key not in B:
            text = ('the map\'s own %s %s as the map has it again (its override taken out)' % (kind_of(A[key], True), short(key))
                    if override else '%s %s %s removed (was at %s)' % (said['removed'], kind_of(A[key]), short(key), _place(A[key])))
            out.append(_change(part, 'removed', key, text, kind=kind_of(A[key], override)))
    for key in B:
        if key not in A:
            r = B[key]
            source = r.get('from') if isinstance(r.get('from'), dict) else None
            text = ('the map\'s own %s %s %s' % (kind_of(r, True), short(key), _override_words(r)) if override else
                    '%s %s %s at %s%s' % (said['added'], kind_of(r), short(key), _place(r), ' (%s)' % model_words(model_of(r))
                                          if model_of(r) else ' (from %s %s)' % (
                        source.get('package'), short(source.get('actor'))) if source else ''))
            out.append(_change(part, 'deleted' if override and r.get('deleted') else 'added', key, text, kind=kind_of(r, override)))
    for key in A:
        if key not in B or A[key] == B[key]: continue
        old, new = A[key], B[key]
        if not (isinstance(old, dict) and isinstance(new, dict)):
            out.append(_change(part, 'changed', key, '%s %s changed: %s -> %s' % (said['changed'], short(key), _shown(old), _shown(new))))
            continue
        fields = _fields(old, new)
        details = {f: [_small(old.get(f)), _small(new.get(f))] for f in fields}
        words = []
        delta = None
        if 'location' in fields and _triple(old.get('location')) and _triple(new.get('location')):
            delta = [round(n - o, 6) for o, n in zip(old['location'], new['location'])]
            words.append('moved by (%s) to %s' % (', '.join('%+g' % d for d in delta), _place(new)))
        if 'rotation' in fields: words.append('turned %s -> %s' % (_shown(old.get('rotation')), _shown(new.get('rotation'))))
        if 'deleted' in fields: words.append('deleted' if new.get('deleted') else 'deleted no more')
        rest = [f for f in fields if f not in ('location', 'rotation', 'deleted')]
        if 'generated' in rest and model_of(old) and model_of(new):
            # (a model's asset or scale, said by the asset)
            rest.remove('generated')
            words.append('%s -> %s' % (model_words(model_of(old)), model_words(model_of(new))))
        words += ['%s %s -> %s' % (f, _shown(old.get(f), 60), _shown(new.get(f), 60)) for f in rest]
        change = 'moved' if set(fields) <= {'location', 'rotation'} else 'deleted' if fields == ['deleted'] and new.get('deleted') else 'changed'
        out.append(_change(part, change, key, '%s %s %s %s' % (said['changed'], kind_of(new, override), short(key), '; '.join(words)),
                           kind=kind_of(new, override), fields=details, delta=delta))
    return out


def _group_changes(a, b):
    A, B = _keyed(a, lambda g, k: str(g.get('id', '#%d' % k))), _keyed(b, lambda g, k: str(g.get('id', '#%d' % k)))
    out = []
    names = lambda g: [short(member_key(m).split('|', 1)[-1]) for m in g.get('members') or []]  # noqa: E731
    for key in A:
        if key not in B:
            out.append(_change('groups', 'removed', key, 'group %s removed (it held %s)' % (key[:8], ', '.join(names(A[key])))))
    for key in B:
        if key not in A:
            g = B[key]
            out.append(_change('groups', 'added', key, 'group %s added%s: %s' % (
                key[:8], ', breaks together' if g.get('breakTogether') else '', ', '.join(names(g)))))
    for key in A:
        if key not in B or A[key] == B[key]: continue
        old, new = A[key], B[key]
        was = {member_key(m) for m in old.get('members') or []}
        now = {member_key(m) for m in new.get('members') or []}
        words = ['+%s' % short(m.split('|', 1)[-1]) for m in sorted(now - was)] + ['-%s' % short(m.split('|', 1)[-1]) for m in sorted(was - now)]
        words += ['%s %s -> %s' % (f, _shown(old.get(f), 60), _shown(new.get(f), 60)) for f in _fields(old, new, skip=('members',))]
        out.append(_change('groups', 'changed', key, 'group %s changed: %s' % (key[:8], '; '.join(words) or 'its members\' order'),
                           fields={f: [_small(old.get(f)), _small(new.get(f))] for f in _fields(old, new)}))
    return out


def _building_changes(a, b):
    A, B = _keyed(a, lambda r, k: str(r.get('id', '#%d' % k))), _keyed(b, lambda r, k: str(r.get('id', '#%d' % k)))
    out = []
    floors = lambda r: len(r.get('floors') or []) if isinstance(r.get('floors'), list) else '?'  # noqa: E731
    for key in A:
        if key not in B:
            out.append(_change('buildings', 'removed', key, 'building %r removed (%s floors)' % (A[key].get('name'), floors(A[key]))))
    for key in B:
        if key not in A:
            out.append(_change('buildings', 'added', key, 'building %r added (%s floors)' % (B[key].get('name'), floors(B[key]))))
    for key in A:
        if key in B and A[key] != B[key]:
            fields = _fields(A[key], B[key])
            words = ['floors %s -> %s, boxes changed' % (floors(A[key]), floors(B[key])) if f == 'floors' else
                     '%s %s -> %s' % (f, _shown(A[key].get(f), 60), _shown(B[key].get(f), 60)) for f in fields]
            out.append(_change('buildings', 'changed', key, 'building %r changed: %s' % (B[key].get('name'), '; '.join(words)),
                               fields={f: [_small(A[key].get(f)), _small(B[key].get(f))] for f in fields}))
    return out


def _list_changes(part, a, b, word):
    """A list compared by its entries (missions): added, removed, reordered."""
    A, B = [json.dumps(x, sort_keys=True) for x in a], [json.dumps(x, sort_keys=True) for x in b]
    out = [_change(part, 'removed', x, '%s %s removed' % (word, x)) for x in A if x not in B]
    out += [_change(part, 'added', x, '%s %s added' % (word, x)) for x in B if x not in A]
    if not out and A != B: out.append(_change(part, 'changed', part, '%s reordered: %s -> %s' % (word, _shown(a), _shown(b))))
    return out


def _value_changes(part, a, b, path=None):
    """A settings record compared field by field (sun.light.brightness); lists and leaves as whole values."""
    path = path or part
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            if a.get(k, ...) != b.get(k, ...):
                out += _value_changes(part, a.get(k, ...), b.get(k, ...), '%s.%s' % (path, k))
        return out
    if a is ...:
        return [_change(part, 'added', path, '%s set to %s' % (path, _shown(b)), new=_small(b))]
    if b is ...:
        return [_change(part, 'removed', path, '%s taken out (was %s)' % (path, _shown(a)), old=_small(a))]
    return [_change(part, 'changed', path, '%s %s -> %s' % (path, _shown(a), _shown(b)), old=_small(a), new=_small(b))]


def _diagonal_changes(a, b):
    if not (isinstance(a, dict) and isinstance(b, dict)) or not all(isinstance(d.get('marks', []), list) for d in (a, b)):
        return _value_changes('diagonalCover', a, b)
    out = _record_changes('diagonalCover', [m for m in a.get('marks', []) if isinstance(m, dict)],
                          [m for m in b.get('marks', []) if isinstance(m, dict)], lambda m, k: _shown(m.get('at')), 'diagonal mark')
    if a.get('removed') != b.get('removed'):
        out += _list_changes('diagonalCover', a.get('removed') or [], b.get('removed') or [], 'map\'s diagonal mark taken out at')
    return out


def _records_of(value):
    return isinstance(value, list) and all(isinstance(r, dict) for r in value)


# the parts with summaries of their own, in the order they are said; any other key is said as a key
RECORD_PARTS = {
    'added': (lambda r, k: str(r.get('actor') or r.get('id') or '#%d' % k), 'added', False),
    'overrides': (lambda r, k: target_key(r.get('target')), 'override of', True),
    'landingZones': (lambda r, k: str(r.get('id') or '#%d' % k), 'landing zone', False),
    'areaLightBindings': (lambda r, k: target_key(r.get('target')), 'area light', False),
}
ORDER = ('name', 'source', 'blankBase', 'output', 'mapIdentity', 'loadoutArea', 'added', 'overrides', 'groups', 'buildings', 'landingZones', 'skyranger', 'missions',
         'spawnRules', 'lwrMapInfo', 'cleared', 'stage', 'patches', 'exaltCleanup', 'sun', 'atmosphere', 'backgroundSound',
         'diagonalCover', 'areaLightBindings', 'starterSurface', 'picture', 'view')


def diff(old, new):
    """What differs between two project documents, every top-level key compared: {metadata: {key: [old, new]} for the
    server's own keys, changes: [{part, change, id, text, ...}]}."""
    metadata = {k: [old.get(k), new.get(k)] for k in SERVER_KEYS if old.get(k) != new.get(k)}
    keys = [k for k in ORDER if k in old or k in new]
    keys += sorted(k for k in set(old) | set(new) if k not in ORDER and k not in SERVER_KEYS)
    changes = []
    for key in keys:
        a, b = old.get(key, ...), new.get(key, ...)
        if a == b: continue
        if key in RECORD_PARTS and _records_of(a if a is not ... else []) and _records_of(b if b is not ... else []):
            ident, word, override = RECORD_PARTS[key]
            changes += _record_changes(key, [] if a is ... else a, [] if b is ... else b, ident, word, override)
        elif key == 'groups' and _records_of(a if a is not ... else []) and _records_of(b if b is not ... else []):
            changes += _group_changes([] if a is ... else a, [] if b is ... else b)
        elif key == 'buildings' and _records_of(a if a is not ... else []) and _records_of(b if b is not ... else []):
            changes += _building_changes([] if a is ... else a, [] if b is ... else b)
        elif key == 'missions' and isinstance(a if a is not ... else [], list) and isinstance(b if b is not ... else [], list):
            changes += _list_changes('missions', [] if a is ... or a is None else a, [] if b is ... or b is None else b, 'mission')
            if not changes or changes[-1]['part'] != 'missions':
                changes.append(_change('missions', 'changed', 'missions', 'missions %s -> %s' % (_shown(None if a is ... else a), _shown(None if b is ... else b))))
        elif key == 'diagonalCover' and a is not ... and b is not ...:
            changes += _diagonal_changes(a, b)
        elif key == 'picture':
            sha = lambda p: p.get('sha256') if isinstance(p, dict) else None  # noqa: E731
            changes.append(_change('picture', 'changed' if sha(a) and sha(b) else 'added' if sha(b) else 'removed', 'picture',
                                   'map picture %s -> %s' % ((sha(a) or 'none')[:12], (sha(b) or 'none')[:12]),
                                   old=sha(a), new=sha(b)))
        else:
            changes += _value_changes(key, a, b)
    return dict(metadata=metadata, changes=changes)


def same_content(a, b):
    """Whether two documents hold the same project, the server's own keys apart."""
    return {k: v for k, v in a.items() if k not in SERVER_KEYS} == {k: v for k, v in b.items() if k not in SERVER_KEYS}


def counts(found):
    """{part: {change: n}} of a diff's changes."""
    out = {}
    for c in found['changes']:
        out.setdefault(c['part'], {}).setdefault(c['change'], 0)
        out[c['part']][c['change']] += 1
    return out


def summary(found):
    """One line: how many changes of each part, and the server's keys that moved."""
    labels = {'added': 'project piece', 'overrides': 'base override', 'groups': 'group', 'buildings': 'building',
              'landingZones': 'landing zone', 'missions': 'mission', 'nextSerial': 'piece counter'}
    parts = []
    for part, values in counts(found).items():
        noun = labels.get(part, part)
        for action, n in sorted(values.items()):
            parts.append('%d %s%s %s' % (n, noun, 's' if n != 1 and part in labels else '', action))
    line = ', '.join(parts) if parts else 'no difference of content'
    moved = server_keys(found)
    if moved:
        line += ' (the server\'s own: %s)' % ', '.join(moved)
    return line


def server_keys(found):
    """The server's own keys that moved between two saved sides, as words. A side not saved yet (a candidate about to
    be sent) has none of them, and nothing is said of a key it lacks."""
    return ['%s %s -> %s' % (k, a, b) for k, (a, b) in found['metadata'].items() if a is not None and b is not None]


# ---- what the operations share -------------------------------------------------------------------------------------

def _added(doc):
    if not _records_of(doc.get('added')):
        raise PatchError('the project\'s "added" is not a list of records', 'malformed')
    return doc['added']


def find_added(doc, name):
    """The added record `name` names: its output name in full, or its last part when only one record has it."""
    records = _added(doc)
    hits = [r for r in records if r.get('actor') == name] or [r for r in records if short(r.get('actor', '')) == name]
    if not hits:
        raise PatchError('the project has no added piece %s' % name, 'no-piece')
    if len(hits) > 1:
        raise PatchError('%s names %d added pieces: give the full name (%s)' % (name, len(hits), ', '.join(r['actor'] for r in hits)),
                         'ambiguous')
    return hits[0]


def linked(doc, record):
    """The added records the editor moves with `record` (the parts of one copied assembly: one `prefab` link, or
    named partners), itself among them."""
    records = _added(doc)
    found, todo = {record['actor']}, [record]
    while todo:
        r = todo.pop()
        for o in records:
            if o['actor'] in found: continue
            if (r.get('prefab') and o.get('prefab') == r.get('prefab')) or o.get('partner') == r['actor'] or r.get('partner') == o['actor']:
                found.add(o['actor'])
                todo.append(o)
    return [r for r in records if r['actor'] in found]


def prune_groups(groups):
    """The groups made sound as the page makes them (project.js pruneGroups): a member naming a group that is gone
    is dropped, and a group left with fewer than two members ends, its last member taking its place in the group it
    was in."""
    by = {g['id']: g for g in groups if isinstance(g, dict) and isinstance(g.get('id'), str) and isinstance(g.get('members'), list)}
    changed = True
    while changed:
        changed = False
        for g in list(by.values()):
            members = [m for m in g['members'] if not (isinstance(m, dict) and isinstance(m.get('group'), str)
                                                       and (m['group'] not in by or m['group'] == g['id']))]
            if len(members) != len(g['members']):
                g['members'] = members
                changed = True
            if len(members) >= 2: continue
            del by[g['id']]
            changed = True
            parent = next((p for p in by.values() if any(member_key(m) == 'group|' + g['id'] for m in p['members'])), None)
            if parent is not None:
                parent['members'] = sorted([m for m in parent['members'] if member_key(m) != 'group|' + g['id']] + members,
                                           key=member_key)
    # (a malformed group is carried as it is, as the page carries it)
    return [g for g in groups if not (isinstance(g, dict) and isinstance(g.get('id'), str) and isinstance(g.get('members'), list))
            or g['id'] in by]


def tidy_group(g):
    """A group in the page's spelling (project.js tidyGroup): its keys in order, its members sorted."""
    out = dict(id=g['id'], locked=g.get('locked') is not False, breakTogether=g.get('breakTogether') is True)
    if isinstance(g.get('prefab'), dict): out['prefab'] = g['prefab']
    out['members'] = sorted(g.get('members') or [], key=member_key)
    return out


def drop_members(doc, keys):
    """The members whose keys are `keys` taken out of every group, the groups pruned. Gives [(group id, members
    before, members after or None when it ended)]."""
    groups = doc.get('groups') or []
    before = {g['id']: len(g.get('members') or []) for g in groups if isinstance(g, dict) and 'id' in g}
    for g in groups:
        if isinstance(g, dict) and isinstance(g.get('members'), list):
            g['members'] = [m for m in g['members'] if member_key(m) not in keys]
    pruned = prune_groups(groups)
    after = {g['id']: len(g.get('members') or []) for g in pruned if isinstance(g, dict) and 'id' in g}
    doc['groups'] = sorted(pruned, key=lambda g: str(g.get('id')) if isinstance(g, dict) else '')
    return [(gid, n, after.get(gid)) for gid, n in before.items() if after.get(gid) != n]


def sort_records(doc):
    """Records in the order the page saves them (project.js sortState): overrides by target, added by output name,
    groups by id."""
    if _records_of(doc.get('overrides')): doc['overrides'].sort(key=lambda r: target_key(r.get('target')))
    if _records_of(doc.get('added')): doc['added'].sort(key=lambda r: str(r.get('actor')))
    if _records_of(doc.get('groups')): doc['groups'].sort(key=lambda g: str(g.get('id')))
    return doc


def _tidy_number(old, new):
    """A coordinate after a move: the document's precision kept, a whole number written whole when it was."""
    value = round(new, PRECISION) + 0.0
    return int(value) if isinstance(old, int) and value.is_integer() else value


def _move(record, delta):
    record['location'] = [_tidy_number(o, o + d) if d else o for o, d in zip(record['location'], delta)]


class Outcome:
    """An operation's answer: the changed document, what it did, what it warns of and what it left."""

    def __init__(self, doc):
        self.doc, self.done, self.warnings, self.left = doc, [], [], []
        # carry-edits: the SHA-256 of the picture the candidate now names by hand, whose bytes the caller brings to
        # the workspace's store (a document holds only the name)
        self.picture = None


# ---- pair-cover ------------------------------------------------------------------------------------------------------

def pair_cover(doc, block, pieces):
    """The cover block `block` and the breakable pieces `pieces` it stands for made a group of their own that breaks
    together (the Build then takes the block away with them: editor contracts, section 2). Each leaves the group that
    held it, since a piece is in one group. A piece is an added piece's name, or `base:<actor>` for one of the base
    map's own left in place."""
    doc = copy.deepcopy(doc)
    out = Outcome(doc)
    b = find_added(doc, block)
    template = b.get('template') if isinstance(b.get('template'), dict) else {}
    cover = b.get('cover') if isinstance(b.get('cover'), dict) else {}
    if template.get('kind') != 'cover':
        raise PatchError('%s is not a cover block' % block, 'not-cover')
    if cover.get('type') not in BREAKING_COVERS:
        raise PatchError('%s is a cover block of type %s, which stays when its group breaks (only %s go)'
                         % (block, cover.get('type'), ', '.join(BREAKING_COVERS)), 'cover-stays')
    if not pieces:
        raise PatchError('name the breakable piece or pieces the block stands for', 'no-piece')
    members = [dict(added=b['actor'])]
    source = (doc.get('source') or {}).get('map')
    deleted = {target_key(o.get('target')) for o in doc.get('overrides') or [] if isinstance(o, dict) and o.get('deleted')}
    for name in pieces:
        if name.startswith('base:'):
            actor = name[5:] if '.' in name[5:] else LEVEL + name[5:]
            member = dict(package=source, level='base', actor=actor)
            if target_key(member) in deleted:
                raise PatchError('%s is deleted by the project' % name, 'deleted')
            cls = actor_class(actor)
            out.warnings.append('%s is the base map\'s own piece: whether it is there is checked when the project compiles' % short(actor))
        else:
            r = find_added(doc, name)
            if not isinstance(r.get('from'), dict) or 'kind' in r or 'template' in r:
                raise PatchError('%s is no copied piece (a %s): only a prop breaks' % (name, kind_of(r)), 'not-breakable')
            member, cls = dict(added=r['actor']), actor_class(r['from'].get('actor', ''))
        if cls == 'XComFracLevelActor':
            raise PatchError('%s breaks by parts (a fracturing piece): no group can take a block away with it' % name, 'fractured')
        if cls not in BREAKABLE:
            raise PatchError('%s is %s by its name, which does not break (only %s do)' % (name, cls, ', '.join(BREAKABLE)), 'not-breakable')
        members.append(member)
    keys = [member_key(m) for m in members]
    if len(set(keys)) != len(keys):
        raise PatchError('a piece is named twice', 'twice')
    for g in doc.get('groups') or []:
        if isinstance(g, dict) and g.get('breakTogether') and sorted(member_key(m) for m in g.get('members') or []) == sorted(keys):
            out.done.append('%s and its piece(s) already break together (group %s)' % (short(b['actor']), g['id'][:8]))
            return out
    for gid, was, now in drop_members(doc, set(keys)):
        out.done.append('group %s gave up its member(s): %d -> %s' % (gid[:8], was, now if now is not None else 'ended'))
    ids = {g.get('id') for g in doc.get('groups') or [] if isinstance(g, dict)}
    gid = str(uuid.uuid5(NAMESPACE, '%s:pair:%s' % (doc.get('id'), b['actor'])))
    for n in range(2, 1000):
        if gid not in ids: break
        gid = str(uuid.uuid5(NAMESPACE, '%s:pair:%s:%d' % (doc.get('id'), b['actor'], n)))
    group = dict(id=gid, locked=True, breakTogether=True, members=sorted(members, key=member_key))
    doc['groups'] = sorted((doc.get('groups') or []) + [group], key=lambda g: str(g.get('id')))
    out.done.append('%s and %s break together (group %s)' % (short(b['actor']), ', '.join(short(m.get('added') or m.get('actor')) for m in members[1:]),
                                                           group['id'][:8]))
    return out


# ---- faces ------------------------------------------------------------------------------------------------------------

def _look_mesh(wall):
    look = wall.get('look')
    return str(look.get('mesh') or '') if isinstance(look, dict) else str(look or '')


def faces(doc, walls=(), look=None, a=None, b=None):
    """What each face of made walls shows: face A shows side `a` of the wall's own look, face B side `b` ('A' or
    'B'; None leaves that face as it is). The walls are named, or every made wall whose look's mesh holds `look`. Only
    a wall in the free form keeps what its faces show (made_edits.free_valid); a face showing its own side is written
    as nothing, as the editor writes it."""
    doc = copy.deepcopy(doc)
    out = Outcome(doc)
    if a not in (None, 'A', 'B') or b not in (None, 'A', 'B') or (a is None and b is None):
        raise PatchError('say what face A, face B or both show: A or B (a side of the wall\'s own look)', 'usage')
    if bool(walls) == bool(look):
        raise PatchError('name the walls, or give the text of their look\'s mesh (not both)', 'usage')
    chosen = [find_added(doc, name) for name in walls] if walls else [
        r for r in _added(doc) if isinstance(r.get('generated'), dict) and r['generated'].get('kind') == 'fracWall'
        and look in _look_mesh(r['generated'].get('wall') or {})]
    if not chosen:
        raise PatchError('no made wall\'s look has %r in its mesh' % look, 'no-piece')
    for r in chosen:
        g = r.get('generated') if isinstance(r.get('generated'), dict) else {}
        if g.get('kind') != 'fracWall' or not isinstance(g.get('wall'), dict):
            raise PatchError('%s is no made wall' % short(r['actor']), 'not-wall')
        if g['wall'].get('free') != 1:
            raise PatchError('%s is a made wall of an older form, which keeps no faces: nudge its size in the editor (the '
                             'page writes it in the free form), then set its faces' % short(r['actor']), 'not-free')
    for r in chosen:
        wall = r['generated']['wall']
        sides = dict(wall.get('sides') or {})
        for face, side in (('A', a), ('B', b)):
            if side is None: continue
            # (a face naming game materials on its zones keeps them: its entry's base is what it shows)
            if _is_entry(sides.get(face)):
                entry = dict(sides[face])
                if side == face: entry.pop('base', None)
                else: entry['base'] = side
                sides[face] = entry
            elif side == face: sides.pop(face, None)
            else: sides[face] = side
        if sides == (wall.get('sides') or {}): continue
        if sides: wall['sides'] = sides
        else: wall.pop('sides', None)
        out.done.append('%s: face A shows %s, face B shows %s' % (short(r['actor']), _side_word(sides, 'A'), _side_word(sides, 'B')))
    if out.done:
        out.warnings.append('a side shown on the other face can leave a wall thinner than the Build makes: compile and '
                            'quick-build the candidate')
    return out


def _is_entry(v):
    return isinstance(v, dict) and 'look' not in v and 'side' not in v


def _side_word(sides, face):
    v = sides.get(face, face)
    v = v.get('base', face) if _is_entry(v) else v
    return 'side %s' % v if isinstance(v, str) else 'side %s of another look' % v.get('side')


# ---- move -------------------------------------------------------------------------------------------------------------

def parse_delta(text):
    """x,y,z in units (an empty one is 0): three finite numbers."""
    parts = text.split(',')
    if len(parts) != 3:
        raise PatchError('a move is <dx>,<dy>,<dz> in units: %r' % text, 'usage')
    try:
        values = [float(p) if p.strip() else 0.0 for p in parts]
    except ValueError:
        raise PatchError('a move is <dx>,<dy>,<dz> in units: %r' % text, 'usage')
    if not all(math.isfinite(v) for v in values):
        raise PatchError('a move takes finite numbers: %r' % text, 'usage')
    return values


def move(doc, moves):
    """Added pieces moved by deltas ({name: [dx, dy, dz]}), each exactly (to the document's 1/10,000 of a unit, never
    to a tile or a step). The parts the editor moves with a piece (one copied assembly) move with it by the same
    delta; a piece of a group whose other members stay is said."""
    doc = copy.deepcopy(doc)
    out = Outcome(doc)
    planned = {}
    for name, delta in moves.items():
        r = find_added(doc, name)
        for part in linked(doc, r):
            if part['actor'] in planned and planned[part['actor']] != list(delta):
                raise PatchError('%s is moved two ways (it is one assembly with %s)' % (short(part['actor']), name), 'twice')
            if not _triple(part.get('location')):
                raise PatchError('%s has no place to move' % short(part['actor']), 'malformed')
            if part is not r and part['actor'] not in planned:
                out.done.append('%s moves with %s (one assembly, as the editor moves it)' % (short(part['actor']), short(r['actor'])))
            planned[part['actor']] = list(delta)
    for r in _added(doc):
        if r['actor'] not in planned: continue
        before = list(r['location'])
        _move(r, planned[r['actor']])
        out.done.append('%s %s -> %s' % (short(r['actor']), _place(dict(location=before)), _place(r)))
    for g in doc.get('groups') or []:
        held = [m.get('added') for m in g.get('members') or [] if isinstance(m, dict)]
        if any(a in planned for a in held) and not all(a in planned for a in held if a):
            out.warnings.append('group %s keeps its other members where they are: in the editor it moves as one'
                                % str(g.get('id'))[:8])
    return out


# ---- delete-base ------------------------------------------------------------------------------------------------------

def delete_base(doc, actors):
    """Pieces, effects, sounds or lights of the base map deleted by name (an override `deleted`, as the editor writes
    a deletion: the record's pose and values go with it). They leave their groups. The map's own assemblies are not
    read here: the compile of the candidate refuses one split."""
    doc = copy.deepcopy(doc)
    out = Outcome(doc)
    source = (doc.get('source') or {}).get('map')
    if not isinstance(source, str):
        raise PatchError('the project names no base map', 'malformed')
    overrides = doc.get('overrides')
    if not _records_of(overrides):
        raise PatchError('the project\'s "overrides" is not a list of records', 'malformed')
    names = {r.get('actor') for r in _added(doc)}
    keys = set()
    for name in actors:
        actor = name if '.' in name else LEVEL + name
        if actor in names:
            raise PatchError('%s is an added piece, not one of the map\'s own' % name, 'added')
        target = dict(package=source, level='base', actor=actor)
        key = target_key(target)
        keys.add('orig|' + key)
        have = next((o for o in overrides if target_key(o.get('target')) == key), None)
        if have is not None and have.get('deleted'):
            out.done.append('%s was deleted already' % short(actor))
            continue
        if have is not None:
            overrides.remove(have)
            out.warnings.append('%s had an override (%s): a deletion keeps none of it' % (short(actor), ', '.join(sorted(k for k in have if k != 'target'))))
        overrides.append(dict(target=target, deleted=True))
        out.done.append('%s (%s) deleted' % (short(actor), kind_of(dict(target=target), override=True)))
    for gid, was, now in drop_members(doc, keys):
        out.done.append('group %s: %d members -> %s' % (gid[:8], was, now if now is not None else 'ended'))
    sort_records(doc)
    return out


# ---- merge-buildings --------------------------------------------------------------------------------------------------

def _building(doc, name):
    buildings = doc.get('buildings')
    if not _records_of(buildings):
        raise PatchError('the project has no buildings of its own', 'no-building')
    hits = [b for b in buildings if b.get('id') == name] or [b for b in buildings if b.get('name') == name]
    if len(hits) != 1:
        raise PatchError('%s names %d of the project\'s buildings' % (name, len(hits)), 'no-building' if not hits else 'ambiguous')
    if hits[0].get('replaces'):
        raise PatchError('%s stands for one of the map\'s own buildings: it is not merged' % name, 'map-building')
    return hits[0]


def merge_buildings(doc, keep, fold, name=None):
    """Two of the project's buildings made one: floor k of `keep` takes the boxes of floor k of `fold`, a floor
    `fold` has beyond `keep`'s is added, and a group that named `fold` names `keep` (once)."""
    doc = copy.deepcopy(doc)
    out = Outcome(doc)
    kept, folded = _building(doc, keep), _building(doc, fold)
    if kept is folded:
        raise PatchError('a building is not merged with itself', 'usage')
    floors = [dict(f, boxes=[list(x) for x in f.get('boxes') or []]) for f in kept.get('floors') or []]
    for k, f in enumerate(folded.get('floors') or []):
        if k < len(floors): floors[k]['boxes'] += [list(x) for x in f.get('boxes') or []]
        else: floors.append(dict(f, boxes=[list(x) for x in f.get('boxes') or []]))
    merged = dict(kept, floors=floors)
    if name: merged['name'] = name
    doc['buildings'] = [merged if b is kept else b for b in doc['buildings'] if b is not folded]
    renamed = 0
    for g in doc.get('groups') or []:
        members, seen = [], set()
        for m in g.get('members') or []:
            if isinstance(m, dict) and m.get('building') == folded.get('id'):
                m, renamed = dict(building=kept['id']), renamed + 1
            if member_key(m) not in seen:
                seen.add(member_key(m))
                members.append(m)
        g['members'] = members
    doc['groups'] = sorted(prune_groups(doc.get('groups') or []), key=lambda g: str(g.get('id')))
    out.done.append('%r and %r are one building%s, %d floors (%s)' % (
        kept.get('name'), folded.get('name'), ' named %r' % name if name else '', len(floors),
        ', '.join('%d boxes' % len(f['boxes']) for f in floors)))
    if renamed: out.done.append('%d group member(s) named the folded building: they name the kept one' % renamed)
    return out


# ---- to-grid ----------------------------------------------------------------------------------------------------------

def to_grid(doc, names, origin, step=96.0, offset=0.0, z_step=None, yaw_step=None):
    """Named added pieces moved onto a grid on purpose: their places' x and y to the nearest `origin` + `offset` + a
    whole number of `step`s (z by `z_step` from the origin's z, and the yaw to a whole number of `yaw_step` degrees,
    when given). The parts of one assembly move with the piece named, by its move. Each move is said."""
    doc = copy.deepcopy(doc)
    out = Outcome(doc)
    if not (_number(step) and step > 0) or (z_step is not None and not (_number(z_step) and z_step > 0)) \
            or (yaw_step is not None and not (_number(yaw_step) and 0 < yaw_step <= 360)):
        raise PatchError('a step is a number over 0 (a turn\'s step at most 360 degrees)', 'usage')
    if not (isinstance(origin, (list, tuple)) and len(origin) >= 2 and all(_number(v) for v in origin)):
        raise PatchError('the grid\'s origin is two or three numbers', 'usage')
    oz = origin[2] if len(origin) > 2 else 0.0
    snap = lambda v, o: o + round((v - o) / step) * step  # noqa: E731
    deltas = {}
    for name in names:
        r = find_added(doc, name)
        if not _triple(r.get('location')):
            raise PatchError('%s has no place to move' % short(r['actor']), 'malformed')
        x, y, z = r['location']
        target = [snap(x, origin[0] + offset), snap(y, origin[1] + offset),
                  oz + round((z - oz) / z_step) * z_step if z_step else z]
        delta = [round(t - v, PRECISION) for t, v in zip(target, (x, y, z))]
        turn = None
        if yaw_step and _triple(r.get('rotation')):
            unit = 65536.0 * yaw_step / 360.0
            yaw = r['rotation'][1]
            new = round(yaw / unit) * unit
            new = int(new) if float(new).is_integer() else round(new, 3)
            if new != yaw: turn = (yaw, new)
        for part in linked(doc, r):
            if part['actor'] in deltas and deltas[part['actor']][0] != delta:
                raise PatchError('%s would move two ways (it is one assembly with %s)' % (short(part['actor']), name), 'twice')
            deltas[part['actor']] = (delta, turn if part is r else None, part is r)
    for r in _added(doc):
        if r['actor'] not in deltas: continue
        delta, turn, named = deltas[r['actor']]
        before = list(r['location'])
        if any(delta): _move(r, delta)
        if turn:
            r['rotation'] = [r['rotation'][0], turn[1], r['rotation'][2]]
        if any(delta) or turn:
            out.done.append('%s %s -> %s%s%s' % (short(r['actor']), _place(dict(location=before)), _place(r),
                                                 ' (by (%s))' % ', '.join('%+g' % d for d in delta) if any(delta) else '',
                                                 ', yaw %s -> %s' % turn if turn else '' if named else ' (with its assembly)'))
        else:
            out.done.append('%s is on the grid already' % short(r['actor']))
    return out


# ---- carry-edits ------------------------------------------------------------------------------------------------------

def _plain(record, skip=('id', 'actor')):
    return {k: v for k, v in record.items() if k not in skip}


def _near(a, b):
    return _triple(a) and _triple(b) and all(abs(x - y) <= PLACE_SLACK for x, y in zip(a, b))


def _source(record):
    """What a record is a copy of: its source actor, or its recipe's values for one made by the editor."""
    if isinstance(record.get('from'), dict):
        return json.dumps(record['from'], sort_keys=True)
    return json.dumps({k: record.get(k) for k in ('template', 'cover', 'ladder', 'kind', 'generated') if k in record}, sort_keys=True)


def _counterpart(record, target):
    """The target's record that is `record`: the same id, else the one copy of the same source at the same place."""
    by_id = [t for t in target if record.get('id') and t.get('id') == record.get('id')]
    if by_id: return by_id[0], 'id'
    same = [t for t in target if _source(t) == _source(record) and _near(t.get('location'), record.get('location'))
            and (_near(t.get('rotation'), record.get('rotation')) or t.get('rotation') == record.get('rotation'))]
    if len(same) == 1: return same[0], 'place'
    return (None, 'ambiguous') if same else (None, None)


def _three_way(base, edited, target):
    """What a target value becomes when an edit (base -> edited) is carried: ('carry', value), ('already', None),
    ('left', None) when the target has it otherwise, or ('same', None) when there was no edit."""
    if base == edited: return 'same', None
    if target == base: return 'carry', edited
    if target == edited: return 'already', None
    return 'left', None


def carry_edits(base, edited, target):
    """The edits made from `base` to `edited` (the user's saves of the project) made again on `target` (a candidate
    made since from `base`, a regenerated one among them), so a hand's edits survive. An edit is carried where the
    target still has the thing as `base` had it; where the target has it otherwise it is left, and said. Added
    records are matched by id, else by their source and place; one the edits added takes a name and id of the
    target's own. The target keeps its id, output names, serial and the server's keys; the picture the edits chose
    is given in `picture` for the caller to bring (its bytes are not in a document)."""
    doc = copy.deepcopy(target)
    out = Outcome(doc)
    names = {}           # an actor of the base or the edited project -> the target's name for that record
    B = {r['actor']: r for r in _added(base)}
    E = {r['actor']: r for r in _added(edited)}
    T = _added(doc)
    for actor, b in B.items():
        t, how = _counterpart(b, T)
        if t is not None: names[actor] = t['actor']
        e = E.get(actor)
        if e == b: continue
        label = short(actor)
        if t is None:
            out.left.append('%s was %s by hand, but the candidate has %s' % (label, 'changed' if e else 'deleted',
                                                                             'two copies like it there' if how == 'ambiguous' else 'no such piece'))
            continue
        if e is None:
            if _plain(t) == _plain(b):
                T.remove(t)
                out.done.append('%s deleted (as by hand)' % short(t['actor']))
            else:
                out.left.append('%s was deleted by hand, but the candidate has it otherwise' % short(t['actor']))
            continue
        fields = _fields(b, e, skip=('id', 'actor'))
        carried, left = [], []
        for f in fields:
            verdict, value = _three_way(b.get(f, ...), e.get(f, ...), t.get(f, ...))
            if verdict == 'carry':
                if value is ...: t.pop(f, None)
                else: t[f] = copy.deepcopy(value)
                carried.append(f)
            elif verdict == 'left':
                left.append(f)
        if carried: out.done.append('%s: %s (as by hand; matched by %s)' % (short(t['actor']), ', '.join(carried), how))
        if left: out.left.append('%s: %s changed by hand, and the candidate changed it too' % (short(t['actor']), ', '.join(left)))
    first = serial = doc.get('nextSerial') if isinstance(doc.get('nextSerial'), int) else 0
    taken = {r['actor'] for r in T}
    for actor, e in E.items():
        if actor in B: continue
        like = [t for t in T if t['actor'] not in names.values() and _plain(t) == _plain(e)]
        if like:
            names[actor] = like[0]['actor']
            out.done.append('%s was added by hand; the candidate has it already as %s' % (short(actor), short(like[0]['actor'])))
            continue
        stem = re.sub(r'_copy\d+$', '', actor)
        if stem == actor and actor not in taken:
            name = actor
        else:
            serial += 1
            name = '%s_copy%d' % (stem, serial)
            while name in taken:
                serial += 1
                name = '%s_copy%d' % (stem, serial)
        record = dict(copy.deepcopy(e), actor=name, id=str(uuid.uuid5(NAMESPACE, '%s:carry:%s' % (doc.get('id'), name))))
        T.append(record)
        taken.add(name)
        names[actor] = name
        out.done.append('%s added (as by hand)%s' % (short(name), ' (by hand it is %s)' % short(actor) if name != actor else ''))
    if serial != first: doc['nextSerial'] = serial      # (the last serial used: a later copy never takes one again)
    for key, ident, word in (('overrides', lambda r: target_key(r.get('target')), 'the override of'),
                             ('buildings', lambda r: str(r.get('id')), 'building'),
                             ('landingZones', lambda r: str(r.get('id')), 'landing zone'),
                             ('areaLightBindings', lambda r: target_key(r.get('target')), 'the area light')):
        _carry_keyed(out, key, base.get(key), edited.get(key), ident, word)
    _carry_groups(out, base, edited, names)
    own = set(SERVER_KEYS) | {'id', 'output', 'nextSerial', 'schema', 'schemaVersion', 'added', 'overrides', 'groups',
                              'buildings', 'landingZones', 'areaLightBindings'}
    for key in sorted((set(base) | set(edited)) - own):
        verdict, value = _three_way(base.get(key, ...), edited.get(key, ...), doc.get(key, ...))
        if verdict == 'carry':
            if key == 'picture' and isinstance(value, dict):
                out.picture = value.get('sha256')
            if value is ...: doc.pop(key, None)
            else: doc[key] = copy.deepcopy(value)
            out.done.append('%s (as by hand)' % key)
        elif verdict == 'left':
            out.left.append('%s was changed by hand, and the candidate changed it too' % key)
    sort_records(doc)
    return out


def _carry_keyed(out, key, base, edited, ident, word, norm=None):
    """The records of one list carried, each whole: changed, added or taken out by hand. `norm` gives the spelling the
    three sides are compared in (the target's records not carried stay as they are)."""
    norm = norm or (lambda r: r)
    lists = [base or [], edited or [], out.doc.get(key) or []]
    if not all(_records_of(x) for x in lists):
        if base != edited: out.left.append('%s is not a list of records on one side: not carried' % key)
        return
    B, E = ({ident(r): norm(r) for r in x} for x in lists[:2])
    T = list(lists[2])
    for k in sorted(set(B) | set(E)):
        t = next((r for r in T if ident(r) == k), ...)
        verdict, value = _three_way(B.get(k, ...), E.get(k, ...), norm(t) if t is not ... else ...)
        if verdict == 'carry':
            at = T.index(t) if t is not ... else len(T)
            if t is not ...: T.remove(t)
            if value is not ...: T.insert(at, copy.deepcopy(value))
            out.done.append('%s %s %s (as by hand)' % (word, short(k), 'taken out' if value is ... else 'added' if t is ... else 'changed'))
        elif verdict == 'left':
            out.left.append('%s %s was changed by hand, and the candidate has it otherwise' % (word, short(k)))
    if T or key in out.doc: out.doc[key] = T


def _carry_groups(out, base, edited, names):
    """Groups carried as the other lists, their added members named as the target names them, each compared in the
    page's spelling."""
    rename = lambda g: tidy_group(dict(g, members=[dict(added=names.get(m['added'], m['added'])) if isinstance(m, dict) and 'added' in m
                                                   else m for m in g.get('members') or []]))  # noqa: E731
    sound = lambda d: [g for g in d.get('groups') or [] if isinstance(g, dict) and 'id' in g and isinstance(g.get('members'), list)]  # noqa: E731
    _carry_keyed(out, 'groups', [rename(g) for g in sound(base)], [rename(g) for g in sound(edited)], lambda g: str(g.get('id')),
                 'group', norm=lambda g: tidy_group(g) if isinstance(g.get('members'), list) else g)
    present = {r.get('actor') for r in _added(out.doc)}
    for g in out.doc.get('groups') or []:
        # (an added piece gone from the candidate is no member: the page keeps only the members on the map)
        if isinstance(g, dict) and isinstance(g.get('members'), list):
            g['members'] = [m for m in g['members'] if not (isinstance(m, dict) and 'added' in m and m['added'] not in present)]
    held = {}
    for g in out.doc.get('groups') or []:
        for m in g.get('members') or [] if isinstance(g, dict) else []:
            held.setdefault(member_key(m), []).append(g['id'])
    twice = sorted(k for k, ids in held.items() if len(ids) > 1)
    if twice:
        out.left.append('after the groups were carried, %s are in two groups: the candidate\'s groups need a look' % ', '.join(twice[:6]))
    out.doc['groups'] = prune_groups(out.doc.get('groups') or [])
