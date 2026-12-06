"""Prints the Kismet graph of a map package: for each sequence op, its output links (output name -> linked ops) and
its variable links (link name -> variables, with a named variable's FindVarName or a variable's VarName and value).

  python tools/upk/kismet_links.py <map.upk or .udk> [op name prefix ...]

Reads tagged properties of a v845 package (compressed or not: tools/upk/upkinfo.py's load decodes it) with
tools/upk/props.py's bounded walk (props.tags). Written for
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
                links = [kp.objp(l['LinkedOp']) for l in kp.array_of_structs(ol['Links'])
                         if 'LinkedOp' in l] if 'Links' in ol else []
                out.append((desc, links))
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

    anchors = collections.defaultdict(list)
    for op, (cls, d) in ops.items():
        if cls != 'SeqCond_SwitchString' or 'StringArray' not in d:
            continue
        cases = [kp.str_(e['StringName']) if 'StringName' in e else '' for e in kp.array_of_structs(d['StringArray'])]
        for k, (_, links) in enumerate(outputs(d)):
            if k >= len(cases) or not cases[k] or cases[k] == 'Default':
                continue
            for target in links:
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
