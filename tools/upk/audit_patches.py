"""Long War's patch levels taken apart into changes: a read-only research tool, not shipped.

  python -B tools/upk/audit_patches.py <CookedPCConsole folder> [--json out.json] [--level patch_bar] [--proposed]

For every patch_*.upk of the folder: the level's actors by class, its script's events, and its script taken apart
into changes by the rule the script reader is to follow, each op classed by tools/viewer/patch_actions.json:

- the walk starts at the level's one enabled sequence event; a second one, or none, leaves the script whole
  (`events`);
- a change is one action op with the ops that fill the variables it reads, found by following its variable links
  back through the flow ops and choosers that write them; actions whose such ops meet are one change (the first in
  the run is its action, the others are `also`);
- the change's run is those ops that lead to its action without leaving them; a chooser or flow op at the run's start
  that also leads out of it (a fork) stays in the script, a selector `outside` the run, and so does one that feeds
  the change from elsewhere;
- `entry` is the link into the run (the one op's links into its first op: the Level Loaded event's three outputs
  are one way in), `next` the one op and input the run leads out to, none where it ends its branch; more than one way
  in or out leaves the script whole (`flow`);
- changes that follow each other on a branch (one's next is the other's first op), of one action class with equal
  values but for the level's own actors each names, are one change;
- a latent op or a condition reached leaves the script whole (`latent`, `condition`), so does an op class the table
  lacks (`unknown-op`), an output link turned off or delayed (`flow`) and an op that can't be read (`unread`). The
  changes found are listed under a whole script all the same.

--proposed takes the scripts apart by the rule with three changes the install asks for: a change whose last op leads
to several ops (a fork after it) has each of them as its next; changes entered by links of one output of one op
(siblings of one fork), each ending its branch, of one action class with equal values, are one change; and an action
on the way from a For Loop's body back to the loop is in the loop's change.

It prints a line a level and the totals; --level prints one level's changes in full; --json writes every record.
"""
import argparse
import collections
import json
import struct
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import paths  # noqa: E402
paths.use('viewer')
from package import FormatError, Package  # noqa: E402
import scene_metadata  # noqa: E402

LEVEL = 'TheWorld.PersistentLevel'
TABLE = TOOLS / 'viewer' / 'patch_actions.json'
SEQUENCES = ('Sequence', 'PrefabSequence')
REASONS = ('unread', 'events', 'unknown-op', 'latent', 'condition', 'flow')
# what of an op is the editor's layout, its links or its class's bookkeeping, not a setting
LAYOUT = {'objposx', 'objposy', 'drawwidth', 'drawheight', 'outputlabelx', 'outputlabely', 'parentsequence',
          'objname', 'objcomment', 'objinstanceversion', 'objcategory', 'objcolor', 'outputlinks', 'inputlinks',
          'variablelinks', 'eventlinks', 'maxwidth', 'bcallhandler', 'bautoactivateoutputlinks', 'targets',
          'bsuppressautocomment', 'boutputobjcommenttoscreen'}


def text(raw):
    """A StrProperty's value from its raw bytes ('' for none)."""
    if not isinstance(raw, (bytes, bytearray)) or len(raw) < 4:
        return '' if raw is None else str(raw)
    n = struct.unpack_from('<i', raw)[0]
    if n > 0:
        return bytes(raw[4:4 + n - 1]).decode('latin-1')
    if n < 0:
        return bytes(raw[4:4 - 2 * n - 2]).decode('utf-16-le')
    return ''


def short(path):
    return str(path).rsplit('.', 1)[-1]


class Op:
    """A sequence op as saved: cls, short, outputs [[(target, input)]], flags (outputs turned off or delayed), links
    [(desc, member, writable, [variable])], props {lower-case name: item}, comment."""

    def __init__(self, cls, name):
        self.cls, self.short = cls, name
        self.outputs, self.flags, self.links, self.props, self.comment = [], [], [], {}, ''


class Script:
    """A level's sequence: ops {export: Op}, variables {export: {cls, short, key, value}}, persistent (its export),
    listed (the level's actors), actors {export: class} of the listed ones, unread [(name, why)], nested (ops in a
    sequence under the main one)."""

    def __init__(self):
        self.ops, self.variables, self.actors, self.unread, self.nested = {}, {}, {}, [], []
        self.persistent, self.listed = None, None


def read_script(p):
    """Package `p`'s persistent level's sequence and actors (a Script)."""
    s = Script()
    s.persistent = p.by_name.get(LEVEL)
    main = p.by_name.get(LEVEL + '.Main_Sequence')
    for i in range(1, len(p.exports) + 1):
        path = p.paths[i - 1]
        cls = p.cls(i)
        if not path.startswith(LEVEL + '.') or not (cls.startswith('Seq') or cls in SEQUENCES):
            continue
        if cls in SEQUENCES:
            if i != main:
                s.nested.append(short(path))
            continue
        try:
            props = p.properties(i)[0]
            if cls.startswith('SeqVar'):
                s.variables[i] = read_variable(p, i, cls, props)
                continue
            op = Op(cls, short(path))
            if p.exports[i - 1]['outer'] != main:
                s.nested.append(op.short)
            op.props = {name.lower(): item for (name, slot), item in props.items() if slot == 0}
            op.comment = text(props.get(('ObjComment', 0), {}).get('value'))
            item = props.get(('OutputLinks', 0))
            for row in p.structs(item['value']) if item else []:
                found = row.get(('Links', 0))
                targets = []
                for one in p.structs(found['value']) if found else []:
                    target = one.get(('LinkedOp', 0), {}).get('value')
                    if isinstance(target, int) and target > 0:
                        targets.append((target, one.get(('InputLinkIdx', 0), {}).get('value') or 0))
                if row.get(('bDisabled', 0), {}).get('value') or row.get(('ActivateDelay', 0), {}).get('value'):
                    op.flags.append(len(op.outputs))
                op.outputs.append(targets)
            item = props.get(('VariableLinks', 0))
            for row in p.structs(item['value']) if item else []:
                linked = row.get(('LinkedVariables', 0), {}).get('value')
                member = row.get(('PropertyName', 0), {}).get('value')
                op.links.append((text(row.get(('LinkDesc', 0), {}).get('value')),
                                 None if member in (None, 'None') else str(member),
                                 bool(row.get(('bWriteable', 0), {}).get('value')),
                                 [v for v in (p.refs(linked) if linked else []) if v > 0]))
            s.ops[i] = op
        except (FormatError, ValueError, struct.error, IndexError, KeyError) as error:
            s.unread.append((short(path), str(error)))
    s.listed = scene_metadata.level_list(p)
    for i in p.children.get(s.persistent, []) if s.persistent else []:
        cls = p.cls(i)
        if (s.listed is None or i in s.listed) and not (cls.startswith('Seq') or cls in SEQUENCES):
            s.actors[i] = cls
    return s


def read_variable(p, i, cls, props):
    """A sequence variable: its group key (a named variable and one with a VarName are found by the name), its value
    (an object, a list, a number, a vector, a string) where it saves one."""
    name = props.get(('FindVarName' if cls == 'SeqVar_Named' else 'VarName', 0), {}).get('value')
    name = '' if name in (None, 'None') else str(name)
    value = None
    for key in ('ObjValue', 'IntValue', 'FloatValue', 'VectValue', 'bValue', 'StrValue'):
        item = props.get((key, 0))
        if item is not None:
            value = text(item['value']) if key == 'StrValue' else item['value']
    item = props.get(('ObjList', 0))
    if item is not None:
        value = p.refs(item['value'])
    return dict(cls=cls, short=short(p.paths[i - 1]), key=('name', name.lower()) if name else ('export', i),
                value=value)


class Reader:
    """One level's script taken apart (the module's rule) with the action table `table` ({class: entry})."""

    def __init__(self, p, script, table, proposed=False):
        self.p, self.s, self.table = p, script, table
        self.proposed = proposed        # the rule with the changes this audit proposes (--proposed)
        self.writers = collections.defaultdict(set)     # variable group -> ops that write it
        for i, op in script.ops.items():
            for desc, member, writable, variables in op.links:
                if self.writes(op, desc):
                    for v in variables:
                        self.writers[self.key(v)].add(i)
        self.preds = collections.defaultdict(set)       # op -> (op, output, link) that lead to it
        for i, op in script.ops.items():
            for out, targets in enumerate(op.outputs):
                for k, (t, way) in enumerate(targets):
                    self.preds[t].add((i, out, k))

    def key(self, v):
        found = self.s.variables.get(v)
        return found['key'] if found else ('export', v)

    def role(self, i):
        return self.table.get(self.s.ops[i].cls, {}).get('role')

    def inert(self, i):
        """Whether op `i` only logs or reads names for a log (it changes nothing and fills nothing an action reads)."""
        entry = self.table.get(self.s.ops[i].cls, {})
        return entry.get('role') == 'flow' and entry.get('words') in ('log', 'read-names')

    def link_entry(self, op, desc):
        return self.table.get(op.cls, {}).get('links', {}).get(desc)

    def writes(self, op, desc):
        """Whether `op` writes what its link `desc` holds: by the table for a flow op, a chooser or an event; an
        action's writable links (Set LOS Blocking's target) only hand the actor back."""
        if self.table.get(op.cls, {}).get('role') not in ('flow', 'chooser', 'event'):
            return False
        entry = self.link_entry(op, desc)
        return bool(entry and entry.get('writes'))

    def reads(self, op, desc, member):
        """Whether the run reads link `desc` of `op` (a Targets link is read only where the class acts on it, or a
        flow op logs or places by it)."""
        if self.writes(op, desc):
            return False
        entry = self.table.get(op.cls, {})
        if (member or (self.link_entry(op, desc) or {}).get('member')) == 'Targets':
            return entry.get('role') == 'flow' or entry.get('acts', {}).get('member') == 'Targets'
        return True

    def reach(self, events):
        """{op: its distance in links from the events} over the flow links."""
        seen = {e: 0 for e in events}
        queue = collections.deque(events)
        while queue:
            i = queue.popleft()
            for targets in self.s.ops[i].outputs:
                for t, _ in targets:
                    if t in self.s.ops and t not in seen:
                        seen[t] = seen[i] + 1
                        queue.append(t)
        return seen

    def closure(self, action, only=None):
        """The flow ops and choosers that write the variables `action` reads, followed back; `only` limits the
        first step to the action's links of those names."""
        found, queue = {action}, [(action, only)]
        while queue:
            i, names = queue.pop()
            op = self.s.ops[i]
            for desc, member, _, variables in op.links:
                if (names is not None and desc not in names) or not self.reads(op, desc, member):
                    continue
                for v in variables:
                    for w in self.writers.get(self.key(v), ()):
                        if w not in found and self.role(w) in ('flow', 'chooser'):
                            found.add(w)
                            queue.append((w, None))
        return found

    def run_of(self, ops, actions, reached):
        """The run of a change whose closure is `ops`: (run, outside) where run holds the ops that lead to one of
        `actions` through `ops` alone, less the forks at its start; outside the others."""
        back, queue = set(actions), list(actions)
        while queue:
            i = queue.pop()
            for src, _, _ in self.preds.get(i, ()):
                # (an op that only logs, standing on the way, is the change's: a Log in a loop's body)
                if (src in ops or self.inert(src)) and src not in back and src in reached:
                    back.add(src)
                    queue.append(src)
        run, grew = set(back), True
        while grew:
            grew = False
            for i in sorted(run - set(actions)):
                inside = any(src in run for src, _, _ in self.preds.get(i, ()))
                targets = [t for out in self.s.ops[i].outputs for t, _ in out]
                if not inside and any(t in run for t in targets) and any(t not in run for t in targets):
                    run.discard(i)
                    grew = True
        return run, set(ops) - run

    def ways(self, run, reached):
        """(entry, exits): entry {from, links: [(output, link)], to, input} or None where the run is not entered from
        one op into one op; exits [(from, output, link, to, input)] the links out of the run."""
        incoming = [(src, out, k) for i in run for src, out, k in self.preds.get(i, ())
                    if src not in run and src in reached]
        entry = None
        if incoming and len({src for src, _, _ in incoming}) == 1:
            src = incoming[0][0]
            ends = {self.s.ops[src].outputs[out][k] for _, out, k in incoming}
            if len(ends) == 1:
                (to, way), = ends
                entry = dict(src=src, links=sorted((out, k) for _, out, k in incoming), to=to, input=way)
        exits = [(i, out, k, t, way) for i in run for out, targets in enumerate(self.s.ops[i].outputs)
                 for k, (t, way) in enumerate(targets) if t not in run]
        return entry, exits

    def ref(self, value, owner=None):
        """An object reference as the audit names it: None, a level actor's short name, 'own <class>' for an object
        of the op itself, else the object's last name."""
        if not isinstance(value, int) or value == 0:
            return None
        try:
            if value > 0 and owner is not None and self.p.exports[value - 1]['outer'] == owner:
                return 'own ' + self.p.cls(value)
            return short(self.p.name(value))
        except FormatError:
            return '?%d' % value

    def actor(self, value):
        """(short name, class) where `value` is one of the level's own listed actors, else None."""
        if isinstance(value, int) and value in self.s.actors:
            return short(self.p.paths[value - 1]), self.s.actors[value]
        return None

    def member(self, i, name):
        """The op's own value of member `name` (any case), else the table's default."""
        op = self.s.ops[i]
        item = op.props.get(name.lower())
        if item is None:
            return self.table.get(op.cls, {}).get('members', {}).get(name, {}).get('default')
        return item['value']

    def plain(self, i, name):
        """A member's value as a change records it (objects by name, numbers rounded, strings decoded)."""
        op = self.s.ops[i]
        item = op.props.get(name.lower())
        value = self.member(i, name)
        if item is None:
            return value
        if item['kind'] in ('ObjectProperty', 'ClassProperty', 'ComponentProperty'):
            return self.ref(value, owner=i)
        if item['kind'] == 'StrProperty':
            return text(value)
        if isinstance(value, float):
            return round(value, 3)
        if isinstance(value, list):
            return [round(v, 3) if isinstance(v, float) else v for v in value]
        if isinstance(value, (bytes, bytearray)):
            return 'raw %d bytes' % len(value)
        return value

    def linked(self, op, desc):
        return [v for d, _, _, variables in op.links if d == desc for v in variables]

    def name_value(self, i, name):
        value = self.plain(i, name)
        return '' if value in (None, 'None') else value

    def select(self, i, entry=None):
        """What chooser `i` (or an action that chooses its own actors, by `entry`) takes: {op, by, value or fields,
        area, touch}."""
        op = self.s.ops[i]
        entry = entry or self.table[op.cls]
        by, rec = entry.get('by'), {'op': op.short}
        if isinstance(by, str):
            rec['by'] = by
            values = [self.name_value(i, m) for m in entry.get('filter', [])]
            if entry.get('classes'):
                rec['value'] = entry['classes']
            elif values:
                rec['value'] = values[0] if len(values) == 1 else values
        elif isinstance(by, dict) and 'member' in by:
            kind = self.name_value(i, by['member'])
            rec['by'] = by.get(kind, '?%s' % kind)
            rec['value'] = self.name_value(i, entry['filter'][0])
        elif isinstance(by, dict) and 'fields' in by:
            found = {kind: self.name_value(i, m) for m, kind in by['fields'].items() if self.name_value(i, m)}
            if not found:
                rec['by'] = by.get('none', 'all')
            elif len(found) == 1:
                (rec['by'], rec['value']), = found.items()
            else:
                rec['by'], rec['fields'] = 'filter', found
        if entry.get('volume'):
            volume, chosen = self.member(i, entry['volume']), False
            for v in self.linked(op, entry.get('volumeLink')) if entry.get('volumeLink') else []:
                volume = (self.s.variables.get(v) or {}).get('value') or volume
                chosen = chosen or bool(self.writers.get(self.key(v)))
            found = self.actor(volume)
            # ('chosen': the volume is what a chooser hands it as the script runs)
            rec['area'] = found[0] if found else 'chosen' if chosen else self.ref(volume)
            touch = entry.get('touch')
            rec['touch'] = touch if isinstance(touch, str) else touch.get(self.name_value(i, touch['member']), '?')
        return rec

    def level_refs(self, ops):
        """(names, areas): the level's own actors the ops name, by a member or a variable they read that saves one;
        a volume is an area."""
        names, areas = {}, {}
        for i in ops:
            op = self.s.ops[i]
            values = [item['value'] for item in op.props.values() if item['kind'] == 'ObjectProperty']
            for desc, member, _, variables in op.links:
                if self.reads(op, desc, member):
                    for v in variables:
                        value = (self.s.variables.get(v) or {}).get('value')
                        values += value if isinstance(value, list) else [value]
            for value in values:
                found = self.actor(value)
                if found:
                    (areas if found[1].endswith('Volume') else names)[found[0]] = found[1]
        return names, areas

    def values(self, i):
        """The action's own settings over its class's defaults (those it saves, and the one its words follow), with
        a value link's constant (or 'computed' where an op writes it)."""
        op = self.s.ops[i]
        entry = self.table[op.cls]
        out = {}
        keep = entry.get('wordsBy', {}).get('member')
        for name in entry.get('values', []):
            if name.lower() not in op.props and name != keep:
                continue
            value = self.plain(i, name)
            found = self.actor(self.member(i, name))
            out[name] = 'level actor' if found else value
        for desc in entry.get('valueLinks', []):
            for v in self.linked(op, desc):
                var = self.s.variables.get(v) or {}
                out['link ' + desc] = 'computed' if self.writers.get(self.key(v)) else var.get('value')
        return out

    def targets(self, i, ops):
        """(selects, names) for action `i` among change ops `ops`: the choosers that fill what it acts on, or its own
        filter; the level actor it names when its link holds none."""
        op = self.s.ops[i]
        entry = self.table[op.cls]
        acts = entry.get('acts', {})
        if acts.get('self'):
            return [dict(self.select(i, entry), self=True)], []
        if acts.get('location'):
            return [], []
        link = acts.get('link')
        feeding = self.closure(i, only={link}) if link else {i}
        selects = [self.select(c) for c in sorted(feeding & ops) if self.role(c) == 'chooser']
        direct = []
        if not self.linked(op, link):
            found = self.actor(self.member(i, acts.get('member', '')))
            if found:
                direct.append(found[0])
            elif acts.get('else') and not self.member(i, acts.get('member', '')):
                selects.append(dict(self.select(i, acts['else']), self=True))
        return selects, direct

    def take_apart(self):
        """The script record: {events, whole, why, whys, changes, left, unknown}."""
        ops, table = self.s.ops, self.table
        whys = set()
        if self.s.unread:
            whys.add('unread')
        if self.s.nested:
            whys.add('flow')
        events = sorted(i for i in ops if table.get(ops[i].cls, {}).get('role') == 'event')
        enabled = [e for e in events if self.member(e, 'bEnabled') is not False]
        if len(enabled) != 1:
            whys.add('events')
        unknown = sorted({ops[i].cls for i in ops if ops[i].cls not in table})
        if unknown:
            whys.add('unknown-op')
        reached = self.reach(enabled)
        for i in reached:
            role = table.get(ops[i].cls, {}).get('role')
            if role in ('latent', 'condition'):
                whys.add(role)
            if ops[i].flags:
                whys.add('flow')
        groups = self.groups([i for i in reached if self.role(i) == 'action'])
        changes = []
        for actions, closure in groups:
            changes.append(self.change(actions, closure, reached, whys))
        changes = self.merge(changes, reached)
        if self.proposed:
            changes = self.merge_siblings(changes)
        runs = collections.Counter(i for c in changes for i in c['_run'])
        for c in changes:
            if any(runs[i] > 1 for i in c['_run']):
                c['flow'].append('shared op')   # an op in the runs of two changes: neither can be cut alone
                whys.add('flow')
        taken = set(runs) | {i for c in changes for i in c['_outside']}
        left = [dict(op=ops[i].short, cls=ops[i].cls, reached=i in reached)
                for i in sorted(ops) if i not in taken and i not in events]
        order = {i: (reached.get(i, 1 << 30), i) for i in ops}
        changes.sort(key=lambda c: order[c['_first']])
        return dict(events=[dict(op=ops[e].short, cls=ops[e].cls, enabled=e in enabled,
                                 links=sum(len(t) for t in ops[e].outputs)) for e in events],
                    whole=bool(whys), why=next((r for r in REASONS if r in whys), None),
                    whys=[r for r in REASONS if r in whys], changes=changes, left=left, unknown=unknown)

    def groups(self, actions):
        """[(actions, closure)]: the actions whose closures meet, each set with the union of its closures."""
        closures = {a: self.closure(a) for a in actions}
        parent = {a: a for a in actions}

        def top(a):
            while parent[a] != a:
                a = parent[a]
            return a
        for a in actions:
            for b in actions:
                if a < b and (closures[a] - {a}) & (closures[b] - {b}):
                    parent[top(b)] = top(a)
        if self.proposed:
            # a loop's body is its change's: an action on the way from a For Loop's body back to it joins the
            # change of the loop
            for a in actions:
                for loop in sorted(closures[a]):
                    body = self.loop_body(loop)
                    for b in actions:
                        if b in body and top(b) != top(a):
                            parent[top(b)] = top(a)
                            closures[a] |= closures[b] | body
        out = collections.defaultdict(set)
        for a in actions:
            out[top(a)].add(a)
        return [(sorted(group), set().union(*(closures[a] for a in group))) for group in out.values()]

    def loop_body(self, loop):
        """The ops on the way from a For Loop's body output back to it (none for another op)."""
        entry = self.table.get(self.s.ops[loop].cls, {}).get('loop')
        if not entry or entry['body'] >= len(self.s.ops[loop].outputs):
            return set()
        ahead, queue = set(), [t for t, _ in self.s.ops[loop].outputs[entry['body']]]
        while queue:
            i = queue.pop()
            if i in ahead or i == loop or i not in self.s.ops:
                continue
            ahead.add(i)
            queue += [t for out in self.s.ops[i].outputs for t, _ in out]
        back, queue = set(), [loop]
        while queue:
            i = queue.pop()
            for src, _, _ in self.preds.get(i, ()):
                if src not in back and src != loop:
                    back.add(src)
                    queue.append(src)
        return ahead & back

    def change(self, actions, closure, reached, whys):
        """One change of the script before the merge (internal fields start with _)."""
        ops = self.s.ops
        run, outside = self.run_of(closure, actions, reached)
        entry, exits = self.ways(run, reached)
        ends = {(t, way) for _, _, _, t, way in exits}
        flow = []
        if entry is None:
            flow.append('ways in')
        if len({src for src, *_ in exits}) > 1:
            flow.append('ways out')
        elif len(ends) > 1:
            flow.append('fork after')       # the change's last op leads to several ops
        if flow and not (self.proposed and flow == ['fork after']):
            whys.add('flow')
        order = sorted(run, key=lambda i: (reached.get(i, 1 << 30), i))
        first = min(actions, key=lambda i: (reached.get(i, 1 << 30), i))
        selects, direct, uses = [], [], []
        for a in actions:
            got, named = self.targets(a, run | outside)
            selects += got
            direct += named
        selects = list({json.dumps(sel, sort_keys=True): sel for sel in selects}.values())
        feeding = {s['op'] for s in selects}
        uses = [self.select(c) for c in sorted(run | outside) if self.role(c) == 'chooser' and ops[c].short not in feeding]
        names, areas = self.level_refs(run | outside)
        entry_table = self.table[ops[first].cls]
        values = self.values(first)
        if len(actions) > 1:
            values['also'] = [dict(action=ops[a].cls.replace('SeqAct_', ''), values=self.values(a))
                              for a in actions if a != first]
        comment = next((ops[i].comment for i in order + sorted(outside) if ops[i].comment), None)
        return dict(id=ops[first].short, action=ops[first].cls.replace('SeqAct_', ''), values=values,
                    selects=selects, uses=uses, names=sorted(set(names) | set(direct)), areas=sorted(areas),
                    ops=[ops[i].short for i in order], outside=sorted(ops[i].short for i in outside),
                    entry=self.entry_record(entry), next=self.next_record(exits),
                    comment=comment, knownEnd=all(self.table[ops[a].cls].get('knownEnd') for a in actions),
                    words=self.words(first, entry_table), merged=1, flow=flow,
                    _run=set(run), _outside=set(outside), _entry=entry, _exits=exits, _first=entry['to'] if entry else first,
                    _cls=[ops[a].cls for a in actions], _names={**names, **{d: '' for d in direct}})

    def words(self, i, entry):
        by = entry.get('wordsBy')
        if by:
            value = self.member(i, by['member'])
            key = str(value).lower() if isinstance(value, bool) else str(value)
            return by.get(key, entry.get('words'))
        return entry.get('words')

    def entry_record(self, entry):
        if entry is None:
            return None
        rec = {'from': self.s.ops[entry['src']].short}
        if len(entry['links']) == 1:
            rec['output'], rec['link'] = entry['links'][0]
        else:
            rec['links'] = [list(x) for x in entry['links']]
        rec['to'] = self.s.ops[entry['to']].short
        return rec

    def next_record(self, exits):
        ends = sorted({(t, way) for _, _, _, t, way in exits})
        if not ends:
            return None
        return [{'op': self.s.ops[t].short if t in self.s.ops else '?%d' % t, 'input': way} for t, way in ends] \
            if len(ends) > 1 else {'op': self.s.ops[ends[0][0]].short if ends[0][0] in self.s.ops else '?',
                                   'input': ends[0][1]}

    def comparable(self, change):
        """A change's values with the level's own actors left out (they may differ between changes that merge)."""
        return json.dumps(change['values'], sort_keys=True, default=str)

    def merge(self, changes, reached):
        """Changes that follow each other on a branch, of one action class with equal values, made one."""
        grew = True
        while grew:
            grew = False
            for x in changes:
                ends = {(t, way) for _, _, _, t, way in x['_exits']}
                if len(x['_exits']) != 1 or len(ends) != 1:
                    continue
                src, out, k, t, way = x['_exits'][0]
                for y in changes:
                    e = y['_entry']
                    if y is x or e is None or e['src'] != src or e['links'] != [(out, k)] or e['to'] != t:
                        continue
                    if y['_cls'] != x['_cls'] or self.comparable(y) != self.comparable(x):
                        continue
                    x['selects'] += y['selects']
                    x['uses'] += y['uses']
                    x['names'] = sorted(set(x['names']) | set(y['names']))
                    x['areas'] = sorted(set(x['areas']) | set(y['areas']))
                    x['ops'] += y['ops']
                    x['outside'] = sorted(set(x['outside']) | set(y['outside']))
                    x['next'], x['_exits'] = y['next'], y['_exits']
                    x['flow'] = [w for w in x['flow'] if w == 'ways in'] + [w for w in y['flow'] if w != 'ways in']
                    x['_run'] |= y['_run']
                    x['_outside'] |= y['_outside']
                    x['_names'].update(y['_names'])
                    x['comment'] = x['comment'] or y['comment']
                    x['merged'] += y['merged']
                    x['knownEnd'] = x['knownEnd'] and y['knownEnd']
                    changes.remove(y)
                    grew = True
                    break
                if grew:
                    break
        return changes


    def merge_siblings(self, changes):
        """(--proposed) Changes entered by links of one output of one op, each ending its branch, of one action
        class with equal values, made one: its entry is all those links."""
        out, seen = [], set()
        for x in changes:
            if id(x) in seen:
                continue
            e = x['_entry']
            mates = [y for y in changes if y is not x and id(y) not in seen and e is not None and y['_entry'] is not None
                     and y['_entry']['src'] == e['src'] and len(e['links']) == len(y['_entry']['links']) == 1
                     and y['_entry']['links'][0][0] == e['links'][0][0] and not x['_exits'] and not y['_exits']
                     and y['_cls'] == x['_cls'] and self.comparable(y) == self.comparable(x)]
            for y in mates:
                seen.add(id(y))
                for key in ('selects', 'uses', 'ops'):
                    x[key] += y[key]
                for key in ('names', 'areas', 'outside'):
                    x[key] = sorted(set(x[key]) | set(y[key]))
                x['_run'] |= y['_run']
                x['_outside'] |= y['_outside']
                x['_names'].update(y['_names'])
                x['merged'] += y['merged']
                x['knownEnd'] = x['knownEnd'] and y['knownEnd']
                x['comment'] = x['comment'] or y['comment']
                x['siblings'] = x.get('siblings', 1) + 1
            if mates:
                links = sorted([tuple(l) for l in e['links']] + [tuple(y['_entry']['links'][0]) for y in mates])
                x['entry'] = {'from': x['entry']['from'], 'links': [list(l) for l in links], 'to': 'several'}
            out.append(x)
        return out


def read_level(path, table, proposed=False):
    """One patch level's record: {level, actors {class: count}, script (None for a level with no op) or the
    take_apart record, unread}."""
    p = Package(path)
    s = read_script(p)
    record = dict(level=path.stem, actors=dict(sorted(collections.Counter(s.actors.values()).items())),
                  listed=s.listed is not None, unread=s.unread, nested=s.nested)
    if not s.ops:
        record['script'] = None
        return record
    reader = Reader(p, s, table, proposed)
    script = reader.take_apart()
    for c in script['changes']:
        c['_names'] = {n: s.actors.get(p.by_name.get(LEVEL + '.' + n), '') for n in c['_names']}
    record['script'] = script
    return record



def public(record):
    """A level record without the reader's own fields (those starting with _), for the JSON and the printout."""
    if isinstance(record, dict):
        return {k: public(v) for k, v in record.items() if not str(k).startswith('_')}
    if isinstance(record, list):
        return [public(v) for v in record]
    return record


def totals(records):
    """The counts over every level (the module's list)."""
    t = collections.Counter()
    by_reason, all_reasons = collections.Counter(), collections.Counter()
    whole_levels = collections.defaultdict(list)
    kinds, self_kinds, unknown, left, named, areas, tags = (collections.Counter(), collections.Counter(),
                                                            collections.defaultdict(set), collections.Counter(),
                                                            [], [], [])
    multi_entry, not_known, actions, flows = [], [], collections.Counter(), collections.defaultdict(list)
    siblings, no_volume = [], []
    for r in records:
        t['levels'] += 1
        s = r['script']
        if s is None:
            t['no script'] += 1
            continue
        t['scripts'] += 1
        if s['whole']:
            t['whole'] += 1
            by_reason[s['why']] += 1
            whole_levels[s['why']].append(r['level'])
            for w in s['whys']:
                all_reasons[w] += 1
        else:
            t['apart'] += 1
        if not s['changes'] and not s['whole']:
            t['apart with no change'] += 1
        for cls in s['unknown']:
            unknown[cls].add(r['level'])
        for item in s['left']:
            left[('reached ' if item['reached'] else 'unreached ') + item['cls']] += 1
        for c in s['changes']:
            t['changes'] += 1
            t['changes in whole scripts' if s['whole'] else 'changes in scripts that come apart'] += 1
            t['changes ending a branch' if c['next'] is None else 'changes with a next'] += 1
            t['changes merged from more'] += c['merged'] > 1
            actions[c['action']] += 1
            if c['names']:
                named.append('%s %s: %s' % (r['level'], c['id'], ', '.join(
                    '%s (%s)' % (n, c['_names'].get(n, '')) for n in c['names'])))
            if c['areas'] or any(sel.get('area') for sel in c['selects'] + c['uses']):
                areas.append('%s %s: %s' % (r['level'], c['id'], ', '.join(sorted(
                    set(c['areas']) | {sel['area'] for sel in c['selects'] + c['uses'] if sel.get('area')}))))
            if c['entry'] and c['entry'].get('to') == 'several':
                siblings.append('%s %s (%d)' % (r['level'], c['id'], len(c['entry']['links'])))
            elif c['entry'] and 'links' in c['entry']:
                multi_entry.append('%s %s' % (r['level'], c['id']))
            if not c['knownEnd']:
                not_known.append('%s %s' % (r['level'], c['id']))
            for why in c['flow']:
                flows[why].append('%s %s' % (r['level'], c['id']))
            for sel in c['selects'] + c['uses']:
                counter = self_kinds if sel.get('self') else kinds
                counter[sel['by'] + ('+volume' if 'area' in sel else '')] += 1
                if 'area' in sel and not sel['area']:
                    no_volume.append('%s %s %s' % (r['level'], c['id'], sel['op']))
                if sel['by'] == 'tag' or 'tag' in sel.get('fields', {}):
                    tags.append('%s %s: %s' % (r['level'], sel['op'], sel.get('value', sel.get('fields'))))
    return dict(counts=dict(t), whole_by_first_reason=dict(by_reason), whole_by_any_reason=dict(all_reasons),
                whole_levels={k: sorted(v) for k, v in whole_levels.items()},
                choosers=dict(kinds.most_common()), self_choosing_actions=dict(self_kinds.most_common()),
                actions=dict(actions.most_common()),
                unknown_classes={k: sorted(v) for k, v in unknown.items()}, left_by_class=dict(sorted(left.items())),
                changes_naming_level_actors=named, changes_using_level_volumes=areas, tag_choosers=tags,
                entries_of_several_outputs=multi_entry, sibling_changes_merged=siblings,
                volume_choosers_naming_no_volume=no_volume, changes_not_known_end=not_known,
                changes_by_flow_problem={k: len(v) for k, v in flows.items()},
                levels_by_flow_problem={k: sorted({x.split()[0] for x in v}) for k, v in flows.items()})


def line(r):
    """One level's line."""
    actors = ', '.join('%s %d' % (k, v) for k, v in sorted(r['actors'].items(), key=lambda kv: -kv[1]))
    s = r['script']
    if s is None:
        state = 'no script'
    else:
        ends = sum(c['next'] is None for c in s['changes'])
        state = '%s; %d change%s (%d end a branch), %d left' % (
            'whole: ' + ', '.join(s['whys']) if s['whole'] else 'apart', len(s['changes']),
            '' if len(s['changes']) == 1 else 's', ends, len(s['left']))
    return '%-36s %s | %s' % (r['level'], state, actors)


def show(r):
    """One level in full."""
    print(line(r))
    s = r['script']
    if s is None:
        return
    print('events:', json.dumps(s['events']))
    for c in public(s['changes']):
        print('\n== %s (%s, %s)' % (c['id'], c['action'], c['words']))
        for key in ('values', 'selects', 'uses', 'names', 'areas', 'entry', 'next', 'ops', 'outside', 'comment',
                    'knownEnd', 'merged'):
            print('   %-9s %s' % (key, json.dumps(c[key])))
    print('\nleft:', json.dumps(s['left']))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('folder', type=Path, help='the CookedPCConsole folder of a Long War install')
    parser.add_argument('--json', type=Path, help='write every record and the totals here')
    parser.add_argument('--level', help='print this level\'s changes in full')
    parser.add_argument('--proposed', action='store_true',
                        help='take the scripts apart by the rule with the changes this audit proposes: a change may '
                             'lead to several ops (a fork after it), sibling changes of one fork that each end their '
                             'branch are one, and a loop\'s body is its change\'s')
    args = parser.parse_args(argv)
    table = json.loads(TABLE.read_text(encoding='utf-8'))['classes']
    files = sorted(args.folder.glob('patch_*.upk'))
    if args.level:
        files = [f for f in files if f.stem.lower() == args.level.lower()]
        if not files:
            parser.error('no %s.upk in %s' % (args.level, args.folder))
    records = []
    for f in files:
        try:
            records.append(read_level(f, table, args.proposed))
        except (FormatError, OSError, struct.error) as error:
            records.append(dict(level=f.stem, actors={}, script=None, unread=[('package', str(error))], nested=[]))
    if args.level:
        show(records[0])
    else:
        for r in records:
            print(line(r))
    summary = totals(records)
    if not args.level:
        print()
        for key, value in summary.items():
            if isinstance(value, list):
                print('%s (%d):' % (key, len(value)))
                for item in value:
                    print('   ' + item)
            else:
                print('%s: %s' % (key, json.dumps(value)))
    if args.json:
        args.json.write_text(json.dumps(dict(levels=public(records), totals=summary), indent=1, default=str) + '\n',
                             encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
