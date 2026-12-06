"""A variant's own dropship intro (F-45): a copy of its base map's intro stream in which the base map's name is the
variant's.

The landing intro's Kismet is in a streamed package, CIN_DropshipIntros (or CIN_FastropeIntros), not in the map.
XGBattle fires its SeqEvent_OnTacticalIntro with the map's name, and Switch String nodes pick the landing by that
exact name: for URB_Bar, the dropship goes to URB_Bar's landing. A map under a new name falls through every switch
and no landing plays. The patch's XComMapEdIntro used to rename the base map's case in the running game; a Build with
no patch needs the rename in the data instead.

The alien bases' entrance, CIN_TP05A_EnteringAlienBase, works the same way (F-76): its one switch ("Which alien base
map are we in?") picks AlienBase01's or AlienBase02's place, and a variant's name, matching neither, left cinematic
mode on with no cutscene, so the battle never started. (The exe doesn't name that stream; the copy's name keeps it
at the start all the same.)

So this copies the intro package under a new name, with every Switch String entry (`StringArray`) that names the base
map naming the variant. The variant's map record streams the copy in place of the original. The copy's name keeps
the original's as its start (CIN_DropshipIntros_<variant>): the exe recognises the intro streams by that substring
(three places, read from the exe copy on 7 November).

A project that moves the map's own landing (private/plans/done/clear-map-plan.md, section 4; F-97) also moves the
intro's flight: the dropship flies to a fixed place for each map and group, a Set Location's saved LocationValue and
RotationValue (picked by the map's switch, then on a map of several landings by a Compare Int of GroupNumber). Each
such action of the base map is moved by its landing's rigid move (`moves`: the landing's frame from its old place and
yaw to its new ones; the group a map with one landing has no Compare Int for is landing 0's). An action not found is
reported, never an error.

A base map's entry whose Set Location saves no place (F-106: `URB_StreetHurricane_Terror`'s, the one such entry in
LWR's CIN_DropshipIntros) puts the rig at (0, 0, 0), so the dropship lands in the middle of the map and stays there.
Given the map (`--map`), the copy gives such an action its landing's grounded Skyranger's place and yaw, where the
intro places of the other maps stand (F-97: the median distance from them is under two units, the yaw the same).
A landing the project moves then moves that place with it, as any other.

A place that stands off its landing's grounded Skyranger is not moved as it is (F-287). The flight's places are
hand-set at the maps' grounded Skyrangers, some 1,000 units past the grid's edge (F-97), but not all: LSmallScout_River's
first stands beside the squad, 830 from its Skyranger and 127 past the edge, and its third at its first landing's
Skyranger, 7,700 from its own. Moved with a landing to another side of a map of another size, such a place put the
landed ship over the map's tiles or far inside it (and Long War flies group 0's flight whichever landing the squad
takes). So, given the map (`--map`), a moved landing's place that is more than APART from its grounded Skyranger
moves from the Skyranger's place and yaw instead, as an entry that saves none does; one beside it moves as before.

A project's Skyranger place (the Skyranger place plan, S6: `place`, given only for the dropship intro and only where
the project sets the place by hand) is written into every flight place of the base map, every group's, its yaw with
the saved pitch and roll; F-106's fill and F-287's rule are not needed on that path. Under LWR the ship lands there
whichever zone the squad uses; under plain EW every group's flight does. The flight a place plays (`flight`, S9: one of
the game's eight, CIN_PlayDS_01 to _08) is the name of the remote event the Set Location fires next, written for every
place of the map (same-size writes: every name is in the package). The intro's own end names the copy (name_levels).

A map pack carries one copy of each intro for all its maps (`pack_copy`, written by Export map pack; EXP-87, F-142):
the game's intro with, in each Switch String that has a case for a map's base map, one more case right after it, the
map's own name, whose output link is the base case's (the same actions). The base map's own case stays. Maps of one
base share its flight places, so each map's moved, filled or placed places (its build's report names the actions;
their values are read from the build's own copy) and its flights (the remote events its places fire) go into the
pack's copy; a map whose places or flights differ from another's there gets a branch of its own (clones of its case's
Set Locations and remote events, intro_chain.own_branch), and where the maps' ends differ (one unloads the intro,
another keeps its ship) a switch on the map's name picks each one's (intro_chain.write_ends). The pack's copy's end
names the pack's copy.

The Skyranger place plan's stage 2 (`chain`, `end`: tools/bake/intro_chain.py): a chain of new Kismet nodes in front of
the variant's case picks the flight by where Long War's evac volume stands (F-356), each zone's own place and flight,
the case's own place (the Skyranger's) where no zone holds it; and with the Skyranger kept, a Set Location at the
intro's end puts the ship that landed at a zone at the Skyranger place. A pack's copy writes each map's chain behind its own
case, read from its build's own copy (intro_chain.copy_chain, copy_end).

  python -B tools/bake/intro_copy.py <intro.upk> <copy.upk> <base map> <variant> [--report report.json]
                                     [--landing-moves moves.json] [--map <map.upk>] [--place=x,y,z,yaw]
                                     [--first-place=x,y,z,yaw] [--flight 01..08] [--keep-ship] [--no-level-names]
                                     [--chain chain.json [--end=x,y,z,yaw]]
"""
import argparse
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'upk'))
sys.path.insert(0, str(HERE.parent / 'viewer'))
sys.path.insert(0, str(HERE))
import lighting_records as lighting  # noqa: E402
import native_copy  # noqa: E402
import package_grow  # noqa: E402
import props as legacy_props  # noqa: E402


def read_fstring(b, at):
    """(text, offset after) of the FString at `at`: a length with its terminator, ANSI when positive, UTF-16 when
    negative."""
    n = struct.unpack_from('<i', b, at)[0]
    if n >= 0:
        return bytes(b[at + 4:at + 4 + max(n - 1, 0)]).decode('latin-1'), at + 4 + n
    return bytes(b[at + 4:at + 4 - 2 * n - 2]).decode('utf-16-le'), at + 4 - 2 * n


def fstring(text):
    try:
        raw = text.encode('ascii')
        return struct.pack('<i', len(raw) + 1) + raw + b'\0'
    except UnicodeEncodeError:
        raw = text.encode('utf-16-le')
        return struct.pack('<i', -(len(raw) // 2 + 1)) + raw + b'\0\0'


def switches(p, data_of=None):
    """For each Switch String: (export, its data, the StringArray value's offset and size, its entries). An entry is
    a struct whose one tagged property is the string (`StringName`): (its bytes as saved, its text)."""
    w = native_copy.Walker(p)
    out = []
    for i in range(1, len(p.exports) + 1):
        if p.cls(i) != 'SeqCond_SwitchString':
            continue
        e = p.exports[i - 1]
        data = bytearray(data_of(i) if data_of else p.data[e['off']:e['off'] + e['size']])
        start = legacy_props.props_start(p.data, e, p.names) - e['off']
        for prop, kind, _, at, size in w.walk(bytes(data), start, len(data)):
            if prop == 'StringArray[0]' and kind == 'ArrayProperty':
                count, entries, o = struct.unpack_from('<i', data, at)[0], [], at + 4
                for _ in range(count):
                    gen, text = w.walk(bytes(data), o, at + size), None
                    try:
                        while True:
                            name, k, _, v, _ = next(gen)
                            if name == 'StringName[0]' and k == 'StrProperty':
                                text = read_fstring(data, v)[0]
                    except StopIteration as done:
                        entries.append((bytes(data[o:done.value]), text))
                        o = done.value
                out.append((i, data, at, size, entries))
                break
    return out


def same_map(text, base):
    """Whether a switch's string names the map `base`, whatever its case: CIN_DropshipIntros names the package's
    (CsmallScout_Farm), a project the record's (CSmallScout_Farm), T-17."""
    return text is not None and text.casefold() == base.casefold()


def renamed_entry(w, raw, base, variant):
    """An entry's bytes with its string `base` (whatever its case) made `variant` (the tag's size follows)."""
    raw = bytearray(raw)
    for name, kind, _, v, size in list(w.walk(bytes(raw), 0, len(raw))):
        if name == 'StringName[0]' and kind == 'StrProperty' and same_map(read_fstring(raw, v)[0], base):
            new = fstring(variant)
            struct.pack_into('<i', raw, v - 8, len(new))
            raw[v:v + size] = new
            break
    return bytes(raw)


def anchors(p, base):
    """The base map's flight places in the intro: [dict(group (None for a map with one landing, else 0, 1 or 2),
    action (its export), location, rotation)], as tools/upk/kismet_links.py intro_anchors reads them (F-97)."""
    import kismet_links
    found = kismet_links.intro_anchors(p.path)
    by_op = {name.split('.')[-1]: i for name, i in p.by_name.items() if '.Main_Sequence.' in name}
    out = []
    for case, places in found.items():
        if not same_map(case, base):
            continue
        for a in places:
            i = by_op.get(a['action'])
            if i:
                out.append(dict(a, action=i))
    return out


# A flight place this far from its landing's grounded Skyranger is no place beside it (F-287): half the Skyranger's
# width (VEH_Skyranger_Grounded_REV is 1,036 across), so the landed ship would stand clear of the grounded one
APART = 518.0


def grounded(landings, k):
    """Landing `k`'s grounded Skyranger as (location, yaw, its name), or None (no such landing, or none grounded
    there). `landings`: scene_metadata.landing_metadata of the map."""
    sky = landings[k].get('skyranger') if landings and 0 <= k < len(landings) else None
    mesh = next((x for x in (sky or {}).get('actors') or [] if x['role'] == 'mesh'), None)
    if mesh is None:
        return None
    return [float(v) for v in mesh['location']], int(mesh['rotation'][1]), mesh['path'].split('.')[-1]


def missing_places(p, base, landings):
    """The base map's flight places that save no place (no LocationValue, or one at (0, 0, 0)), each given its landing's
    grounded Skyranger's place and yaw: [dict(action, group, landing, location, rotation, skyranger)]. `landings`:
    scene_metadata.landing_metadata of the map (group None is landing 0's). A place whose landing has no grounded
    Skyranger is left as it is (`skyranger` None, no location)."""
    out = []
    for a in anchors(p, base):
        saved = p.own(a['action'], 'LocationValue')
        if saved is not None and any(abs(float(v)) > 1e-3 for v in saved):
            continue
        k = a['group'] if a['group'] is not None else 0
        sky = grounded(landings, k)
        if sky is None:
            out.append(dict(action=a['action'], group=a['group'], landing=k, location=None, rotation=None, skyranger=None))
            continue
        rotation = [int(a['rotation'][0]), sky[1], int(a['rotation'][2])]
        out.append(dict(action=a['action'], group=a['group'], landing=k, location=sky[0], rotation=rotation, skyranger=sky[2]))
    return out


def set_place(g, p, w, i, location, rotation):
    """Set Location `i`'s LocationValue and RotationValue set (added where it saves none)."""
    native_copy.set_pose(w, g, p, i, location, rotation, names=('LocationValue', 'RotationValue'))


def fill_places(g, p, base, landings):
    """missing_places written into the copy: the report's rows (action by name, group, landing, the place and yaw,
    the Skyranger it came from; a place left alone has `left` and why) and {action: (location, rotation)} for
    move_anchors."""
    w = native_copy.Walker(p, g)
    rows, filled = [], {}
    for f in missing_places(p, base, landings):
        name = p.name(f['action']).split('.')[-1]
        if f['location'] is None:
            rows.append(dict(action=name, group=f['group'], landing=f['landing'], left='its landing has no grounded Skyranger'))
            continue
        set_place(g, p, w, f['action'], f['location'], f['rotation'])
        filled[f['action']] = (f['location'], f['rotation'])
        rows.append(dict(action=name, group=f['group'], landing=f['landing'], skyranger=f['skyranger'],
                         location=[round(v, 3) for v in f['location']], rotation=f['rotation']))
    return rows, filled


def move_anchors(g, p, base, moves, filled=None, landings=None):
    """Each of the base map's flight places moved by its landing's move ({index, frame: {old: [location, yaw], new:
    [location, yaw]}}): returns [dict(action, group, old, new)] and the moves no place was found for. `filled`: the
    places fill_places gave ({action: (location, rotation)}), taken as the old ones. `landings`: the map's
    (scene_metadata.landing_metadata); with them a place more than APART from its landing's grounded Skyranger moves
    from the Skyranger's place and yaw (F-287): its row then names the `skyranger`, has that place as `old` and the
    place the intro saved as `saved`. A move marked `level` is a mission level's own landing (the EXALT missions plan,
    B2: CIN_FastropeIntros's place for the map stands at it, F-328), which has no grounded Skyranger: its places move
    as they are."""
    import math
    import spawns
    w = native_copy.Walker(p, g)
    done, places = [], anchors(p, base)
    for a in places:
        if a['action'] in (filled or {}):
            a['location'], a['rotation'] = [list(v) for v in filled[a['action']]]
    for m in moves:
        mine = [a for a in places if (a['group'] if a['group'] is not None else 0) == m['index']]
        (f0, y0), (f1, y1) = m['frame']['old'], m['frame']['new']
        sky = None if m.get('level') else grounded(landings, m['index'])
        for a in mine:
            start, turned, more = a['location'], a['rotation'], {}
            if sky and a['action'] not in (filled or {}) and math.dist(start[:2], sky[0][:2]) > APART:
                more = dict(skyranger=sky[2], saved=dict(location=a['location'], rotation=a['rotation']))
                start, turned = sky[0], [a['rotation'][0], sky[1], a['rotation'][2]]
            d = spawns.turn([start[k] - f0[k] for k in range(3)], y1 - y0)
            location = [f1[k] + d[k] for k in range(3)]
            rotation = [turned[0], turned[1] + y1 - y0, turned[2]]
            i = a['action']
            set_place(g, p, w, i, location, rotation)
            done.append(dict(action=p.name(i).split('.')[-1], group=a['group'], landing=m['index'],
                             old=dict(location=start, rotation=turned),
                             new=dict(location=[round(v, 3) for v in location], rotation=rotation), **more))
        m['found'] = bool(mine)
    return done, [m['index'] for m in moves if not m['found']]


def place_all(g, p, base, location, yaw, groups=None):
    """Every flight place of the base map (every group's) given the Skyranger place (S6): `location` and `yaw`, the
    saved pitch and roll kept; with `groups` (a set: None for a map of one landing, 0, 1, 2), only those groups'
    places. The report's rows: [dict(action, group, old, new)]."""
    w = native_copy.Walker(p, g)
    rows = []
    for a in anchors(p, base):
        if groups is not None and a['group'] not in groups:
            continue
        rotation = [int(a['rotation'][0]), turn_of(yaw), int(a['rotation'][2])]
        set_place(g, p, w, a['action'], [float(v) for v in location], rotation)
        rows.append(dict(action=p.name(a['action']).split('.')[-1], group=a['group'],
                         old=dict(location=a['location'], rotation=a['rotation']),
                         new=dict(location=[round(float(v), 3) for v in location], rotation=rotation)))
    return rows


# the game's eight flights a place can play (the Skyranger place plan, S9): the remote events of the intro's matinees
FLIGHTS = ('01', '02', '03', '04', '05', '06', '07', '08')


def flight_event(flight):
    """The remote event that plays flight `flight` ('01' to '08')."""
    if flight not in FLIGHTS:
        raise ValueError('no flight %r: one of %s' % (flight, ', '.join(FLIGHTS)))
    return 'CIN_PlayDS_%s' % flight


def event_name_at(p, data, start):
    """(the EventName value's offset, its text) in an Activate Remote Event's data, or None."""
    w = native_copy.Walker(p)
    for prop, kind, _, at, _ in w.walk(bytes(data), start, len(data)):
        if prop == 'EventName[0]' and kind == 'NameProperty':
            return at, read_name(p.names, data, at)
    return None


def set_flights(g, p, base, flight):
    """The remote event each of the base map's flight places fires next named flight `flight`'s (S9), each event once
    (two places may share one). The report's rows: [dict(event, actions, old, new)]."""
    name = flight_event(flight)
    if name not in p.names:
        raise ValueError('%s names no %s' % (Path(p.path).name, name))
    by_op = {n.split('.')[-1]: i for n, i in p.by_name.items() if '.Main_Sequence.' in n}
    rows = {}
    for a in anchors(p, base):
        i = by_op.get(a.get('event') or '')
        if not i:
            continue
        if i in rows:
            rows[i]['actions'].append(p.name(a['action']).split('.')[-1])
            continue
        e = p.exports[i - 1]
        data = bytearray(g.export_data(i))
        start = legacy_props.props_start(p.data, e, p.names) - e['off']
        found = event_name_at(p, data, start)
        if found is None:
            raise ValueError('%s saves no EventName' % p.name(i))
        at, old = found
        base_name, number = split_name(name)
        data[at:at + 8] = struct.pack('<ii', g.name(base_name), number)
        g.relocate(i, bytes(data))
        rows[i] = dict(event=p.name(i).split('.')[-1], actions=[p.name(a['action']).split('.')[-1]], old=old, new=name)
    return list(rows.values())


def flight_names(copy, events):
    """{event: the remote event it fires} of the named Activate Remote Events in a build's own intro copy (the flights
    its report says it wrote)."""
    q = lighting.Package(copy)
    ops = {name.split('.')[-1]: i for name, i in q.by_name.items() if '.Main_Sequence.' in name}
    out = {}
    for ev in events:
        if ev not in ops:
            raise ValueError('%s has no %s' % (Path(copy).name, ev))
        i = ops[ev]
        e = q.exports[i - 1]
        found = event_name_at(q, q.data[e['off']:e['off'] + e['size']], legacy_props.props_start(q.data, e, q.names) - e['off'])
        if found is None:
            raise ValueError('%s: %s saves no EventName' % (Path(copy).name, ev))
        out[ev] = found[1]
    return out


def rename_switches(g, p, base, variant):
    """Every Switch String entry of package `p` (grower `g`) that names `base` made `variant`: [{switch, entries,
    of}] of the switches changed."""
    w = native_copy.Walker(p, g)
    renamed = []
    for i, data, at, size, entries in switches(p, g.export_data):
        hits = [k for k, (_, text) in enumerate(entries) if same_map(text, base)]
        if not hits:
            continue
        payload = struct.pack('<i', len(entries)) + b''.join(
            renamed_entry(w, raw, base, variant) if same_map(text, base) else raw for raw, text in entries)
        struct.pack_into('<i', data, at - 8, len(payload))
        data[at:at + size] = payload
        g.relocate(i, bytes(data))
        renamed.append(dict(switch=p.name(i), entries=hits, of=len(entries)))
    return renamed


# ---------------------------------------------------------------- the intro's own end (the Skyranger place plan, S6)
# When its flight is over the intro unloads its own level by name (a Multi Level Streaming action, "Unload!", naming
# CIN_DropshipIntros), and a loaded save hides it by name (CIN_DS_OnLoadedSaveGame, a Level Visibility action). The
# engine finds a streaming level by its exact package name, so a copy (CIN_DropshipIntros_<variant>) was reached by
# neither: its ship stayed parked where it landed, and came back after a load. name_levels writes the copy's own name
# into both (same-size writes: a name's index and number); a Skyranger kept on the map keeps the unload as it was, so the
# landed ship stays (S10).
LEVEL_ACTIONS = {'SeqAct_MultiLevelStreaming': 'unload', 'SeqAct_LevelStreaming': 'unload',
                 'SeqAct_LevelVisibility': 'visibility'}


def split_name(text):
    """(base, number) of a name made from `text`, as the engine splits it: a last `_<digits>` (no leading zero but
    `_0`) is its number plus one, kept apart from the base (URB_Bar_2 is URB_Bar and 3), where that number fits the
    name's signed 32-bit count; else (text, 0) (River_202612061234 stays whole: the Codex review)."""
    head, sep, tail = text.rpartition('_')
    if sep and head and tail.isascii() and tail.isdigit() and (tail == '0' or not tail.startswith('0')) \
            and int(tail) + 1 <= 0x7FFFFFFF:
        return head, int(tail) + 1
    return text, 0


def turn_of(yaw):
    """A yaw as the package saves it: the same facing within one turn, -32768 to 32767 (a project's yaw may be any
    number of turns round: the Codex review)."""
    return (int(round(float(yaw))) + 32768) % 65536 - 32768


def read_name(names, data, at):
    """The text of the name value at data[at:at + 8] (`names`: the package's name table)."""
    index, number = struct.unpack_from('<ii', data, at)
    return names[index] + ('_%d' % (number - 1) if number else '')


def level_actions(p, data_of=None):
    """The package's actions that name a level: [dict(action (export), kind ('unload' or 'visibility'), names: [(the
    name value's offset in the export's data, its text)])]; a Multi Level Streaming action's names are its Levels'."""
    w = native_copy.Walker(p)
    out = []
    for i in range(1, len(p.exports) + 1):
        kind = LEVEL_ACTIONS.get(p.cls(i))
        if kind is None:
            continue
        e = p.exports[i - 1]
        data = bytes(data_of(i) if data_of else p.data[e['off']:e['off'] + e['size']])
        start = legacy_props.props_start(p.data, e, p.names) - e['off']
        found = []
        for prop, k, _, at, size in w.walk(data, start, len(data)):
            if prop == 'LevelName[0]' and k == 'NameProperty':
                found.append((at, read_name(p.names, data, at)))
            elif prop == 'Levels[0]' and k == 'ArrayProperty':
                for a, b in _elements(w, data, at, size):
                    for inner, k2, _, v, _ in w.walk(data, a, b):
                        if inner == 'LevelName[0]' and k2 == 'NameProperty':
                            found.append((v, read_name(p.names, data, v)))
        out.append(dict(action=i, kind=kind, names=found))
    return out


def name_levels(g, p, original, copy, unload=True):
    """Every level action of package `p` (grower `g`) that names the level `original` (whatever its case) made to name
    `copy`; an unload is left as it was when `unload` is false. Returns the report's rows: [dict(action, kind, old,
    new)] (`new` None for one left)."""
    base, number = split_name(copy)
    rows = []
    for a in level_actions(p, g.export_data):
        hits = [(at, text) for at, text in a['names'] if same_map(text, original)]
        if not hits:
            continue
        name = p.name(a['action']).split('.')[-1]
        if a['kind'] == 'unload' and not unload:
            rows.append(dict(action=name, kind=a['kind'], old=hits[0][1], new=None))
            continue
        data = bytearray(g.export_data(a['action']))
        for at, _ in hits:
            data[at:at + 8] = struct.pack('<ii', g.name(base), number)
        g.relocate(a['action'], bytes(data))
        rows.append(dict(action=name, kind=a['kind'], old=hits[0][1], new=copy))
    return rows


def make(src, dst, base, variant, moves=None, map_path=None, levels=True, unload=True, place=None, flight=None,
         first_place=None, chain=None, end=None):
    """Writes the copy; returns its report: each switch whose entries named `base`, and where. When no switch names
    `base` (the intro has no landing of its own for that map), nothing is written and `copy` is None: the variant
    streams the original, as its base map does. `moves`: the map's own landings the project moves
    (native_spawns.plan's index and frame), whose flight places move with them (report: `moved`, `notFound`).
    `map_path`: the base map's package, whose grounded Skyrangers give a place to an entry that saves none (F-106;
    report: `filled`) and to a moved landing's entry whose place stands off its Skyranger (F-287; `moved` rows with
    `skyranger`). `levels`: the intro's level actions name the copy (name_levels; report: `levels`), but its unload
    while `unload` is false (a Skyranger kept on the map). `place`: (location, yaw), the project's Skyranger place set
    by hand, written into every flight place of the base map in place of the fill and the moves (place_all; report:
    `placed`). `first_place`: (location, yaw), the Skyranger's place written into the first group's flight place
    alone (the group Long War plays, F-97), after the fill and the moves have put the others (report: `placed`): the
    intro lands where the editor draws the Skyranger (the Codex review). `flight`: '01' to '08', the flight every
    place of the base map plays (set_flights; report: `flights`). `chain`: the zones whose squad the flight lands
    behind (the compiler's skyranger lane `chain`: stage 2, intro_chain.write_chain; report: `chain`), `end`:
    (location, yaw), where the intro's end puts the ship, the chain written (intro_chain.write_end; report: `end`).
    The chain and the end are read back before the copy is kept."""
    src, dst = Path(src), Path(dst)
    if dst.stem.lower() == src.stem.lower():
        raise ValueError('the copy needs a name of its own')
    p = lighting.Package(src)
    g = package_grow.Grower(str(src))
    renamed = rename_switches(g, p, base, variant)
    report = dict(source=str(src), copy=None, base=base, variant=variant, renamed=renamed)
    filled, landings = {}, None
    if place is not None and renamed:
        # (the Skyranger place: every place of the map, so neither the fill nor the moves is needed)
        report['placed'] = place_all(g, p, base, place[0], place[1])
        map_path, moves = None, None
    if map_path and renamed:
        import scene_metadata
        from package import Package
        landings = scene_metadata.landing_metadata(Package(str(map_path)))
        rows, filled = fill_places(g, p, base, landings)
        if rows:
            report['filled'] = rows
    if moves and renamed:
        report['moved'], report['notFound'] = move_anchors(g, p, base, moves, filled, landings)
    if first_place is not None and place is None and renamed:
        report['placed'] = place_all(g, p, base, first_place[0], first_place[1], groups={None, 0})
    if flight and renamed:
        report['flights'] = set_flights(g, p, base, flight)
    if chain and renamed:
        # (after the places and flights: the zones' nodes clone the case's, with what those wrote)
        import intro_chain
        report['chain'] = intro_chain.write_chain(g, p, variant, chain)
        if end and any('left' not in r for r in report['chain']):
            report['end'] = intro_chain.write_end(g, p, end[0], end[1])
    if levels and renamed:
        report['levels'] = name_levels(g, p, src.stem, dst.stem, unload=unload)
    if renamed:
        dst.parent.mkdir(parents=True, exist_ok=True)
        g.write(str(dst))
        if report.get('chain'):
            try:
                intro_chain.check_copy(dst, variant, report['chain'], report.get('end'))
            except Exception:
                dst.unlink()                     # no copy that failed its check is left behind
                raise
        report['copy'] = str(dst)
    return report


def _elements(w, data, at, size):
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


def _array(w, data, start, name):
    """(value offset, size) of the export data's array property `name`."""
    for prop, kind, _, at, size in w.walk(bytes(data), start, len(data)):
        if prop == name + '[0]' and kind == 'ArrayProperty':
            return at, size
    raise ValueError('no %s' % name)


def _insert(w, data, at, size, index, element):
    """The array at data[at:at + size] with `element` put in at `index`; its count and its tag's size follow."""
    parts = _elements(w, data, at, size)
    cut = parts[index][0] if index < len(parts) else at + size
    data[cut:cut] = element
    struct.pack_into('<i', data, at, len(parts) + 1)
    struct.pack_into('<i', data, at - 8, size + len(element))


def _case_names(w, data, at, size):
    names = []
    for a, b in _elements(w, data, at, size):
        text = None
        for prop, kind, _, v, _ in w.walk(bytes(data), a, b):
            if prop == 'StringName[0]' and kind == 'StrProperty':
                text = read_fstring(data, v)[0]
        names.append(text)
    return names


def add_cases(g, p, pairs):
    """In package `p` (grower `g`), each Switch String with a case for a pair's base map gets one more case, the pair's
    variant, right after the base's, whose output link is a copy of the base case's: {variant: [switch]}."""
    w = native_copy.Walker(p, g)
    added = {variant: [] for _, variant in pairs}
    for i, data, _, _, _ in switches(p, g.export_data):
        e = p.exports[i - 1]
        start = legacy_props.props_start(p.data, e, p.names) - e['off']
        data = bytearray(data)
        changed, later = False, {}               # the cases added after each base's so far: the next goes after them
        for base, variant in pairs:
            s_at, s_size = _array(w, data, start, 'StringArray')
            names = _case_names(w, data, s_at, s_size)
            hits = [k for k, t in enumerate(names) if same_map(t, base)]
            if not hits:
                continue
            h = hits[0]
            at = h + 1 + later.get(base.casefold(), 0)
            o_at, o_size = _array(w, data, start, 'OutputLinks')
            outputs = _elements(w, data, o_at, o_size)
            if len(outputs) != len(names):
                raise ValueError('%s: %d cases, %d outputs' % (p.name(i), len(names), len(outputs)))
            cases = _elements(w, data, s_at, s_size)
            output = bytes(data[outputs[h][0]:outputs[h][1]])
            case = renamed_entry(w, bytes(data[cases[h][0]:cases[h][1]]), base, variant)
            _insert(w, data, o_at, o_size, at, output)         # the later array first: the earlier one's offsets hold
            _insert(w, data, s_at, s_size, at, case)
            later[base.casefold()] = later.get(base.casefold(), 0) + 1
            added[variant].append(p.name(i))
            changed = True
        if changed:
            g.relocate(i, bytes(data))
    return added


def flight_places(copy, actions):
    """{action: (location, rotation)} of the named Set Location actions in a build's own intro copy (the places its
    report says it moved or filled)."""
    p = lighting.Package(copy)
    ops = {name.split('.')[-1]: i for name, i in p.by_name.items() if '.Main_Sequence.' in name}
    out = {}
    for a in actions:
        if a not in ops:
            raise ValueError('%s has no %s' % (Path(copy).name, a))
        location, rotation = p.own(ops[a], 'LocationValue'), p.own(ops[a], 'RotationValue')
        if location is None or rotation is None:
            raise ValueError('%s: %s saves no place' % (Path(copy).name, a))
        out[a] = ([float(v) for v in location], [int(v) for v in rotation])
    return out


def pack_copy(src, dst, maps):
    """A map pack's one copy of the intro `src` for several maps (see the module notes). `maps`: [dict(base, variant,
    places={action: (location, rotation)}, flights={event: remote event}, unload=True, chain=[], end=None)] in order
    (`unload` false: a map whose Skyranger is kept, whose end leaves the intro loaded; `chain`: the zones its flight
    lands behind, intro_chain.copy_chain; `end`: where its end puts the ship, intro_chain.copy_end). Maps of one base
    share its flight places and flights; a map whose places or flights differ from those already in gets a branch of
    its own (intro_chain.own_branch), a map with a chain its chain in front of its case (the Skyranger place plan,
    stage 2), and where the maps' ends differ a switch on the map's name picks each one's (intro_chain.write_ends). A
    map is left out (it keeps its own copy) when no case names its base, when an action or event of its own is not in
    the intro, or when its own nodes can't be made. Returns dict(copy (None when no map is in),
    cases=[{variant, base, switches}], places=[{action, location, rotation, variants}], flights=[{event, flight,
    variants}], own=[{variant, switches}], chains=[{variant, rows}], ends (write_ends' row, or None), made (the objects
    added), levels (name_levels' rows), left=[{variant, base, why}]). The copy is read back before it is kept."""
    import intro_chain
    src, dst = Path(src), Path(dst)
    if dst.stem.lower() == src.stem.lower():
        raise ValueError('the copy needs a name of its own')
    p = lighting.Package(src)
    ops = {name.split('.')[-1]: i for name, i in p.by_name.items() if '.Main_Sequence.' in name}
    named = [t for *_, entries in switches(p) for _, t in entries]
    report = dict(source=str(src), copy=None, cases=[], places=[], flights=[], own=[], chains=[], ends=None, made=0,
                  left=[])
    taken, flown, fired = [], {}, {}             # the maps in, each shared action's place there (None: the intro's own), each event's flight
    for m in maps:
        base, variant, places, flights = m['base'], m['variant'], m.get('places') or {}, m.get('flights') or {}
        if not any(same_map(t, base) for t in named):
            report['left'].append(dict(variant=variant, base=base, why='the intro has no case for %s' % base))
            continue
        missing = [a for a in list(places) + list(flights) if a not in ops]
        if missing:
            report['left'].append(dict(variant=variant, base=base, why='the intro has no %s' % ', '.join(missing)))
            continue
        mine = anchors(p, base)
        flight = {a['action']: None for a in mine}
        flight.update({ops[a]: (list(v[0]), list(v[1])) for a, v in places.items()})
        events = {ops[a['event']]: None for a in mine if a.get('event') in ops}
        events.update({ops[e]: v for e, v in flights.items()})
        shared = [x for x in taken if not x['own']]
        own = any(any(i in x['flight'] and x['flight'][i] != v for i, v in flight.items()) or
                  any(i in x['events'] and x['events'][i] != v for i, v in events.items()) for x in shared)
        # (how its intro ends: the ship put at its place, the intro unloaded, or left)
        ending = m['end'] if m.get('end') else (True if m.get('unload', True) is not False else None)
        taken.append(dict(base=base, variant=variant, flight=flight, events=events, own=own, chain=m.get('chain') or [],
                          ending=ending))
        if not own:
            for i, v in flight.items():
                flown.setdefault(i, (v, []))[1].append(variant)
            for i, v in events.items():
                fired.setdefault(i, (v, []))[1].append(variant)
    if not taken:
        return report
    g = package_grow.Grower(str(src))
    before = len(g.entries)
    added = add_cases(g, p, [(x['base'], x['variant']) for x in taken])
    w = native_copy.Walker(p, g)
    for i, (v, variants) in sorted(flown.items()):
        if v is None:
            continue
        set_place(g, p, w, i, v[0], v[1])
        report['places'].append(dict(action=p.name(i).split('.')[-1], location=v[0], rotation=v[1], variants=variants))
    for i, (v, variants) in sorted(fired.items()):
        if v is None:
            continue
        e = p.exports[i - 1]
        data = bytearray(g.export_data(i))
        at, _ = event_name_at(p, data, legacy_props.props_start(p.data, e, p.names) - e['off'])
        base_name, number = split_name(v)
        data[at:at + 8] = struct.pack('<ii', g.name(base_name), number)
        g.relocate(i, bytes(data))
        report['flights'].append(dict(event=p.name(i).split('.')[-1], flight=v, variants=variants))
    # each map's own nodes: its branch where it differs (its case, or its chain's last miss, led there), its chain
    for x in taken:
        branch = None
        if x['own']:
            nodes, made = intro_chain.Nodes(g, p), {}
            mine = {i: v for i, v in x['flight'].items() if v is not None}
            fires = {i: v for i, v in x['events'].items() if v}

            def branch(first, nodes=nodes, made=made, mine=mine, fires=fires):
                if first not in made:
                    made[first] = intro_chain.own_branch(nodes, first, mine, fires)
                return made[first]
        if x['chain']:
            rows = intro_chain.write_chain(g, p, x['variant'], x['chain'], fallback_of=branch)
            report['chains'].append(dict(variant=x['variant'], rows=rows))
        if x['own']:
            # (a case its chain leads from already falls through to the branch)
            switched = [r['switch'] for r in report['chains'][-1]['rows'] if 'left' not in r] if x['chain'] else []
            switched += intro_chain.relink_case(g, p, x['variant'], branch)
            nodes.list_new()
            report['own'].append(dict(variant=x['variant'], switches=switched))
    endings = [x['ending'] for x in taken]
    if all(e == endings[0] for e in endings):
        if isinstance(endings[0], dict):
            report['ends'] = intro_chain.write_end(g, p, endings[0]['location'], endings[0]['yaw'])
        unload = endings[0] is True
    else:
        report['ends'] = intro_chain.write_ends(g, p, [(x['variant'], x['ending']) for x in taken])
        unload = True                            # (the unload is reached by the maps that unload and by Default only)
    report['levels'] = name_levels(g, p, src.stem, dst.stem, unload=unload)
    report['made'] = len(g.entries) - before
    report['cases'] = [dict(variant=x['variant'], base=x['base'], switches=[s.split('.')[-1] for s in added[x['variant']]])
                       for x in taken]
    dst.parent.mkdir(parents=True, exist_ok=True)
    g.write(str(dst))
    try:
        check_pack_copy(dst, p, report)
    except Exception:
        dst.unlink()                             # no copy that failed its check is left behind
        raise
    report['copy'] = str(dst)
    return report


def check_pack_copy(dst, source, report):
    """The written copy read back: every switch's cases and outputs as many; each map's case in exactly the switches
    that have its base's case, right after it, with the base case's output (a map with its own branch or a chain: its
    own); each place written; each chain as written (intro_chain.check_copy); the ends' switch with a case for each
    map, each leading where the report says (check_ends); as many objects as the intro has and those made."""
    import intro_chain
    q = lighting.Package(dst)
    if len(q.exports) != len(source.exports) + report.get('made', 0):
        raise ValueError('the copy has %d objects, the intro %d and %d made' % (len(q.exports), len(source.exports),
                                                                             report.get('made', 0)))
    own = {o['variant'] for o in report.get('own') or []} | {c['variant'] for c in report.get('chains') or []}
    w = native_copy.Walker(q)
    for i, data, _, _, entries in switches(q):
        e = q.exports[i - 1]
        start = legacy_props.props_start(q.data, e, q.names) - e['off']
        names = [t for _, t in entries]
        o_at, o_size = _array(w, data, start, 'OutputLinks')
        outputs = [bytes(data[a:b]) for a, b in _elements(w, data, o_at, o_size)]
        if len(outputs) != len(names):
            raise ValueError('%s: %d cases, %d outputs' % (q.name(i), len(names), len(outputs)))
        if report.get('ends') and report['ends'].get('switch') == q.name(i).split('.')[-1]:
            if names != [c['variant'] for c in report['ends']['cases']] + ['Default']:
                raise ValueError('%s: its cases are not the maps\' ends' % q.name(i))
            check_ends(q, w, i, data, start, report['ends'])
            continue
        for c in report['cases']:
            here = [k for k, t in enumerate(names) if t == c['variant']]
            bases = [k for k, t in enumerate(names) if same_map(t, c['base'])]
            if bool(here) != bool(bases) or bool(here) != (q.name(i).split('.')[-1] in c['switches']):
                raise ValueError('%s: %s is not where %s is' % (q.name(i), c['variant'], c['base']))
            if here and c['variant'] not in own and outputs[here[0]] != outputs[bases[0]]:
                raise ValueError('%s: %s leads elsewhere than %s' % (q.name(i), c['variant'], c['base']))
    ops = {name.split('.')[-1]: k for name, k in q.by_name.items() if '.Main_Sequence.' in name}
    for place in report['places']:
        k = ops[place['action']]
        if [float(v) for v in q.own(k, 'LocationValue')] != place['location'] \
                or [int(v) for v in q.own(k, 'RotationValue')] != place['rotation']:
            raise ValueError('%s: its place is not the one written' % place['action'])
    if report.get('flights') and flight_names(dst, [f['event'] for f in report['flights']]) != \
            {f['event']: f['flight'] for f in report['flights']}:
        raise ValueError('a flight is not the one written')
    for c in report.get('chains') or []:
        intro_chain.check_copy(dst, c['variant'], c['rows'])
    if report.get('ends') and 'setLocation' in report['ends']:
        intro_chain.check_copy(dst, None, [], report['ends'])
    named = {r['action']: r['new'] for r in report.get('levels') or [] if r['new']}
    for a in level_actions(q):
        short = q.name(a['action']).split('.')[-1]
        if short in named and any(text != named[short] for _, text in a['names']):
            raise ValueError('%s names another level than the copy' % short)
    return True


def check_ends(q, w, i, data, start, ends):
    """A pack copy's switch of ends (export `i` of the written package `q`, its data and where its properties start)
    followed output by output (intro_chain.write_ends; the Codex review): each map's case leads to the op its row
    names (`to`): a Set Location of the rig at the row's place and yaw, which leads nowhere, the intro's unload
    (`cut`), or nothing; its Default to the unload; and the intro's end (`after`) leads to the switch, not the unload."""
    import intro_chain
    ops = {name.split('.')[-1]: k for name, k in q.by_name.items() if '.Main_Sequence.' in name}

    def led(k, of=None):
        """The short names of the ops output `k` of the switch (or of the op named `of`) leads to."""
        here, at = data, start
        if of is not None:
            e = q.exports[ops[of] - 1]
            here, at = bytes(q.data[e['off']:e['off'] + e['size']]), legacy_props.props_start(q.data, e, q.names) - e['off']
        return [q.name(op).split('.')[-1] if op else 'nothing' for op, _ in intro_chain.output_targets(w, here, at, k)]
    for k, c in enumerate(ends['cases'] + [dict(variant='Default', to=ends['cut'])]):
        if led(k) != ([c['to']] if c['to'] else []):
            raise ValueError('%s: %s leads to %s, not %s' % (q.name(i), c['variant'], ', '.join(led(k)) or 'nothing',
                                                           c['to'] or 'nothing'))
        if c['to'] is None or c['to'] == ends['cut']:
            if 'location' in c:
                raise ValueError('%s: %s puts no ship at its place' % (q.name(i), c['variant']))
            continue
        s = ops[c['to']]
        if q.cls(s) != 'SeqAct_SetLocation' or 'location' not in c or not intro_chain.at_place(q, s, c['location'], c['yaw']):
            raise ValueError('%s: %s is no Set Location at the place written for %s' % (q.name(i), c['to'], c['variant']))
        if led(0, c['to']):
            raise ValueError('%s: %s leads on to %s' % (q.name(i), c['to'], ', '.join(led(0, c['to']))))
    after = led(0, ends['after'])
    if ends['switch'] not in after or ends['cut'] in after:
        raise ValueError('%s does not lead to %s in place of %s' % (ends['after'], ends['switch'], ends['cut']))


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    a.add_argument('src', type=Path, help='the intro package (CIN_DropshipIntros.upk, CIN_FastropeIntros.upk or '
                                         'CIN_TP05A_EnteringAlienBase.upk)')
    a.add_argument('dst', type=Path, help='the copy, named <intro>_<variant>.upk')
    a.add_argument('base', help='the base map, as the intro names it (URB_Bar)')
    a.add_argument('variant', help='the variant\'s map name')
    a.add_argument('--report', type=Path, help='write the report here too')
    a.add_argument('--landing-moves', type=Path, help='the map\'s own landings the project moves (native_spawns.plan)')
    a.add_argument('--map', type=Path, help='the base map\'s package: its grounded Skyrangers give a place to an entry '
                                            'that saves none (F-106), and to a moved landing\'s that stands off its '
                                            'own (F-287)')
    a.add_argument('--place', help='the project\'s Skyranger place set by hand, x,y,z,yaw: written into every flight '
                                    'place of the base map (S6)')
    a.add_argument('--first-place', help='the Skyranger\'s place, x,y,z,yaw: written into the first group\'s flight '
                                          'place alone, after the moves (the Codex review)')
    a.add_argument('--flight', choices=FLIGHTS, help='the flight every place of the base map plays (S9)')
    a.add_argument('--keep-ship', action='store_true', help='leave the intro\'s unload naming its own level, so the '
                                                             'landed ship stays on the map (the Skyranger kept, S10)')
    a.add_argument('--no-level-names', action='store_true', help='write no level action (as before the Skyranger '
                                                                  'place plan: a check\'s copy)')
    a.add_argument('--chain', type=Path, help='a JSON file of the zones whose squad the flight lands behind (the '
                                              'compiler\'s skyranger lane `chain`: [{box, location, yaw, flight?}])')
    a.add_argument('--end', help='with --chain, where the intro\'s end puts the ship, x,y,z,yaw (the Skyranger kept)')
    args = a.parse_args(argv)
    moves = json.loads(args.landing_moves.read_text(encoding='utf-8')) if args.landing_moves else None
    def place_of(text):
        x, y, z, yaw = (float(v) for v in text.split(','))
        return [x, y, z], yaw
    chain = json.loads(args.chain.read_text(encoding='utf-8')) if args.chain else None
    report = make(args.src, args.dst, args.base, args.variant, moves, args.map, levels=not args.no_level_names,
                  unload=not args.keep_ship, place=place_of(args.place) if args.place else None, flight=args.flight,
                  first_place=place_of(args.first_place) if args.first_place else None, chain=chain,
                  end=place_of(args.end) if args.end else None)
    for r in report['renamed']:
        print(f"{r['switch']}: entry {', '.join(map(str, r['entries']))} of {r['of']} names {args.variant} "
              f"instead of {args.base}")
    for f in report.get('filled') or []:
        print(f"{f['action']} (landing {f['landing']}): " + (f"no place saved; given the grounded Skyranger's, {f['location']} yaw "
                                                            f"{f['rotation'][1]} ({f['skyranger']})" if 'left' not in f else
                                                            f"no place saved, left as it is: {f['left']}"))
    for m in report.get('moved') or []:
        print(f"{m['action']} (landing {m['landing']}): the flight moved from {m['old']['location']} to {m['new']['location']}"
              + (f" (from its grounded Skyranger {m['skyranger']}: the intro's own place {m['saved']['location']} stands "
                 f"off it)" if m.get('skyranger') else ''))
    for r in report.get('placed') or []:
        print(f"{r['action']} (group {r['group']}): the Skyranger place, {r['new']['location']} yaw {r['new']['rotation'][1]}")
    for r in report.get('flights') or []:
        print(f"{r['event']} ({', '.join(r['actions'])}): plays {r['new']} in place of {r['old']}")
    for r in report.get('chain') or []:
        if 'left' in r:
            print(f"{r['switch']}: no chain ({r['left']}): the flight lands as the Skyranger place has it")
            continue
        print(f"{r['switch']}: a chain of {len(r['zones'])} zone{'' if len(r['zones']) == 1 else 's'} in front of "
              f"{r['fallback']}: " + '; '.join(f"{z['box']} to {z['location']} yaw {z['yaw']}"
                                               + (f" flight {z['flight']}" if z['flight'] else '') for z in r['zones']))
    if report.get('end'):
        e = report['end']
        print(f"{e['after']}: leads to {e['setLocation']}, the ship to {e['location']} yaw {e['yaw']}, in place of {e['cut']}")
    for r in report.get('levels') or []:
        print(f"{r['action']} ({r['kind']}): " + (f"names {r['new']} in place of {r['old']}" if r['new'] else
                                                  f"left naming {r['old']}: the landed ship stays on the map"))
    for k in report.get('notFound') or []:
        print(f'warning: no flight place of {args.base} for its landing {k}: the intro flies to the old place')
    print(f'wrote {args.dst}' if report['copy'] else
          f'no switch in {args.src.name} names {args.base}: nothing written; the variant streams {args.src.stem}')
    if args.report:
        args.report.write_text(json.dumps(report, indent=1) + '\n', encoding='utf-8', newline='\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
