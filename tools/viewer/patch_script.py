"""Long War's patch levels' scripts read as changes (the patch levels plan, Part B; findings register F-366 to F-368):
the one reader of a patch level's script, for the export (export 59: `streams[<name>].script`) and the census tool
(tools/upk/audit_patches.py, which takes its walk and its rule from here).

  read(p, actions, warn=None)          the script record of package `p`'s level (research/editor-contracts.md section
                                       21), None for a level with no sequence op
  load_actions(path=ACTIONS) -> dict   the action table's classes (patch_actions.json)
  walk(p) -> Script                    the level's sequence as saved, each output's and each link's index kept
  Reader(p, script, actions)           the rule; take_apart() gives the record with the census's own fields (_...)
  chooser_classes(record) -> [name]    the classes the record's `by: class` choosers name (the export's classParents)

The walk takes the sequence objects of the persistent level's Main_Sequence: its ops, and the variables they link. An
op elsewhere (a nested sequence's, or a nested sequence itself) leaves the script whole (`flow`); so does a link to
anything but an op of Main_Sequence, or to an input the op lacks (the engine asserts on one: research/native/
kismet-links.md), and an output turned off or delayed. A link whose LinkedOp is None is no link (the engine passes
it over, F-368); its index still counts, so a link's `link` is its place in the saved Links array. An op whose saved
properties don't read leaves the script whole (`unread`), never guessed at.

The rule (the plan's B1 with Part A's amendments; tools/upk/audit_patches.py's census counted it over the install):
- the walk starts at the level's one enabled sequence event; a second one, or none, leaves the script whole
  (`events`); an op the action table lacks (`unknown-op`), a latent op (`latent`) or a condition (`condition`)
  reached from it does too. The changes found are listed under a whole script all the same;
- a change is one action op with the flow ops and choosers that fill the variables it reads, followed back through
  their variable links (writes by the table; an action's writable link, as Set LOS Blocking's target, is no write);
  actions whose such ops meet are one change, its action the first, the others under `values.also`; an action on
  the way from a For Loop's body back to the loop is in the loop's change (patch_researchoutpost);
- the change's run is the ops that lead to its actions through those ops alone, an op that only logs standing on
  the way taken in; a chooser at the run's start that also leads out of it (a fork) stays in the script, `outside`
  the run, as does one that feeds the change from another branch (patch_bar's first Get All Actors);
- `entry` is every link into the run's first op from the one op before it (the Level Loaded event's three outputs
  link one op: three links), `next` every op and input the run leads out to, empty where it ends its branch; a run
  entered from two ops, or left from two of its ops, leaves the script whole (`flow`), and so does an op in the runs
  of two changes;
- changes that follow each other on a branch (one's only way out is the other's only way in), of one action class
  with equal values, are one change, their choosers and the level's own actors they name together (`merged`);
  changes entered by links of one output of one op, each ending its branch, of one action class with equal values,
  are one change, its entry all those links (the 13 remove-by-name branches of patch_clean_overseer_barrens).

Every loop of the walk and the rule is bounded by the ops it has not yet seen.
"""
import collections
import json
from pathlib import Path
import struct

from package import FormatError
import scene_metadata

LEVEL = 'TheWorld.PersistentLevel'
MAIN = LEVEL + '.Main_Sequence'
ACTIONS = Path(__file__).resolve().with_name('patch_actions.json')
SEQUENCES = ('Sequence', 'PrefabSequence')
# why a script is whole, in the order the record names the first
REASONS = ('unread', 'events', 'unknown-op', 'latent', 'condition', 'flow')
# what a saved op or variable that doesn't read raises (a refusal of the walk, or a value of the wrong kind)
UNREADABLE = (FormatError, ValueError, struct.error, IndexError, KeyError, TypeError)


def load_actions(path=ACTIONS):
    """The action table's classes: {class: entry} (patch_actions.json's `classes`)."""
    return json.loads(Path(path).read_text(encoding='utf-8'))['classes']


def short(path):
    return str(path).rsplit('.', 1)[-1]


def text(raw):
    """A StrProperty's saved value as text ('' for none)."""
    if raw is None:
        return ''
    return scene_metadata._link_text(raw) if isinstance(raw, (bytes, bytearray)) else str(raw)


def _int(item, default=0):
    """An int or object property's value; a value of another kind is refused."""
    if item is None:
        return default
    value = item.get('value')
    if not isinstance(value, int) or isinstance(value, bool):
        raise FormatError('a link holds %r where a number was saved' % (value,))
    return value


class Op:
    """A sequence op as saved: cls, short, path (under the level: Main_Sequence.<short>), outputs [[(link, target,
    input)]] (each output's links by their index in its saved Links, those with no LinkedOp left out), flags (the
    outputs turned off or delayed), inputs (how many input links it saves, None where it saves none), links [(desc,
    member, writable, [variable])], props {lower-case name: item}, comment."""

    def __init__(self, cls, name, path):
        self.cls, self.short, self.path = cls, name, path
        self.outputs, self.flags, self.links, self.props, self.comment, self.inputs = [], [], [], {}, '', None


class Script:
    """A level's sequence as walk reads it: ops {export: Op} (Main_Sequence's), variables {export: {cls, short, key,
    value}}, actors {export: class} (the level's listed actors), listed (the level's actor list, None where it doesn't
    read), unread [(name, why)], nested [names] (sequence objects outside Main_Sequence), stray [(op, output, link,
    why)] (links to no op of Main_Sequence, or to an input the op lacks), main and persistent (their exports)."""

    def __init__(self):
        self.ops, self.variables, self.actors, self.unread, self.nested, self.stray = {}, {}, {}, [], [], []
        self.main, self.persistent, self.listed = None, None, None


def walk(p):
    """Package `p`'s persistent level's sequence and actors (a Script)."""
    s = Script()
    s.persistent = p.by_name.get(LEVEL)
    s.main = p.by_name.get(MAIN)
    for i in range(1, len(p.exports) + 1):
        path = p.paths[i - 1]
        cls = p.cls(i)
        if not path.startswith(LEVEL + '.') or not (cls.startswith('Seq') or cls in SEQUENCES):
            continue
        if cls in SEQUENCES:
            if i != s.main:
                s.nested.append(short(path))
            continue
        try:
            props = p.properties(i)[0]
            if cls.startswith('SeqVar'):
                s.variables[i] = read_variable(p, i, cls, props)
                continue
            if s.main is None or p.exports[i - 1]['outer'] != s.main:
                s.nested.append(short(path))
                continue
            s.ops[i] = read_op(p, i, cls, path, props)
        except UNREADABLE as error:
            s.unread.append((short(path), str(error)))
    for i, op in s.ops.items():
        for out, targets in enumerate(op.outputs):
            for k, t, way in targets:
                target = s.ops.get(t)
                if target is None:
                    s.stray.append((op.short, out, k, 'it leads to %s, no op of Main_Sequence' % t))
                elif way < 0 or (target.inputs is not None and way >= target.inputs):
                    s.stray.append((op.short, out, k, 'it enters %s by input %d, which it lacks' % (target.short, way)))
    s.listed = scene_metadata.level_list(p)
    for i in p.children.get(s.persistent, []) if s.persistent else []:
        cls = p.cls(i)
        if (s.listed is None or i in s.listed) and not (cls.startswith('Seq') or cls in SEQUENCES):
            s.actors[i] = cls
    return s


def read_op(p, i, cls, path, props):
    """An op of Main_Sequence as saved (an Op)."""
    op = Op(cls, short(path), path[len(LEVEL) + 1:])
    op.props = {name.lower(): item for (name, slot), item in props.items() if slot == 0}
    op.comment = text(props.get(('ObjComment', 0), {}).get('value'))
    item = props.get(('InputLinks', 0))
    if item is not None:
        op.inputs = len(p.structs(item['value']))
    item = props.get(('OutputLinks', 0))
    for row in p.structs(item['value']) if item else []:
        found = row.get(('Links', 0))
        targets = []
        for k, one in enumerate(p.structs(found['value']) if found else []):
            target = _int(one.get(('LinkedOp', 0)))
            if target != 0:
                targets.append((k, target, _int(one.get(('InputLinkIdx', 0)))))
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
    return op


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
    """One level's script taken apart by the module's rule, with the action table `actions` ({class: entry}).
    take_apart() gives the record; `whys` every reason the script is whole, `reached` {op: links from the event}."""

    def __init__(self, p, script, actions):
        self.p, self.s, self.table = p, script, actions
        self.whys, self.reached = set(), {}
        self.writers = collections.defaultdict(set)     # variable group -> ops that write it
        for i, op in script.ops.items():
            for desc, member, writable, variables in op.links:
                if self.writes(op, desc):
                    for v in variables:
                        self.writers[self.key(v)].add(i)
        self.preds = collections.defaultdict(set)       # op -> (op, output, link, input) that lead to it
        for i, op in script.ops.items():
            for out, targets in enumerate(op.outputs):
                for k, t, way in targets:
                    if t in script.ops:
                        self.preds[t].add((i, out, k, way))

    def key(self, v):
        found = self.s.variables.get(v)
        return found['key'] if found else ('export', v)

    def role(self, i):
        return self.table.get(self.s.ops[i].cls, {}).get('role')

    def targets_of(self, i):
        """The ops op `i`'s outputs lead to."""
        return [t for out in self.s.ops[i].outputs for _, t, _ in out if t in self.s.ops]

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
            for t in self.targets_of(i):
                if t not in seen:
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

    def run_of(self, ops, actions):
        """The run of a change whose closure is `ops`: (run, outside), run the ops that lead to one of `actions`
        through `ops` alone (an op that only logs, standing on the way, taken in: a Log in a loop's body), less the
        forks at its start; outside the others."""
        back, queue = set(actions), list(actions)
        while queue:
            i = queue.pop()
            for src, _, _, _ in self.preds.get(i, ()):
                if (src in ops or self.inert(src)) and src not in back and src in self.reached:
                    back.add(src)
                    queue.append(src)
        run, grew = set(back), True
        while grew:         # each pass takes an op out, or ends
            grew = False
            for i in sorted(run - set(actions)):
                inside = any(src in run for src, _, _, _ in self.preds.get(i, ()))
                targets = self.targets_of(i)
                if not inside and any(t in run for t in targets) and any(t not in run for t in targets):
                    run.discard(i)
                    grew = True
        return run, set(ops) - run

    def ways(self, run):
        """(entry, exits): entry {src, links: [(output, link)], to, input} or None where the run is not entered from
        one op into one op; exits [(from, output, link, to, input)] the links out of the run."""
        incoming = [(src, out, k, i, way) for i in run for src, out, k, way in self.preds.get(i, ())
                    if src not in run and src in self.reached]
        entry = None
        if incoming and len({src for src, *_ in incoming}) == 1:
            ends = {(i, way) for *_, i, way in incoming}
            if len(ends) == 1:
                (to, way), = ends
                entry = dict(src=incoming[0][0], links=sorted((out, k) for _, out, k, _, _ in incoming), to=to,
                             input=way)
        exits = [(i, out, k, t, way) for i in run for out, targets in enumerate(self.s.ops[i].outputs)
                 for k, t, way in targets if t not in run]
        return entry, exits

    def ref(self, value, owner=None):
        """An object reference as a change names it: None, a level actor's short name, 'own <class>' for an object
        of the op itself, else the object's last name."""
        if not isinstance(value, int) or value == 0:
            return None
        try:
            if value > 0 and owner is not None and self.p.exports[value - 1]['outer'] == owner:
                return 'own ' + self.p.cls(value)
            return short(self.p.name(value))
        except UNREADABLE:
            self.whys.add('unread')
            return None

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

    def kind_of(self, i, by):
        """The kind an enum member's value names (by[<the value>]); a value the table doesn't know leaves the script
        whole (`unread`) and gives None."""
        value = self.name_value(i, by['member'])
        if not isinstance(value, str) or value == 'member' or value not in by:
            self.whys.add('unread')
            return None
        return by[value]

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
            rec['by'] = self.kind_of(i, by)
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
            rec['touch'] = touch if isinstance(touch, str) else self.kind_of(i, touch)
        return rec

    def level_refs(self, ops):
        """(names, areas): the level's own actors the ops name, by a member or a variable they read that saves one;
        a volume is an area. {short name: class} each."""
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
            return [dict(self.select(i, entry), self=True, pick='all')], []
        if acts.get('location'):
            return [], []
        link = acts.get('link')
        feeding = self.closure(i, only={link}) if link else {i}
        selects = [dict(self.select(c), pick=self.pick(c, ops)) for c in sorted(feeding & ops)
                   if self.role(c) == 'chooser']
        direct = []
        if not self.linked(op, link):
            found = self.actor(self.member(i, acts.get('member', '')))
            if found:
                direct.append(found[0])
            elif acts.get('else') and not self.member(i, acts.get('member', '')):
                selects.append(dict(self.select(i, acts['else']), self=True, pick='all'))
        return selects, direct

    def pick(self, c, ops):
        """How much of what chooser `c` finds the change acts on: 'one' (a chooser that keeps one actor: by name), 'all'
        (the list handed to the action, or a For Loop's index reading it At Index), or one actor of the list by an
        Access Object List among `ops` entered at 'first', 'last', 'random' or a fixed 'index'; 'mixed' where the
        list is read more than one way."""
        entry = self.table[self.s.ops[c].cls]
        if (entry.get('links', {}).get(entry.get('result')) or {}).get('type') != 'objects':
            return 'one'
        keys = {self.key(v) for v in self.linked(self.s.ops[c], entry.get('result'))}
        kinds = set()
        for a in sorted(ops):
            access = self.table.get(self.s.ops[a].cls, {}).get('access')
            if not access or not keys & {self.key(v) for v in self.linked(self.s.ops[a], access['list'])}:
                continue
            for src, _, _, way in self.preds.get(a, ()):
                if src not in self.reached:
                    continue
                if way == access['at']:
                    index = {self.key(v) for v in self.linked(self.s.ops[a], access['index'])}
                    loop = any(self.table.get(self.s.ops[w].cls, {}).get('loop') for k in index
                               for w in self.writers.get(k, ()))
                    kinds.add('all' if loop else 'index')
                else:
                    kinds.add({access['first']: 'first', access['last']: 'last', access['random']: 'random'}.get(way, 'mixed'))
        return 'all' if not kinds else kinds.pop() if len(kinds) == 1 else 'mixed'

    def take_apart(self):
        """The script record (research/editor-contracts.md section 21), with the census's fields: _whys (every
        reason it is whole), _unknown (the classes the table lacks), and each change's _-fields."""
        ops, table = self.s.ops, self.table
        whys = self.whys
        if self.s.unread:
            whys.add('unread')
        if self.s.nested or self.s.stray:
            whys.add('flow')
        events = sorted(i for i in ops if table.get(ops[i].cls, {}).get('role') == 'event')
        enabled = [e for e in events if self.member(e, 'bEnabled') is not False]
        if len(enabled) != 1:
            whys.add('events')
        unknown = sorted({ops[i].cls for i in ops if ops[i].cls not in table})
        if unknown:
            whys.add('unknown-op')
        self.reached = self.reach(enabled)
        for i in self.reached:
            role = table.get(ops[i].cls, {}).get('role')
            if role in ('latent', 'condition'):
                whys.add(role)
            if ops[i].flags:
                whys.add('flow')
        changes = [self.change(actions, closure)
                   for actions, closure in self.groups([i for i in self.reached if self.role(i) == 'action'])]
        changes = self.merge_siblings(self.merge(changes))
        runs = collections.Counter(i for c in changes for i in c['_run'])
        for c in changes:
            if any(runs[i] > 1 for i in c['_run']):
                c['_flow'].append('shared op')   # an op in the runs of two changes: neither can be cut alone
                whys.add('flow')
            if c['_flow'] and c['_flow'] != ['fork after']:
                whys.add('flow')
        taken = set(runs) | {i for c in changes for i in c['_outside']}
        left = [dict(op=ops[i].short, **{'class': ops[i].cls}, reached=i in self.reached)
                for i in sorted(ops) if i not in taken and i not in events]
        order = {i: (self.reached.get(i, 1 << 30), i) for i in ops}
        changes.sort(key=lambda c: order[c['_first']])
        loaded = next((e for e in events if ops[e].cls == 'SeqEvent_LevelLoaded'), None)
        start = enabled[0] if len(enabled) == 1 else loaded or (events[0] if events else None)
        return dict(event=ops[start].path if start else None,
                    enabled=start in enabled if start else False,
                    events=[ops[e].path for e in enabled],
                    whole=bool(whys), why=next((r for r in REASONS if r in whys), None),
                    changes=changes, left=left,
                    _whys=[r for r in REASONS if r in whys], _unknown=unknown,
                    _events=[dict(op=ops[e].short, cls=ops[e].cls, enabled=e in enabled,
                                  links=sum(len(t) for t in ops[e].outputs)) for e in events])

    def groups(self, actions):
        """[(actions, closure)]: the actions whose closures meet, each set with the union of its closures; an action
        on the way from a For Loop's body back to the loop joins the loop's."""
        closures = {a: self.closure(a) for a in actions}
        parent = {a: a for a in actions}

        def top(a):
            while parent[a] != a:       # (a root is its own parent; joins only ever point a root at another)
                a = parent[a]
            return a
        for a in actions:
            for b in actions:
                if a < b and (closures[a] - {a}) & (closures[b] - {b}) and top(a) != top(b):
                    parent[top(b)] = top(a)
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
        ahead, queue = set(), [t for _, t, _ in self.s.ops[loop].outputs[entry['body']]]
        while queue:
            i = queue.pop()
            if i in ahead or i == loop or i not in self.s.ops:
                continue
            ahead.add(i)
            queue += self.targets_of(i)
        back, queue = set(), [loop]
        while queue:
            i = queue.pop()
            for src, _, _, _ in self.preds.get(i, ()):
                if src not in back and src != loop:
                    back.add(src)
                    queue.append(src)
        return ahead & back

    def change(self, actions, closure):
        """One change of the script before the merges (the census's own fields start with _)."""
        ops, reached = self.s.ops, self.reached
        run, outside = self.run_of(closure, actions)
        entry, exits = self.ways(run)
        flow = []
        if entry is None:
            flow.append('ways in')
        if len({src for src, *_ in exits}) > 1:
            flow.append('ways out')
        elif len({(t, way) for *_, t, way in exits}) > 1:
            flow.append('fork after')       # the change's last op leads to several ops: each is a next
        order = sorted(run, key=lambda i: (reached.get(i, 1 << 30), i))
        first = min(actions, key=lambda i: (reached.get(i, 1 << 30), i))
        selects, direct = [], []
        for a in actions:
            got, named = self.targets(a, run | outside)
            selects += got
            direct += named
        selects = list({json.dumps(sel, sort_keys=True): sel for sel in selects}.values())
        feeding = {s['op'] for s in selects}
        uses = [self.select(c) for c in sorted(run | outside) if self.role(c) == 'chooser' and ops[c].short not in feeding]
        names, areas = self.level_refs(run | outside)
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
                    words=self.words(first, self.table[ops[first].cls]), merged=1,
                    _flow=flow, _run=set(run), _outside=set(outside), _entry=entry, _exits=exits,
                    _first=entry['to'] if entry else first, _cls=[ops[a].cls for a in actions],
                    _names={**names, **{d: '' for d in direct}})

    def words(self, i, entry):
        by = entry.get('wordsBy')
        if by:
            value = self.member(i, by['member'])
            key = str(value).lower() if isinstance(value, bool) else str(value)
            return by.get(key, entry.get('words'))
        return entry.get('words')

    def entry_record(self, entry):
        """[{from, output, link, to}]: every link into the change ([] where it has no one way in)."""
        if entry is None:
            return []
        ops = self.s.ops
        return [{'from': ops[entry['src']].short, 'output': out, 'link': k, 'to': ops[entry['to']].short}
                for out, k in entry['links']]

    def next_record(self, exits):
        """[{op, input}]: where the change leads out to, sorted ([] where it ends its branch)."""
        return [{'op': self.s.ops[t].short, 'input': way} for t, way in sorted({(t, way) for *_, t, way in exits})]

    def comparable(self, change):
        return json.dumps(change['values'], sort_keys=True, default=str)

    def join(self, x, y):
        """Change `y`'s choosers, ops, names and areas into `x`."""
        for key in ('selects', 'uses', 'ops'):
            x[key] += y[key]
        for key in ('names', 'areas', 'outside'):
            x[key] = sorted(set(x[key]) | set(y[key]))
        x['_run'] |= y['_run']
        x['_outside'] |= y['_outside']
        x['_names'].update(y['_names'])
        x['comment'] = x['comment'] or y['comment']
        x['merged'] += y['merged']
        x['knownEnd'] = x['knownEnd'] and y['knownEnd']

    def merge(self, changes):
        """Changes that follow each other on a branch, of one action class with equal values, made one: each pass
        joins two, so it ends."""
        for _ in range(len(changes)):
            pair = next(((x, y) for x in changes if len(x['_exits']) == 1 for y in changes
                         if y is not x and self.follows(x, y)), None)
            if pair is None:
                break
            x, y = pair
            self.join(x, y)
            x['next'], x['_exits'] = y['next'], y['_exits']
            x['_flow'] = [w for w in x['_flow'] if w == 'ways in'] + [w for w in y['_flow'] if w != 'ways in']
            changes.remove(y)
        return changes

    def follows(self, x, y):
        """Whether change `y` is entered by change `x`'s one way out alone and does as `x` does."""
        src, out, k, t, way = x['_exits'][0]
        e = y['_entry']
        return (e is not None and e['src'] == src and e['links'] == [(out, k)] and e['to'] == t
                and y['_cls'] == x['_cls'] and self.comparable(y) == self.comparable(x))

    def merge_siblings(self, changes):
        """Changes entered by links of one output of one op, each ending its branch, of one action class with equal
        values, made one: its entry is all those links."""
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
                self.join(x, y)
                x['entry'] = x['entry'] + y['entry']
                x['_siblings'] = x.get('_siblings', 1) + 1
            if mates:
                x['entry'].sort(key=lambda link: (link['output'], link['link']))
            out.append(x)
        return out


def public(record):
    """A record without the reader's own fields (those starting with _)."""
    if isinstance(record, dict):
        return {k: public(v) for k, v in record.items() if not str(k).startswith('_')}
    if isinstance(record, list):
        return [public(v) for v in record]
    return record


def read(p, actions, warn=None):
    """Package `p`'s level's script record (research/editor-contracts.md section 21), taken apart with the action
    table `actions` ({class: entry}: load_actions()); None for a level with no sequence op. What could not be read is
    said to warn(source, message): an op that doesn't read (the script whole, `unread`), and a level whose sequence
    can't be walked at all (a whole script with no change)."""
    try:
        script = walk(p)
        for name, why in script.unread:
            if warn:
                warn(name, 'script op not read: %s' % why)
        if not script.ops:
            return None
        return public(Reader(p, script, actions).take_apart())
    except UNREADABLE as error:
        if warn:
            warn('script', 'not read: %s' % error)
        return dict(event=None, enabled=False, events=[], whole=True, why='unread', changes=[], left=[])


def chooser_classes(record):
    """The classes the record's choosers take by class (`by: class`, or a filter's class field), in the order found,
    each once: what the export's classParents answers for."""
    out = []
    for change in (record or {}).get('changes', []):
        for sel in change['selects'] + change['uses']:
            values = sel.get('value') if sel.get('by') == 'class' else (sel.get('fields') or {}).get('class')
            for value in values if isinstance(values, list) else [values]:
                if isinstance(value, str) and value and value not in out:
                    out.append(value)
    return out
