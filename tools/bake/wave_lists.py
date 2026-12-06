"""A wave system's reinforcement points rewritten (private/plans/todo/exalt-stages-plan.md, Part D1; F-340).

An XComWaveSystem's `m_arrAlienSets` is an array of AlienSet structs (EventName, DisableEvent, Waves), each wave an
AlienWave (TurnAppearance, Groups), each group an AlienGroup (Scalable, AlienType, NumAliens, Hunter, SpawnPoints,
OriginationPoints, SpawnMethod, m_strOnGroupActivated, m_strOnGroupSpawned, Priority: the script's order,
XComWaveSystem.uc). Each struct of an array is a run of tagged properties closed by None, saving only what differs
from the struct's defaults: a group with no origins saves no OriginationPoints. A group's SpawnPoints (its
destinations) is an array of object references: a count, then each reference's 4 bytes.

`read` gives the groups' destinations, `rewrite` the whole value with chosen groups' destinations replaced. Every tag
holding a changed list is sized anew (the group's SpawnPoints, its wave's Groups, its set's Waves); the property's own
tag is its writer's (stream_copy.py sets it with native_lights.set_property). Everything else is kept byte for byte,
so a rewrite with the lists unchanged gives the same bytes. A group that saves no SpawnPoints gets a tag before the
first of the properties after it in the script's order that it saves (the name SpawnPoints and the kind
ArrayProperty must be in the package's name table already); a group given no destinations keeps its tag, with count
0, or stays without one. `share` and `stage_lists` are the plan's rule D9: a stage's points shared out among each
wave's groups in turn, the groups that send an event when they spawn served first (`events`: the game sends a group's
m_strOnGroupSpawned through each unit it spawns, so a group given no point sends nothing; Police Station's data recovery
closes its second stage, and ends its last wave, with such events: F-341).

The bytes are walked by props.tags with the names they were written with: for bytes a Build has written, its
grower's table (package_grow.Grower names).
"""
import struct

import props as legacy_props

NAMED = ('StructProperty', 'ByteProperty')      # kinds whose tag holds a struct or enum name before the value
# AlienGroup's properties after SpawnPoints, in the script's order: an added SpawnPoints tag goes before the first
# of these the group saves, else before its closing None
AFTER_POINTS = ('OriginationPoints', 'SpawnMethod', 'm_strOnGroupActivated', 'm_strOnGroupSpawned', 'Priority')


def _rows(b, at, end, names):
    """The tagged properties of the run from `at`: ([(name, kind, array index, value offset, size, tag start)], the
    offset after the closing None). A ValueError where the tags do not follow each other."""
    rows, after = legacy_props.read_tags(b, at, end, names)
    out, pos = [], at
    for name, kind, _, index, v, size in rows:
        start = v - 24 - (8 if kind in NAMED else 0)
        if start != pos:
            raise ValueError('property %s at %d does not follow the one before it (%d)' % (name, start, pos))
        out.append((name, kind, index, v, size, start))
        pos = v + size
    if after != pos + 8:
        raise ValueError('the closing None at %d does not follow the last property (%d)' % (after - 8, pos))
    return out, after


def _elements(b, v, size, names):
    """The structs of the array of structs whose value (its count, then each struct's tagged properties) is at `v`:
    [(start, end)]. A ValueError where they do not fill the value."""
    if size < 4:
        raise ValueError('an array of %d bytes at %d holds no count' % (size, v))
    count = struct.unpack_from('<i', b, v)[0]
    if count < 0:
        raise ValueError('an array at %d counts %d' % (v, count))
    out, pos, end = [], v + 4, v + size
    for _ in range(count):
        _, after = legacy_props.read_tags(b, pos, end, names)
        out.append((pos, after))
        pos = after
    if pos != end:
        raise ValueError('the array at %d holds %d bytes past its %d structs' % (v, end - pos, count))
    return out


def _value(rows, name, kind):
    """The row of property `name` (array index 0) of a run's rows, or None; a ValueError where it is saved as another
    kind."""
    for row in rows:
        if row[0] == name and row[2] == 0:
            if row[1] != kind:
                raise ValueError('%s is saved as a %s, not a %s' % (name, row[1], kind))
            return row
    return None


def _refs(b, row):
    """The object references of an array of them (a row of _rows)."""
    _, _, _, v, size, _ = row
    count = struct.unpack_from('<i', b, v)[0] if size >= 4 else -1
    if count < 0 or size != 4 + 4 * count:
        raise ValueError('an object array at %d of %d bytes counts %d' % (v, size, count))
    return list(struct.unpack_from('<%di' % count, b, v + 4))


def read(b, names, at=0, end=None):
    """The destinations of each group of the m_arrAlienSets value `b[at:end]` (its count and its sets): [[[object
    references, or None for a group that saves no SpawnPoints] per group] per wave] per set."""
    end = len(b) if end is None else end
    out = []
    for s0, s1 in _elements(b, at, end - at, names):
        rows, _ = _rows(b, s0, s1, names)
        waves = _value(rows, 'Waves', 'ArrayProperty')
        sets = []
        for w0, w1 in (_elements(b, waves[3], waves[4], names) if waves else []):
            rows, _ = _rows(b, w0, w1, names)
            groups = _value(rows, 'Groups', 'ArrayProperty')
            wave = []
            for g0, g1 in (_elements(b, groups[3], groups[4], names) if groups else []):
                rows, _ = _rows(b, g0, g1, names)
                points = _value(rows, 'SpawnPoints', 'ArrayProperty')
                wave.append(_refs(b, points) if points else None)
            sets.append(wave)
        out.append(sets)
    return out


def events(b, names, at=0, end=None):
    """Whether each group of the m_arrAlienSets value `b[at:end]` sends an event when it spawns (it saves an
    m_strOnGroupSpawned other than None): [[[bool] per group] per wave] per set, the shape of read's."""
    end = len(b) if end is None else end
    out = []
    for s0, s1 in _elements(b, at, end - at, names):
        rows, _ = _rows(b, s0, s1, names)
        waves = _value(rows, 'Waves', 'ArrayProperty')
        sets = []
        for w0, w1 in (_elements(b, waves[3], waves[4], names) if waves else []):
            rows, _ = _rows(b, w0, w1, names)
            groups = _value(rows, 'Groups', 'ArrayProperty')
            wave = []
            for g0, g1 in (_elements(b, groups[3], groups[4], names) if groups else []):
                rows, _ = _rows(b, g0, g1, names)
                row = _value(rows, 'm_strOnGroupSpawned', 'NameProperty')
                wave.append(row is not None and str(names[struct.unpack_from('<i', b, row[3])[0]]) != 'None')
            sets.append(wave)
        out.append(sets)
    return out


def _name_index(names, text):
    """Where `text` stands in the name table (number 0), or a ValueError."""
    try:
        return list(names).index(text)
    except ValueError:
        raise ValueError('the package\'s name table has no %s: a group\'s SpawnPoints tag can\'t be added' % text) from None


def _run(b, at, end, names, changes):
    """The run of tagged properties from `at` rebuilt: each property named in `changes` ({name: (kind, function of
    (value offset, size) giving the new value bytes)}) given its new value and its tag's size; every other byte kept."""
    rows, after = _rows(b, at, end, names)
    out = bytearray()
    for name, kind, index, v, size, start in rows:
        change = changes.get(name) if index == 0 else None
        if change is None:
            out += b[start:v + size]
            continue
        if kind != change[0]:
            raise ValueError('%s is saved as a %s, not a %s' % (name, kind, change[0]))
        new = change[1](v, size)
        head = bytearray(b[start:v])
        struct.pack_into('<i', head, 16, len(new))
        out += head + new
    out += b[after - 8:after]
    return bytes(out)


def _array(b, v, size, names, edit):
    """The array of structs at `v` rebuilt: its count, then edit(k, start, end), the k-th struct's bytes."""
    return bytes(b[v:v + 4]) + b''.join(edit(k, s, e) for k, (s, e) in enumerate(_elements(b, v, size, names)))


def _group(b, at, end, names, refs):
    """An AlienGroup's run with its destinations `refs`: its SpawnPoints set, added where it saves none (before the
    first of AFTER_POINTS it saves); a group without one given none stays as it is."""
    raw = struct.pack('<i%di' % len(refs), len(refs), *refs)
    rows, after = _rows(b, at, end, names)
    if _value(rows, 'SpawnPoints', 'ArrayProperty') is not None:
        return _run(b, at, end, names, {'SpawnPoints': ('ArrayProperty', lambda v, size: raw)})
    if not refs:
        return bytes(b[at:end])
    tag = struct.pack('<iiiiii', _name_index(names, 'SpawnPoints'), 0, _name_index(names, 'ArrayProperty'), 0, len(raw), 0)
    where = next((row[5] for row in rows if row[0] in AFTER_POINTS), after - 8)
    return bytes(b[at:where]) + tag + raw + bytes(b[where:end])


def rewrite(b, names, lists, at=0, end=None):
    """The m_arrAlienSets value `b[at:end]` with the destinations of the groups `lists` names ({(set, wave, group),
    each from 0: [object references]}) replaced, each enclosing tag sized anew; a ValueError for a group the value
    lacks. Returns the new value's bytes (count and sets)."""
    end = len(b) if end is None else end
    lists = {tuple(k): [int(r) for r in refs] for k, refs in lists.items()}
    shape = read(b, names, at, end)
    for s, w, g in lists:
        if not (0 <= s < len(shape) and 0 <= w < len(shape[s]) and 0 <= g < len(shape[s][w])):
            raise ValueError('the wave system has no set %d wave %d group %d' % (s + 1, w + 1, g + 1))

    def group_of(s, w):
        return lambda g, start, stop: (_group(b, start, stop, names, lists[(s, w, g)]) if (s, w, g) in lists
                                       else bytes(b[start:stop]))

    def wave_of(s):
        def edit(w, start, stop):
            if not any(k[:2] == (s, w) for k in lists):
                return bytes(b[start:stop])
            return _run(b, start, stop, names,
                        {'Groups': ('ArrayProperty', lambda v, size: _array(b, v, size, names, group_of(s, w)))})
        return edit

    def set_of(s, start, stop):
        if not any(k[0] == s for k in lists):
            return bytes(b[start:stop])
        return _run(b, start, stop, names, {'Waves': ('ArrayProperty', lambda v, size: _array(b, v, size, names, wave_of(s)))})
    return _array(b, at, end - at, names, set_of)


def share(points, groups, first=()):
    """`points` shared out among `groups` groups in turn (the stages plan's D9): the groups `first` names (those that
    send an event when they spawn), then the others, each in the level's order, point k going to the k-th of that turn
    (mod groups). [[points] per group]; a group may get none, never one of `first` while another has a point."""
    turn = [g for g in range(groups) if g in set(first)] + [g for g in range(groups) if g not in set(first)]
    out = [[] for _ in range(groups)]
    for k, point in enumerate(points):
        out[turn[k % groups]].append(point)
    return out


def stage_lists(shape, s, points, sends=None):
    """{(set, wave, group): points} for every wave of set `s` (from 0) of `shape` (read's), each wave's groups
    sharing `points` in turn (share), those that send an event when they spawn first (`sends`: events', or None)."""
    def first(w):
        return [g for g, yes in enumerate(sends[s][w]) if yes] if sends else []
    return {(s, w, g): mine for w, groups in enumerate(shape[s]) for g, mine in enumerate(share(points, len(groups), first(w)))}
