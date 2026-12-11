"""Prints the Kismet graph of a map package: for each sequence op, its output links (output name -> linked ops) and
its variable links (link name -> variables, with a named variable's FindVarName or a variable's VarName and value).

  python tools/upk/kismet_links.py <map.upk or .udk> [op name prefix ...]

Reads tagged properties of a v845 package (compressed or not: tools/upk/upkinfo.py's load decodes it) with
tools/upk/props.py's bounded walk (props.tags). A link whose LinkedOp is None is no link, as the game reads it (F-368:
a patch level's change cut by the editor's copy, tools/bake/kismet_skip.py), so it is left out of every list here.
Written for
EXP-08 F-45, the dropship intro in CIN_DropshipIntros; intro_anchors, where that intro puts its flight for each map, is
what every Build that makes an intro copy reads (tools/bake/intro_copy.py).
"""
import collections, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import upkinfo
from props import props_start, read_tags


class P:
    def __init__(s, b, names, imps, exps):
        s.b, s.names, s.imps, s.exps = b, names, imps, exps

    def name(s, o):
        """The name at `o` and the offset after it; ValueError for an index the name table lacks (KB-9: none of the
        install's maps has one, so a damaged package is refused rather than read on as '?N')."""
        i, n = struct.unpack_from('<ii', s.b, o)
        if not 0 <= i < len(s.names):
            raise ValueError('a name index %d at byte %d: the package has %d names' % (i, o, len(s.names)))
        t = s.names[i]
        return (t if n == 0 else '%s_%d' % (t, n - 1)), o + 8

    def obj(s, ref):
        if ref == 0:
            return None
        return upkinfo.objname(ref, s.imps, s.exps).split('.')[-1] if ref > 0 else upkinfo.objname(ref, s.imps, s.exps)

    def props(s, o, end):
        """Tagged properties from o: a dict name -> (type, value offset, size, struct name), and the offset after the
        closing None. Read by props.tags, bounded by `end` (review finding 52): a name the package lacks, a size that
        runs past `end` or a list without its None is refused, never read through."""
        out = {}
        rows, after = read_tags(s.b, o, end, s.names)
        for pname, ptype, sub, idx, at, size in rows:
            key = pname if idx == 0 or ptype == 'BoolProperty' else '%s[%d]' % (pname, idx)
            out[key] = (ptype, at, size, sub if ptype == 'StructProperty' else None)
        return out, after

    def array_of_structs(s, val):
        """The elements of an array of structs, each a props dict."""
        _, o, size, _ = val
        n = struct.unpack_from('<i', s.b, o)[0]; o += 4
        els = []
        for _ in range(n):
            d, o = s.props(o, val[1] + size)
            els.append(d)
        return els

    def str_(s, val):
        _, o, size, _ = val
        n = struct.unpack_from('<i', s.b, o)[0]
        if n > 0:
            return s.b[o + 4:o + 4 + n - 1].decode('latin-1')
        if n < 0:
            return s.b[o + 4:o + 4 - 2 * n - 2].decode('utf-16-le')
        return ''

    def objp(s, val):
        return s.obj(struct.unpack_from('<i', s.b, val[1])[0])

    def int_(s, val):
        return struct.unpack_from('<i', s.b, val[1])[0]

    def linked(s, ol):
        """The ops an output's struct `ol` links, by name, a link with no LinkedOp (or a None one) left out."""
        return [t for t in (s.objp(l['LinkedOp']) for l in s.array_of_structs(ol['Links']) if 'LinkedOp' in l)
                if t is not None] if 'Links' in ol else []


# a Compare Int's outputs as tests of A against B
COMPARE = {'A < B': lambda a, b: a < b, 'A <= B': lambda a, b: a <= b, 'A == B': lambda a, b: a == b,
           'A > B': lambda a, b: a > b, 'A >= B': lambda a, b: a >= b}


def intro_anchors(intro_path):
    """Where CIN_DropshipIntros puts its flight for each map: {map: [{group, location, rotation, action, event,
    flight}]}, group None for a map whose switch entry leads straight to a Set Location, else 0, 1 or 2 (a Compare Int
    of GroupNumber with 1: A < B, A == B, A > B). `event` is the Activate Remote Event the Set Location leads to and
    `flight` the remote event it fires (CIN_PlayDS_01 to _08, CIN_PlayDS_Highway1: the flight played there; the
    Skyranger place plan, S9), each None where the Set Location leads to none."""
    b, h = upkinfo.load(intro_path)
    names, imps, exps = upkinfo.tables(b, h)
    kp = P(b, names, imps, exps)
    ops = {}
    for n, e in enumerate(exps):
        full = upkinfo.objname(n + 1, imps, exps)
        if '.Main_Sequence.' not in full:
            continue
        d, _ = kp.props(props_start(b, e, names), e['off'] + e['size'])
        ops[full.split('.')[-1]] = (upkinfo.clsname(e['cls'], imps, exps), d)

    def outputs(d):
        out = []
        if 'OutputLinks' in d:
            for ol in kp.array_of_structs(d['OutputLinks']):
                desc = kp.str_(ol['LinkDesc']) if 'LinkDesc' in ol else ''
                out.append((desc, kp.linked(ol)))
        return out

    def setloc(op):
        cls, d = ops[op]
        loc = list(struct.unpack_from('<3f', b, d['LocationValue'][1])) if 'LocationValue' in d else [0.0, 0.0, 0.0]
        rot = list(struct.unpack_from('<3i', b, d['RotationValue'][1])) if 'RotationValue' in d else [0, 0, 0]
        event = next((t for _, links in outputs(d) for t in links
                      if ops.get(t, (None,))[0] == 'SeqAct_ActivateRemoteEvent'), None)
        named = ops[event][1] if event else {}
        flight = kp.name(named['EventName'][1])[0] if 'EventName' in named else None
        return dict(location=loc, rotation=rot, action=op, event=event, flight=flight)

    def chain_fallback(ops_, outs, head):
        """The op a chain's last zone misses to: on from its head through its Get nodes to its first compare, then
        each zone's first compare's 'A < B' walked zone by zone; None where a miss leads back to a compare walked
        already (a damaged chain: the Codex review)."""
        node = head
        for _ in range(3):
            if ops_.get(node, (None,))[0] not in CHAIN_GETS:
                break
            node = next((t for _, l in outs(ops_[node][1]) for t in l), None)
        seen = set()
        while ops_.get(node, (None,))[0] == 'SeqCond_CompareFloat':
            if node in seen:
                return None
            seen.add(node)
            node = next((t for desc, l in outs(ops_[node][1]) if desc.strip() == 'A < B' for t in l), None)
        return node

    anchors = collections.defaultdict(list)
    for op, (cls, d) in ops.items():
        if cls != 'SeqCond_SwitchString' or 'StringArray' not in d:
            continue
        # (a pack's switch of ends, on the map's name between the intro's end and its unload, its Default to the unload
        # (tools/bake/intro_chain.py write_ends): no landing; no switch of the game's intros leads to a Multi Level
        # Streaming action. A map whose end parks the ship read its Set Location as a second landing: the Codex review)
        if any(ops.get(t, (None,))[0] == 'SeqAct_MultiLevelStreaming' for _, links in outputs(d) for t in links):
            continue
        cases = [kp.str_(e['StringName']) if 'StringName' in e else '' for e in kp.array_of_structs(d['StringArray'])]
        for k, (_, links) in enumerate(outputs(d)):
            if k >= len(cases) or not cases[k] or cases[k] == 'Default':
                continue
            for target in links:
                tcls = ops.get(target, (None,))[0]
                # (a chain a Build wrote in front of the case, stage 2: its places are intro_chains'; the case keeps
                # the place no zone leads to, its fallback, found by walking on to the op no compare leads past)
                if tcls == 'SeqAct_GetExtractionVolume':
                    target = chain_fallback(ops, outputs, target)
                    tcls = ops.get(target, (None,))[0]
                if tcls == 'SeqAct_SetLocation':
                    anchors[cases[k]].append(dict(group=None, **setloc(target)))
                elif tcls == 'SeqCond_CompareInt':
                    # GroupNumber against the node's ValueB: a place's group is the lowest of 0 to 2 that any output
                    # leading to it takes (a two-landing map's `A >= B` takes groups 1 and 2: its landing 1, read as no
                    # group before, so its place moved with landing 0's: the Skyranger place plan's Part A, read 5;
                    # CSmallScout_Roadhouse sends groups 1 and 2 to one place by `A == B` and `A > B`, which is its
                    # landing 1's, and CLrgScout_TheBarrens groups 0 and 2 by `A < B` and `A > B`, landing 0's)
                    cd = ops[target][1]
                    value_b = kp.int_(cd['ValueB']) if 'ValueB' in cd else 0
                    taken = {}
                    for desc, tl in outputs(cd):
                        test = COMPARE.get(desc.strip())
                        groups = {g for g in range(3) if test and test(g, value_b)}
                        for t2 in tl:
                            if ops.get(t2, (None,))[0] == 'SeqAct_SetLocation':
                                taken.setdefault(t2, set()).update(groups)
                    for t2, groups in taken.items():
                        # (two outputs to one place, as a two-landing map's == and >=: the place once)
                        if not any(x['action'] == t2 for x in anchors[cases[k]]):
                            anchors[cases[k]].append(dict(group=min(groups) if groups else None, **setloc(t2)))
    return dict(anchors)


# the Get nodes at a chain's head (tools/bake/intro_chain.py; F-356): the volume found, its place read, its components
CHAIN_GETS = ('SeqAct_GetExtractionVolume', 'SeqAct_GetLocationAndRotation', 'SeqAct_GetVectorComponents')


def intro_chains(intro_path):
    """The chains a Build wrote in front of a case of the dropship intro (tools/bake/intro_chain.py; the Skyranger place
    plan, stage 2, F-356): {case: dict(head (the Get Extraction Volume), volume (its object variable), read (the Get
    Location and Rotation of it), vector, x, y, z, zones: [dict(box: [x0, x1, y0, y1, z0, z1], location, rotation,
    action, event, flight)], fallback (the op no zone leads to))}. A case whose output leads to no Get Extraction Volume
    has none. Raises ValueError where a chain is not whole: a read of another variable than the volume's, components of
    another vector than the one the read writes, a compare whose value or links are not the chain's, a miss that leads
    back to a compare walked already, a zone's Set Location that leads to no remote event."""
    b, h = upkinfo.load(intro_path)
    names, imps, exps = upkinfo.tables(b, h)
    kp = P(b, names, imps, exps)
    ops = {}
    for n, e in enumerate(exps):
        full = upkinfo.objname(n + 1, imps, exps)
        if '.Main_Sequence.' not in full:
            continue
        d, _ = kp.props(props_start(b, e, names), e['off'] + e['size'])
        ops[full.split('.')[-1]] = (upkinfo.clsname(e['cls'], imps, exps), d)

    def output_list(d):
        # [(desc, links)] in order: a pack's copy has cases whose outputs share their base case's desc
        out = []
        for k, ol in enumerate(kp.array_of_structs(d['OutputLinks']) if 'OutputLinks' in d else []):
            desc = kp.str_(ol['LinkDesc']) if 'LinkDesc' in ol else str(k)
            out.append((desc, kp.linked(ol)))
        return out

    def outputs(d):
        return dict(output_list(d))

    def variables(d):
        out = {}
        for vl in kp.array_of_structs(d['VariableLinks']) if 'VariableLinks' in d else []:
            desc = kp.str_(vl['LinkDesc']) if 'LinkDesc' in vl else '?'
            refs = []
            if 'LinkedVariables' in vl:
                _, o, size, _ = vl['LinkedVariables']
                n = struct.unpack_from('<i', b, o)[0]
                refs = [kp.obj(struct.unpack_from('<i', b, o + 4 + 4 * k)[0]) for k in range(n)]
            out[desc] = refs
        return out

    def one(names_, what):
        if len(names_) != 1:
            raise ValueError('%s: %d links, not one' % (what, len(names_)))
        return names_[0]

    found = {}
    for op, (cls, d) in ops.items():
        if cls != 'SeqCond_SwitchString' or 'StringArray' not in d:
            continue
        cases = [kp.str_(e['StringName']) if 'StringName' in e else '' for e in kp.array_of_structs(d['StringArray'])]
        for k, (_, links) in enumerate(output_list(d)):
            if k >= len(cases) or len(links) != 1 or ops.get(links[0], (None,))[0] != 'SeqAct_GetExtractionVolume':
                continue
            head = links[0]
            volume = one(variables(ops[head][1]).get('ExtractionVolume', []), head + ' ExtractionVolume')
            read = one(outputs(ops[head][1]).get('Out', []), head)
            if ops.get(read, (None,))[0] != 'SeqAct_GetLocationAndRotation':
                raise ValueError('%s leads to %s, not Get Location and Rotation' % (head, read))
            hv = variables(ops[read][1])
            if hv.get('Target', []) != [volume]:
                raise ValueError('%s reads %s, not the volume %s' % (read, ', '.join(hv.get('Target', [])), volume))
            comps = one(outputs(ops[read][1]).get('Out', []), read)
            if ops.get(comps, (None,))[0] != 'SeqAct_GetVectorComponents':
                raise ValueError('%s leads to %s, not Get Vector Components' % (read, comps))
            vector = one(hv.get('Location', []), read + ' Location')
            cv = variables(ops[comps][1])
            # (the components are the vector's the read writes: the Codex review)
            if cv.get('Input Vector', []) != [vector]:
                raise ValueError('%s takes the components of %s, not of %s' % (
                    comps, ', '.join(str(v) for v in cv.get('Input Vector', [])) or 'nothing', vector))
            x, y, z = one(cv.get('X', []), comps + ' X'), one(cv.get('Y', []), comps + ' Y'), one(cv.get('Z', []), comps + ' Z')
            node, zones, seen = one(outputs(ops[comps][1]).get('Out', []), comps), [], set()
            while ops.get(node, (None,))[0] == 'SeqCond_CompareFloat':
                bounds, miss = [], None
                for want_var, low in ((x, True), (x, False), (y, True), (y, False), (z, True), (z, False)):
                    cls_, cd = ops.get(node, (None, None))
                    if cls_ != 'SeqCond_CompareFloat':
                        raise ValueError('%s: a zone of six compares ends at %s' % (cases[k], node))
                    # (a damaged chain whose links lead back was walked for ever: the Codex review)
                    if node in seen:
                        raise ValueError('%s: the chain leads back to %s' % (cases[k], node))
                    seen.add(node)
                    if one(variables(cd).get('A', []), node + ' A') != want_var:
                        raise ValueError('%s compares the wrong value' % node)
                    out = outputs(cd)
                    hit, gone = one(out.get('A >= B' if low else 'A <= B', []), node), one(out.get('A < B' if low else 'A > B', []), node)
                    if miss is not None and gone != miss:
                        raise ValueError('%s misses to %s, not %s' % (node, gone, miss))
                    miss = gone
                    bounds.append(struct.unpack_from('<f', b, cd['ValueB'][1])[0])
                    node = hit
                if ops.get(node, (None,))[0] != 'SeqAct_SetLocation':
                    raise ValueError('a zone of %s leads to %s, not a Set Location' % (cases[k], node))
                cls_, sd = ops[node]
                loc = list(struct.unpack_from('<3f', b, sd['LocationValue'][1])) if 'LocationValue' in sd else [0.0, 0.0, 0.0]
                rot = list(struct.unpack_from('<3i', b, sd['RotationValue'][1])) if 'RotationValue' in sd else [0, 0, 0]
                event = next((t for t in outputs(sd).get('Out', []) if ops.get(t, (None,))[0] == 'SeqAct_ActivateRemoteEvent'), None)
                if event is None:
                    raise ValueError('%s leads to no remote event' % node)
                flight = kp.name(ops[event][1]['EventName'][1])[0] if 'EventName' in ops[event][1] else None
                zones.append(dict(box=bounds, location=loc, rotation=rot, action=node, event=event, flight=flight))
                node = miss
            found[cases[k]] = dict(head=head, volume=volume, read=read, vector=vector, x=x, y=y, z=z, zones=zones,
                                   fallback=node)
    return found


def main():
    path = sys.argv[1]; want = sys.argv[2:]
    b, h = upkinfo.load(path)
    names, imps, exps = upkinfo.tables(b, h)
    p = P(b, names, imps, exps)
    ops = {}
    for n, e in enumerate(exps):
        full = upkinfo.objname(n + 1, imps, exps)
        if '.Main_Sequence.' not in full and not full.endswith('Main_Sequence'):
            continue
        d, _ = p.props(props_start(b, e, names), e['off'] + e['size'])
        ops[full.split('.')[-1]] = (upkinfo.clsname(e['cls'], imps, exps), d)

    def var_desc(v):
        if v not in ops:
            return v
        cls, d = ops[v]
        bits = [v]
        if 'FindVarName' in d:
            bits.append('find ' + p.name(d['FindVarName'][1])[0])
        if 'VarName' in d:
            bits.append('name ' + p.name(d['VarName'][1])[0])
        if 'ObjValue' in d:
            bits.append('= ' + str(p.objp(d['ObjValue'])))
        if 'IntValue' in d:
            bits.append('= %d' % p.int_(d['IntValue']))
        if 'StrValue' in d:
            bits.append('= ' + repr(p.str_(d['StrValue'])))
        return ' '.join(bits)

    for op, (cls, d) in sorted(ops.items()):
        if want and not any(op.startswith(w) for w in want):
            continue
        if cls.startswith('SeqVar'):
            continue
        extra = []
        if 'ObjComment' in d:
            extra.append('comment %r' % p.str_(d['ObjComment']))
        if 'LocationValue' in d:
            extra.append('location %s' % (struct.unpack_from('<3f', b, d['LocationValue'][1]),))
        if 'EventName' in d:
            extra.append('event ' + p.name(d['EventName'][1])[0])
        print('== %s %s %s' % (cls, op, ' '.join(extra)))
        if 'StringArray' in d:
            sa = [p.str_(e['StringName']) if 'StringName' in e else '' for e in p.array_of_structs(d['StringArray'])]
        else:
            sa = None
        if 'ValueArray' in d:
            va = [str(p.int_(e['Value'])) if 'Value' in e else '?' for e in p.array_of_structs(d['ValueArray'])]
        else:
            va = None
        if 'OutputLinks' in d:
            for k, ol in enumerate(p.array_of_structs(d['OutputLinks'])):
                desc = p.str_(ol['LinkDesc']) if 'LinkDesc' in ol else str(k)
                if sa and k < len(sa):
                    desc = '%s (%s)' % (desc, sa[k])
                if va and k < len(va):
                    desc = '%s (%s)' % (desc, va[k])
                links = []
                if 'Links' in ol:
                    for l in p.array_of_structs(ol['Links']):
                        tgt = p.objp(l['LinkedOp']) if 'LinkedOp' in l else None
                        if tgt is None:
                            continue        # (no link: the game passes it over)
                        idx = p.int_(l['InputLinkIdx']) if 'InputLinkIdx' in l else 0
                        links.append('%s[%d]' % (tgt, idx))
                if links:
                    print('   out %s -> %s' % (desc, ', '.join(links)))
        if 'VariableLinks' in d:
            for vl in p.array_of_structs(d['VariableLinks']):
                desc = p.str_(vl['LinkDesc']) if 'LinkDesc' in vl else '?'
                vs = []
                if 'LinkedVariables' in vl:
                    _, o, size, _ = vl['LinkedVariables']
                    n = struct.unpack_from('<i', b, o)[0]
                    vs = [var_desc(p.obj(struct.unpack_from('<i', b, o + 4 + 4 * k)[0])) for k in range(n)]
                if vs:
                    print('   var %s: %s' % (desc, '; '.join(vs)))


if __name__ == '__main__':
    main()
