"""A Long War patch level's script switched off, or some of its changes cut out of it, in the variant's own copy of the
level (the patch levels plan, private/plans/todo/patch-levels-plan.md, Part E3; research/editor-contracts.md sections
21 and 22; how the game runs a link: research/native/kismet-links.md, findings F-366 to F-368).

The compiler (tools/editor/patch_edits.py) hands a level's edits over as the native edit's streamScripts[level], worked
out from the export's script record (tools/viewer/patch_script.py), so nothing here reads what the script means:
- {off: true, events: [path]}: every event the script runs from (its path under the persistent level) switched off,
  bEnabled false (native_copy.switch_off, the one writer of an event's bEnabled; patch_abductor_farm runs from two);
- {skip: [{id, entry: [{from, output, link, to}], next: [{op, input}], ops: [op], folds?: [id]}]}: each change cut out
  of the flow. Each entry link (element `link` of output `output`'s saved Links of op `from`, a None link counted, as
  the reader counts it) must lead to `to` as the export read it (a stale export is refused, never guessed at); then
  - `next` empty (the change ends its branch): its LinkedOp written None in place, its InputLinkIdx kept (F-368: the
    engine passes a None link over and never reads its index);
  - one `next`: its LinkedOp and InputLinkIdx written in place, to that op and input (G6a);
  - several (the change's last op forks): written to the first, and one link added to the entry's output for each of
    the others, after the output's own links, so the place of every link the export names holds (16 changes of 15
    levels): the one edit that resizes an array (native_copy's struct array helpers, as frac_columns.py's).
  A link re-pointed or added names an op of the same sequence and an input below that op's input count (the engine
  asserts on one out of range, and reads through an empty array for input 0 of an op with none): checked for every
  edit before anything is written. Two changes that follow each other on a branch come as one edit (the compiler folds
  them: the first's entry to the last's next), `ops` every op of the changes an edit cuts. Never an output's bDisabled
  (no cut behind the four engine ops that set their output's impulse themselves), never a variable link: what each op
  reads and writes, an Access Object List's list among it, stays as Long War saved it.

  skip(g, p, edits)      the package `p` (grown as `g`) with `edits` made; the record ({off} or {cut, added})
  verify(q, p, record)   the written copy `q` read back against `p`: its script off (every event saved off, nothing
                         reached), or every edited link as written, no op of a cut change reached from any event and
                         every other op the source reached still reached, and nothing of the sequence else changed

The readers take a None link as no link (kismet_talk.read_level, patch_script.walk, tools/upk/kismet_links.py), so a
copy read again shows the cut, and the export of a variant's copy reads its script as the game runs it.
"""
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'viewer'))
sys.path.insert(0, str(HERE.parent / 'upk'))
import props as legacy_props  # noqa: E402

LEVEL = 'TheWorld.PersistentLevel'
MAIN = LEVEL + '.Main_Sequence'


def short(path):
    return str(path).rsplit('.', 1)[-1]


def op_index(p, name, what='an op'):
    """The export of op `name` (its short name, as SeqAct_SetLOSBlocking_0) of the level's Main_Sequence, or a
    ValueError naming it."""
    i = p.by_name.get(MAIN + '.' + name)
    main = p.by_name.get(MAIN)
    if i is None or main is None or p.exports[i - 1]['outer'] != main or not p.cls(i).startswith('Seq') \
            or p.cls(i).startswith('SeqVar'):
        raise ValueError('%s has no %s %s in its Main_Sequence' % (Path(p.path).name, what, name))
    return i


def event_index(p, path):
    """The export of the sequence event at `path` (under the persistent level, as Main_Sequence.SeqEvent_LevelLoaded_0),
    or a ValueError."""
    i = p.by_name.get(LEVEL + '.' + path)
    if i is None or not p.cls(i).startswith('SeqEvent'):
        raise ValueError('%s has no sequence event %s' % (Path(p.path).name, path))
    return i


def input_count(p, i):
    """How many input links op `i` saves (0 where it saves none)."""
    item = p.properties(i)[0].get(('InputLinks', 0))
    return len(p.structs(item['value'])) if item else 0


def start_of(p, i):
    e = p.exports[i - 1]
    return legacy_props.props_start(p.data, e, p.names) - e['off']


def outputs_of(walker, data, start, name):
    """(the OutputLinks property as find_prop gives it, [(start, end)] of each output's struct) of an op's bytes."""
    import native_copy
    field = native_copy.find_prop(walker, data, start, len(data), 'OutputLinks[0]')
    if field is None:
        raise ValueError('%s saves no output links' % name)
    return field, native_copy.struct_elements(walker, data, field[2], field[3])


def links_of(walker, data, element):
    """(the Links property of an output's struct `element` (start, end), or None, [(start, end)] of each link)."""
    import native_copy
    s, e = element
    field = native_copy.find_prop(walker, data, s, e, 'Links[0]')
    return field, (native_copy.struct_elements(walker, data, field[2], field[3]) if field else [])


def link_fields(walker, raw):
    """(where LinkedOp's value lies, where InputLinkIdx's lies) in a link's bytes `raw`, each None where it saves none."""
    import native_copy
    op = native_copy.find_prop(walker, raw, 0, len(raw), 'LinkedOp[0]')
    way = native_copy.find_prop(walker, raw, 0, len(raw), 'InputLinkIdx[0]')
    return (op[2] if op else None), (way[2] if way else None)


def link_target(walker, raw):
    """(the op a link's bytes lead to, 0 for None, its input) as saved."""
    op_at, way_at = link_fields(walker, raw)
    return (struct.unpack_from('<i', raw, op_at)[0] if op_at is not None else 0,
            struct.unpack_from('<i', raw, way_at)[0] if way_at is not None else 0)


def fresh_link(g, target, way):
    """A link's bytes from its fields, as the game saves one: LinkedOp, InputLinkIdx, the closing None."""
    return (struct.pack('<iiiiii', g.name('LinkedOp'), 0, g.name('ObjectProperty'), 0, 4, 0) + struct.pack('<i', target)
            + struct.pack('<iiiiii', g.name('InputLinkIdx'), 0, g.name('IntProperty'), 0, 4, 0) + struct.pack('<i', way)
            + struct.pack('<ii', g.name('None'), 0))


def write_output(g, p, i, output, writes, adds):
    """Op `i`'s output `output` with its links `writes` ({link: (target, input)}: target 0 writes None and keeps the
    input) written and `adds` ([(target, input)]) added after its own. A link is written in place where it saves both
    fields (four bytes each, nothing resized), else from its fields; the Links array and the OutputLinks around it are
    sized anew only where a link is added or written whole."""
    import native_copy
    walker = native_copy.Walker(p, g)
    data = bytearray(g.export_data(i))
    field, outputs = outputs_of(walker, data, start_of(p, i), short(p.name(i)))
    links_field, links = links_of(walker, data, outputs[output])
    resized = bool(adds)
    raws = []
    for k, (ls, le) in enumerate(links):
        raw = bytearray(data[ls:le])
        if k in writes:
            target, way = writes[k]
            op_at, way_at = link_fields(walker, raw)
            if op_at is None or (target and way and way_at is None):
                kept = link_target(walker, raw)[1]
                raw, resized = bytearray(fresh_link(g, target, way if target else kept)), True
            else:
                struct.pack_into('<i', raw, op_at, target)
                if target and way_at is not None:
                    struct.pack_into('<i', raw, way_at, way)
        raws.append(bytes(raw))
    if not resized:
        for (ls, le), raw in zip(links, raws):
            data[ls:le] = raw
        g.relocate(i, bytes(data))
        return
    raws += [fresh_link(g, t, w) for t, w in adds]
    element = native_copy.with_array(g, data, outputs[output], links_field, 'Links', raws)
    pieces = [element if n == output else bytes(data[s:e]) for n, (s, e) in enumerate(outputs)]
    g.relocate(i, native_copy.rebuilt(data, field, pieces))


def plan(p, edits):
    """The skips of `edits` checked against the package and grouped by op and output: [(op export, output, {link:
    (target, input)}, [(target, input)] added, [record rows])], and the record's rows. Every check is made here, before
    anything is written: an entry link that leads elsewhere than the export read, a next that is no op of the sequence
    or an input that op lacks."""
    import native_copy
    walker = native_copy.Walker(p)
    groups, seen, rows = {}, set(), []
    for change in edits.get('skip') or []:
        cid = change.get('id')
        if not change.get('entry'):
            raise ValueError('%s: the change %s has no way in to cut' % (Path(p.path).name, cid))
        nexts = []
        for n in change.get('next') or []:
            t = op_index(p, n['op'], 'op to lead to,')
            way = int(n.get('input') or 0)
            count = input_count(p, t)
            if not 0 <= way < count:
                raise ValueError('%s: %s has %d inputs, and the cut of %s would lead to its input %d'
                                 % (Path(p.path).name, n['op'], count, cid, way))
            nexts.append((t, way))
        for link in change['entry']:
            src = op_index(p, link['from'], 'op leading into a change,')
            output, k = int(link['output']), int(link['link'])
            if (src, output, k) in seen:
                raise ValueError('%s: %s output %d link %d is cut twice' % (Path(p.path).name, link['from'], output, k))
            seen.add((src, output, k))
            e = p.exports[src - 1]
            data = bytes(p.data[e['off']:e['off'] + e['size']])
            _, outputs = outputs_of(walker, data, start_of(p, src), link['from'])
            if not 0 <= output < len(outputs):
                raise ValueError('%s: %s has %d outputs, not an output %d' % (Path(p.path).name, link['from'], len(outputs), output))
            _, links = links_of(walker, data, outputs[output])
            if not 0 <= k < len(links):
                raise ValueError('%s: %s output %d has %d links, not a link %d'
                                 % (Path(p.path).name, link['from'], output, len(links), k))
            ls, le = links[k]
            target, _ = link_target(walker, data[ls:le])
            want = op_index(p, link['to'], 'op entered,') if link.get('to') else None
            if want is not None and target != want:
                raise ValueError('%s: %s output %d link %d leads to %s, not to %s as the export read it: the level is not '
                                 'the one the export read' % (Path(p.path).name, link['from'], output, k,
                                                               short(p.name(target)) if target > 0 else 'nothing', link['to']))
            for t, _ in nexts:
                if p.exports[t - 1]['outer'] != e['outer']:
                    raise ValueError('%s: %s is not in %s\'s sequence' % (Path(p.path).name, short(p.name(t)), link['from']))
            group = groups.setdefault((src, output), dict(writes={}, adds=[]))
            group['writes'][k] = nexts[0] if nexts else (0, None)
            group['adds'] += nexts[1:]
            rows.append(dict(change=cid, **{'from': link['from']}, output=output, link=k, was=short(p.name(target)),
                             now=short(p.name(nexts[0][0])) if nexts else None, input=nexts[0][1] if nexts else None,
                             added=[dict(op=short(p.name(t)), input=w) for t, w in nexts[1:]]))
    return [(src, output, v['writes'], v['adds']) for (src, output), v in sorted(groups.items())], rows


def skip(g, p, edits):
    """The level `p` (grown as `g`) with its script's `edits` made (the module's docstring). Returns the record: {off:
    [event paths]} for a script switched off, else {cut: [{id, ops, folds}], links: [{change, from, output, link, was,
    now, input, added}]}."""
    import native_copy
    if edits.get('off'):
        events = [event_index(p, path) for path in edits.get('events') or []]
        if not events:
            raise ValueError('%s: the script is switched off by no event' % Path(p.path).name)
        native_copy.switch_off(g, p, events)
        return dict(off=sorted(edits['events']))
    groups, rows = plan(p, edits)
    for src, output, writes, adds in groups:
        write_output(g, p, src, output, writes, adds)
    return dict(cut=[dict(id=c['id'], ops=sorted(c.get('ops') or []), folds=list(c.get('folds') or []))
                     for c in edits.get('skip') or []], links=rows)


def flow(p):
    """The level's flow as the talk rule reads it (kismet_talk.read_level: a None link is none): ({op short name: [(to
    short name, input)]}, [the enabled events' short names]), over the persistent level's sequence."""
    import kismet_talk
    level = kismet_talk.read_level(p)
    if level.unread:
        raise ValueError('%s: its script reads only in part: %s' % (Path(p.path).name, level.unread[:3]))
    edges = {level.short[i]: [(level.short[t], way) for t, way in outs if t in level.short]
             for i, (_, outs, _, _) in level.ops.items()}
    events = sorted(level.short[e] for e, ev in level.events.items() if ev['enabled'])
    return edges, events


def reached(edges, events):
    """The ops the events reach (the events left out)."""
    seen, queue = set(), list(events)
    while queue:
        a = queue.pop()
        for t, _ in edges.get(a, ()):
            if t not in seen:
                seen.add(t)
                queue.append(t)
    return seen - set(events)


def sequence_props(p):
    """{op or variable short name: its properties but OutputLinks} of the level's Main_Sequence."""
    main = p.by_name.get(MAIN)
    out = {}
    for i in range(1, len(p.exports) + 1):
        if main is not None and p.exports[i - 1]['outer'] == main:
            out[short(p.name(i))] = {k: v for k, v in p.properties(i)[0].items() if k[0] not in ('OutputLinks', 'bEnabled')}
    return out


def verify(q, p, record):
    """The written copy `q` read back against the source `p` (the module's docstring). Raises ValueError on a
    difference; returns the record with what was read: reached (how many ops the source's events reach, and the
    copy's), and for a cut the ops no longer reached."""
    import patch_script
    before_edges, before_events = flow(p)
    edges, events = flow(q)
    if record.get('off') is not None:
        for path in record['off']:
            i = event_index(q, path)
            if q.effective(i, 'bEnabled', True):
                raise ValueError('the copy has the event %s switched on' % path)
        left = reached(edges, events)
        if left:
            raise ValueError('the copy\'s script still runs %s from %s' % (sorted(left)[:5], events))
        return dict(record, reached=dict(source=len(reached(before_edges, before_events)), copy=0))
    walked = patch_script.walk(q)
    ops = {op.short: op for op in walked.ops.values()}
    for row in record.get('links') or []:
        op = ops.get(row['from'])
        if op is None or row['output'] >= len(op.outputs):
            raise ValueError('the copy has no %s output %d' % (row['from'], row['output']))
        got = {k: (short(q.name(t)), way) for k, t, way in op.outputs[row['output']]}
        if row['now'] is None and row['link'] in got:
            raise ValueError('the copy\'s %s output %d link %d still leads to %s' % (row['from'], row['output'], row['link'],
                                                                                   got[row['link']][0]))
        if row['now'] is not None and got.get(row['link']) != (row['now'], row['input']):
            raise ValueError('the copy\'s %s output %d link %d leads to %s, not %s input %d' % (
                row['from'], row['output'], row['link'], got.get(row['link']), row['now'], row['input']))
        for a in row['added']:
            if (a['op'], a['input']) not in got.values():
                raise ValueError('the copy\'s %s output %d has no link to %s input %d' % (row['from'], row['output'], a['op'], a['input']))
    cut = {o for c in record.get('cut') or [] for o in c['ops']}
    was, now = reached(before_edges, before_events), reached(edges, events)
    still = sorted(now & cut)
    if still:
        raise ValueError('the copy\'s script still reaches %s, of a change it cuts' % ', '.join(still[:6]))
    lost = sorted(was - cut - now)
    if lost:
        raise ValueError('the copy\'s script no longer reaches %s, of no change it cuts' % ', '.join(lost[:6]))
    if events != before_events:
        raise ValueError('the copy runs from %s, not %s' % (events, before_events))
    before, after = sequence_props(p), sequence_props(q)
    changed = sorted(n for n in set(before) | set(after) if before.get(n) != after.get(n))
    if changed:
        raise ValueError('the copy\'s sequence differs beyond its links in %s' % ', '.join(changed[:6]))
    edited = {row['from'] for row in record.get('links') or []}
    walked_p = {op.short: op for op in patch_script.walk(p).ops.values()}
    other = sorted(n for n, op in walked_p.items() if n not in edited and ops.get(n) is not None
                   and ops[n].outputs != op.outputs)
    if other:
        raise ValueError('the copy\'s links differ in %s, which no cut edits' % ', '.join(other[:6]))
    return dict(record, reached=dict(source=len(was), copy=len(now)), unreached=sorted(was - now))
