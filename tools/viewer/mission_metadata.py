"""A mission stream's objects (export 24 and 33; private/plans/done/mission-types-plan.md, C1): the objects of a
mission's level that its script and the game's handlers count on, each with a kind, where it stands, what lists it
and the group it moves with, and the added kinds' donor levels read the same way. Moved out of scene_metadata.py
for the EXALT missions plan (private/plans/todo/exalt-missions-plan.md, section 8); the spawn reader it builds on
(SpawnReader, the unit types) stays there."""
import math

from scene_metadata import SpawnReader, UNIT_KINDS, _ref_array, _unit_type, rebuild_spheres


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


BOMB_DONOR = "URB_Slaughterhouse_Stream"


def donor_objects(path, warn=None):
    """The bomb donor's mission objects (export 33, review item 7): {"Special/Bomb": dict(stream, package,
    missionObjects, rebuildSpheres)} read from the install's URB_Slaughterhouse_Stream (`path`, export.stream_package's),
    without its pieces; {} where the package isn't there or doesn't read. rebuildSpheres (export 42): its rebuild
    volumes as the battle reads them (rebuild_spheres), which an added bomb mission streams with it (KB-22)."""
    from pathlib import Path
    from package import Package
    if path is None or not Path(path).is_file(): return {}
    path = Path(path)
    try:
        package = Package(path)
        objects = mission_objects(package, warn)
        spheres = rebuild_spheres(package, warn)
    except Exception as error:      # noqa: BLE001
        if warn: warn(BOMB_DONOR, f"bomb donor not read: {error}")
        return {}
    return {"Special/Bomb": dict(stream=BOMB_DONOR, package=path.name, missionObjects=objects, rebuildSpheres=spheres)}
