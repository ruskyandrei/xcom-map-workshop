"""The landing intro's flight lands at the zone Long War lands the squad at (the Skyranger place plan, stage 2: F2, F3).

The dropship intro (CIN_DropshipIntros) picks its flight by the map's name: a Switch String's case leads to a Set
Location of the rig (`SkeletalMeshActor_6`, the dropship's base) and on to an Activate Remote Event that plays one of the
game's flights (CIN_PlayDS_01 to _08). On a map of several landings a Compare Int of the squad's `GroupNumber` picks a
place per group, but Long War lands at its own lines whatever the group (its LZ mutator), and the flight goes to the
group's place however the squad landed (F-97, F-287). The squad's pawns can't tell where it landed: at the intro's
event they are already in the cabin (F-350). The evac volume can: Long War's mutator destroys the map's dropship volume
and spawns one where the line it picked lays it out (StartLoc + (0, -47, 32) turned by StartDir), and XCOM's own Get
Extraction Volume finds the first XComBuildingVolume with IsDropShip at run time (F-356, EXP-131). The chain written
here goes in front of the variant's case, behind it only:
- Get Extraction Volume (XComGame's), the volume into an object variable;
- Get Location and Rotation of that variable, its Location into a vector variable (saved with a place far off the map,
  which no zone holds: no volume found falls through);
- Get Vector Components, the vector's X, Y and Z into three float variables;
- for each zone, six Compare Floats (X, Y and Z against the box round where its line's volume stands:
  skyranger_edits.py chain, spawns.volume_box), each bound in the node's own ValueB; a miss goes to the next zone's
  first compare, a hit to the zone's own Set Location (a clone of the case's, the zone's flight place and yaw) and its
  own Activate Remote Event (a clone, the zone's flight);
- no zone held: the case's own Set Location (or Compare Int), as stage 1 wrote it (the Skyranger place). So it goes
  under plain EW (its volumes stand off every box: the Build writes the lines higher, spawns.LINE_LIFT), on a mission
  Long War lands no line for, and where no volume is found.
Two outputs of each compare are used, complementary (A >= B with A < B, A <= B with A > B), so exactly one fires.

With the Skyranger kept on the map (`end`: S10, F3), a Set Location of the rig to the Skyranger place goes between the
intro's end (the Modify Property that sets m_bTacticalIntroDone) and its "Unload!", whose link it takes (under the fade,
before the soldiers are put back), so the ship landed at a zone stands at the place after the landing.

These are the first Kismet nodes the tools add to a package: four class imports (Engine's SeqAct_GetLocationAndRotation,
SeqAct_GetVectorComponents, SeqCond_CompareFloat: read 4 of the plan; XComGame's SeqAct_GetExtractionVolume, its one
variable link as its class's defaults have it), the variables made new, the Set Locations and remote events cloned,
each listed in Main_Sequence's SequenceObjects and naming it as ParentSequence, each with a net index of its own. The
node layouts are the game streams' (DLC2_2_Deluge_Stream's Get nodes) and the intro's own Compare Int.
tools/upk/kismet_links.py `intro_chains` reads a written chain back.
"""
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'upk'))
import native_copy  # noqa: E402
import props as legacy_props  # noqa: E402

# the object flags every Kismet export of the intro and the game's streams saves (read 4)
KISMET_FLAGS = 0x0007000100000000
# the vector variable's saved place: far off any map, so no volume read matches no zone
NOWHERE = (-1.0e7, -1.0e7, 0.0)
# a Compare's five outputs, in the class's order (read 4)
OUTPUTS = ('A <= B', 'A > B', 'A == B', 'A < B', 'A >= B')
NEW_CLASSES = ('SeqAct_GetLocationAndRotation', 'SeqAct_GetVectorComponents', 'SeqCond_CompareFloat')
# XCOM's own action that finds the evac volume at run time (F-356): its package's class
VOLUME_CLASS = 'SeqAct_GetExtractionVolume'


def split_name(text):
    """(base, number) of a name as the engine splits it (intro_copy.split_name)."""
    head, sep, tail = text.rpartition('_')
    if sep and head and tail.isascii() and tail.isdigit() and (tail == '0' or not tail.startswith('0')):
        return head, int(tail) + 1
    return text, 0


def fstring(text):
    raw = text.encode('latin-1') + b'\0'
    return struct.pack('<i', len(raw)) + raw


class Tags:
    """Tagged properties written with a grower's name table (package_grow.Grower): each method gives one property's
    bytes (its tag and value), struct() a struct's (its properties and the closing None)."""

    def __init__(self, g):
        self.g = g

    def ref(self, text):
        base, number = split_name(text)
        return struct.pack('<ii', self.g.name(base), number)

    def tag(self, name, kind, size, sub=None):
        return self.ref(name) + self.ref(kind) + struct.pack('<ii', size, 0) + (self.ref(sub) if sub else b'')

    def int(self, name, v):
        return self.tag(name, 'IntProperty', 4) + struct.pack('<i', int(v))

    def float(self, name, v):
        return self.tag(name, 'FloatProperty', 4) + struct.pack('<f', float(v))

    def obj(self, name, ref):
        return self.tag(name, 'ObjectProperty', 4) + struct.pack('<i', int(ref))

    def name(self, name, text):
        return self.tag(name, 'NameProperty', 8) + self.ref(text)

    def str(self, name, text):
        raw = fstring(text)
        return self.tag(name, 'StrProperty', len(raw)) + raw

    def bool(self, name, v):
        return self.tag(name, 'BoolProperty', 0) + bytes([1 if v else 0])

    def vector(self, name, v):
        return self.tag(name, 'StructProperty', 12, 'Vector') + struct.pack('<3f', *[float(x) for x in v])

    def objs(self, name, refs):
        return self.tag(name, 'ArrayProperty', 4 + 4 * len(refs)) + struct.pack('<i%di' % len(refs), len(refs), *refs)

    def structs(self, name, bodies):
        raw = struct.pack('<i', len(bodies)) + b''.join(bodies)
        return self.tag(name, 'ArrayProperty', len(raw)) + raw

    def struct(self, *props):
        return b''.join(props) + self.ref('None')

    def end(self):
        return self.ref('None')

    # -- a sequence op's parts
    def links(self, targets):
        """An output's Links: [(op, input index)]."""
        return self.structs('Links', [self.struct(self.obj('LinkedOp', op), *([self.int('InputLinkIdx', k)] if k else []))
                                      for op, k in targets])

    def outputs(self, named):
        """OutputLinks: [(LinkDesc, [(op, input index)])], each saved with its links where it has any."""
        return self.structs('OutputLinks', [self.struct(*([self.links(t)] if t else []), self.str('LinkDesc', d))
                                            for d, t in named])

    def inputs(self, *descs):
        return self.structs('InputLinks', [self.struct(self.str('LinkDesc', d)) for d in descs])


class Graph:
    """Nodes of one sequence `seq` of package `p` (its grower `g`) cloned and relinked: clone() a node made from
    another, links_of() an output's links written anew, list_new() every node made listed in the sequence's
    SequenceObjects. The intro chain's Nodes and a mission level copy's landing removals (landing_removals.py) are
    made with it."""

    def __init__(self, g, p, seq):
        self.g, self.p, self.t, self.seq = g, p, Tags(g), seq
        self.walker = native_copy.Walker(p, g)
        self.new = []

    def clone(self, template, change):
        """A clone of export `template` (its entry and data, a net index of its own), `change(data, start)` making
        its data what it is to be (a bytearray, changed in place or given back)."""
        data = bytearray(self.g.export_data(template))
        self.g.fresh_net_index(template, data, at=0)
        e = self.p.exports[template - 1]
        start = legacy_props.props_start(self.p.data, e, self.p.names) - e['off']
        data = change(data, start) or data
        i = self.g.add_export(template, bytes(data))
        self.new.append(i)
        return i

    def relinked(self, data, start, mapping):
        """`data` (an op's) with every output's links to an op of `mapping` ({op: op}) sent to that op's image."""
        w = native_copy.Walker(self.p, self.g)
        o_at, o_size = array_at(w, data, start, 'OutputLinks')
        for k in range(len(elements(w, data, o_at, o_size))):
            targets = output_targets(w, data, start, k)
            if any(op in mapping for op, _ in targets):
                data = self.links_of(data, start, k, [(mapping.get(op, op), j) for op, j in targets])
        return data

    def relink(self, template, mapping):
        """A clone of op `template`, its links sent where `mapping` ({op: op}) sends them, the others kept."""
        return self.clone(template, lambda data, start: self.relinked(data, start, mapping))

    def links_of(self, data, start, index, targets):
        """`data` (an op's) with output `index`'s Links made `targets` ([(op, input index)]); the OutputLinks array,
        and the output's own struct, rewritten with every other property of it kept."""
        w = native_copy.Walker(self.p, self.g)
        o_at, o_size = array_at(w, data, start, 'OutputLinks')
        parts = elements(w, data, o_at, o_size)
        a, b = parts[index]
        kept = b''
        for prop, kind, _, at, size in w.walk(bytes(data), a, b):
            if prop == 'Links[0]':
                continue
            tag_start = at - 24 - (8 if kind in ('StructProperty', 'ByteProperty') else 0)
            kept += bytes(data[tag_start:at + size])
        element = (self.t.links(targets) if targets else b'') + kept + self.t.end()
        out = bytearray(data[:a]) + element + data[b:]
        struct.pack_into('<i', out, o_at - 8, o_size - (b - a) + len(element))
        return out

    def list_new(self):
        """Every node made, listed in the sequence's SequenceObjects."""
        if not self.new:
            return
        data = bytearray(self.g.export_data(self.seq))
        e = self.p.exports[self.seq - 1]
        start = legacy_props.props_start(self.p.data, e, self.p.names) - e['off']
        at, size = array_at(self.walker, data, start, 'SequenceObjects')
        count = struct.unpack_from('<i', data, at)[0]
        data[at + size:at + size] = struct.pack('<%di' % len(self.new), *self.new)
        struct.pack_into('<i', data, at, count + len(self.new))
        struct.pack_into('<i', data, at - 8, size + 4 * len(self.new))
        self.g.relocate(self.seq, bytes(data))
        self.new = []


class Nodes(Graph):
    """The new nodes' makers for package `p` (its grower `g`): the classes imported once, every node under
    Main_Sequence; made() lists the exports made, for SequenceObjects."""

    def __init__(self, g, p):
        seq = next(i for n, i in p.by_name.items() if n.endswith('.Main_Sequence') and p.cls(i) == 'Sequence')
        super().__init__(g, p, seq)
        engine = g.find_import('Package', 'Engine')
        if engine is None:
            raise ValueError('%s imports no Engine package' % Path(p.path).name)
        self.cls = {c: g.add_import('Core', 'Class', engine, c) for c in NEW_CLASSES}
        xcom = g.find_import('Package', 'XComGame')
        if xcom is None:
            raise ValueError('%s imports no XComGame package' % Path(p.path).name)
        self.cls[VOLUME_CLASS] = g.find_import('Class', VOLUME_CLASS) or g.add_import('Core', 'Class', xcom, VOLUME_CLASS)
        for c in ('SeqVar_Vector', 'SeqVar_Float', 'SeqVar_Object'):
            self.cls[c] = g.find_import('Class', c)
            if self.cls[c] is None:
                raise ValueError('%s imports no class %s' % (Path(p.path).name, c))

    def make(self, cls, name, body):
        """A new export of class `cls` (a class name above) named `name`: its net index, then `body` (tagged
        properties with their closing None)."""
        net = self.g.next_net_index(self.seq)
        i = self.g.new_export(self.cls[cls], self.seq, name, struct.pack('<i', net) + body, flags=KISMET_FLAGS)
        self.new.append(i)
        return i

    def object_var(self):
        t = self.t
        return self.make('SeqVar_Object', 'SeqVar_Object', t.int('ObjInstanceVersion', 1) + t.obj('ParentSequence', self.seq) + t.end())

    def extraction_volume(self, volume, then):
        """XCOM's Get Extraction Volume (F-356), the volume found into the object variable `volume`, its output to
        `then`: its one variable link as Default__SeqAct_GetExtractionVolume has it (LinkDesc and PropertyName
        ExtractionVolume, written), with its instance version 1 as the intro's other XComGame actions save."""
        t = self.t
        links = t.structs('VariableLinks', [
            t.struct(t.obj('ExpectedType', self.cls['SeqVar_Object']), t.objs('LinkedVariables', [volume]),
                     t.str('LinkDesc', 'ExtractionVolume'), t.name('PropertyName', 'ExtractionVolume'), t.bool('bWriteable', True))])
        return self.make(VOLUME_CLASS, VOLUME_CLASS,
                         t.bool('bCallHandler', False) + t.inputs('In') + t.outputs([('Out', [(then, 0)])]) + links
                         + t.int('ObjInstanceVersion', 1) + t.obj('ParentSequence', self.seq) + t.end())

    def vector_var(self):
        t = self.t
        return self.make('SeqVar_Vector', 'SeqVar_Vector', t.vector('VectValue', NOWHERE) + t.int('ObjInstanceVersion', 1)
                         + t.obj('ParentSequence', self.seq) + t.end())

    def float_var(self):
        t = self.t
        return self.make('SeqVar_Float', 'SeqVar_Float', t.int('ObjInstanceVersion', 1) + t.obj('ParentSequence', self.seq) + t.end())

    def get_location(self, targets, vector, then):
        t = self.t
        links = t.structs('VariableLinks', [
            t.struct(t.obj('ExpectedType', self.cls['SeqVar_Object']), t.objs('LinkedVariables', targets), t.str('LinkDesc', 'Target'),
                     t.name('PropertyName', 'Targets')),
            t.struct(t.obj('ExpectedType', self.cls['SeqVar_Vector']), t.objs('LinkedVariables', [vector]), t.str('LinkDesc', 'Location'),
                     t.name('PropertyName', 'Location'), t.bool('bWriteable', True))])
        return self.make('SeqAct_GetLocationAndRotation', 'SeqAct_GetLocationAndRotation',
                         t.inputs('In') + t.outputs([('Out', [(then, 0)])]) + links + t.int('ObjInstanceVersion', 3)
                         + t.obj('ParentSequence', self.seq) + t.end())

    def get_components(self, vector, x, y, z, then):
        t = self.t
        f = self.cls['SeqVar_Float']
        links = t.structs('VariableLinks', [
            t.struct(t.obj('ExpectedType', self.cls['SeqVar_Vector']), t.objs('LinkedVariables', [vector]),
                     t.str('LinkDesc', 'Input Vector'), t.name('PropertyName', 'InVector')),
            t.struct(t.obj('ExpectedType', f), t.objs('LinkedVariables', [x]), t.str('LinkDesc', 'X'), t.name('PropertyName', 'X')),
            t.struct(t.obj('ExpectedType', f), t.objs('LinkedVariables', [y]), t.str('LinkDesc', 'Y'), t.name('PropertyName', 'Y')),
            t.struct(t.obj('ExpectedType', f), t.objs('LinkedVariables', [z]), t.str('LinkDesc', 'Z'), t.name('PropertyName', 'Z'))])
        return self.make('SeqAct_GetVectorComponents', 'SeqAct_GetVectorComponents',
                         t.inputs('In') + t.outputs([('Out', [(then, 0)])]) + links + t.int('ObjInstanceVersion', 1)
                         + t.obj('ParentSequence', self.seq) + t.end())

    def compare(self, value, bound, low, hit, miss):
        """A Compare Float of `value` (a float variable) against `bound` (its own ValueB): `low` true takes A >= B as
        the hit (A < B the miss), else A <= B (A > B the miss)."""
        t = self.t
        f = self.cls['SeqVar_Float']
        out = {'A >= B' if low else 'A <= B': [(hit, 0)], 'A < B' if low else 'A > B': [(miss, 0)]}
        links = t.structs('VariableLinks', [
            t.struct(t.obj('ExpectedType', f), t.objs('LinkedVariables', [value]), t.str('LinkDesc', 'A'), t.name('PropertyName', 'ValueA')),
            t.struct(t.obj('ExpectedType', f), t.str('LinkDesc', 'B'), t.name('PropertyName', 'ValueB'), t.bool('bHidden', True))])
        return self.make('SeqCond_CompareFloat', 'SeqCond_CompareFloat',
                         t.float('ValueB', bound) + t.inputs('In') + t.outputs([(d, out.get(d)) for d in OUTPUTS]) + links
                         + t.int('ObjInstanceVersion', 1) + t.obj('ParentSequence', self.seq) + t.end())

    def set_location(self, template, location, yaw, then, rotation=None):
        """A clone of Set Location `template` (the rig its target), at `location` and `yaw` (the pitch and roll the
        template saves in the copy kept, else none; `rotation`, all three, in their place), its output to `then` (an op,
        or None: no link; a dict {op: op}: each link sent where it sends it, the others kept). Its LocationValue and
        RotationValue are written in place, or added where the template saves none (the Codex review: stage 1 adds them
        to the copy's own, F-106's Street Hurricane Terror; Marshlands' and Quagmire's group 0 save no RotationValue).
        The caller gives the yaw as the package saves it (intro_copy.turn_of)."""
        import native_lights

        def change(data, start):
            if isinstance(then, dict):
                data = self.relinked(data, start, then)
            else:
                data = self.links_of(data, start, 0, [(then, 0)] if then else [])
            w = native_copy.Walker(self.p, self.g)
            at = w.value(bytes(data), start, len(data), 'RotationValue[0]')
            saved = list(struct.unpack_from('<3i', data, at)) if at is not None else [0, 0, 0]
            rot = rotation or [saved[0], yaw, saved[2]]
            data = native_lights.set_property(w, self.g, data, start, 'LocationValue', 'StructProperty', 'Vector',
                                              struct.pack('<3f', *[float(v) for v in location]))
            return native_lights.set_property(w, self.g, data, start, 'RotationValue', 'StructProperty', 'Rotator',
                                              struct.pack('<3i', int(rot[0]), int(round(rot[1])), int(rot[2])))
        return self.clone(template, change)

    def remote_event(self, template, event):
        """A clone of Activate Remote Event `template` firing remote event `event`."""
        def change(data, start):
            w = native_copy.Walker(self.p, self.g)
            for prop, kind, _, at, _ in w.walk(bytes(data), start, len(data)):
                if prop == 'EventName[0]' and kind == 'NameProperty':
                    data[at:at + 8] = self.t.ref(event)
                    return data
            raise ValueError('%s saves no EventName' % self.p.name(template))
        return self.clone(template, change)



def array_at(w, data, start, name):
    for prop, kind, _, at, size in w.walk(bytes(data), start, len(data)):
        if prop == name + '[0]' and kind == 'ArrayProperty':
            return at, size
    raise ValueError('no %s' % name)


def elements(w, data, at, size):
    """[(start, end)] of the struct elements of the array whose value is data[at:at + size]."""
    count, o, out = struct.unpack_from('<i', data, at)[0], at + 4, []
    for _ in range(count):
        gen = w.walk(bytes(data), o, at + size)
        try:
            while True:
                next(gen)
        except StopIteration as done:
            out.append((o, done.value))
            o = done.value
    if o != at + size:
        raise ValueError('an array ends where its elements do not')
    return out


def output_targets(w, data, start, index):
    """[(op, input index)] of output `index`'s Links."""
    o_at, o_size = array_at(w, data, start, 'OutputLinks')
    a, b = elements(w, data, o_at, o_size)[index]
    out = []
    for prop, kind, _, at, size in w.walk(bytes(data), a, b):
        if prop == 'Links[0]':
            for c, d in elements(w, data, at, size):
                op, k = 0, 0
                for p2, _, _, v, _ in w.walk(bytes(data), c, d):
                    if p2 == 'LinkedOp[0]':
                        op = struct.unpack_from('<i', data, v)[0]
                    elif p2 == 'InputLinkIdx[0]':
                        k = struct.unpack_from('<i', data, v)[0]
                out.append((op, k))
    return out


def write_chain(g, p, variant, zones, fallback_of=None):
    """The chain in front of the variant's case in every Switch String that names it (package `p`, grower `g`; the
    case renamed already: intro_copy.rename_switches). `zones`: [dict(box: [x0, x1, y0, y1, z0, z1] (spawns.volume_box), location,
    yaw, flight ('01' to '08', or None: the case's own flight), event? (the remote event's name, in place of flight))],
    the compiler's (skyranger_edits.py `chain`) or a build's own copy's (copy_chain). Returns the report's rows:
    [dict(switch, head, fallback, zones: [dict(box, location, yaw (as written: its turn), flight, setLocation, event,
    compares)])], a case
    whose landing has no Set Location to clone as dict(switch, left), or [] with no zone or no case.
    `fallback_of(op)`: where a squad no zone holds goes in place of `op`, the op the case leads to (a pack's map with a
    branch of its own: own_branch), the nodes still cloned from `op`'s."""
    import intro_copy
    if not zones:
        return []
    nodes = Nodes(g, p)
    w = native_copy.Walker(p, g)
    rows = []
    for i, data, _, _, entries in intro_copy.switches(p, g.export_data):
        hits = [k for k, (_, text) in enumerate(entries) if intro_copy.same_map(text, variant)]
        if not hits:
            continue
        e = p.exports[i - 1]
        start = legacy_props.props_start(p.data, e, p.names) - e['off']
        h = hits[0]
        fallback = output_targets(w, data, start, h)
        if len(fallback) != 1:
            raise ValueError('%s: the case for %s leads to %d ops, not one' % (p.name(i), variant, len(fallback)))
        first, _ = fallback[0]
        try:
            template_sl, template_are = case_templates(p, g, w, first)
        except ValueError as error:
            # (a case whose landing has no place of its own: the flight is left to land as stage 1 has it)
            rows.append(dict(switch=p.name(i).split('.')[-1], left=str(error)))
            continue
        # the variables, then each zone from the last (its misses go on to the next zone's first compare)
        volume, vector = nodes.object_var(), nodes.vector_var()
        x, y, z_ = nodes.float_var(), nodes.float_var(), nodes.float_var()
        last = fallback_of(first) if fallback_of else first
        miss, made = last, []
        for z in reversed(zones):
            flight = z.get('flight')
            # (a zone read from a build's own copy names its remote event: copy_chain, a pack's rows. A zone with no
            # flight of its own plays the case's, as the copy has it: in a build's own copy, the flight stage 1 wrote
            # there, set_flights)
            event = nodes.remote_event(template_are, z.get('event') or ('CIN_PlayDS_%s' % flight if flight
                                                                         else event_of(p, g, w, template_are)))
            # (a yaw any number of turns round written as its turn, as stage 1 writes it: the Codex review)
            yaw = intro_copy.turn_of(z['yaw'])
            sl = nodes.set_location(template_sl, z['location'], yaw, event)
            x0, x1, y0, y1, z0, z1 = z['box']
            c6 = nodes.compare(z_, z1, False, sl, miss)
            c5 = nodes.compare(z_, z0, True, c6, miss)
            c4 = nodes.compare(y, y1, False, c5, miss)
            c3 = nodes.compare(y, y0, True, c4, miss)
            c2 = nodes.compare(x, x1, False, c3, miss)
            c1 = nodes.compare(x, x0, True, c2, miss)
            made.append(dict(box=[round(v, 3) for v in z['box']], location=[round(float(v), 3) for v in z['location']],
                             yaw=yaw, flight=flight, setLocation=p_name(g, sl), event=p_name(g, event),
                             compares=[p_name(g, c) for c in (c1, c2, c3, c4, c5, c6)],
                             **({'remoteEvent': z['event']} if z.get('event') else {})))
            miss = c1
        comps = nodes.get_components(vector, x, y, z_, miss)
        read = nodes.get_location([volume], vector, comps)
        head = nodes.extraction_volume(volume, read)
        data = nodes.links_of(bytearray(g.export_data(i)), start, h, [(head, 0)])
        g.relocate(i, bytes(data))
        rows.append(dict(switch=p.name(i).split('.')[-1], head=p_name(g, head), fallback=p_name(g, last),
                         zones=list(reversed(made))))
    nodes.list_new()
    return rows


def write_end(g, p, location, yaw, template=None):
    """F3: a Set Location of the rig to the Skyranger place (`location`, `yaw`) between the intro's end (the Modify
    Property whose output leads to the "Unload!") and that unload, whose link it takes: the ship that landed at a zone
    stands at the place after the landing. `template`: the Set Location cloned (else the intro's first that saves a
    place). Returns the report's row: dict(after, setLocation, cut, location, yaw), the yaw as written (its turn)."""
    import intro_copy
    yaw = intro_copy.turn_of(yaw)
    nodes = Nodes(g, p)
    w = native_copy.Walker(p, g)
    unload = next((i for i in range(1, len(p.exports) + 1) if p.cls(i) == 'SeqAct_MultiLevelStreaming'), None)
    if unload is None:
        raise ValueError('%s has no Multi Level Streaming action' % Path(p.path).name)
    before = None
    for i in range(1, len(p.exports) + 1):
        if p.cls(i) != 'SeqAct_ModifyProperty':
            continue
        e = p.exports[i - 1]
        start = legacy_props.props_start(p.data, e, p.names) - e['off']
        data = bytearray(g.export_data(i))
        try:
            if any(op == unload for op, _ in output_targets(w, data, start, 0)):
                before = (i, start, data)
                break
        except ValueError:
            continue
    if before is None:
        raise ValueError('%s: nothing leads to its unload' % Path(p.path).name)
    if template is None:
        template = next(i for i in range(1, len(p.exports) + 1) if p.cls(i) == 'SeqAct_SetLocation'
                        and p.own(i, 'LocationValue') is not None and p.own(i, 'RotationValue') is not None)
    sl = nodes.set_location(template, location, yaw, None)
    i, start, data = before
    kept = [(op, k) for op, k in output_targets(w, data, start, 0) if op != unload]
    g.relocate(i, bytes(nodes.links_of(data, start, 0, kept + [(sl, 0)])))
    nodes.list_new()
    return dict(after=p.name(i).split('.')[-1], setLocation=p_name(g, sl), cut=p.name(unload).split('.')[-1],
                location=[round(float(v), 4) for v in location], yaw=yaw)


def relink_case(g, p, variant, to_of):
    """Every Switch String's case for `variant` (package `p`, grower `g`) sent to `to_of(op)`, `op` the one op it led
    to, but a case that leads to a node made here (a chain's head). Returns the switches' short names."""
    import intro_copy
    w = native_copy.Walker(p, g)
    nodes = Nodes.__new__(Nodes)
    nodes.p, nodes.g, nodes.t = p, g, Tags(g)
    done = []
    for i, data, _, _, entries in intro_copy.switches(p, g.export_data):
        hits = [k for k, (_, text) in enumerate(entries) if intro_copy.same_map(text, variant)]
        if not hits:
            continue
        e = p.exports[i - 1]
        start = legacy_props.props_start(p.data, e, p.names) - e['off']
        targets = output_targets(w, data, start, hits[0])
        if len(targets) != 1:
            raise ValueError('%s: the case for %s leads to %d ops, not one' % (p.name(i), variant, len(targets)))
        if targets[0][0] > len(p.exports):
            continue
        to = to_of(targets[0][0])
        g.relocate(i, bytes(nodes.links_of(bytearray(g.export_data(i)), start, hits[0], [(to, 0)])))
        done.append(p.name(i).split('.')[-1])
    return done


def own_branch(nodes, first, places, events):
    """For one map of a pack whose places or flights differ from another map's of its base: a clone of its case's op
    `first` and what that leads to (a Compare Int of the group, its Set Locations, their remote events), each Set
    Location at the map's place where `places` ({action: (location, rotation)}) has one and each remote event firing
    the map's flight where `events` ({event: name}) has one, the intro's own elsewhere: the original package's (the
    copy's may hold another map's flight already, pack_copy's shared ones: the Codex review). Returns the clone of
    `first`."""
    p, g = nodes.p, nodes.g
    w = native_copy.Walker(p, g)

    def start_of(i):
        e = p.exports[i - 1]
        return legacy_props.props_start(p.data, e, p.names) - e['off']

    def branch(sl):
        targets = output_targets(w, bytes(g.export_data(sl)), start_of(sl), 0)
        mapping = {op: nodes.remote_event(op, events.get(op) or stock_event(p, op))
                   for op, _ in targets if op > 0 and p.cls(op) == 'SeqAct_ActivateRemoteEvent'}
        location, rotation = places.get(sl) or (p.own(sl, 'LocationValue'), p.own(sl, 'RotationValue'))
        if location is None or rotation is None:
            raise ValueError('%s saves no place' % p.name(sl).split('.')[-1])
        return nodes.set_location(sl, location, rotation[1], mapping, rotation=list(rotation))

    if p.cls(first) == 'SeqAct_SetLocation':
        return branch(first)
    if p.cls(first) != 'SeqCond_CompareInt':
        raise ValueError('%s is neither a Set Location nor a Compare Int' % p.name(first).split('.')[-1])
    data = bytes(g.export_data(first))
    o_at, o_size = array_at(w, data, start_of(first), 'OutputLinks')
    mapping = {}
    for k in range(len(elements(w, data, o_at, o_size))):
        for op, _ in output_targets(w, data, start_of(first), k):
            if op > 0 and p.cls(op) == 'SeqAct_SetLocation' and op not in mapping:
                mapping[op] = branch(op)
            elif op > 0 and p.cls(op) == 'SeqAct_ActivateRemoteEvent' and op not in mapping:
                mapping[op] = nodes.remote_event(op, events.get(op) or stock_event(p, op))
    return nodes.relink(first, mapping)


def write_ends(g, p, ends):
    """A pack copy's ends where its maps' differ (`ends`: [(variant, end)], end a dict(location, yaw): the ship put there,
    True: the intro unloaded, None: left as it is): a clone of one of the intro's Switch Strings, on the map's name,
    between the intro's end (the Modify Property that leads to its "Unload!") and that unload, each map's case leading
    to a Set Location of the rig of its own, to the unload or to nothing, and its Default to the unload, as before.
    Returns the report's row: dict(after, switch, cases: [dict(variant, to (the op its case leads to, or None), and for
    a ship put at its place, location and yaw as written)], cut); intro_copy.check_pack_copy follows each case."""
    import intro_copy
    nodes = Nodes(g, p)
    w = native_copy.Walker(p, g)
    unload = next((i for i in range(1, len(p.exports) + 1) if p.cls(i) == 'SeqAct_MultiLevelStreaming'), None)
    before = next((i for i in range(1, len(p.exports) + 1) if p.cls(i) == 'SeqAct_ModifyProperty' and any(
        op == unload for op, k in safe_targets(p, g, w, i))), None)
    if unload is None or before is None:
        raise ValueError('%s: nothing leads to its unload' % Path(p.path).name)
    k_unload = next(k for op, k in safe_targets(p, g, w, before) if op == unload)
    template_sl = next(i for i in range(1, len(p.exports) + 1) if p.cls(i) == 'SeqAct_SetLocation'
                       and p.own(i, 'LocationValue') is not None and p.own(i, 'RotationValue') is not None)
    template = intro_copy.switches(p, g.export_data)[0][0]
    t = nodes.t
    cases, outputs, rows = [], [], []
    for variant, end in ends:
        place = {}
        if isinstance(end, dict):
            place = dict(location=[round(float(v), 4) for v in end['location']], yaw=intro_copy.turn_of(end['yaw']))
            to = [(nodes.set_location(template_sl, end['location'], place['yaw'], None), 0)]
        else:
            to = [(unload, k_unload)] if end is True else []
        cases.append(t.struct(t.str('StringName', variant)))
        outputs.append(t.struct(*([t.links(to)] if to else []), t.str('LinkDesc', variant)))
        rows.append(dict(variant=variant, to=p_name(g, to[0][0]) if to else None, **place))
    cases.append(t.struct(t.str('StringName', 'Default')))
    outputs.append(t.struct(t.links([(unload, k_unload)]), t.str('LinkDesc', 'Default')))

    def change(data, start):
        data = set_array(w, data, start, 'StringArray', cases)
        return set_array(w, data, start, 'OutputLinks', outputs)
    switch = nodes.clone(template, change)
    e = p.exports[before - 1]
    start = legacy_props.props_start(p.data, e, p.names) - e['off']
    data = bytearray(g.export_data(before))
    kept = [(op, k) for op, k in output_targets(w, data, start, 0) if op != unload]
    g.relocate(before, bytes(nodes.links_of(data, start, 0, kept + [(switch, 0)])))
    nodes.list_new()
    return dict(after=p.name(before).split('.')[-1], switch=p_name(g, switch), cases=rows, cut=p.name(unload).split('.')[-1])


def safe_targets(p, g, w, i):
    """Output 0's links of export `i`, or [] for an op with none."""
    e = p.exports[i - 1]
    try:
        return output_targets(w, bytes(g.export_data(i)), legacy_props.props_start(p.data, e, p.names) - e['off'], 0)
    except (ValueError, IndexError):
        return []


def set_array(w, data, start, name, parts):
    """`data` with its array property `name` holding the elements `parts` (their bytes), its count and size with them."""
    at, size = array_at(w, data, start, name)
    raw = struct.pack('<i', len(parts)) + b''.join(parts)
    out = bytearray(data[:at]) + raw + data[at + size:]
    struct.pack_into('<i', out, at - 8, len(raw))
    return out


def copy_chain(path, variant):
    """A build's own copy's chain for its map (kismet_links.intro_chains), as write_chain takes it: [dict(box,
    location, yaw, event)], [] for none."""
    import kismet_links
    got = kismet_links.intro_chains(str(path)).get(variant)
    return [dict(box=[round(float(v), 3) for v in z['box']], location=[round(float(v), 4) for v in z['location']],
                 yaw=int(z['rotation'][1]), event=z['flight']) for z in got['zones']] if got else []


def copy_end(path):
    """Where a build's own copy's end puts the ship (write_end's Set Location after the Modify Property that led to
    the unload): dict(location, yaw), or None for an end that leads elsewhere."""
    from lighting_records import Package
    q = Package(path)
    w = native_copy.Walker(q)
    for i in range(1, len(q.exports) + 1):
        if q.cls(i) != 'SeqAct_ModifyProperty':
            continue
        e = q.exports[i - 1]
        start = legacy_props.props_start(q.data, e, q.names) - e['off']
        try:
            ops = [op for op, _ in output_targets(w, bytes(q.data[e['off']:e['off'] + e['size']]), start, 0)]
        except (ValueError, IndexError):
            continue
        for op in ops:
            if op > 0 and q.cls(op) == 'SeqAct_SetLocation':
                return dict(location=[round(float(v), 4) for v in q.own(op, 'LocationValue')],
                            yaw=int(q.own(op, 'RotationValue')[1]))
    return None


def check_copy(path, variant, rows, end=None):
    """The written copy at `path` read back (kismet_links.intro_chains): a chain in front of `variant`'s case wherever
    write_chain wrote one (`rows`), its zones' boxes, places, yaws and flights as written, in order, and its fallback the
    case's own op; where write_end wrote one (`end`, its row), its Set Location after the intro's end with the place.
    Raises ValueError for any that differs."""
    import kismet_links
    from lighting_records import Package
    found = kismet_links.intro_chains(str(path))
    rows = [r for r in rows if 'left' not in r]
    if rows and variant not in found:
        raise ValueError('%s: no chain in front of %s' % (Path(path).name, variant))
    for row in rows:
        got = found[variant]
        # (kismet_links refuses a chain whose read is not of the volume Get Extraction Volume found)
        if len(got['zones']) != len(row['zones']):
            raise ValueError('the chain has %d zones, %d written' % (len(got['zones']), len(row['zones'])))
        for want, z in zip(row['zones'], got['zones']):
            if any(abs(a - b) > 0.01 for a, b in zip(want['box'], z['box'])) or \
                    any(abs(a - b) > 0.01 for a, b in zip(want['location'], z['location'])) or z['rotation'][1] != want['yaw']:
                raise ValueError('%s: its box or place is not the one written' % z['action'])
            named = want.get('remoteEvent') or ('CIN_PlayDS_%s' % want['flight'] if want['flight'] else None)
            if named and z['flight'] != named:
                raise ValueError('%s plays %s, not %s' % (z['event'], z['flight'], named))
        if got['fallback'] != row['fallback']:
            raise ValueError('the chain falls through to %s, not %s' % (got['fallback'], row['fallback']))
    if end:
        q = Package(path)
        by = {n.split('.')[-1]: i for n, i in q.by_name.items() if '.Main_Sequence.' in n}
        i = by.get(end['setLocation'])
        # (within a hundredth, as the zones' places: the package saves a float32, which may round to another
        # hundredth than the place written: the Codex review)
        if i is None or not at_place(q, i, end['location'], end['yaw']):
            raise ValueError('the end\'s %s is not at the place written' % end['setLocation'])
        w = native_copy.Walker(q)
        e = q.exports[by[end['after']] - 1]
        start = legacy_props.props_start(q.data, e, q.names) - e['off']
        ops = [op for op, _ in output_targets(w, bytes(q.data[e['off']:e['off'] + e['size']]), start, 0)]
        if i not in ops or by.get(end['cut']) in ops:
            raise ValueError('%s does not lead to the end\'s Set Location alone' % end['after'])
    return True


def at_place(q, i, location, yaw):
    """Whether Set Location `i` of the written package `q` saves `location` (within 0.01 on each axis) and `yaw`."""
    saved, rotation = q.own(i, 'LocationValue'), q.own(i, 'RotationValue')
    return saved is not None and rotation is not None and int(rotation[1]) == yaw and \
        all(abs(float(a) - float(b)) <= 0.01 for a, b in zip(saved, location))


def case_templates(p, g, w, first):
    """The Set Location and Activate Remote Event a case's chain clones: the case's own Set Location, or for a
    Compare Int of the group, the Set Location its group 0 output (A < B) leads to, else its first that leads to one; and
    the remote event it leads to."""
    sl = first
    if p.cls(first) == 'SeqCond_CompareInt':
        e = p.exports[first - 1]
        start = legacy_props.props_start(p.data, e, p.names) - e['off']
        data = bytes(g.export_data(first))
        # (A < B: group 0's, which a zone with no flight of its own plays as the map's landing 1 does)
        for k in [OUTPUTS.index('A < B')] + [j for j in range(len(OUTPUTS)) if OUTPUTS[j] != 'A < B']:
            ops = [op for op, _ in output_targets(w, data, start, k) if op > 0 and p.cls(op) == 'SeqAct_SetLocation']
            if ops:
                sl = ops[0]
                break
    if p.cls(sl) != 'SeqAct_SetLocation':
        raise ValueError('%s leads to no Set Location' % p.name(first))
    e = p.exports[sl - 1]
    start = legacy_props.props_start(p.data, e, p.names) - e['off']
    are = next((op for op, _ in output_targets(w, bytes(g.export_data(sl)), start, 0)
                if op > 0 and p.cls(op) == 'SeqAct_ActivateRemoteEvent'), None)
    if are is None:
        raise ValueError('%s leads to no remote event' % p.name(sl))
    return sl, are


def event_of(p, g, w, are):
    """The remote event an Activate Remote Event fires, as written in the grower."""
    import intro_copy
    e = p.exports[are - 1]
    start = legacy_props.props_start(p.data, e, p.names) - e['off']
    found = intro_copy.event_name_at(p, bytearray(g.export_data(are)), start)
    if found is None:
        raise ValueError('%s saves no EventName' % p.name(are))
    index, number = struct.unpack_from('<ii', g.export_data(are), found[0])
    return g.name_of(index, number)


def stock_event(p, are):
    """The remote event an Activate Remote Event fires in the original package `p` (the intro's own flight)."""
    import intro_copy
    e = p.exports[are - 1]
    found = intro_copy.event_name_at(p, p.data[e['off']:e['off'] + e['size']],
                                     legacy_props.props_start(p.data, e, p.names) - e['off'])
    if found is None:
        raise ValueError('%s saves no EventName' % p.name(are))
    return found[1]


def p_name(g, i):
    """An export's short name as the grower has it (a new one's too)."""
    e = g.entries[i - 1]
    return g.name_of(e.name_index, e.name_number)
