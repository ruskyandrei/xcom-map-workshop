"""In-place translation of a base level's script cues. The original export is their identity.

An override carries the export, class and source hash from the read-only list. A cue has no new
actor, turn, parent, brush or event. Verify it against the original package before writing and
again in the final package. Reject an attachment or a project which removes these script actors.
"""
from collections import defaultdict
import hashlib
import math
import re

CLASSES = ('TriggerVolume', 'XComSquadVisiblePoint', 'PointInSpace')
PREFIX = 'TheWorld.PersistentLevel.'


def vector(v):
    return (isinstance(v, (list, tuple)) and len(v) == 3
            and all(type(n) in (int, float) and -3.4e38 <= n <= 3.4e38 for n in v))


def wish(record, source):
    """A checked move from one override, without reading a package. Fail closed on extra edits."""
    if set(record) != {'target', 'location', 'rotation', 'cue'}:
        raise ValueError('A base cue takes only its original identity and turn and a new location.')
    t, cue = record['target'], record['cue']
    if (not isinstance(t, dict) or set(t) != {'actor', 'package', 'level'} or t['level'] != 'base'
            or t['package'] != source.get('map') or not isinstance(t['actor'], str)):
        raise ValueError('Choose a cue on the project’s own base map.')
    if (not isinstance(cue, dict) or set(cue) != {'actorClass', 'export', 'sha256'}
            or cue['actorClass'] not in CLASSES or type(cue['export']) is not int or cue['export'] < 1):
        raise ValueError('Expected a named base cue and its original export from mapmaker cues.')
    if (not isinstance(cue['sha256'], str) or not re.fullmatch('[0-9a-f]{64}', cue['sha256'])
            or cue['sha256'] != source.get('sha256')):
        raise ValueError('The base cue belongs to another source package. Read mapmaker cues again.')
    actor = t['actor'].removeprefix(PREFIX)
    if (t['actor'] != PREFIX + actor or not re.fullmatch(r'[A-Za-z0-9_]+', actor)
            or not vector(record['location']) or not vector(record['rotation'])
            or not all(type(v) is int for v in record['rotation'])):
        raise ValueError('A base cue requires its short name, original turn and three finite coordinates.')
    return dict(actor=actor, location=list(record['location']), rotation=list(record['rotation']), **cue)


def cue_record(cue, location, source):
    """The project's ordinary override. The caller supplies a full row from the original package."""
    fields = ('actor', 'actorClass', 'export', 'sha256', 'rotation')
    if not isinstance(cue, dict) or not all(k in cue for k in fields) or not isinstance(cue['actor'], str):
        raise ValueError('Choose an original actor row from mapmaker cues.')
    record = dict(target=dict(actor=PREFIX + cue['actor'], package=source.get('map'), level='base'),
                  cue={k: cue[k] for k in ('actorClass', 'export', 'sha256')},
                  location=list(location), rotation=cue['rotation'])
    wish(record, source)
    record['rotation'] = list(record['rotation'])
    return record


def inventory(p, sha256):
    """The live names and poses, world brush bounds and direct Kismet references of a persistent Level."""
    import native_copy
    import scene_metadata
    live = {i for i in native_copy.level_actors(p) if i > 0 and p.cls(i) in CLASSES}
    refs = defaultdict(list)
    named, _, _, unread = scene_metadata.kismet_walk(p)
    for j, items in named.items():
        for i, prop in items:
            if i in live:
                refs[i].append(dict(node=p.paths[j - 1], export=j, field=prop))
    result = {}
    for i in sorted(live):
        path = p.paths[i - 1]
        if not path.startswith(PREFIX) or '.' in path[len(PREFIX):]:
            continue
        actor = path[len(PREFIX):]
        loc, rot = native_copy.placed_pose(p, i)
        problems = []
        if p.effective(i, 'Base', 0):
            problems.append('attached to another actor')
        bounds = None
        brush = None
        if p.cls(i) == 'TriggerVolume':
            try:
                lo, hi = native_copy.brush_box(p, i)
                bounds = list(lo) + list(hi)
                j = p.own(i, 'Brush')
                b = p.exports[j - 1]
                digest = hashlib.sha256(p.data[b['off']:b['off'] + b['size']]).hexdigest()
                brush = dict(export=j, sha256=digest)
            except ValueError as error:
                problems.append(str(error))
        if actor in result:
            raise ValueError('Duplicate base cue %s' % actor)
        result[actor] = dict(actor=actor, actorClass=p.cls(i), export=i, sha256=sha256,
                             location=list(loc), rotation=list(rot), bounds=bounds, brush=brush,
                             references=sorted(refs[i], key=lambda r: (r['export'], r['field'])),
                             blocked=problems)
    return result, [str(note) for note in unread]


def expect(moves, original):
    """Preview the destination and the translated world box without changing the source."""
    rows = {}
    for move in moves:
        name = move['actor']
        src = original.get(name)
        if name in rows or not src or any(move[k] != src[k] for k in ('export', 'actorClass', 'sha256', 'rotation')):
            raise ValueError('%s is missing, duplicated, changed or turned. Choose it again from mapmaker cues.' % name)
        if src['blocked']:
            raise ValueError('%s cannot move (%s).' % (name, ', '.join(src['blocked'])))
        delta = [v - o for v, o in zip(move['location'], src['location'])]
        box = [v + delta[i % 3] for i, v in enumerate(src['bounds'])] if src['bounds'] else None
        rows[name] = dict(src, location=move['location'], bounds=box)
    return rows


def check(p, wanted, sha256):
    """Check index, turn, brush and directly linked nodes in the variant, with float32 placement tolerance."""
    actual, unread = inventory(p, sha256)
    if unread:
        raise ValueError('Could not read all script references (%s).' % unread[0])
    for name, row in wanted.items():
        live = actual.get(name)
        if not live:
            raise ValueError('The built level has no %s.' % name)
        for field in ('actorClass', 'export', 'rotation', 'references', 'blocked', 'brush'):
            if live[field] != row[field]:
                raise ValueError('%s changed %s in the built level.' % (name, field))
        for field in ('location', 'bounds'):
            a, b = live[field] or [], row[field] or []
            if len(a) != len(b) or not all(math.isclose(x, y, rel_tol=1.2e-7, abs_tol=0.005) for x, y in zip(a, b)):
                raise ValueError('%s has different %s in the built level.' % (name, field))
    return {name: actual[name] for name in wanted}


def apply(source, built, out, sha256, moves):
    """Only the temporary build copy is transformed. The Build checks again after compression."""
    from package import Package
    from package_grow import Grower
    from stream_copy import move_actors
    original, unread = inventory(Package(source), sha256)
    if unread:
        raise ValueError('Could not read all original script references (%s).' % unread[0])
    wanted = expect(moves, original)
    p = Package(built)
    check(p, {name: original[name] for name in wanted}, sha256)
    g = Grower(built)
    rows = move_actors(g, p, list(wanted.values()), built)
    g.write(str(out))
    check(Package(out), wanted, sha256)
    return rows, wanted
