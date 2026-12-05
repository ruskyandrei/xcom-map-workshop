"""What of a map's script only speaks (the fixes batch plan, Part C; findings register F-245): the one reader of the
talk rule, for the export's counts (export 51), the Build's records (an added kind of mission leaves out a level of its
template that holds nothing but talk: talk_only_level) and the Build's clear of the triggers (the map's own level,
tools/bake/native_copy.py clear_level, and the levels of the missions the variant keeps, tools/bake/stream_copy.py).

The rule, one for the map's own level and for a streamed one. A sequence event is followed through everything it can
set going: its outputs; a delay, a compare, a switch, a gate's way in; a sub-sequence's entries and, from its finish,
the sub-sequence's outputs; the remote events it fires, to their listeners in the same level; and every op that reads
a variable it writes (a flag a later line checks), that op's outputs followed too. An event is *clean* when all of
that is narration, the camera's look at what is spoken of and the record of having spoken (TALK), or flow (FLOW and
WRITERS), and every remote event it fires that a listener in another level loaded with it hears is heard only by clean
listeners: worked out over every level at once, from the events that fire nothing across, so a loop between levels
stays unclean. A remote event that a wave system's set starts or stops by (its EventName, its DisableEvent) is no
talk, though nothing listens to it: the wave system watches the firing action itself (XComWaveSystem's set event
links), so a chain that fires one does more than speak (F-330: a covert extraction's arrays call their reinforcements
so). A clean event that reaches talk is *talk-only*; one that reaches nothing leads nowhere.

1. A talk-only event whose own chain reaches a narration (directly, not only through a variable it writes) is switched
   off (bEnabled false, as a taken trigger volume's events are: F-159, which holds across a save, EXP-94).
2. A sight point goes when every listener of the remote events it fires, in any level loaded with it, is clean, and
   whatever of the level's script names it is talk or clean. Its own narration goes with it.
3. A trigger volume of a streamed level goes when it is no water volume and every event it starts is clean; its events
   are switched off with it. (The map's own trigger volumes all go by their class, as the clear has taken them since
   F-159.)
4. Everything else is left whole. A narration inside a chain that does more stays: a script that waits for a line to
   end would stop there with it silenced.

What a variable written over is read by is followed as it is written, every variable an op that writes links taken as
written (a Set's value too) and a named variable as every variable of its name: more is reached than is, never less,
so an event is called talk-only only when it is. A level whose script can't be read whole is left whole, and so is
every level loaded with it (`unread`).

The levels loaded with a map are its own and every level any of its records streams (the intros and cinematics, the
patch levels, the missions' levels) and the bomb's donor stream: one world for the map, in which a listener of any
level counts, which hears more than any one record streams, never less.
"""
import struct

import scene_metadata

LEVEL = 'TheWorld.PersistentLevel'
NARRATION = 'SeqAct_ActivateNarrative'
# what a talk-only chain may do: narration, the camera's look at what is spoken of and its end, and the record of having
# spoken (SaveLoadData keeps the script's flags in a save)
TALK = frozenset({NARRATION, 'SeqAct_XComCameraLookAt', 'SeqAct_StopCameraLookAt', 'SeqAct_SaveLoadData'})
# flow that changes nothing outside the chain: it is followed through
FLOW = frozenset({
    'SeqAct_Delay', 'SeqAct_Gate', 'SeqAct_Switch', 'SeqAct_Log', 'SeqAct_DebugOutput', 'SeqAct_ActivateRemoteEvent',
    'SeqAct_FinishSequence', 'SeqAct_EndSubSequence', 'SeqCond_CompareBool', 'SeqCond_CompareInt', 'SeqCond_CompareFloat',
    'SeqCond_CompareObject', 'SeqCond_SwitchString', 'SeqCond_SwitchObject', 'SeqCond_IsInCombat',
    'SeqEvent_SequenceActivated', 'SeqEvent_BeginSubSequence', 'Sequence', 'PrefabSequence'})
# flow that writes the variables it links: followed through, and every op that reads them followed too
WRITERS = frozenset({
    'SeqAct_SetBool', 'SeqAct_SetInt', 'SeqAct_SetFloat', 'SeqAct_SetString', 'SeqAct_SetObject', 'SeqAct_AddInt',
    'SeqAct_SubtractInt', 'SeqAct_AddFloat', 'SeqAct_SubtractFloat', 'SeqAct_ConvertToString', 'SeqAct_AccessObjectList',
    'SeqAct_ModifyObjectList', 'SeqAct_RandomSwitch', 'SeqAct_Timer', 'SeqCond_Increment'})
# flow with a state of its own, which a way in other than the first changes for every chain through it (a gate opened
# or closed, a delay stopped): taken as doing more than speak
STATEFUL = frozenset({'SeqAct_Gate', 'SeqAct_Delay', 'SeqAct_Switch', 'SeqAct_RandomSwitch', 'SeqAct_Timer'})
SUBSEQUENCES = frozenset({'Sequence', 'PrefabSequence'})
FIRE = 'SeqAct_ActivateRemoteEvent'
REMOTE = 'SeqEvent_RemoteEvent'
SIGHT = 'XComSquadVisiblePoint'
WAVES = 'XComWaveSystem'
VOLUME = 'TriggerVolume'
SIGHT_EVENTS = ('nmRemoteEventToTrigger', 'nmRemoteEventToTriggerOnNarrativeComplete')
# what of the script may name a sight point that goes: talk, and its own end once it has spoken (AlienBase01 destroys
# each of its eight after its line)
AT_POINT = TALK | {'SeqAct_Destroy'}
# the actors a level that holds nothing but talk may list (talk_only_level)
QUIET_ACTORS = frozenset({'WorldInfo', 'Brush', 'PointInSpace', 'Note', SIGHT, VOLUME})
# what a chain reaches that is neither talk nor flow, when it writes a variable a sub-sequence shares
SHARED = 'a variable a sub-sequence shares'


def _short(path):
    return str(path).rsplit('.', 1)[-1]


def _name(value):
    """A NameProperty's value, '' for none."""
    return '' if value in (None, 'None') else str(value)


class Level:
    """A level's script and actors as the talk rule reads them (read_level). ops {export: (class, [(target, way in)],
    [variable], outer)}; events {export: {enabled, originator, name}} (name: a remote event's); listens {name:
    [event]}; fires {op: name}; entries {sub-sequence: [its entry events]}; variables {variable: group}; readers
    {group: {op}}; shared {group} (a sub-sequence's own variables); listed (the level's actors, or None where the list
    can't be read); classes {class: count} of the listed actors; sight {export: {fires: [name], speaks}}; volumes
    {export: {water, events: [event]}}; named {actor: [sequence object]} (kismet_walk's); short {export: its name's last
    part}, path {sequence object: its path under the persistent level}; waves {the names its wave systems' sets start
    and stop by}; unread [(name, why)]."""

    def __init__(self, name):
        self.name = name
        self.ops, self.events, self.listens, self.fires, self.entries = {}, {}, {}, {}, {}
        self.variables, self.readers, self.shared = {}, {}, set()
        self.listed, self.classes, self.sight, self.volumes, self.named = None, {}, {}, {}, {}
        self.short, self.path, self.unread = {}, {}, []
        self.waves = set()


def read_level(p, name=None):
    """The talk rule's reading of package `p`'s persistent level (a Level), named `name` (the package's stem)."""
    level = Level(name or p.path.stem)
    persistent = p.by_name.get(LEVEL)
    keys = {}
    for i in range(1, len(p.exports) + 1):
        cls = p.cls(i)
        if not (cls.startswith('Seq') or cls in SUBSEQUENCES) or p.exports[i - 1]['outer'] <= 0:
            continue
        try:
            props = p.properties(i)[0]
            outs, links = [], []
            item = props.get(('OutputLinks', 0))
            if item and item['kind'] == 'ArrayProperty':
                for row in p.structs(item['value']):
                    found = row.get(('Links', 0))
                    for link in p.structs(found['value']) if found else []:
                        op = link.get(('LinkedOp', 0), {}).get('value')
                        if isinstance(op, int) and op > 0:
                            outs.append((op, link.get(('InputLinkIdx', 0), {}).get('value') or 0))
            item = props.get(('VariableLinks', 0))
            if item and item['kind'] == 'ArrayProperty':
                for row in p.structs(item['value']):
                    linked = row.get(('LinkedVariables', 0), {}).get('value')
                    links += [v for v in (p.refs(linked) if linked else []) if v > 0]
        except Exception as error:      # noqa: BLE001  (any refusal of the walk: the level is left whole)
            level.unread.append((p.name(i), str(error)))
            continue
        level.short[i] = _short(p.name(i))
        # (a sequence object's short name may be another's in another sub-sequence: an event is named by its path)
        level.path[i] = p.name(i)[len(LEVEL) + 1:] if p.name(i).startswith(LEVEL + '.') else p.name(i)
        outer = p.exports[i - 1]['outer']
        if cls.startswith('SeqVar'):
            # a variable's group: its own, or one with every variable of its name (a named variable finds them by it)
            key = _name(props.get(('FindVarName' if cls == 'SeqVar_Named' else 'VarName', 0), {}).get('value'))
            keys[i] = ('name', key) if key else ('export', i)
            if cls == 'SeqVar_External':
                level.shared.add(keys[i])
            continue
        level.ops[i] = (cls, outs, links, outer)
        if cls.startswith('SeqEvent'):
            origin = props.get(('Originator', 0), {}).get('value')
            enabled = props.get(('bEnabled', 0))
            level.events[i] = dict(enabled=enabled is None or bool(enabled['value']),
                                   originator=origin if isinstance(origin, int) and origin > 0 else None,
                                   name=_name(props.get(('EventName', 0), {}).get('value')) if cls == REMOTE else '')
            if cls == REMOTE and level.events[i]['name']:
                level.listens.setdefault(level.events[i]['name'], []).append(i)
            if cls == 'SeqEvent_SequenceActivated' and outer > 0:
                level.entries.setdefault(outer, []).append(i)
        elif cls == FIRE:
            fired = _name(props.get(('EventName', 0), {}).get('value'))
            if fired:
                level.fires[i] = fired
    level.variables = keys
    for i, (cls, _, links, _) in level.ops.items():
        for v in links:
            group = keys.get(v, ('export', v))
            level.readers.setdefault(group, set()).add(i)
            if cls in SUBSEQUENCES:
                level.shared.add(group)
    level.listed = scene_metadata.level_list(p)
    if persistent is not None:
        for i in p.children.get(persistent, []):
            if level.listed is not None and i not in level.listed:
                continue
            cls = p.cls(i)
            level.classes[cls] = level.classes.get(cls, 0) + 1
            try:
                if cls == SIGHT:
                    level.sight[i] = dict(fires=[n for n in (_name(p.own(i, k)) for k in SIGHT_EVENTS) if n],
                                          speaks=bool(p.own(i, 'Narrative')))
                elif cls == VOLUME:
                    level.volumes[i] = dict(water=bool(p.own(i, 'bWaterVolume', False)), events=[])
                elif cls == WAVES:
                    for row in p.structs(p.own(i, 'm_arrAlienSets')):
                        for key in ('EventName', 'DisableEvent'):
                            found = _name(row.get((key, 0), {}).get('value'))
                            if found:
                                level.waves.add(found)
            except Exception as error:      # noqa: BLE001
                level.unread.append((p.name(i), str(error)))
            level.short[i] = _short(p.name(i))
    for e, event in level.events.items():
        if event['originator'] in level.volumes:
            level.volumes[event['originator']]['events'].append(e)
    named, _, _, unread = scene_metadata.kismet_walk(p)
    level.unread += [u for u in unread if u not in level.unread]
    for i, refs in named.items():
        for actor, _ in refs:
            if actor in level.sight:
                level.named.setdefault(actor, []).append(i)
    return level


def walk(level, root):
    """What event `root` of `level` sets going (the module's rule): {effects: the classes it reaches that are neither
    talk nor flow, talks: whether it reaches talk, narrations: the narrations its own chain reaches (not only through a
    variable it writes), fired: the remote events it fires}."""
    best = {root: True}
    queue = [(root, True)]
    effects, narrations, fired, talks = set(), set(), set(), False
    while queue:
        i, direct = queue.pop()
        found = level.ops.get(i)
        if found is None:
            continue
        cls, outs, links, outer = found
        nexts = list(outs)
        if i != root:
            if cls in TALK:
                talks = True
                if cls == NARRATION and direct:
                    narrations.add(i)
            elif not (cls in FLOW or cls in WRITERS or cls.startswith('SeqEvent')):
                effects.add(cls)
        if cls == FIRE and i in level.fires:
            fired.add(level.fires[i])
            nexts += [(e, 0) for e in level.listens.get(level.fires[i], [])]
        if cls in SUBSEQUENCES:
            nexts += [(e, 0) for e in level.entries.get(i, [])]
        if cls == 'SeqAct_FinishSequence' and outer in level.ops:
            nexts += level.ops[outer][1]
        influenced = []
        # (an event writes what it links: the unit that touched, the one seen)
        if cls in WRITERS or (i == root and links):
            for v in links:
                group = level.variables.get(v, ('export', v))
                if group in level.shared:
                    effects.add(SHARED)
                influenced += [r for r in level.readers.get(group, ())
                               if r != i and not level.ops[r][0].startswith('SeqEvent')]
        for j, way in nexts:
            if way and level.ops.get(j, ('',))[0] in STATEFUL:
                effects.add('%s (way in %d)' % (level.ops[j][0], way))
            if not best.get(j, False) and (j not in best or direct):
                best[j] = direct
                queue.append((j, direct))
        for j in influenced:
            if j not in best:
                best[j] = False
                queue.append((j, False))
    return dict(effects=effects, talks=talks, narrations=narrations, fired=fired)


def plan(levels, own=None):
    """The talk rule over `levels` ({name: Level}, every level loaded with the map), `own` the map's own level's name
    (its trigger volumes all go by their class, so its plan names none and switches off none of their events):
    {name: {events (the events to switch off, by their path under the persistent level: Main_Sequence.<...>), sight
    (the sight points that go), keepSight (those that stay: something they start does more than speak), volumes (a
    streamed level's trigger volumes that go),
    voiceLines (the narrations silenced, the sight points' own not counted), left (the narrations that stay, in chains
    that do more), talkOnly (talk_only_level), unread}}. Every list is sorted."""
    unread = sorted({'%s: %s' % (name, _short(u[0])) for name, level in levels.items() for u in level.unread})
    reach = {(name, e): walk(level, e) for name, level in levels.items()
             for e, event in level.events.items() if event['enabled'] and not unread}
    # the names a wave system of any level starts or stops a set by: firing one does more than speak (F-330)
    waves = {n for level in levels.values() for n in level.waves}

    def heard(name, fired):
        """The enabled listeners in levels other than `name` of the remote event `fired`."""
        return [(other, e) for other, level in levels.items() if other != name
                for e in level.listens.get(fired, []) if level.events[e]['enabled']]
    clean, grew = set(), True
    while grew:
        grew = False
        for key, r in reach.items():
            if key in clean or r['effects'] or r['fired'] & waves:
                continue
            if all(k in clean for f in r['fired'] for k in heard(key[0], f)):
                clean.add(key)
                grew = True
    talking = {}

    def talk_only(key, path=()):
        if key in talking:
            return talking[key]
        if key not in clean or key in path:
            return False
        r = reach[key]
        found = r['talks'] or any(talk_only(k, path + (key,)) for f in r['fired'] for k in heard(key[0], f))
        if not path:
            talking[key] = found
        return found
    out = {}
    for name, level in levels.items():
        if unread:
            out[name] = dict(events=[], sight=[], keepSight=sorted(level.short[s] for s, v in level.sight.items() if v['fires']),
                             volumes=[], voiceLines=0, left=0, talkOnly=False, unread=unread)
            continue
        events = {e for e in level.events if level.events[e]['enabled']}

        def listeners_clean(names):
            for fired in names:
                for other, lv in levels.items():
                    for e in lv.listens.get(fired, []):
                        if lv.events[e]['enabled'] and (other, e) not in clean:
                            return False
            return True

        def users_clean(actor):
            for i in level.named.get(actor, []):
                cls = level.ops[i][0] if i in level.ops else ''
                if i in level.events:
                    if level.events[i]['enabled'] and (name, i) not in clean:
                        return False
                elif cls and cls not in AT_POINT:
                    return False
                elif not cls:
                    # a variable holding it: every op that reads it is talk, or destroys it once it has spoken
                    group = level.variables.get(i, ('export', i))
                    if any(level.ops[r][0] not in AT_POINT for r in level.readers.get(group, ())):
                        return False
            return True

        def leads_to_talk(names):
            return any(talk_only((other, e)) for fired in names for other, lv in levels.items()
                       for e in lv.listens.get(fired, []) if lv.events[e]['enabled'])
        # a sight point that starts nothing but talk; in a streamed level only one that speaks or leads to talk goes
        # (the map's own all go but those, as the clear took them all by their class before)
        clean_sight = {s for s, v in level.sight.items() if listeners_clean(v['fires']) and users_clean(s)}
        sight = {s for s in clean_sight if name == own or level.sight[s]['speaks'] or leads_to_talk(level.sight[s]['fires'])}
        volumes = set()
        if name != own:
            volumes = {v for v, rec in level.volumes.items()
                       if not rec['water'] and any(level.events[e]['enabled'] for e in rec['events'])
                       and all((name, e) in clean for e in rec['events'] if level.events[e]['enabled'])
                       and any(talk_only((name, e)) for e in rec['events'] if level.events[e]['enabled'])}
        off = {e for e in events if talk_only((name, e)) and reach[(name, e)]['narrations']
               and not (name == own and level.events[e]['originator'] in level.volumes)}
        off |= {e for v in volumes for e in level.volumes[v]['events'] if level.events[e]['enabled']}
        stays = events - off - ({e for e in events if level.events[e]['originator'] in level.volumes} if name == own else set())
        silenced = {n for e in off for n in reach[(name, e)]['narrations']}
        kept = {n for e in stays for n in reach[(name, e)]['narrations']}
        quiet = level.listed is not None and set(level.classes) <= QUIET_ACTORS and not any(
            rec['water'] for rec in level.volumes.values())
        out[name] = dict(events=sorted(level.path[e] for e in off), sight=sorted(level.short[s] for s in sight),
                         keepSight=sorted(level.short[s] for s in set(level.sight) - sight),
                         volumes=sorted(level.short[v] for v in volumes), voiceLines=len(silenced - kept),
                         left=len(kept), talkOnly=bool(quiet and all((name, e) in clean for e in events)
                                                       and clean_sight == set(level.sight)),
                         unread=[])
    return out


def talk_only_level(level_plan):
    """Whether a level holds nothing but talk (the fixes batch plan, C1): it lists only its WorldInfo, brushes, points,
    notes, sight points and trigger volumes (none a water volume), every event of its script is clean (it leads to
    talk or nowhere) and every sight point would go. EWI_ExaltHQAssault_Stream (the EXALT raid's voice lines) and
    TempleShip_Stream (empty) are the two of the game's 47 missions' levels."""
    return bool(level_plan and level_plan.get('talkOnly'))


def counts(level_plan):
    """A level's plan as the export counts it (export 51): {events, voiceLines, sight, volumes, left}."""
    return dict(events=len(level_plan['events']), voiceLines=level_plan['voiceLines'], sight=len(level_plan['sight']),
                volumes=len(level_plan['volumes']), left=level_plan['left'])


def clears(level_plan):
    """Whether the clear of the triggers changes anything in a streamed level by the rule (a copy of it is made)."""
    return bool(level_plan and (level_plan['events'] or level_plan['sight'] or level_plan['volumes']))


def read_world(own_path, streams, opened=None):
    """The talk rule over a map and the levels loaded with it: (plan's result, the level names it read, [the streams
    it found no package of]). `own_path`: the map's package; `streams`: {name: path or None}; `opened`: {name: an open
    Package} to read in place of opening one again (the export's). A package that can't be opened or read stops it:
    ValueError."""
    from package import Package
    opened = dict(opened or {})
    own = own_path.stem
    levels, missing = {}, []
    for name, path in [(own, own_path)] + sorted(streams.items()):
        if name in levels:
            continue
        p = opened.get(name)
        if p is None:
            if path is None or not path.is_file():
                missing.append(name)
                continue
            try:
                p = Package(path)
            except (OSError, struct.error, IndexError) as error:
                raise ValueError('%s could not be read: %s' % (name, error)) from None
        levels[name] = read_level(p, name)
    return plan(levels, own=own), sorted(levels), missing
