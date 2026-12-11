"""The map's own landings moved in place (private/plans/done/clear-map-plan.md, section 4; findings register F-96 to
F-98): what a plain Enemy Within install plays, and what LWR's landing-zone mutator spawns its landing from.

A project's landing zones (the compiler's `landingZones`: {zones, own, ownLandings}) name, by `own`, the zones that are
also the map's own landings: the first own slot is the map's first landing (its group by the game's order, export 22),
the second the second. Each such zone that puts the landing somewhere else than the map has it moves the landing's
prefab's actors in place, by the offsets of LWR's mutator (XComLZMutator.CalcLocations; tools/viewer/spawns.py), so
that both installs land the squad at the same place:
- the drop zone's frame to the zone's place, turned by the zone's direction;
- the evac volume, the player start and the PointInSpace to their offsets, each turned as the mutator turns them
  (AdjRotation: the zone's turn plus its own yaw less the frame's). The evac volume saves Rotation (0, 0, 0), its turn
  being baked into its brush (F-98), so it is written the zone's turn less the frame's;
- the six soldier points to their offsets, facing a quarter turn on (FaceRot);
- the grounded Skyranger next to the landing (its prefab's mesh, emitter, sound and PointInSpace) by the same rigid
  move as the frame: from the frame's old place and turn to its new ones.
A landing with no frame (the tutorial's, TempleShip's, the alien bases') is the zone spawns.fit_zone fits to its soldier
points; while the zone stays there nothing moves, and moved, its actors go to the zone's offsets as any landing's do
(its own layout is not kept), the Skyranger from where the fitted zone's frame would stand.
Every actor keeps its name and archetype (LWR finds its templates by archetype; the mission script's show-or-hide
switch names the Skyranger and the frame). A player start based on another actor gets its RelativeLocation anew.
The Skyranger is in the baked tile data: a rebuild volume goes over its old place and its new one, which is seeded as
a copy's is.

A landing no zone holds (the compiler's `takenOut`: the prefabs spawns.unheld_actors names; KNOWN-BUGS.md KB-38, F-264)
is taken out of the map whole (take_out): its prefab instance and every actor it places, and its grounded Skyranger's
prefab instance, actors and dust, each slot in the level's list emptied as a delete is made. A plain install finds its
landings by the level's prefab instances (F-96), so with them gone it lands at the zones alone; LWR spawns its landing
from the landings kept. The Skyranger's old tiles are rebuilt, and the relight takes it away as a removed caster.

A full Build's relight sees the move (F-98): native_copy.py hands each moved piece with a mesh to relight.py as
moved in place (--moved-in-place, with its old pose), so its shadow leaves the old place and falls at the new one. Its
own lightmap and shadow maps keep their bake.

The map's one Skyranger (the Skyranger place plan, S6, S7, S10; the native edit's `skyranger` lane, the compiler's
skyranger_edits.py): the grounded Skyrangers it names (`takenOut`: hidden after the landing, every landing's; kept, every
one but landing 1's) are taken out as a landing no zone holds is (taken_out merges the two lanes' names for take_out,
unheld_actors and the Kismet cut). Kept with a place set by hand, landing 1's grounded Skyranger moves to it on its own
(skyranger_move: its mesh's pivot to the place, its emitter, sound, PointInSpace and dust rigidly with it), and the zone
that holds landing 1 no longer carries it (apply's `skip`). On a map of several landings the kept one joins each group's
object list in the map's Kismet in place of that group's own (share_skyranger), so the intro hides it and every group's
end shows it.

  python -B tools/bake/native_spawns.py <map.upk> <native-edit.json> <out.upk>   (a check: the moves on their own)
"""
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'upk'))
sys.path.insert(0, str(HERE.parent / 'viewer'))
sys.path.insert(0, str(HERE))
import props as legacy_props  # noqa: E402
import scene_metadata  # noqa: E402
import spawns  # noqa: E402

TURN = spawns.TURN
# (the moves themselves are spawns.py's, which the compiler reads too: a mission level's landing, the EXALT plan's B2)
SAME, norm, unmoved = spawns.SAME, spawns.norm, spawns.unmoved


def plan(landings, zones, bottom=None):
    """The moves for a project's zones ({zones, own}): [dict(landing (its prefab), group, zone (its id), actors:
    [dict(path, role, old: (location, rotation), new: (location, rotation), relative?)])], one for each own slot
    whose zone moves its landing. `landings` is scene_metadata.landing_metadata's list, in the game's order;
    `bottom` the tile grid's (a landing with no frame is fitted on it: spawns.fit_zone)."""
    out = []
    for k, slot in enumerate(zones.get('own') or []):
        if k >= len(landings):
            break
        landing, zone = landings[k], zones['zones'][slot]
        m = spawns.landing_move(landing, zone, bottom)
        if m is None:
            continue
        sky = landing.get('skyranger')
        out.append(dict(landing=landing['prefab'], group=landing.get('group'), index=k, zone=zone['id'], slot=slot,
                        frame=m['frame'], skyranger=sky['prefab'] if sky else None, actors=m['actors']))
    return out


def apply(g, p, zones, gone=(), skip=()):
    """The project's own landings moved in the map (`g` the grower of package `p`): returns (the report: the moves,
    each actor's old and new pose, and the tiles; the rebuild volumes to add to the level). `gone`: actors the edit
    takes out (never moved). `skip`: actors' paths another move places (a grounded Skyranger the Skyranger lane moves
    on its own), left out of these moves."""
    import native_copy
    moves = plan(scene_metadata.landing_metadata(p), zones, native_copy.level_grid(p)['oz'])
    for m in moves:
        m['actors'] = [a for a in m['actors'] if a['path'] not in set(skip)]
    return move_actors(g, p, moves, gone)


def move_actors(g, p, moves, gone=()):
    """Each move's actors set at their new poses in `g` (plan's or skyranger_move's records): returns (the report, the
    rebuild volumes). A based player start gets its relative place anew; a piece in the baked tiles (the Skyranger)
    has its old tiles rebuilt and its new ones seeded."""
    import native_copy
    walker = native_copy.Walker(p, g)
    volumes, report = [], []
    for m in moves:
        tiles = []
        for a in m['actors']:
            i = p.by_name[a['path']]
            if i in gone:
                a['skipped'] = 'taken out by the edit'
                continue
            (loc0, rot0), (loc1, rot1) = a['old'], a['new']
            rotation = rot1 if (a['savesRotation'] or rot1 != rot0) else None
            relative = None
            if p.cls(i) == 'PlayerStart' and p.own(i, 'RelativeLocation') is not None:
                base = p.own(i, 'Base', 0)
                if base > 0:
                    b_loc, b_turn = native_copy.placed_pose(p, base)
                    b_yaw = b_turn[1]
                    relative = spawns.turn([loc1[j] - b_loc[j] for j in range(3)], -b_yaw)
                    a['relative'] = [round(v, 4) for v in relative]
            native_copy.set_pose(walker, g, p, i, loc1, rotation, relative)
            # a piece in the baked tiles (the Skyranger): its old tiles rebuilt, its new ones seeded and rebuilt
            if native_copy.has_mesh(p, i) and native_copy.touches_tiles(p, i):
                old = native_copy.hide_tiles(g, p, native_copy.piece_box(p, i, loc0, rot0))
                new = native_copy.add_tiles_box(g, p, native_copy.piece_box(p, i, loc1, rot1))
                for t in (old, new):
                    if t:
                        volumes.append(t['volume']['export'])
                tiles.append(dict(actor=a['path'].split('.')[-1], old=old['tiles'] if old else None,
                                  new=new['tiles'] if new else None, seeded=new['seeded'] if new else 0))
        report.append(dict(m, tiles=tiles))
    return report, volumes


def taken_out(zones, sky):
    """The prefabs the edit takes out whole, as take_out and unheld_actors read them (dict(takenOut) or None): the
    landings no zone holds (the landing zones lane's `takenOut`, with the grounded Skyrangers that go with them) and
    the grounded Skyrangers the Skyranger lane takes out (its `takenOut`)."""
    names = sorted(set((zones or {}).get('takenOut') or ()) | set((sky or {}).get('takenOut') or ()))
    return dict(takenOut=names) if names else None


def skyranger_move(p, sky, gone=()):
    """Landing 1's grounded Skyranger moved to the Skyranger lane's place set by hand, when it is kept on the map (S6):
    [a move record as plan's: dict(landing, skyranger, index 0, frame, actors)] (each actor rigidly with the mesh: the
    frame is the mesh's pivot and yaw, from where the map has it to the place), or [] (hidden, no place, no grounded
    Skyranger, or the mesh taken out)."""
    if not (sky and sky.get('shown') and sky.get('place')):
        return []
    landings = scene_metadata.landing_metadata(p)
    mesh = spawns.grounded_mesh(landings[0]) if landings else None
    if mesh is None or p.by_name.get(mesh['path']) in set(gone):
        return []
    place = sky['place']
    # (the yaw as the package saves it, within one turn: a project's yaw may be any number of turns round)
    frame = dict(old=[[float(v) for v in mesh['location']], int(mesh['rotation'][1])],
                 new=[[float(v) for v in place['location']], (int(round(float(place['yaw']))) + 32768) % 65536 - 32768])
    actors = []
    for a in landings[0]['skyranger']['actors']:
        location, rotation = spawns.follow(frame, a['location'], a['rotation'])
        actors.append(dict(path=a['path'], role=a['role'], actorClass=a['actorClass'], savesRotation=a['savesRotation'],
                           old=(list(a['location']), list(a['rotation'])), new=(location, rotation)))
    sky_prefab = landings[0]['skyranger']['prefab']
    return [dict(landing=landings[0]['prefab'], group=landings[0].get('group'), index=0, zone=None, slot=None,
                 frame=frame, skyranger=sky_prefab, actors=actors, own=True)]


def share_skyranger(g, p, keep, others):
    """The kept grounded Skyranger (`keep`, its prefab instance's name) put in each of the map's Kismet object lists
    (SeqVar_ObjectList) that listed one of the Skyrangers taken out (`others`, their prefab instances' names), as read
    in `p` before the Kismet cut, unless the list holds it already (S7): a map of several landings hides every group's
    landing and Skyranger for the intro by those lists and shows the played group's at its end (F-337), so the one
    Skyranger shows whichever group plays. Its dust, an actor of its own beside the prefab
    (scene_metadata.skyranger_metadata's role `dust`), joins each list that listed a taken-out one's dust, so it shows
    with it (CLrgScout_TheBarrens: the Codex review). Returns the lists' names. Run after kismet_cut, which reads
    `p`'s offsets."""
    import native_copy
    level = 'TheWorld.PersistentLevel.'
    k = p.by_name.get(level + str(keep))
    want = {p.by_name[level + n] for n in others or () if level + n in p.by_name}
    if k is None or not want:
        return []
    skies = {s['prefab']: s for s in scene_metadata.skyranger_metadata(p)}

    def dust(prefab):
        return [p.by_name[a['path']] for a in (skies.get(prefab) or {}).get('actors') or []
                if a['role'] == 'dust' and a['path'] in p.by_name]
    mine = dust(keep)
    theirs = {i for n in others or () for i in dust(n)}
    walker = native_copy.Walker(p)
    out = []
    for name, i in sorted(p.by_name.items()):
        if p.cls(i) != 'SeqVar_ObjectList':
            continue
        e = p.exports[i - 1]
        start = legacy_props.props_start(p.data, e, p.names) - e['off']
        found = _obj_list(walker, p.data[e['off']:e['off'] + e['size']], start)
        if found is None or not (set(found[2]) & (want | theirs)):
            continue
        add = ([k] if set(found[2]) & want else []) + (mine if set(found[2]) & theirs else [])
        data = bytearray(g.export_data(i))
        now = _obj_list(walker, data, start)
        if now is None:
            continue
        at, size, refs = now
        add = [a for a in add if a not in refs]
        if not add:
            continue
        data[at + size:at + size] = struct.pack('<%di' % len(add), *add)
        struct.pack_into('<i', data, at, len(refs) + len(add))
        struct.pack_into('<i', data, at - 8, size + 4 * len(add))
        g.relocate(i, bytes(data))
        out.append(name.split('.')[-1])
    return out


def _obj_list(walker, data, start):
    """(value offset, size, refs) of an object list's ObjList in `data`, or None."""
    for prop, kind, _, at, size in walker.walk(bytes(data), start, len(data)):
        if prop == 'ObjList[0]' and kind == 'ArrayProperty':
            count = struct.unpack_from('<i', data, at)[0]
            return at, size, list(struct.unpack_from('<%di' % count, data, at + 4))
    return None


def retag(g, p, paths, tag, gone=()):
    """Each of the map's actors `paths` tagged `tag` in place (its Tag name property, added where it saves none): an
    added EXALT kind's donor level removes every actor tagged `deleteme` as it loads, so the map's own landings and
    their grounded Skyrangers go and the donor's landing plays (the EXALT missions plan, D1; F-328). `gone`: actors the
    edit takes out (left as they are). Returns the report: [dict(actor, old)], `old` the tag the actor had."""
    import native_copy
    import native_lights
    walker = native_copy.Walker(p, g)
    out = []
    for path in paths:
        i = p.by_name.get(path)
        if i is None or i in gone:
            continue
        old = p.effective(i, 'Tag')
        e = p.exports[i - 1]
        data = bytearray(g.export_data(i))
        start = legacy_props.props_start(p.data, e, p.names) - e['off']
        data = native_lights.set_property(walker, g, data, start, 'Tag', 'NameProperty', None,
                                          struct.pack('<ii', g.name(tag), 0))
        g.relocate(i, bytes(data))
        out.append(dict(actor=path.split('.')[-1], old=str(old) if old else None))
    return out


def kept(g, p, tags, tag, skip=(), gone=()):
    """The map's actors an added EXALT kind's level would remove as it loads (their Tag one of `tags`, in any case: the
    map's terror dressing and fog pods, F-328), but those `skip` names (the map's landings, which it is to remove),
    tagged `tag` in place, so they stand as the map has them (F-343). `gone`: actors the edit takes out (left as they
    are). Returns retag's report."""
    import native_copy
    want, skip = {t.lower() for t in tags}, set(skip)
    paths = []
    for i in native_copy.level_actors(p):
        if not i or i in gone or p.name(i) in skip:
            continue
        old = p.effective(i, 'Tag')
        if old and str(old).lower() in want:
            paths.append(p.name(i))
    return retag(g, p, paths, tag, gone)


def grown_tag(g, p, index, walker=None):
    """The Tag of export `index` of the growing package `g` over the map `p`, an actor the edit adds or one of the
    map's: the tag its bytes save, else its archetype's (one of the map's, read from `p`, or one the edit adds, read
    from `g`), else None (its class's default, the class's name). A copy saves its source's bytes and archetype, so it
    has its source's tag."""
    import native_copy
    walker = walker or native_copy.Walker(p, g)
    seen = set()
    while index and index > 0 and index not in seen:
        seen.add(index)
        if index <= len(p.exports):
            return p.effective(index, 'Tag')
        data = g.export_data(index)
        at = walker.value(data, grown_props_start(g, index, data), len(data), 'Tag[0]')
        if at is not None:
            return walker.name_at(data, at)
        index = g.entries[index - 1].get('<i', 20)      # (the entry's archetype)
    return None


def grown_props_start(g, index, data):
    """Where the tagged properties of export `index` of the growing package `g` start in its bytes `data`: as
    props.props_start finds them, from the entry's object flags (a copy's are its source's) and the grower's names."""
    flags = g.entries[index - 1].get('<Q', 24)
    return legacy_props.props_start(bytes(data), dict(off=0, size=len(data), flags=flags), g.names)


def kept_added(g, p, actors, tags, tag):
    """The actors the edit adds (`actors`, export indices of the growing package `g` over the map `p`: the copies and
    prefab pieces, the effects they carry and those the lanes copy) whose tag is one of `tags`, in any case, tagged
    `tag` in place, as kept tags the map's own (F-343). A copy has its source's tag (grown_tag), so a copied fog pod
    or piece of terror dressing went as an added EXALT kind's level loaded, the effects copied beside it left standing
    (F-373). The map's own actors among `actors` are left to kept. Returns retag's report, `actor` the copy's name."""
    return tag_added(g, p, actors, tag, {t.lower() for t in tags})


def tag_added(g, p, actors, tag, want=None):
    """Change a clone's tag without touching its archetype. Optionally filter by its old tag."""
    import native_copy
    import native_lights
    walker = native_copy.Walker(p, g)
    out = []
    for i in dict.fromkeys(actors):
        if not i or i <= len(p.exports):
            continue
        old = grown_tag(g, p, i, walker)
        if want is not None and (not old or str(old).lower() not in want):
            continue
        data = bytearray(g.export_data(i))
        data = native_lights.set_property(walker, g, data, grown_props_start(g, i, data), 'Tag', 'NameProperty', None,
                                          struct.pack('<ii', g.name(tag), 0))
        g.relocate(i, bytes(data))
        e = g.entries[i - 1]
        out.append(dict(actor=g.name_of(e.name_index, e.name_number), old=str(old)))
    return out


def unheld_actors(p, zones):
    """The actors (export indices) of the landings the compiler names to take out (`zones['takenOut']`, prefab
    instances by name): each prefab instance and the placed actors of its ArchetypeToInstanceMap, and the grounded
    Skyranger's dust (scene_metadata.landing_metadata's role `dust`), which stands beside its prefab. Empty when it
    names none."""
    names = set((zones or {}).get('takenOut') or ())
    if not names:
        return set()
    level = 'TheWorld.PersistentLevel.'
    out = set()
    for name in sorted(names):
        i = p.by_name.get(level + name)
        if i is None or p.cls(i) != 'PrefabInstance':
            raise ValueError('the map has no prefab instance %s to take out with its landing' % name)
        out.add(i)
        for _, inst in scene_metadata.prefab_pairs(p, i):
            if inst > 0 and p.name(inst).startswith(level) and p.name(inst).count('.') == 2:
                out.add(inst)
    # (every grounded Skyranger's, by a landing or not: scene_metadata.skyranger_metadata)
    for sky in scene_metadata.skyranger_metadata(p):
        if sky['prefab'] in names:
            out |= {p.by_name[a['path']] for a in sky['actors'] if a['role'] == 'dust' and a['path'] in p.by_name}
    return out


def take_out(g, p, zones, gone=(), volumes=True):
    """The landings no zone holds taken out of the map (`g` the grower of package `p`; unheld_actors): each actor's
    slot in the level's list emptied, but those the edit has taken out already (`gone`, export indices: a piece the
    project deletes). A piece in the baked tiles (the grounded Skyranger) gets a rebuild volume over its tiles, unless
    `volumes` is false (a cleared map, whose one volume covers the grid). Returns (the record: dict(prefabs, taken
    (short names), casters (those with a mesh, for the relight), tiles) or None, the export indices taken, the
    rebuild volumes to add to the level)."""
    import native_copy
    wanted = unheld_actors(p, zones)
    if not wanted:
        return None, set(), []
    _, _, listed = native_copy.actor_list(p, g.export_data(p.by_name['TheWorld.PersistentLevel']))
    take = {i for i in wanted if i in set(listed) and i not in set(gone)}
    grid = native_copy.level_grid(p)
    out_volumes, tiles, casters = [], [], []
    for i in sorted(take):
        if not native_copy.has_mesh(p, i):
            continue
        casters.append(p.name(i).split('.')[-1])
        if volumes and native_copy.touches_tiles(p, i):
            box = native_copy.piece_box(p, i, *native_copy.placed_pose(p, i))
            hidden = native_copy.hide_tiles(g, p, box, grid)
            if hidden:
                out_volumes.append(hidden['volume']['export'])
                tiles.append(dict(actor=p.name(i).split('.')[-1], tiles=hidden['tiles']))
    if take:
        native_copy.empty_slots(g, p, take)
    record = dict(prefabs=sorted((zones or {}).get('takenOut') or ()),
                  taken=sorted(p.name(i).split('.')[-1] for i in take), casters=casters, tiles=tiles)
    return record, take, out_volumes


def verify_taken(q, record):
    """The written map `q` read back: no actor the landings' take-out took is on the level's list. Raises ValueError
    naming those that are."""
    import native_copy
    if not record:
        return
    listed = {q.name(i).split('.')[-1] for i in native_copy.level_actors(q) if i > 0}
    left = sorted(set(record['taken']) & listed)
    if left:
        raise ValueError("the landings' take-out left %s on the level's list" % ', '.join(left))


# ---------------------------------------------------------------- the base map's spawn points (editor spawns plan, SP6)
# The native edit's `spawns` lane: {moves: [{name, location, rotation} or a volume's {name, box}], values: [{name,
# spawn}], deletes, copies} (copies and deletes are stage SP7's). A point keeps its export, name, archetype and
# everything that names it: a move sets its Location (and its Rotation where it saves one or turns), a based point's
# RelativeLocation from its base's final place; a value sets one property on the actor itself, adding the tag where the
# actor saves none. A no-spawn volume's move stretches its brush over its box (box [x0, y0, z0, x1, y1, z1]): its
# Location and DrawScale3D, unturned; a copy of one (or a new one, `source` None) is the map's volume cloned (the
# source, else one of the map's plain volumes retyped: native_copy.add_volume) over its box.
# A value's property, its type and, for a byte, its enum (Bar's hard Meld points save m_eDifficulty as an
# EMeldContainerDifficulty name; pods save none of their flags, which then take a bool tag as other writers' do)
SPAWN_VALUES = {
    'commander': ('bCommanderPod', 'BoolProperty', None),
    'secondary': ('bSecondaryPod', 'BoolProperty', None),
    'use': ('bUse', 'BoolProperty', None),
    'difficulty': ('m_eDifficulty', 'ByteProperty', 'EMeldContainerDifficulty'),
    'destroyedOnTurn': ('m_iDestroyedOnTurn', 'IntProperty', None),
    'spawnGroup': ('m_iSpawnGroup', 'IntProperty', None),
    # a pod's copy's own index (SP7), never a value a project sets
    'podIndex': ('PodIndex', 'IntProperty', None),
    # a no-spawn volume's switches (both true in the class's default)
    'aliens': ('AlienNoSpawnZone', 'BoolProperty', None),
    'civilians': ('CivilianNoSpawnZone', 'BoolProperty', None),
}
VALUE_KINDS = {'pod': ('commander', 'secondary', 'use'), 'meld': ('difficulty', 'destroyedOnTurn', 'spawnGroup'),
               'dropIn': (), 'noSpawn': ('aliens', 'civilians')}
DIFFICULTY_PREFIX = 'eMeldContainerDifficulty_'
PL = 'TheWorld.PersistentLevel.'
VOLUME_CLASS = 'XComNoSpawnVolume'


def spawn_kind(cls):
    """'pod', 'meld', 'dropIn' or 'noSpawn' for the classes the lane edits (scene_metadata.spawn_family's), else
    None."""
    if cls.startswith('XComAlienPod'): return 'pod'
    if cls == 'XComMeldContainerSpawnPoint': return 'meld'
    if cls == 'XComSpawnPoint_Alien': return 'dropIn'
    if cls == VOLUME_CLASS: return 'noSpawn'
    return None


def lane_actor(p, name, listed):
    """The export of spawn point `name` (a short name): a pod, Meld point, drop-in point or no-spawn volume in the
    level's actor list; ValueError for anything else (the compiler checks the same against the export)."""
    i = p.by_name.get(PL + str(name))
    if i is None:
        raise ValueError('the map has no actor %s (a spawn point)' % name)
    if spawn_kind(p.cls(i)) is None:
        raise ValueError('%s is %s, not a pod, Meld point, drop-in point or no-spawn volume' % (name, p.cls(i)))
    if i not in listed:
        raise ValueError('%s is not in the level\'s actor list' % name)
    return i


def value_bytes(g, key, value):
    """(property, type, enum, value bytes) of a spawn value: a bool as one byte, a whole number as 4, the Meld
    difficulty ('Easy' or 'Hard') as its enum value's name in `g`'s name table."""
    prop, kind, sub = SPAWN_VALUES[key]
    if kind == 'BoolProperty':
        return prop, kind, sub, bytes([1 if value else 0])
    if kind == 'IntProperty':
        return prop, kind, sub, struct.pack('<i', int(value))
    return prop, kind, sub, struct.pack('<ii', g.name(DIFFICULTY_PREFIX + str(value)), 0)


def set_values(g, p, index, values, walker, like=None, pod_index=None, kind=None):
    """A spawn point's values ({commander, secondary, use} for a pod, {difficulty, destroyedOnTurn, spawnGroup} for a
    Meld point, {aliens, civilians} for a no-spawn volume) written on actor `index` of `g`, the grower of `p`. A copy
    (SP7) is `index` in `g` laid out as its template `like` of `p` (`kind`: a retyped volume's, whose template is of
    another class), and a pod's copy gets `pod_index` (its PodIndex). Returns what was written."""
    import native_lights
    like = like or index
    kind = kind or spawn_kind(p.cls(like))
    wrong = sorted(set(values) - set(VALUE_KINDS.get(kind) or ()))
    if wrong:
        raise ValueError('%s (%s) has no value %s' % (p.name(like), p.cls(like), ', '.join(wrong)))
    values = dict(values)
    if pod_index is not None:
        if kind != 'pod':
            raise ValueError('%s (%s) is no pod, so it has no pod index' % (p.name(like), p.cls(like)))
        values['podIndex'] = int(pod_index)
    e = p.exports[like - 1]
    data = bytearray(g.export_data(index))
    start = legacy_props.props_start(p.data, e, p.names) - e['off']
    written = {}
    for key in sorted(values):
        prop, ptype, sub, raw = value_bytes(g, key, values[key])
        data = native_lights.set_property(walker, g, data, start, prop, ptype, sub, raw)
        written[key] = values[key]
    g.relocate(index, bytes(data))
    return written


def apply_lane(g, p, ops):
    """The `spawns` lane made in `g`, the grower of `p`: returns (the clones to add to the level's list, the actors to
    take out of it, the record: [dict(actor, how: moved | valued | deleted | copied, export, cls, location?, rotation?,
    before?, relative?, values?, id?, source?, template?, podIndex?)]), as native_effects.apply returns its own. A copy
    (SP7) is its template cloned with its components (native_copy.clone_actor), placed, given its pod index (a pod's)
    and its values; a delete leaves its slot in the level's list empty (native_copy.empty_slots, by the caller)."""
    if not ops or not any(ops.get(k) for k in ('moves', 'values', 'deletes', 'copies')):
        return [], set(), []
    import native_copy
    walker = native_copy.Walker(p, g)
    listed = set(native_copy.level_actors(p))
    record, moved, gone, clones = [], {}, set(), []
    for m in ops.get('moves') or []:
        i = lane_actor(p, m['name'], listed)
        if i in moved:
            raise ValueError('%s is moved twice' % m['name'])
        # (where the map places it: a spawn point of a prefab takes its turn from its archetype, F-317)
        before = native_copy.placed_pose(p, i)
        if 'box' in m:
            # a no-spawn volume stretched over its box in place, unturned
            if spawn_kind(p.cls(i)) != 'noSpawn':
                raise ValueError('%s is %s: only a no-spawn volume is moved by a box' % (m['name'], p.cls(i)))
            box = [float(v) for v in m['box']]
            loc, scale = native_copy.volume_pose(p, i, pairs(box))
            moved[i] = (loc, [0, 0, 0])
            record.append(dict(actor=m['name'], how='moved', export=i, cls=p.cls(i), location=loc, rotation=[0, 0, 0],
                               box=box, scale=scale, before=dict(location=before[0], rotation=before[1],
                                                                 scale=list(p.own(i, 'DrawScale3D', [1.0, 1.0, 1.0])))))
            continue
        loc, rot = [float(v) for v in m['location']], [int(v) for v in m['rotation']]
        moved[i] = (loc, rot)
        record.append(dict(actor=m['name'], how='moved', export=i, cls=p.cls(i), location=loc, rotation=rot,
                           before=dict(location=before[0], rotation=before[1])))
    for r in record:
        i, (loc, rot) = r['export'], moved[r['export']]
        # the turn is written where the point saves its own or it changes; one it keeps stays its archetype's
        rotation = rot if (p.own(i, 'Rotation') is not None or rot != r['before']['rotation']) else None
        if 'box' in r:
            native_copy.set_pose(walker, g, p, i, loc, rotation)
            _set_scale(walker, g, p, i, r['scale'])
            continue
        relative = _relative(p, i, loc, moved)
        if relative is not None:
            r['relative'] = [round(v, 4) for v in relative]
        native_copy.set_pose(walker, g, p, i, loc, rotation, relative)
    valued = set()
    for v in ops.get('values') or []:
        i = lane_actor(p, v['name'], listed)
        valued.add(i)
        written = set_values(g, p, i, v.get('spawn') or {}, walker)
        record.append(dict(actor=v['name'], how='valued', export=i, cls=p.cls(i), values=written))
    for d in ops.get('deletes') or []:
        i = lane_actor(p, d['name'], listed)
        if i in moved or i in valued or i in gone:
            raise ValueError('%s is deleted and also moved, given values or deleted again' % d['name'])
        gone.add(i)
        record.append(dict(actor=d['name'], how='deleted', export=i, cls=p.cls(i)))
    events = scene_metadata.pod_events(p) if any(c.get('podIndex') is not None for c in ops.get('copies') or []) else {}
    for c in ops.get('copies') or []:
        # (a template the edit deletes is still in the package, off the level's list: a cleared map's new pods copy it)
        if c.get('kind') == 'noSpawn':
            made = copy_volume(g, p, c, listed)
            written = set_values(g, p, made['export'], c.get('spawn') or {}, walker, like=made['template'], kind='noSpawn')
            clones.append(made['export'])
            record.append(dict(actor=c['name'], id=c.get('id'), source=c.get('source'), how='copied', export=made['export'],
                               template=made['template'], mapping=made['mapping'], cls=VOLUME_CLASS, location=made['location'],
                               rotation=[0, 0, 0], box=[float(v) for v in c['box']], scale=made['scale'], values=written,
                               templateClass=p.cls(made['template'])))
            continue
        i = lane_actor(p, c['source'], listed)
        kind = spawn_kind(p.cls(i))
        if kind not in ('pod', 'meld') or (c.get('kind') and c['kind'] != kind):
            raise ValueError('%s copies %s (%s): only pods, Meld points and no-spawn volumes are copied' % (c['name'], c['source'], p.cls(i)))
        index = c.get('podIndex')
        if kind == 'pod' and (not isinstance(index, int) or isinstance(index, bool)):
            raise ValueError('%s is a copy of a pod and has no pod index' % c['name'])
        if kind == 'pod' and index in events:
            raise ValueError('%s would take pod index %d, which a pod event of the map names' % (c['name'], index))
        loc, rot = [float(v) for v in c['location']], [int(v) for v in c['rotation']]
        made = native_copy.clone_actor(g, p, i, loc, rot)
        n = made['actor']
        relative = _relative(p, i, loc, moved)
        if relative is not None:
            _set_like(walker, g, p, n, i, relative)
        written = set_values(g, p, n, c.get('spawn') or {}, walker, like=i, pod_index=index if kind == 'pod' else None)
        clones.append(n)
        record.append(dict(actor=c['name'], id=c.get('id'), source=c['source'], how='copied', export=n, template=i,
                           mapping=made['mapping'],
                           cls=p.cls(i), location=loc, rotation=rot, values=written,
                           **({'podIndex': index} if kind == 'pod' else {}),
                           **({'relative': [round(v, 4) for v in relative]} if relative is not None else {})))
    return clones, gone, record


def pairs(box):
    """A box [x0, y0, z0, x1, y1, z1] (the editor's) as native_copy's volumes take it: [x0, x1, y0, y1, z0, z1]."""
    return [box[0], box[3], box[1], box[4], box[2], box[5]]


def volume_template(p, listed):
    """The volume a new no-spawn volume is made from: the map's first listed, plain, unturned XComNoSpawnVolume with a
    brush (no retyping), else native_copy.rebuild_template's (retyped)."""
    import native_copy
    for path, i in sorted(p.by_name.items()):
        if (p.cls(i) == VOLUME_CLASS and path.startswith(PL) and '.' not in path[len(PL):] and i in listed
                and native_copy.plain_volume(p, i) and p.own(i, 'Brush', 0) > 0 and not any(p.own(i, 'Rotation', [0, 0, 0]))):
            return path[len(PL):]
    return native_copy.rebuild_template(p)


def copy_volume(g, p, c, listed):
    """A no-spawn volume's copy (`source` its template's name) or a new one (`source` None) over box c['box']:
    native_copy.add_volume's record."""
    import native_copy
    source = c.get('source')
    if source is not None:
        i = lane_actor(p, source, listed)
        if spawn_kind(p.cls(i)) != 'noSpawn':
            raise ValueError('%s copies %s (%s), which is no no-spawn volume' % (c['name'], source, p.cls(i)))
        if not native_copy.plain_volume(p, i) or p.own(i, 'Brush', 0) <= 0:
            source = None       # (no brush of its own to stretch: one of the map's plain volumes instead)
    box = [float(v) for v in c['box']]
    if not (box[3] > box[0] and box[4] > box[1] and box[5] > box[2]):
        raise ValueError('%s has an empty box %s' % (c['name'], box))
    return native_copy.add_volume(g, p, pairs(box), VOLUME_CLASS, source or volume_template(p, listed))


def _set_scale(walker, g, p, index, scale):
    import native_lights
    e = p.exports[index - 1]
    data = bytearray(g.export_data(index))
    start = legacy_props.props_start(p.data, e, p.names) - e['off']
    data = native_lights.set_property(walker, g, data, start, 'DrawScale3D', 'StructProperty', 'Vector', struct.pack('<3f', *scale))
    g.relocate(index, bytes(data))


def _relative(p, i, loc, moved):
    """A based actor's relative place for world place `loc`, worked from where its base stands after the edit (a base
    this lane moves too: its new place); None for an actor that saves no base or relative place."""
    import native_copy
    base = p.own(i, 'Base', 0)
    if not (isinstance(base, int) and base > 0 and p.own(i, 'RelativeLocation') is not None):
        return None
    b_loc, b_rot = moved.get(base) or native_copy.placed_pose(p, base)
    return spawns.turn([loc[j] - b_loc[j] for j in range(3)], -b_rot[1])


def _set_like(walker, g, p, index, like, relative):
    """A copy's relative place written on export `index` of `g`, laid out as its template `like` of `p`."""
    import native_lights
    e = p.exports[like - 1]
    data = bytearray(g.export_data(index))
    start = legacy_props.props_start(p.data, e, p.names) - e['off']
    data = native_lights.set_property(walker, g, data, start, 'RelativeLocation', 'StructProperty', 'Vector',
                                      struct.pack('<3f', *relative))
    g.relocate(index, bytes(data))


def read_value(q, i, key):
    """A spawn value as the written map `q` (package.Package) has it on actor `i`, or None where it saves none."""
    prop = SPAWN_VALUES[key][0]
    value = q.own(i, prop)
    if key == 'difficulty' and value is not None:
        value = str(value)
        return value[len(DIFFICULTY_PREFIX):] if value.startswith(DIFFICULTY_PREFIX) else value
    if SPAWN_VALUES[key][1] == 'BoolProperty' and value is not None:
        return bool(value)
    return value


def verify(q, record, p=None):
    """The lane read back from the written map `q`: a moved point at its pose and still listed, a valued one with each
    value it was given, a deleted one off the level's list, a copy listed at its pose with its pod index and values
    and, given the map before the edit `p`, its template byte for byte as it was. Raises ValueError at the first thing
    that isn't so."""
    import native_copy
    listed = set(native_copy.level_actors(q))
    for r in record:
        i = r['export']
        if r['how'] == 'deleted':
            if i in listed:
                raise ValueError("%s is still on the level's list after its delete" % r['actor'])
            continue
        if i not in listed:
            raise ValueError("%s is off the level's list after the edit" % r['actor'])
        if r['how'] in ('moved', 'copied'):
            # (a turn left to the archetype reads back through it)
            loc, rot = native_copy.placed_pose(q, i)
            if any(abs(a - b) > 1e-3 for a, b in zip(loc, r['location'])) or rot != list(r['rotation']):
                raise ValueError('%s reads back at %s %s, not %s %s' % (r['actor'], loc, rot, r['location'], r['rotation']))
            if 'scale' in r:        # (a no-spawn volume: stretched over its box)
                scale = [float(v) for v in q.own(i, 'DrawScale3D', [1.0, 1.0, 1.0])]
                if any(abs(a - b) > 1e-4 for a, b in zip(scale, r['scale'])):
                    raise ValueError('%s reads back scaled %s, not %s' % (r['actor'], scale, r['scale']))
        if r['how'] in ('valued', 'copied'):
            for key, want in (r.get('values') or {}).items():
                got = read_value(q, i, key)
                if got != want:
                    raise ValueError('%s reads back %s = %r, not %r' % (r['actor'], key, got, want))
        if r['how'] == 'copied' and p is not None:
            t = r['template']
            if any(e['export'] == t and e['how'] in ('moved', 'valued') for e in record):
                continue        # (a template the same edit changes in place: copied from the map's own bytes)
            a, b = p.exports[t - 1], q.exports[t - 1]
            if q.data[b['off']:b['off'] + b['size']] != p.data[a['off']:a['off'] + a['size']]:
                raise ValueError('%s, the template of %s, changed' % (r['source'], r['actor']))


def main(argv=None):
    import package_grow
    from package import Package
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 3:
        print(__doc__)
        return 2
    src, edit, out = argv
    zones = json.loads(Path(edit).read_text(encoding='utf-8')).get('landingZones')
    p = Package(src)
    g = package_grow.Grower(str(src))
    report, volumes = apply(g, p, zones or {})
    import native_copy
    if volumes:
        native_copy.add_to_level(g, p, volumes)
    g.write(str(out))
    for m in report:
        print('%s (%s) to zone %s: %d actors moved' % (m['landing'], m['group'], m['zone'], len(m['actors'])))
    return 0


if __name__ == '__main__':
    sys.exit(main())
