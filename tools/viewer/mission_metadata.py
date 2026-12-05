"""A mission stream's objects (export 24 and 33; private/plans/done/mission-types-plan.md, C1): the objects of a
mission's level that its script and the game's handlers count on, each with a kind, where it stands, what lists it
and the group it moves with, and the added kinds' donor levels read the same way. Moved out of scene_metadata.py
for the EXALT missions plan (private/plans/todo/exalt-missions-plan.md, section 8); the spawn reader it builds on
(SpawnReader, the unit types) stays there."""
import math
import re

from scene_metadata import SpawnReader, UNIT_KINDS, _ref_array, _unit_type, landing_metadata, rebuild_spheres, volume_bounds


# private/plans/done/mission-types-plan.md, C1: the objects of a mission's stream that its script and the game's
# handlers count on, each with a kind, where it stands, what lists it and the group it moves with. The bomb and its
# power nodes are found as Long War's bomb mutator finds them (XComBombMutator: by archetype, the node's parts and
# the rebuild volumes within 128 units in x and y), so a group is what that mutator would move together.
MISSION_CLASSES = {
    "XComSpawnPoint_Alien": "dropIn", "XComAlienPod": "pod", "PlayerStart": "landing",
    "XComCapturePointActor": "capturePoint", "XComCapturePointVolume": "capturePoint", "XComRadarArrayActor": "radar",
    "XComInteractiveLevelActor": "use", "XComWaveSystem": "wave", "TriggerVolume": "trigger",
    "XComRebuildWorldDataVolume": "rebuild", "XComSquadVisiblePoint": "visible", "XComMeldContainerSpawnPoint": "meld",
}
BOMB_PARTS = {("XComLevelActor", "ARC_AlienBomb_XLA"): "bomb", ("XComInteractiveLevelActor", "ARC_IA_HotButtonColumnHigh"): "button",
              ("XComLevelActor", "ARC_largeWaypoint_Floor"): "waypoint", ("Emitter", "ARC_facingWaypoint"): "effect",
              ("Emitter", "ARC_Alien_Bomb_Destroyed"): "effect", ("Emitter", "ARC_Alien_Bomb_Active"): "effect",
              ("Emitter", "ARC_Alien_Bomb_Inactive"): "effect", ("Emitter", "ARC_Alien_Bomb_Exploding"): "effect"}
NODE_PARTS = {("XComInteractiveLevelActor", "ARC_IA_HotButtonColumnLow"): "button",
              ("Emitter", "ARC_Energy_Node_Inactive"): "effect", ("Emitter", "ARC_Energy_Node_Active"): "effect"}
NEAR_2D = 128.0     # XComBombMutator: a node's parts and a rebuild volume belong to it within this, in x and y

# Export 54 (the EXALT missions plan, private/plans/todo/exalt-missions-plan.md, section 5):
# - a hold area's values and an array's event names, as `values` ({name: {value, from}}, as a spawn point's): the
#   capture volume's turns to capture (2 by its class), its place in the order (0 by its class) and the event it sends
#   when the first alien enters; an array's hacked and nearby events (XComRadarArrayActor's remote events, which the
#   level's script hears), and on a covert extraction the number they carry (`array`: Array<N>Hacked, which ties the
#   array to its reinforcement set SpawnArray<N>Reinforcements; a data recovery's arrays all send RadarArrayUsed);
MISSION_VALUES = {
    "XComCapturePointVolume": (("turnsToCapture", "m_iTurnsToCapture", 2), ("sequence", "m_iCaptureSequenceIndex", 0),
                               ("enteredEvent", "m_nFirstAlienEnteredRemoteEvent", None)),
    "XComRadarArrayActor": (("hackedEvent", "m_nOperativeActivatedRemoteEvent", None),
                            ("nearbyEvent", "m_nOperativeOperativeNearbyRemoteEvent", None)),
}
ARRAY_EVENT = re.compile(r"Array(\d+)Hacked$")
# - the evac group: what the mission's script holds by its evac variables (the floor marker the arrow points at, the
#   point over it and the icon's emitter: the same names in all 20 levels of the two kinds, the template's), and every
#   trigger volume of the level (the reminder, the reinforcements' trigger and the volume of the evac's size: a covert
#   extraction's only trigger volumes, F-332; Portent's reinforcements volume stands 1,795 units from its marker); its
#   group moves with the landing the mission uses, never alone (plan B1)
EVAC_VARIABLES = {"pisEvacWaypoint": "marker", "pisEvac": "point", "pisEvacWaypointIcon": "icon"}
# - a data recovery hold area's camera and reveal point: the PointInSpace its script holds by these variables, nearest
#   the hold area's captured actor (58 to 83 units in the ten levels), in the hold area's group (role "camera", F-335)
CAPTURE_VARIABLES = ("pisTransmitter", "pisDataRelay")


def mission_objects(p, warn=None):
    """A mission stream's objects (C1): [dict(actor, actorClass, kind, location, rotation, archetype (its short name),
    tag, unitType (an XComSpawnPoint's), box (a volume's {min, max}), referencedBy (what lists it: the stream's Kismet,
    a wave system's groups, a capture volume), group (the group it moves with, or None), role (its part in the
    group))], by actor. Kinds: MISSION_CLASSES's, an XComSpawnPoint's by its unit type (UNIT_KINDS, else "point"),
    the bomb and a power node ("bomb", "powerNode") and their parts ("part"). Group ids: "bomb",
    "node:<the node's actor>", "capture:<the volume's actor>".
    Export 33 (SP1): each record also carries SpawnReader.record's listed, savesRotation, based, values, other, links
    and uses; a PointInSpace within NEAR_2D of the bomb joins its group (role "point"), as XComBombMutator.FindBomb
    collects it (F-124)."""
    level = p.by_name.get("TheWorld.PersistentLevel")
    if level is None: return []
    reader = SpawnReader(p, warn)
    kismet = reader.kismet
    out, by_index = [], {}

    def record_of(index, kind, unit=None):
        record = reader.record(index, kind)
        record.pop("landing", None)
        record.update(unitType=unit, referencedBy=list(kismet.get(index, [])), group=None, role=None)
        return record

    found = []
    for index, name in enumerate(p.paths, 1):
        if p.exports[index - 1]["outer"] != level: continue
        cls = p.cls(index)
        arch = p.exports[index - 1]["arch"]
        short = p.name(arch).rsplit(".", 1)[-1] if arch else None
        kind = MISSION_CLASSES.get(cls) or ("pod" if cls.startswith("XComAlienPod") else None)
        unit = None
        try:
            if cls == "XComSpawnPoint":
                unit = _unit_type(p.effective(index, "UnitType", 0))
                kind = UNIT_KINDS.get(unit, "point")
            if (cls, short) in BOMB_PARTS:
                kind = "bomb" if BOMB_PARTS[(cls, short)] == "bomb" else kind or "part"
            elif (cls, short) == ("XComLevelActor", "ARC_AlienEnergyNode_XLA"):
                kind = "powerNode"
            elif (cls, short) in NODE_PARTS:
                kind = kind or "part"
            if kind is None: continue
        except Exception as error:      # noqa: BLE001
            if warn: warn(name, f"mission object not read: {error}")
            continue
        found.append((index, kind, unit))
    reader.collect_incoming([i for i, _, _ in found])
    for index, kind, unit in found:
        try:
            record = record_of(index, kind, unit)
        except Exception as error:      # noqa: BLE001
            if warn: warn(p.name(index), f"mission object not read: {error}")
            continue
        mission_values(p, index, record)
        out.append(record)
        by_index[index] = record

    def near(a, b): return math.hypot(a[0] - b[0], a[1] - b[1]) <= NEAR_2D

    def nearest(test, centre):
        found = [r for r in out if test(r) and r["group"] is None and near(r["location"], centre)]
        return min(found, key=lambda r: math.hypot(r["location"][0] - centre[0], r["location"][1] - centre[1])) if found else None

    rebuild = lambda r: r["actorClass"] == "XComRebuildWorldDataVolume"  # noqa: E731
    # the bomb: its parts by archetype, its rebuild volume and visible point within reach (one bomb a stream)
    bomb = next((r for r in out if r["kind"] == "bomb"), None)
    if bomb:
        bomb.update(group="bomb", role="bomb")
        for r in out:
            role = BOMB_PARTS.get((r["actorClass"], r["archetype"]))
            if role and r is not bomb: r.update(group="bomb", role=role)
        for test, role in ((rebuild, "rebuild"), (lambda r: r["actorClass"] == "XComSquadVisiblePoint", "visible")):
            hit = nearest(test, bomb["location"])
            if hit: hit.update(group="bomb", role=role)
        # every PointInSpace within reach (FindBomb's ArrPoints; it needs one): the arrow's and camera's helper,
        # 2.5 units across and 204.5 above the bomb on Slaughterhouse's stream
        for index, name in enumerate(p.paths, 1):
            if p.cls(index) != "PointInSpace" or p.exports[index - 1]["outer"] != level or index in by_index: continue
            try:
                at = p.effective(index, "Location", [0.0, 0.0, 0.0])
                if not near(at, bomb["location"]): continue
                helper = record_of(index, "part")
            except Exception as error:      # noqa: BLE001
                if warn: warn(name, f"the bomb's helper point not read: {error}")
                continue
            helper.update(group="bomb", role="point")
            out.append(helper)
            by_index[index] = helper
    # each power node: its button and emitters within reach, and the nearest rebuild volume within reach
    for node in [r for r in out if r["kind"] == "powerNode"]:
        gid = "node:" + node["actor"].rsplit(".", 1)[-1]
        node.update(group=gid, role="node")
        for r in out:
            role = NODE_PARTS.get((r["actorClass"], r["archetype"]))
            if role and r["group"] is None and near(r["location"], node["location"]): r.update(group=gid, role=role)
        hit = nearest(rebuild, node["location"])
        if hit: hit.update(group=gid, role="rebuild")
    # each capture point: the volume, the actor it captures (the volume names it), the capture actors standing in it
    # and the rebuild volume nearest the captured actor
    for index, volume in [(i, r) for i, r in list(by_index.items()) if r["actorClass"] == "XComCapturePointVolume"]:
        gid = "capture:" + volume["actor"].rsplit(".", 1)[-1]
        volume.update(group=gid, role="volume")
        centre = volume["location"]
        try: captured = p.effective(index, "m_kActorBeingCaptured", 0) or 0
        except Exception: captured = 0      # noqa: BLE001
        if captured > 0 and p.exports[captured - 1]["outer"] == level:
            target = by_index.get(captured)
            if target is None:
                target = record_of(captured, "capturePoint")
                out.append(target)
                by_index[captured] = target
            target.update(group=gid, role="captured")
            target["referencedBy"].append(f"{volume['actor'].rsplit('.', 1)[-1]} m_kActorBeingCaptured")
            centre = target["location"]
        box = volume["box"]
        for r in out:
            if r["actorClass"] == "XComCapturePointActor" and r["group"] is None:
                inside = box and all(box["min"][k] - 1 <= r["location"][k] <= box["max"][k] + 1 for k in range(2))
                if inside or near(r["location"], centre): r.update(group=gid, role="actor")
        hit = nearest(rebuild, centre)
        if hit: hit.update(group=gid, role="rebuild")
    evac_group(p, level, out, by_index, record_of, warn)
    capture_cameras(p, level, out, by_index, record_of, warn)
    # wave systems: the drop-in points their groups name
    for index, record in list(by_index.items()):
        if record["actorClass"] != "XComWaveSystem": continue
        short = record["actor"].rsplit(".", 1)[-1]
        try:
            for s, row in enumerate(p.structs(p.own(index, "m_arrAlienSets"))):
                for w, wave in enumerate(p.structs(row.get(("Waves", 0), {}).get("value"))):
                    for g, group in enumerate(p.structs(wave.get(("Groups", 0), {}).get("value"))):
                        for key in ("SpawnPoints", "OriginationPoints"):
                            for ref in _ref_array(p, group.get((key, 0), {}).get("value"), lambda r: r in by_index):
                                by_index[ref]["referencedBy"].append(f"{short} set {s + 1} wave {w + 1} group {g + 1} {key}")
        except Exception as error:      # noqa: BLE001
            if warn: warn(record["actor"], f"wave groups not read: {error}")
    for r in out: r["referencedBy"] = sorted(set(r["referencedBy"]))
    return sorted(out, key=lambda r: r["actor"])


def mission_values(p, index, record):
    """A hold area's or an array's values (MISSION_VALUES) set on its record, and an array's `array` number (export 54).
    A value the actor does not save is its class's ('class')."""
    fields = MISSION_VALUES.get(record["actorClass"])
    if not fields: return
    values = dict(record.get("values") or {})
    for name, key, default in fields:
        item = p.properties(index)[0].get((key, 0))
        values[name] = {"value": item["value"] if item is not None else default, "from": "saved" if item is not None else "class"}
    record["values"] = values
    if record["actorClass"] == "XComRadarArrayActor":
        m = ARRAY_EVENT.search(str(values["hackedEvent"]["value"] or ""))
        record["array"] = int(m.group(1)) if m else None


def held_variables(p, level, names):
    """The level's actors its script holds by a variable of `names` ({VarName: value}): {export index: value}, from
    every SeqVar_Object of the level's sequences named so."""
    out = {}
    for index, name in enumerate(p.paths, 1):
        if p.cls(index) != "SeqVar_Object" or not name.startswith(LEVEL_PREFIX): continue
        try:
            value = names.get(str(p.own(index, "VarName") or ""))
            target = p.own(index, "ObjValue", 0) or 0
        except Exception:      # noqa: BLE001
            continue
        if value and target > 0 and p.exports[target - 1]["outer"] == level:
            out.setdefault(target, value)
    return out


def evac_variables(p, level):
    """The level's actors its script holds by an evac variable (EVAC_VARIABLES): {export index: role}."""
    return held_variables(p, level, EVAC_VARIABLES)


LEVEL_PREFIX = "TheWorld.PersistentLevel."


def evac_group(p, level, out, by_index, record_of, warn=None):
    """The mission's evac (export 54): the actors its script holds by an evac variable, each with its role (marker,
    point, icon: records added for those mission_objects does not list), and every trigger volume of the level (role
    trigger), in group "evac". Nothing for a level whose script names no evac marker, and nothing that another group
    (the bomb's) has taken."""
    try:
        held = evac_variables(p, level)
    except Exception as error:      # noqa: BLE001
        if warn: warn("evac", f"the evac's variables not read: {error}")
        return
    if "marker" not in held.values(): return
    for index, role in sorted(held.items()):
        record = by_index.get(index)
        if record is None:
            try:
                record = record_of(index, "part")
            except Exception as error:      # noqa: BLE001
                if warn: warn(p.name(index), f"the evac's {role} not read: {error}")
                continue
            out.append(record)
            by_index[index] = record
        if record["group"] is None: record.update(group="evac", role=role)
    if not any(r["group"] == "evac" and r["role"] == "marker" for r in out): return
    for r in out:
        if r["actorClass"] == "TriggerVolume" and r["group"] is None:
            r.update(group="evac", role="trigger")


def capture_cameras(p, level, out, by_index, record_of, warn=None):
    """Each hold area's camera and reveal point (CAPTURE_VARIABLES, F-335): the PointInSpace so held nearest the
    area's captured actor joins its group (role "camera"; a record added for it)."""
    try:
        held = held_variables(p, level, {n: n for n in CAPTURE_VARIABLES})
    except Exception as error:      # noqa: BLE001
        if warn: warn("hold areas", f"the hold areas' camera points not read: {error}")
        return
    captured = [r for r in out if r["role"] == "captured" and str(r["group"] or "").startswith("capture:")]
    for index in sorted(held):
        if p.cls(index) != "PointInSpace": continue
        at = p.effective(index, "Location", [0.0, 0.0, 0.0])
        near = min(captured, key=lambda r: math.hypot(r["location"][0] - at[0], r["location"][1] - at[1]), default=None)
        if near is None: continue
        record = by_index.get(index)
        if record is None:
            try:
                record = record_of(index, "part")
            except Exception as error:      # noqa: BLE001
                if warn: warn(p.name(index), f"a hold area's camera point not read: {error}")
                continue
            out.append(record)
            by_index[index] = record
        if record["group"] is None: record.update(group=near["group"], role="camera")


# a wave group's SpawnMethodData as the game's script defaults it (XComWaveSystem's structdefaultproperties): a group
# drops in from 768 up unless it says otherwise, and sends no unit unless it says how many
DROP_HEIGHT = 768


def spawn_method(p, group):
    """A wave group's units and how they come (export 56): dict(units: NumAliens (0 by the struct's default: such a
    group sends nobody), method: 'dropIn' or 'walkIn' (SpawnMethod.SpawnType), dropHeight: SpawnMethod.DropHeight for
    a drop-in group). The game spawns a group only with units and at least one destination point (XComWaveSystem: F-340)."""
    from package import Reader
    units = group.get(("NumAliens", 0), {}).get("value")
    raw = group.get(("SpawnMethod", 0), {}).get("value")
    method = p.tagged(Reader(raw)) if isinstance(raw, (bytes, bytearray)) and raw else {}
    walk = str(method.get(("SpawnType", 0), {}).get("value") or "").endswith("WalkIn")
    height = method.get(("DropHeight", 0), {}).get("value")
    return dict(units=units if isinstance(units, int) and not isinstance(units, bool) else 0,
                method="walkIn" if walk else "dropIn",
                **({} if walk else {"dropHeight": height if isinstance(height, (int, float)) and not isinstance(height, bool)
                                    else DROP_HEIGHT}))


# the words of a wave set by what starts it (the page's twin: web/missions.js waveSetWords)
def wave_sets(p, warn=None):
    """A level's wave systems' sets (export 54: streams[<level>].waveSets): [dict(system: its actor's short name, set:
    its number from 1, event: the event that starts it (None: from the battle's start, by turns), disable: the one
    that stops it, waves: [dict(turn: TurnAppearance, groups: [dict(points: [actor], origins: [actor], units, method,
    dropHeight?)])], points: the destination points' count)], in the system's order; a group's units and method are
    export 56's (spawn_method). A drop-in point's `referencedBy` names the same set
    (`XComWaveSystem_0 set 2 wave 1 group 1 SpawnPoints`)."""
    level = p.by_name.get("TheWorld.PersistentLevel")
    if level is None: return []
    out = []
    for index, name in enumerate(p.paths, 1):
        if p.cls(index) != "XComWaveSystem" or p.exports[index - 1]["outer"] != level: continue
        short = name.rsplit(".", 1)[-1]
        try:
            for s, row in enumerate(p.structs(p.own(index, "m_arrAlienSets"))):
                value = lambda key, row=row: row.get((key, 0), {}).get("value")  # noqa: E731
                waves, points = [], set()
                for wave in p.structs(value("Waves")):
                    groups = []
                    for group in p.structs(wave.get(("Groups", 0), {}).get("value")):
                        refs = {key: [p.name(r) for r in _ref_array(p, group.get((key, 0), {}).get("value"), lambda r: r > 0)]
                                for key in ("SpawnPoints", "OriginationPoints")}
                        groups.append(dict(points=refs["SpawnPoints"], origins=refs["OriginationPoints"],
                                           **spawn_method(p, group)))
                        points.update(refs["SpawnPoints"])
                    turn = wave.get(("TurnAppearance", 0), {}).get("value")
                    waves.append(dict(turn=turn if isinstance(turn, int) else 0, groups=groups))
                event, disable = value("EventName"), value("DisableEvent")
                out.append(dict(system=short, set=s + 1, event=str(event) if event else None,
                                disable=str(disable) if disable else None, waves=waves, points=len(points)))
        except Exception as error:      # noqa: BLE001
            if warn: warn(name, f"wave sets not read: {error}")
    return out


BOMB_DONOR = "URB_Slaughterhouse_Stream"


def donor_objects(path, warn=None, kind="Special/Bomb"):
    """An added kind's donor's mission objects (export 33, review item 7; the EXALT kinds' since export 54): {kind:
    dict(stream, package, missionObjects, rebuildSpheres, waveSets, landings)} read from the install's level the kind
    streams (`path`, export.stream_package's: URB_Slaughterhouse_Stream for the bomb, missions.donor_streams), without
    its pieces; {} where the package isn't there or doesn't read. rebuildSpheres (export 42): its rebuild volumes as the
    battle reads them (rebuild_spheres), which an added bomb mission streams with it (KB-22); waveSets and landings
    (export 54) as a mission stream's (wave_sets, scene_metadata.landing_metadata: a landing with no actors left out)."""
    from pathlib import Path
    from package import Package
    if path is None or not Path(path).is_file(): return {}
    path = Path(path)
    try:
        package = Package(path)
        objects = mission_objects(package, warn)
        spheres = rebuild_spheres(package, warn)
        sets = wave_sets(package, warn)
        landings = [l for l in landing_metadata(package, warn) if l["actors"]]
    except Exception as error:      # noqa: BLE001
        if warn: warn(path.stem, f"donor not read: {error}")
        return {}
    return {kind: dict(stream=path.stem, package=path.name, missionObjects=objects, rebuildSpheres=spheres, waveSets=sets,
                       landings=landings)}
