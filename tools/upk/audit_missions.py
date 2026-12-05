"""Census of what each mission of a game install holds: for every package a DefaultMaps.ini record streams for a
mission (its `_Stream`, `_Bomb`, `_CNH`, `_CovExt` and the like; landing intros and patches left out), and for every
base map, the classes of the actors placed in its level and of its Kismet objects, with the missions (mission type
and council type) that use it. Read-only; made for private/plans/done/mission-types-plan.md.

  python -B tools/upk/audit_missions.py <game install> <out.json>
  python -B tools/upk/audit_missions.py --exalt <game install> <out.json> [--label TEXT] [--jobs N]

A record may write a stream's name with or without quotes (`MapName=URB_ResearchOutpost_CovExt`): both are read.

--exalt (private/plans/todo/exalt-missions-plan.md, Part A: A-R4, A-R5, A-R6, with A-R1 and A-R2's counts) reads the
two EXALT kinds, covert extraction and data recovery, from every record that names one, the commented ones too (their
levels are in the install). Per mission level: what its level lists (hold areas with their turns, order, events and
boxes; the arrays with their event names and the wave set each starts, and the distance from each covert extraction
array to the nearest destination of its set; the operative's points; the wave sets; drop-in points; pods; trigger
volumes with their size, whether their box holds the evac floor marker and the touch event each starts; the marker and
the Kismet variables that name the evac's helpers; rebuild volumes; a landing of its own, its tag and whether it has a
grounded Skyranger; dropship volumes), every object its Kismet holds by reference or by variable name, the actors its
script removes by tag as it loads, what a clear of the triggers takes from it (tools/viewer/kismet_talk.py, over the
base map and every level loaded with it, as the export reads it) and the wave sets that clear leaves with no trigger,
and its graph as a list of ops and links for the comparison of the ten levels of a kind (each against the level
nearest all the others). Per base map: its landings and their tags, what is tagged `deleteme` and `FogPod`, its
dropship volumes, the intro's flight places for it, and the landings left to the game's pick once the level's script
has removed what it removes. The base maps' and levels' own Kismet round the intro (what `CIN_HideForIntro` and the
`CIN_IntroFinished` events hide, show and destroy) is read with them. No folder of this computer is written: the
install is named by --label, each package by its name.
"""
import argparse
import collections
import json
import math
import multiprocessing
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import paths  # noqa: E402
paths.use('upk', 'viewer')

LEVEL = 'TheWorld.PersistentLevel.'
LEVEL_PATH = 'TheWorld.PersistentLevel'
SKIPPED = ('cin_', 'patch_')    # landing intros and other cinematics, LWR's patches: not a mission's own
STREAM = re.compile(r'MapName\s*=\s*"?([^",\s)]+)')
LIVE = re.compile(r'\s*\+?Maps\s*=')
COMMENTED = re.compile(r'\s*;\s*\+?Maps\s*=')


def field(line, key):
    m = re.search(r'\b' + key + r'\s*=\s*("[^"]*"|[^,\s)]+)', line)
    return m.group(1).strip('"') if m else None


def streams_of(line):
    """The packages a record streams, its MapName entries in order, quoted or not."""
    return STREAM.findall(line)


def kind_of(line):
    """A record's kind: its mission type and council type without their prefixes."""
    return '%s/%s' % ((field(line, 'MissionType') or '').replace('eMission_', ''),
                      (field(line, 'CouncilType') or 'eFCMType_None').replace('eFCMType_', ''))


def maps_text(game):
    return (Path(game) / 'XEW' / 'XComGame' / 'Config' / 'DefaultMaps.ini').read_text(encoding='latin-1')


def records(game):
    return [line for line in maps_text(game).splitlines() if LIVE.match(line)]


def package(game, name):
    for folder in (Path(game) / 'XEW' / 'XComGame' / 'CookedPCConsole', Path(game) / 'XComGame' / 'CookedPCConsole'):
        path = folder / (name + '.upk')
        if path.is_file():
            return path
    return None


def survey(path):
    """{placed: {class: count}, kismet: {class: count}} of one package."""
    import upkinfo as U
    b, h = U.load(str(path))
    _, imps, exps = U.tables(b, h)
    placed, kismet = collections.Counter(), collections.Counter()
    for n, e in enumerate(exps):
        cls = U.clsname(e['cls'], imps, exps)
        if cls.startswith(('Seq', 'XComSeq', 'InterpData')):
            kismet[cls] += 1
        elif U.objname(n + 1, imps, exps).startswith(LEVEL) and U.objname(n + 1, imps, exps).count('.') == 2:
            placed[cls] += 1
    return dict(placed=dict(sorted(placed.items())), kismet=dict(sorted(kismet.items())))


def census(game, progress=lambda text: None):
    streams, bases = {}, {}
    for line in records(game):
        name, kind = field(line, 'Name'), kind_of(line)
        bases.setdefault(name, set()).add(kind)
        for stream in streams_of(line):
            if not stream.lower().startswith(SKIPPED):
                streams.setdefault(stream, set()).add('%s on %s' % (kind, name))
    out = dict(streams={}, bases={})
    for part, found, key in (('streams', streams, 'usedBy'), ('bases', bases, 'kinds')):
        for name, used in sorted(found.items()):
            path = package(game, name)
            try:
                result = survey(path) if path else dict(missing=True)
            except Exception as error:  # noqa: BLE001
                result = dict(error=repr(error))
            out[part][name] = dict({key: sorted(used)}, **result)
            progress('%s %s' % (part, name))
    return out


# ------------------------------------------------------------------------------------------- the EXALT census
EXALT = {'eMission_CovertOpsExtraction': 'CovertOpsExtraction', 'eMission_CaptureAndHold': 'CaptureAndHold'}
TILE = 96.0
BOMB_DONOR = 'URB_Slaughterhouse_Stream'    # loaded with every map by the export's talk counts (export 51)
MARKER = 'ARC_largeWaypoint_Floor'          # the evac's floor marker
EVAC_NAMES = ('pisEvac', 'pisEvacWaypoint', 'pisEvacWaypointIcon')
CAPTURE_POINTS = ('pisTransmitter', 'pisDataRelay')    # data recovery: the points its script looks at and reveals
OPERATIVE = 10                              # XComSpawnPoint's UnitType of the covert operative
SKYRANGER_PARTS = ('PRE_SkyrangerGrounded', 'ARC_Skyranger_Ground_Periphery')
INTRO_EVENTS = ('CIN_HideForIntro', 'CIN_IntroFinished', 'CIN_IntroFinished1', 'CIN_IntroFinished2')
TOGGLE_WAYS = ('hide', 'show', 'toggle')    # SeqAct_ToggleHidden's inputs
# what an op's label leaves out (A-R5): where it is drawn, its comment and its links (edges are compared apart)
UNLABELLED = frozenset({'ObjComment', 'ObjPosX', 'ObjPosY', 'DrawWidth', 'DrawHeight', 'ObjInstanceVersion',
                        'ParentSequence', 'InputLinks', 'OutputLinks', 'VariableLinks', 'EventLinks', 'ObjName',
                        'ObjColor', 'bDrawFirst', 'bDrawLast', 'bOutputObjCommentToScreen', 'bSuppressAutoComment',
                        'MaxWidth', 'PaneTag', 'DefaultViewX', 'DefaultViewY', 'DefaultViewZoom', 'SequenceObjects',
                        'Originator', 'NestedSequences'})
DRAWN_ONLY = ('SequenceFrame', 'SequenceFrameWrapped', 'Note', 'Sequence', 'PrefabSequence')


def short(path):
    return str(path).rsplit('.', 1)[-1]


def text_of(value):
    """A StrProperty's text (its saved bytes: a length, then the characters, UTF-16 when the length is negative), or
    the value as it is when it is no bytes."""
    if not isinstance(value, (bytes, bytearray)) or len(value) < 4:
        return value
    n = int.from_bytes(value[:4], 'little', signed=True)
    raw = bytes(value[4:])
    return (raw[:-2].decode('utf-16-le', 'replace') if n < 0 else raw[:-1].decode('latin-1', 'replace')) if n else ''


def rounded(values, digits=1):
    return [round(float(v), digits) for v in values]


def inside(box, point, axes=3, margin=0.0):
    """Whether `point` is in `box` ({min, max}) on its first `axes` axes, `margin` units round it."""
    return all(box['min'][k] - margin <= point[k] <= box['max'][k] + margin for k in range(axes))


def size_of(box):
    return rounded([box['max'][k] - box['min'][k] for k in range(3)])


def centre_of(box):
    return rounded([(box['max'][k] + box['min'][k]) / 2 for k in range(3)])


def distances(point, others):
    """(the nearest 2D distance, its 3D distance, the farthest 2D distance) from `point` to the points `others`, in
    units; None for no others."""
    if not others:
        return None
    flat = sorted((math.hypot(o[0] - point[0], o[1] - point[1]), math.dist(o, point)) for o in others)
    return flat[0][0], flat[0][1], flat[-1][0]


def exalt_records(text):
    """The records of the two kinds in a DefaultMaps.ini, live and commented: [dict(map, kind, live, display, test,
    level, intro, streams)], in the file's order; `level` the first stream that is no intro or patch."""
    out = []
    for line in text.splitlines():
        live = bool(LIVE.match(line))
        if not (live or COMMENTED.match(line)):
            continue
        kind = EXALT.get(field(line, 'MissionType'))
        if not kind:
            continue
        streams = streams_of(line)
        display = field(line, 'DisplayName') or ''
        out.append(dict(map=field(line, 'Name'), kind=kind, live=live, display=display, test='Test Map' in display,
                        level=next((s for s in streams if not s.lower().startswith(SKIPPED)), None),
                        intro=next((s for s in streams if s.upper().startswith('CIN_')), None), streams=streams))
    return out


class Script:
    """A level's Kismet as the census reads it: its ops' output links with their indices, variable links, the
    variables declared by name and the named variables that find them, the events heard and fired."""

    def __init__(self, p):
        self.p = p
        self.level = p.by_name.get(LEVEL_PATH)
        self.ops, self.outs, self.vars, self.declared, self.finds = {}, {}, {}, {}, collections.Counter()
        self.listens, self.fires = collections.defaultdict(list), {}
        for i in range(1, len(p.exports) + 1):
            cls = p.cls(i)
            if not (cls.startswith('Seq') or cls in DRAWN_ONLY) or p.exports[i - 1]['outer'] <= 0:
                continue
            if not p.paths[i - 1].startswith(LEVEL):
                continue
            props = p.properties(i)[0]
            self.ops[i] = cls
            if cls.startswith('SeqVar'):
                name = props.get(('VarName', 0), {}).get('value')
                if name and name != 'None':
                    self.declared.setdefault(name, []).append(i)
                found = props.get(('FindVarName', 0), {}).get('value')
                if cls == 'SeqVar_Named' and found and found != 'None':
                    self.finds[found] += 1
                continue
            outs = []
            for k, row in enumerate(p.structs(props.get(('OutputLinks', 0), {}).get('value'))):
                for link in p.structs(row.get(('Links', 0), {}).get('value')):
                    target = link.get(('LinkedOp', 0), {}).get('value')
                    if isinstance(target, int) and target > 0:
                        outs.append((k, target, link.get(('InputLinkIdx', 0), {}).get('value') or 0))
            self.outs[i] = outs
            links = []
            for k, row in enumerate(p.structs(props.get(('VariableLinks', 0), {}).get('value'))):
                linked = row.get(('LinkedVariables', 0), {}).get('value')
                links += [(k, v) for v in (p.refs(linked) if linked else []) if v > 0]
            self.vars[i] = links
            event = props.get(('EventName', 0), {}).get('value')
            if cls == 'SeqEvent_RemoteEvent' and event and event != 'None':
                self.listens[event].append(i)
            elif cls == 'SeqAct_ActivateRemoteEvent' and event and event != 'None':
                self.fires[i] = event

    def placed(self, ref):
        return isinstance(ref, int) and 0 < ref <= len(self.p.exports) and self.p.exports[ref - 1]['outer'] == self.level \
            and not self.p.cls(ref).startswith('Seq')

    def values(self, var):
        """The placed actors a variable holds: a SeqVar_Object's, an object list's, those a named variable finds."""
        p, cls = self.p, self.p.cls(var)
        if cls == 'SeqVar_Named':
            name = p.own(var, 'FindVarName')
            return [a for v in self.declared.get(name, []) if v != var for a in self.values(v)]
        if cls == 'SeqVar_ObjectList':
            return [r for r in p.refs(p.own(var, 'ObjList')) if self.placed(r)]
        ref = p.own(var, 'ObjValue')
        return [ref] if self.placed(ref) else []

    def targets(self, op):
        """The placed actors an action works on: its Targets and every variable linked to it."""
        p = self.p
        found = [r for r in p.refs(p.own(op, 'Targets')) if self.placed(r)] if p.own(op, 'Targets') else []
        for _, var in self.vars.get(op, []):
            found += self.values(var)
        return list(dict.fromkeys(found))

    def reach(self, start, way=0):
        """[(op, way in)] that the op `start` sets going, through output links and the remote events it fires (to their
        listeners in this level), in the order found."""
        seen, queue, out = set(), [(start, way)], []
        while queue:
            op, way = queue.pop(0)
            if (op, way) in seen or op not in self.ops:
                continue
            seen.add((op, way))
            out.append((op, way))
            nexts = [(t, w) for _, t, w in self.outs.get(op, [])]
            if op in self.fires:
                nexts += [(e, 0) for e in self.listens.get(self.fires[op], [])]
            queue += nexts
        return out


def actor_record(p, i, **extra):
    arch = p.exports[i - 1]['arch']
    return dict(dict(actor=short(p.paths[i - 1]), actorClass=p.cls(i), archetype=short(p.name(arch)) if arch else None,
                     location=rounded(p.effective(i, 'Location', [0.0, 0.0, 0.0]))), **extra)


def landing_roles(p, landings):
    """{export index: its part}: each landing's actors ('landing <group> <role>') and prefab, its Skyranger's
    ('skyranger of <group> <role>') and prefab."""
    roles = {}
    for landing in landings:
        group = landing['group']
        roles[p.by_name.get(LEVEL + landing['prefab'])] = 'landing %s prefab' % group
        for a in landing['actors']:
            roles[p.by_name.get(a['path'])] = 'landing %s %s' % (group, a['role'])
        sky = landing.get('skyranger')
        if sky:
            roles[p.by_name.get(LEVEL + sky['prefab'])] = 'skyranger of %s prefab' % group
            for a in sky['actors']:
                roles[p.by_name.get(a['path'])] = 'skyranger of %s %s' % (group, a['role'])
    roles.pop(None, None)
    return roles


def intro_script(p, script, roles):
    """The level's own Kismet round the intro (the Skyranger plan's read 1, A-R2): for each of INTRO_EVENTS heard, the
    actions it sets going that act on placed actors ([dict(op, way, targets: [role or class/archetype])]) and the
    other classes it reaches."""
    out = {}
    for name in INTRO_EVENTS:
        for event in script.listens.get(name, []):
            acts, other = [], collections.Counter()
            for op, way in script.reach(event)[1:]:
                cls = script.ops[op]
                targets = script.targets(op) if not cls.startswith(('SeqCond', 'SeqEvent')) else []
                if targets:
                    label = TOGGLE_WAYS[way] if cls == 'SeqAct_ToggleHidden' and way < 3 else way
                    acts.append(dict(op=short(p.paths[op - 1]), opClass=cls, way=label, targets=sorted(
                        roles.get(t) or '%s %s' % (p.cls(t), (actor_record(p, t)['archetype'] or short(p.paths[t - 1])))
                        for t in targets)))
                else:
                    other[cls] += 1
            out.setdefault(name, []).append(dict(event=short(p.paths[event - 1]), acts=acts, reaches=dict(sorted(other.items()))))
    return out


def tags_of(p, actors):
    return sorted({str(p.effective(i, 'Tag') or p.cls(i)) for i in actors})


def landing_summary(p, landing):
    """A landing as the census lists it: its prefab, group (the soldier points' tag), every part's tag, its frame
    and evac volume, and its grounded Skyranger with that one's tags."""
    parts = {a['role']: a for a in landing['actors']}
    frame, volume = parts.get('frame'), parts.get('volume')
    out = dict(prefab=landing['prefab'], group=landing['group'], parts=len(landing['actors']),
               tags=tags_of(p, [p.by_name[a['path']] for a in landing['actors']]),
               frame=frame and dict(location=rounded(frame['location']), yaw=frame['rotation'][1]))
    if volume:
        import scene_metadata as sm
        box = sm.volume_bounds(p, p.by_name[volume['path']])
        out['evacVolume'] = box and dict(centre=centre_of(box), size=size_of(box))
    sky = landing.get('skyranger')
    if sky:
        mesh = next((a for a in sky['actors'] if a['role'] == 'mesh'), None)
        out['skyranger'] = dict(prefab=sky['prefab'], mesh=mesh and rounded(mesh['location']),
                                tags=tags_of(p, [p.by_name[a['path']] for a in sky['actors']]))
    else:
        out['skyranger'] = None
    return out


def wave_sets(p, script, listed):
    """The level's wave systems' sets: [dict(system, set, event, disable, waves: [dict(turn, groups: [destinations,
    origins])], destinations: [export], origins: [export])]."""
    out = []
    for i in listed:
        if p.cls(i) != 'XComWaveSystem':
            continue
        for s, row in enumerate(p.structs(p.own(i, 'm_arrAlienSets'))):
            dest, orig, waves = [], [], []
            for wave in p.structs(row.get(('Waves', 0), {}).get('value')):
                groups = []
                for group in p.structs(wave.get(('Groups', 0), {}).get('value')):
                    d = [r for r in p.refs(group.get(('SpawnPoints', 0), {}).get('value')) if r > 0]
                    o = [r for r in p.refs(group.get(('OriginationPoints', 0), {}).get('value')) if r > 0]
                    dest += d
                    orig += o
                    groups.append([len(d), len(o)])
                waves.append(dict(turn=wave.get(('TurnAppearance', 0), {}).get('value', 0), groups=groups))
            event = row.get(('EventName', 0), {}).get('value')
            disable = row.get(('DisableEvent', 0), {}).get('value')
            out.append(dict(system=short(p.paths[i - 1]), set=s, event=event, disable=disable, waves=waves,
                            destinations=list(dict.fromkeys(dest)), origins=list(dict.fromkeys(orig))))
    return out


def array_sets(script, arrays, sets, p):
    """Each array's wave set (covert extraction): the set whose event an action fires on the way from the array's
    'operative nearby' event (its proximity), else from its 'hacked' event, else the set named with its digit."""
    by_event = {s['event']: s for s in sets if s['event']}
    out = {}
    for i in arrays:
        found = None
        for how, key in (('nearby', 'm_nOperativeOperativeNearbyRemoteEvent'), ('hacked', 'm_nOperativeActivatedRemoteEvent')):
            name = p.own(i, key)
            for event in script.listens.get(name, []) if name else []:
                for op, _ in script.reach(event):
                    if script.fires.get(op) in by_event and not found:
                        found = (by_event[script.fires[op]], how)
        if not found:
            digits = re.findall(r'\d+', str(p.own(i, 'm_nOperativeActivatedRemoteEvent') or ''))
            match = [s for s in sets if digits and re.search(r'Array%s\D' % digits[0], str(s['event']))]
            found = (match[0], 'digit') if match else None
        out[i] = found
    return out


def capture_records(p, listed, script):
    import scene_metadata as sm
    out = []
    for i in listed:
        if p.cls(i) != 'XComCapturePointVolume':
            continue
        box = sm.volume_bounds(p, i)
        captured = p.effective(i, 'm_kActorBeingCaptured', 0) or 0
        events = [dict(event=row.get(('m_nEventName', 0), {}).get('value'),
                       turnsLeft=row.get(('m_iTurnsRemaining', 0), {}).get('value', 0))
                  for row in p.structs(p.own(i, 'm_arrCaptureEvents'))]
        target = actor_record(p, captured) if script.placed(captured) else None
        out.append(dict(actor_record(p, i), turns=p.effective(i, 'm_iTurnsToCapture', 2),
                        sequence=p.effective(i, 'm_iCaptureSequenceIndex', 0),
                        firstAlienEvent=p.effective(i, 'm_nFirstAlienEnteredRemoteEvent'),
                        advanceEvent=p.effective(i, 'm_nCaptureAdvanceRemoteEvent'), captureEvents=events,
                        box=box and dict(min=rounded(box['min']), max=rounded(box['max'])), size=box and size_of(box),
                        tiles=box and [round((box['max'][k] - box['min'][k]) / TILE, 2) for k in range(2)],
                        plainBox=sm.plain_box(p, i), rotation=p.own(i, 'Rotation'), scale3D=p.own(i, 'DrawScale3D'),
                        captured=target, capturedInside=bool(box and target and inside(box, target['location'], 2, 1.0))))
    return sorted(out, key=lambda r: r['sequence'])


def trigger_records(p, listed, script, marker):
    import scene_metadata as sm
    touches = collections.defaultdict(list)
    for op, cls in script.ops.items():
        if cls == 'SeqEvent_Touch':
            origin = p.own(op, 'Originator')
            if script.placed(origin):
                touches[origin].append(dict(event=short(p.paths[op - 1]), comment=text_of(p.own(op, 'ObjComment')),
                                            enabled=p.own(op, 'bEnabled', True) is not False))
    out = []
    for i in listed:
        if p.cls(i) != 'TriggerVolume':
            continue
        box = sm.volume_bounds(p, i)
        out.append(dict(actor_record(p, i), box=box and dict(min=rounded(box['min']), max=rounded(box['max'])),
                        size=box and size_of(box), centre=box and centre_of(box), water=bool(p.own(i, 'bWaterVolume', False)),
                        holdsMarker=bool(box and marker and inside(box, marker['location'], 2)),
                        holdsMarker3D=bool(box and marker and inside(box, marker['location'], 3)),
                        fromMarker=box and marker and round(math.hypot(*[centre_of(box)[k] - marker['location'][k] for k in range(2)]), 1),
                        touch=touches.get(i, [])))
    return out


def kismet_references(p, script):
    """A-R4: every placed actor the level's Kismet holds by reference ([dict(object, objectClass, property, actor,
    actorClass, archetype, variable)]) and every variable it declares by name with what each holds."""
    import scene_metadata as sm
    named, _, _, unread = sm.kismet_walk(p)
    refs = []
    for obj, found in named.items():
        for actor, prop in found:
            refs.append(dict(object=short(p.paths[obj - 1]), objectClass=p.cls(obj), property=prop,
                             variable=p.own(obj, 'VarName') if p.cls(obj).startswith('SeqVar') else None,
                             **{k: v for k, v in actor_record(p, actor).items() if k != 'location'}))
    declared = {}
    for name, found in sorted(script.declared.items()):
        declared[name] = [dict(varClass=p.cls(v), holds=[actor_record(p, a) for a in script.values(v)]) for v in found]
    return dict(references=sorted(refs, key=lambda r: (r['actorClass'], r['actor'], r['object'])), declared=declared,
                finds=dict(sorted(script.finds.items())), unresolved=sorted(n for n in script.finds if n not in script.declared),
                unread=[str(u) for u in unread])


def ref_label(p, script, ref):
    if not isinstance(ref, int) or ref == 0:
        return None
    if ref < 0:
        return 'import:' + short(p.name(ref))
    if script.placed(ref):
        arch = p.exports[ref - 1]['arch']
        return 'actor:%s%s' % (p.cls(ref), ':' + short(p.name(arch)) if arch else '')
    return None


def op_label(p, script, i):
    """An op's label for the comparison of graphs (A-R5): its class and every saved value that is no drawing, comment
    or link, a reference written as what it points at (a placed actor's class and archetype, an import's name)."""
    bits = [script.ops[i]]
    for (key, slot), item in sorted(p.properties(i)[0].items()):
        if key in UNLABELLED:
            continue
        kind, value = item['kind'], item['value']
        if kind == 'ObjectProperty':
            value = ref_label(p, script, value)
            if value is None:
                continue
        elif kind == 'ArrayProperty':
            if key in ('Targets', 'ObjList'):
                value = sorted(str(ref_label(p, script, r)) for r in p.refs(value))
            else:
                value = '<%d bytes>' % len(value)
        elif kind == 'FloatProperty':
            value = round(value, 3)
        elif kind == 'StrProperty':
            value = repr(text_of(value))
        elif isinstance(value, (bytes, bytearray)):
            value = '<%d bytes>' % len(value)
        elif isinstance(value, list):
            value = rounded(value, 2)
        bits.append('%s=%s' % (key if not slot else '%s[%d]' % (key, slot), value))
    return ' '.join(bits)


def graph_of(p, script):
    """(ops, links): Counters of the op labels and of the links between them, '<label> -out k/in w-> <label>' and
    '<label> -var k-> <variable's label>', of the level's Kismet (frames and notes left out)."""
    labels = {i: op_label(p, script, i) for i, cls in script.ops.items() if cls not in DRAWN_ONLY}
    links = collections.Counter()
    for i, outs in script.outs.items():
        for k, target, way in outs:
            if i in labels and target in labels:
                links['%s -out %d/in %d-> %s' % (labels[i], k, way, labels[target])] += 1
    for i, found in script.vars.items():
        for k, var in found:
            if i in labels and var in labels:
                links['%s -var %d-> %s' % (labels[i], k, labels[var])] += 1
    return collections.Counter(labels.values()), links


def graph_differences(graphs, keep=40):
    """A-R5: the levels' graphs ({level: (ops, links)}) against the one nearest all the others: {template, levels:
    {level: dict(same, opsAdded, opsMissing, linksAdded, linksMissing, ops: {added, missing}, links: {added,
    missing})}}, the lists of labels cut to `keep` each."""
    names = sorted(graphs)
    if not names:
        return dict(template=None, levels={})

    def apart(a, b):
        return sum(((graphs[a][k] - graphs[b][k]) + (graphs[b][k] - graphs[a][k])).total() for k in (0, 1))
    template = min(names, key=lambda a: (sum(apart(a, b) for b in names), a))
    out = {}
    for name in names:
        diffs = [(graphs[name][k] - graphs[template][k], graphs[template][k] - graphs[name][k]) for k in (0, 1)]
        out[name] = dict(same=not any(sum(d.values()) for pair in diffs for d in pair),
                         opsAdded=diffs[0][0].total(), opsMissing=diffs[0][1].total(),
                         linksAdded=diffs[1][0].total(), linksMissing=diffs[1][1].total(),
                         ops=dict(added=sorted(diffs[0][0].elements())[:keep], missing=sorted(diffs[0][1].elements())[:keep]),
                         links=dict(added=sorted(diffs[1][0].elements())[:keep], missing=sorted(diffs[1][1].elements())[:keep]))
    return dict(template=template, levels=out)


def map_words(p, script, words):
    """Strings of the level's Kismet (comments, names, values) that hold any of `words` (map names)."""
    hits = []
    for i in script.ops:
        for (key, _), item in p.properties(i)[0].items():
            value = text_of(item['value']) if item['kind'] == 'StrProperty' else item['value']
            if isinstance(value, str) and any(w.lower() in value.lower() for w in words):
                hits.append('%s %s %s' % (short(p.paths[i - 1]), key, value))
    return sorted(set(hits))


def level_census(p, kind, script, landings):
    """One mission level's objects (A-R4, A-R6): see the module's docstring."""
    import scene_metadata as sm
    listed_set = sm.level_list(p)
    level = p.by_name[LEVEL_PATH]
    listed = [i for i in p.children.get(level, []) if listed_set is None or i in listed_set]
    by_class = collections.Counter(p.cls(i) for i in listed)
    marker_i = next((i for i in listed if p.cls(i) == 'XComLevelActor' and p.exports[i - 1]['arch']
                     and short(p.name(p.exports[i - 1]['arch'])) == MARKER), None)
    marker = actor_record(p, marker_i) if marker_i else None
    sets = wave_sets(p, script, listed)
    arrays = [i for i in listed if p.cls(i) == 'XComRadarArrayActor']
    linked = array_sets(script, arrays, sets, p)
    array_out = []
    for i in arrays:
        found = linked.get(i)
        rec = actor_record(p, i, events=dict(hacked=p.own(i, 'm_nOperativeActivatedRemoteEvent'),
                                             nearby=p.own(i, 'm_nOperativeOperativeNearbyRemoteEvent'),
                                             otherNearby=p.own(i, 'm_nOperativeNonOperativeNearbyRemoteEvent')))
        if kind == 'CovertOpsExtraction' and found:
            s, how = found
            near = distances(rec['location'], [p.effective(d, 'Location', [0.0, 0.0, 0.0]) for d in s['destinations']])
            rec.update(set=s['set'], setEvent=s['event'], setBy=how, destinations=len(s['destinations']),
                       nearest=near and round(near[0], 1), nearestTiles=near and round(near[0] / TILE, 2),
                       nearest3D=near and round(near[1], 1), farthestTiles=near and round(near[2] / TILE, 2))
        array_out.append(rec)
    dest = {d for s in sets for d in s['destinations']}
    orig = {o for s in sets for o in s['origins']}
    drops = [i for i in listed if p.cls(i) == 'XComSpawnPoint_Alien']
    variables = {}
    for name in EVAC_NAMES:
        for v in script.declared.get(name, []):
            variables[name] = [actor_record(p, a) for a in script.values(v)]
    helpers = [actor_record(p, i, variables=sorted(n for n, held in variables.items()
                                                    if any(h['actor'] == short(p.paths[i - 1]) for h in held)))
               for i in listed if p.cls(i) == 'PointInSpace']
    sky = [actor_record(p, i) for i in listed if p.exports[i - 1]['arch']
           and short(p.name(p.exports[i - 1]['arch'])).startswith(SKYRANGER_PARTS)]
    dropship, roles = [], landing_roles(p, landings)
    for i in listed:
        if p.cls(i) == 'XComBuildingVolume' and p.effective(i, 'IsDropShip'):
            box = sm.volume_bounds(p, i)
            dropship.append(actor_record(p, i, part=roles.get(i), centre=box and centre_of(box), size=box and size_of(box)))
    removes = []
    for op, cls in script.ops.items():
        if cls == 'SeqAct_RemoveActor':
            starts = sorted({script.ops[e] for e, c in script.ops.items() if c.startswith('SeqEvent')
                             and any(o == op for o, _ in script.reach(e))})
            removes.append(dict(op=short(p.paths[op - 1]), tag=p.own(op, 'Tag'), comment=text_of(p.own(op, 'ObjComment')),
                                targets=[short(p.paths[t - 1]) for t in script.targets(op)], startedBy=starts))
    prefabs = [short(p.paths[i - 1]) for i in listed if p.cls(i) == 'PrefabInstance'
               and str(_template(p, i)).startswith(sm.LANDING_TEMPLATE)]
    captures = capture_records(p, listed, script)
    for c in captures:
        # the point the script's camera looks at and reveals the map round (pisTransmitter, pisDataRelay)
        found = [(math.hypot(h['location'][0] - c['captured']['location'][0], h['location'][1] - c['captured']['location'][1]),
                  name, h) for name in CAPTURE_POINTS for v in script.declared.get(name, [])
                 for h in [actor_record(p, a) for a in script.values(v)]] if c['captured'] else []
        near = min(found, key=lambda f: f[0]) if found else None
        c['scriptPoint'] = near and dict(variable=near[1], actor=near[2]['actor'], apart=round(near[0], 1))
    return dict(
        listed=len(listed), classes=dict(sorted(by_class.items())), marker=marker,
        captureVolumes=captures, arrays=array_out,
        operativePoints=[actor_record(p, i) for i in listed if p.cls(i) == 'XComSpawnPoint'
                         and _unit(p.effective(i, 'UnitType', 0)) == OPERATIVE],
        waveSets=[dict({k: v for k, v in s.items() if k not in ('destinations', 'origins')},
                       destinations=len(s['destinations']), origins=len(s['origins'])) for s in sets],
        dropIns=dict(placed=len(drops), destinations=len(dest), origins=len(orig), both=len(dest & orig),
                     unused=len([d for d in drops if d not in dest and d not in orig])),
        pods=sum(1 for i in listed if p.cls(i).startswith('XComAlienPod')),
        triggerVolumes=trigger_records(p, listed, script, marker), evacVariables=variables, pointsInSpace=helpers,
        rebuildVolumes=by_class.get('XComRebuildWorldDataVolume', 0),
        ownLandings=[landing_summary(p, l) for l in landings], landingPrefabs=prefabs, skyrangerActors=sky,
        dropshipVolumes=dropship, removesByTag=removes,
        intro=intro_script(p, script, roles),
        kismet=kismet_references(p, script))


def _unit(value):
    import scene_metadata as sm
    return sm._unit_type(value)


def _template(p, i):
    template = p.effective(i, 'TemplatePrefab')
    return p.name(template) if isinstance(template, int) and template else ''


def base_census(p, script):
    """A base map's side (A-R1, A-R2): its landings, what it tags deleteme and FogPod, its dropship volumes and its
    own Kismet round the intro."""
    import scene_metadata as sm
    landings = sm.landing_metadata(p)
    listed_set = sm.level_list(p)
    level = p.by_name[LEVEL_PATH]
    listed = [i for i in p.children.get(level, []) if listed_set is None or i in listed_set]
    roles = landing_roles(p, landings)
    tagged = collections.defaultdict(list)
    for i in listed:
        tag = str(p.effective(i, 'Tag') or '')
        if tag.lower() in ('deleteme', 'fogpod'):
            tagged[tag].append(roles.get(i) or p.cls(i))
    dropship = []
    for i in listed:
        if p.cls(i) == 'XComBuildingVolume' and p.effective(i, 'IsDropShip'):
            box = sm.volume_bounds(p, i)
            dropship.append(dict(actor=short(p.paths[i - 1]), tag=str(p.effective(i, 'Tag')), part=roles.get(i),
                                 centre=box and centre_of(box), size=box and size_of(box)))
    return landings, dict(landings=[landing_summary(p, l) for l in landings],
                          tagged={k: dict(collections.Counter(v)) for k, v in sorted(tagged.items())},
                          dropshipVolumes=dropship, intro=intro_script(p, script, roles))


def groups_left(base_landings, level_landings, removed_tags):
    """The landings the game's pick (findings register F-96) chooses among once the level's script has removed the
    actors it removes by tag: their distinct soldier tags sorted as the game sorts them (text, case kept), the group
    at play count 0, and tags the map and the level share (their points merge into one group)."""
    removed = {t for t in removed_tags if t}
    left = [(l['group'], 'map') for l in base_landings if l['group'] is not None and l['group'] not in removed] + \
           [(l['group'], 'level') for l in level_landings if l['group'] is not None and l['group'] not in removed]
    keys = sorted({g for g, _ in left if g is not None})
    shared = sorted({g for g, w in left if w == 'map'} & {g for g, w in left if w == 'level'})
    return dict(groups=keys, count=len(keys), atPlayCount0=keys[0] if keys else None,
                fromLevel=sorted({g for g, w in left if w == 'level'}), shared=shared,
                removedFromMap=sorted({l['group'] for l in base_landings if l['group'] is not None and l['group'] in removed}))


def clear_of(talk_levels, plan, level_name, census_entry):
    """What a clear of the triggers takes from a level (A-R6): the trigger volumes that go (with the comments of the
    touch events they start), whether the reminder and the reinforcements volumes stay, the events switched off and
    the lines silenced, and the wave sets whose trigger only switched-off events fire (cut)."""
    import kismet_talk
    entry = plan.get(level_name)
    level = talk_levels.get(level_name)
    if not entry or level is None:
        return None
    off_paths = set(entry['events'])
    off = {e for e in level.events if level.path.get(e) in off_paths}
    on = {e for e, ev in level.events.items() if ev['enabled'] and e not in off}
    fired_on = set()
    for e in on:
        fired_on |= kismet_talk.walk(level, e)['fired']
    fired_off = set()
    for e in off:
        fired_off |= kismet_talk.walk(level, e)['fired']
    triggers = census_entry['triggerVolumes']
    gone = set(entry['volumes'])

    def stays(word):
        found = [t for t in triggers if any(word in str(x['comment'] or '') for x in t['touch'])]
        return None if not found else all(t['actor'] not in gone for t in found)
    cut = []
    for s in census_entry['waveSets']:
        for key in ('event', 'disable'):
            name = s.get(key)
            if name and name in fired_off and name not in fired_on:
                cut.append(dict(set=s['set'], what=key, event=name))
    return dict(volumesOut=[dict(actor=t['actor'], touch=[x['comment'] for x in t['touch']], size=t['size'])
                            for t in triggers if t['actor'] in gone],
                reminderStays=stays('Reminder'), reinforcementsStays=stays('Reinforcement'),
                eventsOff=len(entry['events']), voiceLines=entry['voiceLines'], linesLeft=entry['left'],
                sightOut=len(entry['sight']), cutWaveSets=cut, unread=entry['unread'])


def map_census(job):
    """One base map and the EXALT levels its records stream (and the levels of its commented records): (map, base
    record, {level: record}, {level: graph}). Run in a worker."""
    game, base, levels, intro_anchors = job
    import kismet_talk
    from package import Package
    import scene_metadata as sm
    out_levels, graphs = {}, {}
    try:
        p = Package(package(game, base))
        script = Script(p)
        base_landings, base_out = base_census(p, script)
        names = {s for line in records(game) if field(line, 'Name') == base for s in streams_of(line)}
        names |= {BOMB_DONOR} | {lv['level'] for lv in levels}
        talk_levels = {base: kismet_talk.read_level(p, base)}
        for name in sorted(names):
            path = package(game, name)
            if path and name not in talk_levels:
                talk_levels[name] = kismet_talk.read_level(Package(path), name)
        plan = kismet_talk.plan(talk_levels, own=base)
    except Exception as error:      # noqa: BLE001
        return base, dict(error=repr(error)), {}, {}
    anchors = intro_anchors.get(base, {})
    base_out['introPlaces'] = anchors
    for record in levels:
        name = record['level']
        path = package(game, name)
        if not path:
            out_levels[name] = dict(missing=True, record=record)
            continue
        try:
            q = Package(path)
            qs = Script(q)
            landings = sm.landing_metadata(q)
            entry = level_census(q, record['kind'], qs, landings)
            removed = [r['tag'] for r in entry['removesByTag']]
            entry['groupsLeft'] = groups_left(base_landings, landings, removed)
            entry['clear'] = clear_of(talk_levels, plan, name, entry)
            entry['mapWords'] = map_words(q, qs, [base, base.split('_', 1)[-1].replace('_EWI', '')])
            entry['marker'] and entry.update(markerToDropship=_marker_places(entry, base_out))
            entry['introPlaces'] = _intro_places(anchors, base_out, entry)
            graphs[name] = [dict(v) for v in graph_of(q, qs)]
            out_levels[name] = dict(record=record, **entry)
        except Exception as error:      # noqa: BLE001
            out_levels[name] = dict(error=repr(error), record=record)
    return base, base_out, out_levels, graphs


def _marker_places(entry, base_out):
    """How far the evac's floor marker stands from each dropship volume, the map's and the level's own."""
    out = []
    at = entry['marker']['location']
    for where, volumes in (('map', base_out['dropshipVolumes']), ('level', entry['dropshipVolumes'])):
        for v in volumes:
            if v.get('centre'):
                out.append(dict(where=where, volume=v['actor'], part=v.get('part'),
                                apart=round(math.hypot(v['centre'][0] - at[0], v['centre'][1] - at[1]), 1)))
    return sorted(out, key=lambda r: r['apart'])


def _intro_places(anchors, base_out, entry):
    """The intro's flight places for the map, each with how far it stands from the map's landings' and the level's
    own landings' frames and Skyrangers."""
    out = {}
    for intro, places in anchors.items():
        rows = []
        for place in places:
            at = place['location']
            near = []
            for where, landings in (('map', base_out['landings']), ('level', entry['ownLandings'])):
                for l in landings:
                    for part, xy in (('frame', l['frame'] and l['frame']['location']),
                                     ('skyranger', l['skyranger'] and l['skyranger']['mesh'])):
                        if xy:
                            near.append(dict(where=where, group=l['group'], part=part,
                                             apart=round(math.hypot(xy[0] - at[0], xy[1] - at[1]), 1)))
            rows.append(dict(group=place['group'], location=rounded(at), yaw=place['rotation'][1],
                             nearest=sorted(near, key=lambda r: r['apart'])[:3]))
        out[intro] = rows
    return out


def exalt_census(game, label=None, jobs=4, progress=lambda text: None):
    import kismet_links
    found = exalt_records(maps_text(game))
    by_map = collections.OrderedDict()
    for record in found:
        if record['level'] and not any(r['level'] == record['level'] for r in by_map.get(record['map'], [])):
            by_map.setdefault(record['map'], []).append(record)
    anchors = collections.defaultdict(dict)
    for intro in sorted({r['intro'] for r in found if r['intro']}):
        path = package(game, intro)
        if path:
            for name, places in kismet_links.intro_anchors(str(path)).items():
                anchors[name][intro] = [dict(group=x['group'], location=x['location'], rotation=x['rotation']) for x in places]
    jobs_list = [(game, base, levels, {base: anchors.get(base, {})}) for base, levels in by_map.items()]
    bases, levels, graphs = {}, {}, {}
    with multiprocessing.get_context('spawn').Pool(max(1, jobs)) as pool:
        for base, base_out, out_levels, level_graphs in pool.imap_unordered(map_census, jobs_list):
            bases[base] = base_out
            levels.update(out_levels)
            graphs.update(level_graphs)
            progress('%s: %s' % (base, ', '.join(sorted(out_levels))))
    for name, entry in levels.items():
        entry.setdefault('base', next((r['map'] for r in found if r['level'] == name), None))
    comparison = {}
    for kind in EXALT.values():
        mine = {n: tuple(collections.Counter(g) for g in graphs[n]) for n in graphs if levels[n]['record']['kind'] == kind}
        comparison[kind] = graph_differences(mine)
    return dict(tool='tools/upk/audit_missions.py --exalt', game=label or 'the install named on the command line',
                records=found, summary=summary(levels, bases, comparison), bases=dict(sorted(bases.items())),
                levels=dict(sorted(levels.items())), graphs=comparison)


def summary(levels, bases, comparison):
    """The census in a few numbers per kind and per level (the plan's section 3.2 table and A-R1 to A-R6)."""
    rows = {}
    for name, e in sorted(levels.items()):
        if 'error' in e or e.get('missing'):
            rows[name] = dict(problem=e.get('error') or 'not in the install')
            continue
        arrays = e['arrays']
        clear = e.get('clear') or {}
        rows[name] = dict(
            kind=e['record']['kind'], map=e['record']['map'], live=e['record']['live'], intro=e['record']['intro'],
            holdAreas=len(e['captureVolumes']), arrays=len(arrays),
            arrayEvents='own' if len({a['events']['hacked'] for a in arrays}) == len(arrays) > 1 else 'shared',
            operativePoints=len(e['operativePoints']), waveSets=len(e['waveSets']),
            dropIns=e['dropIns'], pods=e['pods'], triggerVolumes=len(e['triggerVolumes']),
            triggersHoldingMarker=sum(t['holdsMarker'] for t in e['triggerVolumes']),
            marker=bool(e['marker']), pointsInSpace=len(e['pointsInSpace']), rebuildVolumes=e['rebuildVolumes'],
            ownLanding=[l['group'] for l in e['ownLandings'] if l['parts']],
            ownSkyranger=bool(e['skyrangerActors']) or any(l['skyranger'] for l in e['ownLandings']),
            mapLandings=[l['group'] for l in bases.get(e['record']['map'], {}).get('landings', []) if l['parts']],
            removesTags=sorted({str(r['tag']) for r in e['removesByTag']}),
            groupsLeft=e['groupsLeft']['groups'], playsAtPlayCount0=e['groupsLeft']['atPlayCount0'],
            clearTakesVolumes=[v['actor'] for v in clear.get('volumesOut', [])],
            reminderStays=clear.get('reminderStays'), clearCutsWaveSets=[c['event'] for c in clear.get('cutWaveSets', [])],
            nearestDestinationTiles=[a.get('nearestTiles') for a in arrays] if e['record']['kind'] == 'CovertOpsExtraction' else None,
            graphSameAsTemplate=comparison.get(e['record']['kind'], {}).get('levels', {}).get(name, {}).get('same'))
    return rows


def intro_map(job):
    """One base map's own Kismet round the intro (--intro): (map, dict(landings: [dict(group, skyranger)], intro))."""
    game, name = job
    from package import Package
    import scene_metadata as sm
    try:
        p = Package(package(game, name))
        landings = [l for l in sm.landing_metadata(p) if l['actors']]
        intro = intro_script(p, Script(p), landing_roles(p, landings))
    except Exception as error:      # noqa: BLE001
        return name, dict(error=repr(error))
    return name, dict(landings=[dict(group=l['group'], skyranger=bool(l['skyranger'])) for l in landings], intro=intro)


def intro_summary(found):
    """--intro's tally: per map, what its intro events hide, show and destroy, as parts of a landing or a Skyranger
    (by group) or other actors; and counts over the maps."""
    rows, counts = {}, collections.Counter()
    for name, entry in sorted(found.items()):
        if 'error' in entry or not entry['landings']:
            continue
        acts = collections.defaultdict(set)
        for event, listeners in entry['intro'].items():
            for listener in listeners:
                for act in listener['acts']:
                    for target in act['targets']:
                        kind = 'skyranger' if target.startswith('skyranger') else 'landing' if target.startswith('landing') else 'other'
                        # a part named by its group alone: 'landing Group1', 'skyranger of Group0' (its prefab or a piece)
                        acts['%s %s' % (event, act['way'] if act['opClass'] == 'SeqAct_ToggleHidden' else act['opClass'])].add(
                            kind if kind == 'other' else ' '.join(target.split()[:-1]))
        rows[name] = dict(landings=len(entry['landings']), acts={k: sorted(v) for k, v in sorted(acts.items())})
        counts['maps with a landing'] += 1
        counts['maps whose intro events act on something'] += bool(acts)
        counts['maps whose intro hides a Skyranger'] += any('skyranger' in t for k, v in acts.items() if 'hide' in k for t in v)
        counts['maps whose intro destroys something'] += any('Destroy' in k or 'Remove' in k for k in acts)
        counts['maps with several landings'] += len(entry['landings']) > 1
        counts['maps with several landings whose intro shows by group'] += len(entry['landings']) > 1 and any(
            k.startswith('CIN_IntroFinished') and k[17:18].isdigit() for k in acts)
    return dict(counts=dict(counts), maps=rows)


def intro_census(game, label=None, jobs=4, progress=lambda text: None):
    """--intro (the Skyranger place plan's Part A read 1, shared with the EXALT plan's A-R2): every base map the
    install's records play, its landings and what its own Kismet's intro events do to them."""
    names = sorted({field(line, 'Name') for line in records(game)} - {None})
    found = {}
    with multiprocessing.get_context('spawn').Pool(max(1, jobs)) as pool:
        for name, entry in pool.imap_unordered(intro_map, [(game, n) for n in names if package(game, n)]):
            found[name] = entry
            progress(name)
    return dict(tool='tools/upk/audit_missions.py --intro', game=label or 'the install named on the command line',
                summary=intro_summary(found), maps=dict(sorted(found.items())))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('game', help='the game install (the folder with XEW in it)')
    parser.add_argument('out', help='the JSON file to write')
    parser.add_argument('--exalt', action='store_true', help='the EXALT missions census (see the docstring)')
    parser.add_argument('--intro', action='store_true', help="every base map's own Kismet round the intro")
    parser.add_argument('--label', help='how the JSON names the install (no folder of this computer)')
    parser.add_argument('--jobs', type=int, default=4)
    args = parser.parse_args(argv)
    if args.exalt or args.intro:
        run = exalt_census if args.exalt else intro_census
        result = run(args.game, args.label, args.jobs, progress=lambda text: print(text, flush=True))
        Path(args.out).write_text(json.dumps(result, indent=1) + '\n', encoding='utf-8', newline='\n')
        print('%s -> %s' % (', '.join('%d %s' % (len(result[k]), k) for k in ('levels', 'bases', 'maps') if k in result),
                            args.out))
        return
    result = census(args.game, progress=lambda text: print(text, flush=True))
    Path(args.out).write_text(json.dumps(result, indent=1) + '\n', encoding='utf-8', newline='\n')
    print('%d streams, %d base maps -> %s' % (len(result['streams']), len(result['bases']), args.out))


if __name__ == '__main__':
    main()
