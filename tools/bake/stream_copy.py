"""A streamed package copied for a variant, with some of its actors taken out (private/plans/done/cars-doors-ladders-plan.md,
section 3.6, step G6).

LWR's patches, which every record of their map keeps streaming, hold hidden pieces that stand in for the map's own:
patch_bar holds a hidden ladder beside each of the bar's two. The game makes a climb for any ladder of any loaded
level, so a bar ladder moved or deleted would still climb where it stood. The variant streams this copy instead
(the Build's manifest, replaceStreams): the named actors' slots in its persistent level's actor list are emptied, as
the map's own hidden pieces are (native_copy.empty_slots), so the game never spawns them. Nothing else changes. The
same takes out Long War's hidden cover blocks whose map pieces a project deletes or moves (tools/viewer/cover_helpers.py,
KNOWN-BUGS.md KB-39): patch_bar's on the Bar's dumpsters and vans.

A mission's stream is copied the same way when the project moves its objects (private/plans/done/mission-types-plan.md,
Part E): each named actor's Location and Rotation are set in place (`--moves`: a JSON list of {actor, location,
rotation}), so every reference to it holds (the Kismet's variables, the wave system's groups, the handlers' lists),
and an actor based on another (a RelativeLocation and a Base) gets its RelativeLocation from its base's pose. The
copy is streamed by the variant's records for that mission alone, so the Switch String entries naming the base map
(the DLC streams' branches by map, F-45's kind) name the variant (`--base`, `--variant`), as an intro copy's do.
`tile_boxes` gives the Build the world boxes of the moved pieces that touch the game's tiles, before and after: the
base map's baked tiles are rebuilt at the old place and seeded and rebuilt at the new one (native_copy.py
--copies' streamTiles).

A mission's stream is copied the same way when a clear of the map's triggers finds in it what only speaks (the fixes
batch plan, C2; tools/viewer/kismet_talk.py, the Build's talk_plan): `--clear-talk` names a JSON record {events,
sight, volumes}: the events switched off (bEnabled false, native_copy.switch_off, named by their path under the level),
the sight points and trigger volumes out of the level's list. The mission's own script is left whole.

The EXALT missions plan (private/plans/todo/exalt-missions-plan.md, Parts C and F) adds, in the same copy:
- a move with a `box` ([x0, y0, z0, x1, y1, z1], the editor's): a volume (a hold area's capture volume, a trigger
  volume) stretched over the box, its brush scaled (Location and DrawScale3D, unturned: native_copy.volume_pose), as a
  no-spawn volume's is; a capture volume's scale goes on its brush component, so the border the game draws is the
  box's (native_copy.stretch_brush, F-365);
- `--values`: a JSON list of {actor, values}: a hold area's turns to capture and place in the order, an array's
  hacked and nearby events (STREAM_VALUES), each property set on the actor;
- `--adds`: a JSON list of {name, source, location, rotation, values?}: an array cloned from one of the level's
  (native_copy.clone_actor, with its components), placed, given its values, and added to the level's list.
An array's meshes come from its class's defaults in the game's script package, not from the level, so the tiles it
fills are its class's footprint (CLASS_FOOTPRINTS: the base maps save one tile column, two levels, as filled under
each array) for tile_boxes.

The EXALT stages plan (private/plans/todo/exalt-stages-plan.md, Part D) adds:
- a drop-in point (XComSpawnPoint_Alien) among `--adds`, {name, source, location, rotation} with no values: cloned
  as an array is, with its unit type, and listed; it fills no tile;
- `--waves`: a JSON list of {system, set, points}: a wave system of the level (as XComWaveSystem_0), one of its sets
  (from 1) and the points its reinforcements drop onto, each a drop-in point of the level (as XComSpawnPoint_Alien_12)
  or the `name` of one of this run's adds. Every wave of the set gets the points, shared out among its groups in turn
  (point k to group k mod the wave's groups, in the given order: a group may get none, and then brings nobody, F-340);
  the groups' origins and the other sets stay as they are (wave_lists.py writes the nested lists). The copy is read
  back (mission_metadata.wave_sets) and refused where a rewritten group's points differ from what was asked.
A copy with moves, adds or rewritten waves is the variant's alone, so its Switch String entries naming `base` name
`variant` (the mission levels read so far have none).

An added EXALT kind's level (KNOWN-BUGS.md KB-72, F-383) gets `--removes`: a JSON list of tags, the variant's own
landings' (stream_edits.landing_tag), each removed by a Remove Actor chained behind the level's own removal of
`deleteme` as it loads (landing_removals.add, read back by landing_removals.verify), so that level, and no other,
takes the map's landings and its own plays.

The patch levels plan (private/plans/todo/patch-levels-plan.md, Part D) copies Long War's patch levels the same way:
its pieces and ladders moved (`--moves`) and deleted (`--hide`), each set in place so every reference of the level's
script holds; and `--areas`: a JSON list of {actor, centre, radius}, each rework area (an XComRebuildWorldDataVolume)
given the sphere the battle reads about that centre with that radius (area_pose: its Location, and its DrawScale3D
times the ratio of the reach asked to its own, its proportions and turn kept), read back with
native_copy.volume_sphere. A deleted part that touches the tiles gives tile_boxes its old box, as a deleted array does.
Part E adds `--script script.json`: the level's script switched off ({off: true, events}) or some of its changes cut
out of its flow ({skip: [edit]}), the native edit's streamScripts[level] as the compiler wrote it
(tools/bake/kismet_skip.py: skip, then verify on the copy read back). The same copy takes the helpers the compiler
hides by itself, and the parts and areas the project edits, beside the script's edits; a mission level's copy is made
as before (its clear of what only speaks is kismet_talk's, never this).

  python -B tools/bake/stream_copy.py <stream.upk> <copy.upk> [--hide XComLadder_11 ...] [--moves moves.json]
                                      [--base <map> --variant <variant>] [--clear-talk talk.json]
                                      [--values values.json] [--adds adds.json] [--waves waves.json]
                                      [--areas areas.json] [--script script.json] [--report report.json]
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

PL = native_copy.PL
# the values a project sets on a mission level's actors: name -> (property, type)
STREAM_VALUES = {
    'turnsToCapture': ('m_iTurnsToCapture', 'IntProperty'),
    'sequence': ('m_iCaptureSequenceIndex', 'IntProperty'),
    'hackedEvent': ('m_nOperativeActivatedRemoteEvent', 'NameProperty'),
    'nearbyEvent': ('m_nOperativeOperativeNearbyRemoteEvent', 'NameProperty'),
}
VALUE_CLASSES = {'turnsToCapture': 'XComCapturePointVolume', 'sequence': 'XComCapturePointVolume',
                 'hackedEvent': 'XComRadarArrayActor', 'nearbyEvent': 'XComRadarArrayActor'}
BOX_CLASSES = ('XComCapturePointVolume', 'TriggerVolume')
ADD_CLASSES = ('XComRadarArrayActor', 'XComSpawnPoint_Alien')
POINT_CLASS = 'XComSpawnPoint_Alien'        # a wave group's destination (a drop-in point)
# what a class whose meshes its defaults give fills of the game's tiles, about its place: (half across, below, above)
CLASS_FOOTPRINTS = {'XComRadarArrayActor': (40.0, 0.0, 120.0)}


def level_actor(p, name, src):
    """The export of actor `name` (as XComLadder_11) of the package's persistent level, or a ValueError."""
    level = p.by_name.get('TheWorld.PersistentLevel')
    if level is None:
        raise ValueError(f'{Path(src).name} has no persistent level')
    i = p.by_name.get(PL + name)
    if i is None or p.exports[i - 1]['outer'] != level:
        raise ValueError(f'{Path(src).name} has no actor {name} in its level')
    return i


def move_actors(g, p, moves, src):
    """Each move ({actor, location, rotation}) set in place: Location and Rotation (added where the actor saves
    none), and an actor's RelativeLocation from its Base's pose (the base's new one when it moves too). A move with a
    `box` stretches a volume over it (box_volume). Returns the report's rows."""
    import native_spawns
    import spawns
    walker = native_copy.Walker(p, g)
    poses = {level_actor(p, m['actor'], src): m for m in moves}
    rows = []
    for i, m in poses.items():
        old = native_copy.placed_pose(p, i)
        if m.get('box') is not None:
            rows.append(box_volume(walker, g, p, i, m, old, src))
            continue
        location, rotation = [float(v) for v in m['location']], [int(v) for v in m['rotation']]
        relative = None
        base = p.own(i, 'Base', 0)
        if base and base > 0 and p.own(i, 'RelativeLocation') is not None:
            b = poses.get(base)
            b_loc, b_turn = (b['location'], b['rotation']) if b else native_copy.placed_pose(p, base)
            b_yaw = b_turn[1]
            relative = spawns.turn([location[k] - b_loc[k] for k in range(3)], -b_yaw)
        native_copy.set_pose(walker, g, p, i, location, rotation if list(rotation) != list(old[1]) or p.own(i, 'Rotation') is not None
                             else None, relative)
        rows.append(dict(actor=m['actor'], export=i, old=dict(location=list(old[0]), rotation=list(old[1])),
                         new=dict(location=location, rotation=rotation),
                         **({'relative': [round(v, 4) for v in relative]} if relative is not None else {})))
    return rows


def box_volume(walker, g, p, i, m, old, src):
    """A volume (BOX_CLASSES) stretched over the move's box [x0, y0, z0, x1, y1, z1], unturned: its Location and
    DrawScale3D (native_copy.volume_pose, its own DrawScale kept), as a no-spawn volume's; a hold area's capture
    volume with the stretch on its brush component's Scale3D instead, its actor unscaled, so the border the game draws
    from the brush's bounds is the box's (native_copy.stretch_brush, F-365). The report's row."""
    import native_spawns
    if p.cls(i) not in BOX_CLASSES:
        raise ValueError(f"{m['actor']} is {p.cls(i)}: only a capture volume or a trigger volume is sized by a box")
    box = [float(v) for v in m['box']]
    if not (box[3] > box[0] and box[4] > box[1] and box[5] > box[2]):
        raise ValueError(f"{m['actor']} has an empty box {box}")
    location, scale = native_copy.volume_pose(p, i, native_spawns.pairs(box))
    native_copy.set_pose(walker, g, p, i, location, [0, 0, 0] if any(old[1]) else None)
    if p.cls(i) == 'XComCapturePointVolume':
        native_copy.stretch_brush(walker, g, p, i, scale)
    else:
        native_spawns._set_scale(walker, g, p, i, scale)
    return dict(actor=m['actor'], export=i, old=dict(location=list(old[0]), rotation=list(old[1]),
                                                     scale=list(p.own(i, 'DrawScale3D', [1.0, 1.0, 1.0]))),
                new=dict(location=location, rotation=[0, 0, 0], scale=scale), box=box)


def value_raw(g, key, value):
    """(property, type, bytes) of a STREAM_VALUES value: a whole number as 4 bytes, a name as its index in `g`'s name
    table and number 0."""
    prop, kind = STREAM_VALUES[key]
    if kind == 'IntProperty':
        if not isinstance(value, int) or isinstance(value, bool):
            raise ValueError(f'{key} must be a whole number, not {value!r}')
        return prop, kind, struct.pack('<i', value)
    if not isinstance(value, str) or not value:
        raise ValueError(f'{key} must be a name, not {value!r}')
    return prop, kind, struct.pack('<ii', g.name(value), 0)


def set_values(walker, g, p, index, values, like=None):
    """Values ({name: value}, STREAM_VALUES) written on actor `index` of `g` (a clone laid out as its template `like`
    of `p`). Returns what was written."""
    import props as legacy_props
    import native_lights
    like = like or index
    cls = p.cls(like)
    wrong = sorted(k for k in values if VALUE_CLASSES.get(k) != cls)
    if wrong:
        raise ValueError(f'{p.name(like)} ({cls}) has no value {", ".join(wrong)}')
    e = p.exports[like - 1]
    data = bytearray(g.export_data(index))
    start = legacy_props.props_start(p.data, e, p.names) - e['off']
    for key in sorted(values):
        prop, kind, raw = value_raw(g, key, values[key])
        data = native_lights.set_property(walker, g, data, start, prop, kind, None, raw)
    g.relocate(index, bytes(data))
    return dict(values)


def add_actors(walker, g, p, adds, src):
    """Each add ({name, source, location, rotation, values?}): the level's actor `source` (ADD_CLASSES: an array, or a
    drop-in point, which takes no values) cloned with its components, placed and given its values. Returns (the clones'
    exports, the report's rows)."""
    clones, rows = [], []
    for a in adds:
        i = level_actor(p, a['source'], src)
        if p.cls(i) not in ADD_CLASSES:
            raise ValueError(f"{a['name']} copies {a['source']} ({p.cls(i)}): only an array or a drop-in point is added "
                             "to a mission's level")
        location, rotation = [float(v) for v in a['location']], [int(v) for v in a['rotation']]
        made = native_copy.clone_actor(g, p, i, location, rotation)
        written = set_values(walker, g, p, made['actor'], a.get('values') or {}, like=i) if a.get('values') else {}
        clones.append(made['actor'])
        rows.append(dict(name=a['name'], source=a['source'], export=made['actor'], location=location, rotation=rotation,
                         values=written))
    return clones, rows


def wave_points(p, row, added, gone, src):
    """The exports of a `--waves` row's points, in its order: an add's clone (by its `name`; `added` are add_actors'
    rows), else a drop-in point of the level that is not taken out (`gone`, exports). A ValueError for anything else,
    or a point named twice."""
    names = row.get('points')
    if not isinstance(names, list) or not all(isinstance(n, str) and n for n in names):
        raise ValueError(f"{row.get('system')} set {row.get('set')}: its points must be a list of names, not {names!r}")
    if len(set(names)) != len(names):
        raise ValueError(f"{row['system']} set {row['set']} names a point twice: {names}")
    clones = {a['name']: a for a in added}
    out = []
    for name in names:
        if name in clones:
            source = level_actor(p, clones[name]['source'], src)
            if p.cls(source) != POINT_CLASS:
                raise ValueError(f"{name} is a copy of {clones[name]['source']} ({p.cls(source)}), not a drop-in point")
            out.append(clones[name]['export'])
            continue
        i = level_actor(p, name, src)
        if p.cls(i) != POINT_CLASS:
            raise ValueError(f'{name} is {p.cls(i)}, not a drop-in point')
        if i in gone:
            raise ValueError(f'{name} is taken out of the level and named a point of {row["system"]} set {row["set"]}')
        out.append(i)
    return out


def rewrite_waves(walker, g, p, waves, added, gone, src):
    """Each `--waves` row ({system, set, points}): every wave of that set of the wave system given the points, shared
    out among its groups in turn (wave_lists.stage_lists: point k to group k mod the wave's groups, those that send an
    event when they spawn first), the groups' origins
    and the other sets kept, and the system's m_arrAlienSets written back (native_lights.set_property, which sizes its
    tag). `added` are add_actors' rows, `gone` the exports taken out. Returns the report's rows: {system, set, points
    (as given), exports ([[export] per group] per wave)}."""
    import native_lights
    import props as legacy_props
    import wave_lists
    if len({a['name'] for a in added}) != len(added):
        raise ValueError('two adds share a name: %s' % sorted(a['name'] for a in added))
    asked, seen = {}, set()
    for k, row in enumerate(waves):
        number = row.get('set')
        if not isinstance(number, int) or isinstance(number, bool) or number < 1:
            raise ValueError(f"{row.get('system')}: a set is a number from 1, not {number!r}")
        i = level_actor(p, str(row.get('system')), src)
        if p.cls(i) != 'XComWaveSystem':
            raise ValueError(f"{row['system']} is {p.cls(i)}, not a wave system")
        if (i, number) in seen:
            raise ValueError(f"{row['system']} set {number} is given twice")
        seen.add((i, number))
        asked.setdefault(i, []).append((k, row, wave_points(p, row, added, gone, src)))
    rows = {}
    for i, items in asked.items():
        e = p.exports[i - 1]
        data = bytearray(g.export_data(i))
        start = legacy_props.props_start(p.data, e, p.names) - e['off']
        found = next(((v, size) for prop, kind, _, v, size in walker.walk(bytes(data), start, len(data))
                      if prop == 'm_arrAlienSets[0]' and kind == 'ArrayProperty'), None)
        if found is None:
            raise ValueError(f'{p.name(i)} saves no wave sets')
        v, size = found
        shape = wave_lists.read(data, g.names, v, v + size)
        sends = wave_lists.events(data, g.names, v, v + size)
        lists = {}
        for k, row, refs in items:
            if row['set'] > len(shape):
                raise ValueError(f"{row['system']} has {len(shape)} sets, not a set {row['set']}")
            mine = wave_lists.stage_lists(shape, row['set'] - 1, refs, sends)
            lists.update(mine)
            rows[k] = dict(system=row['system'], set=row['set'], points=list(row['points']),
                           exports=[[mine[(row['set'] - 1, w, n)] for n in range(len(groups))]
                                    for w, groups in enumerate(shape[row['set'] - 1])])
        value = wave_lists.rewrite(bytes(data), g.names, lists, v, v + size)
        data = native_lights.set_property(walker, g, data, start, 'm_arrAlienSets', 'ArrayProperty', None, value)
        g.relocate(i, bytes(data))
    return [rows[k] for k in sorted(rows)]


def check_waves(q, waved):
    """The copy `q` read back (mission_metadata.wave_sets): each rewritten set's groups list the points asked, by
    name (a clone's own name in the copy), and as the raw references the game reads (wave_lists.read): the exports
    asked and nothing besides, so a list left empty holds no reference at all (the export's reader passes over a null
    one: Codex review 16). Each row's `exports` become `waves` ([[name] per group] per wave); a ValueError where the
    copy differs."""
    import mission_metadata
    import props as legacy_props
    import wave_lists
    sets = {(s['system'], s['set']): s for s in mission_metadata.wave_sets(q)}
    raw = {}
    for row in waved:
        i = q.by_name.get(PL + row['system'])
        if i not in raw:
            e = q.exports[i - 1]
            data = bytes(q.data[e['off']:e['off'] + e['size']])
            tags, _ = legacy_props.read_tags(data, legacy_props.props_start(q.data, e, q.names) - e['off'], len(data), q.names)
            v, size = next(((v, size) for name, kind, _, _, v, size in tags if name == 'm_arrAlienSets' and kind == 'ArrayProperty'),
                           (None, 0))
            raw[i] = [] if v is None else wave_lists.read(data, q.names, v, v + size)
        shape = raw[i][row['set'] - 1] if row['set'] <= len(raw[i]) else None
        have = None if shape is None else [[[] if group is None else list(group) for group in wave] for wave in shape]
        if have != row['exports']:
            raise ValueError(f"the copy's {row['system']} set {row['set']} holds the references {have}, not {row['exports']}")
    for row in waved:
        want = [[[q.name(x).rsplit('.', 1)[-1] for x in group] for group in wave] for wave in row.pop('exports')]
        got = sets.get((row['system'], row['set']))
        have = None if got is None else [[[x.rsplit('.', 1)[-1] for x in group['points']] for group in wave['groups']]
                                         for wave in got['waves']]
        if have != want:
            raise ValueError(f"the copy has {row['system']} set {row['set']}'s points as {have}, not {want}")
        row['waves'] = want


AREA_CLASS = 'XComRebuildWorldDataVolume'
AREA_SLACK = 1.0            # how near the copy's area must read back to the centre and reach asked (units)


def area_pose(p, i, centre, radius):
    """(location, DrawScale3D) that give the rework area `i` (a rebuild volume) the sphere the battle reads (its
    centre, its radius: native_copy.volume_sphere) about `centre` with `radius`: its own scale times the ratio of the
    radius asked to its own, so its proportions and its turn are kept and its brush's box (what a chooser of the
    level's script tests) grows or shrinks about the centre as the editor draws it (the patch levels plan, D3). A
    turned volume about an off-centre brush is a ValueError, as volume_sphere's."""
    _, old = native_copy.volume_sphere(p, i)
    if not old > 0:
        raise ValueError(f'{p.name(i)} has no reach to scale')
    k = float(radius) / old
    own = [float(v) for v in p.own(i, 'DrawScale3D', [1.0, 1.0, 1.0])]
    scale = [v * k for v in own]
    origin, _ = native_copy.brush_bounds(p, i)
    uniform = float(p.own(i, 'DrawScale', 1.0) or 1.0)
    if any(p.own(i, 'Rotation', [0, 0, 0])):
        location = [float(v) for v in centre]
    else:
        location = [float(centre[j]) - scale[j] * uniform * origin[j] for j in range(3)]
    return location, scale


def place_areas(walker, g, p, areas, src):
    """Each `--areas` row ({actor, centre, radius}, the editor's: the cube the battle reworks, centre ± radius) set in
    place on its rebuild volume: its Location, and its DrawScale3D where its reach changes (area_pose). Returns the
    report's rows."""
    import native_spawns
    rows = []
    for a in areas:
        i = level_actor(p, a['actor'], src)
        if p.cls(i) != AREA_CLASS:
            raise ValueError(f"{a['actor']} is {p.cls(i)}, not a rework area ({AREA_CLASS})")
        centre, radius = [float(v) for v in a['centre']], float(a['radius'])
        if not radius > 0:
            raise ValueError(f"{a['actor']} is given no reach ({radius})")
        old = native_copy.volume_sphere(p, i)
        location, scale = area_pose(p, i, centre, radius)
        native_copy.set_pose(walker, g, p, i, location, None)
        if abs(radius - old[1]) > 1e-6:
            native_spawns._set_scale(walker, g, p, i, scale)
        rows.append(dict(actor=a['actor'], export=i, old=dict(centre=[round(v, 3) for v in old[0]], radius=round(old[1], 3)),
                         new=dict(centre=centre, radius=radius), location=[round(v, 4) for v in location],
                         scale=[round(v, 6) for v in scale]))
    return rows


def footprint_box(p, i, location):
    """The tiles a class whose meshes its defaults give fills (CLASS_FOOTPRINTS), as a world box [x0, x1, y0, y1, z0,
    z1] about `location`; None for another class."""
    f = CLASS_FOOTPRINTS.get(p.cls(i))
    if f is None:
        return None
    half, below, above = f
    return [location[0] - half, location[0] + half, location[1] - half, location[1] + half,
            location[2] - below, location[2] + above]


def tile_boxes(src, moves, adds=(), hides=()):
    """The moved actors of stream `src` that touch the game's tiles (native_copy.touches_tiles: a mesh that collides,
    a power node, the bomb, an objective's mesh, or one that fills its tiles by its walking though it collides with
    nothing): [{actor, old, new}], each a world box [x0, x1, y0, y1, z0, z1] at the actor's old and new
    pose. The base map's tiles are rebuilt under the old box and seeded and rebuilt under the new one. An added array
    (`adds`) has no old box; a hidden actor (`hides`, names) whose class fills tiles by its footprint (a deleted array),
    or that has a mesh and touches the tiles (a part of a Long War patch level the project deletes: the patch levels
    plan, D3), has no new one: the tiles where it stood are rebuilt without it."""
    p = lighting.Package(src)
    out = []
    for m in moves:
        i = level_actor(p, m['actor'], src)
        old = native_copy.placed_pose(p, i)
        if m.get('box') is None and footprint_box(p, i, old[0]) is not None:
            out.append(dict(actor=m['actor'], old=footprint_box(p, i, list(old[0])),
                            new=footprint_box(p, i, [float(v) for v in m['location']])))
            continue
        if m.get('box') is not None or not (native_copy.has_mesh(p, i) and native_copy.touches_tiles(p, i)):
            continue
        out.append(dict(actor=m['actor'], old=native_copy.piece_box(p, i, list(old[0]), list(old[1])),
                        new=native_copy.piece_box(p, i, [float(v) for v in m['location']], [int(v) for v in m['rotation']])))
    # an added array fills tiles where it stands, and nothing stood there before (old None: nothing to rebuild)
    for a in adds:
        i = level_actor(p, a['source'], src)
        box = footprint_box(p, i, [float(v) for v in a['location']])
        if box is not None:
            out.append(dict(actor=a['name'], old=None, new=box))
    # a deleted array leaves the tiles the base map saved as filled under it (new None: nothing stands there now)
    for name in hides:
        i = level_actor(p, name, src)
        at = native_copy.placed_pose(p, i)
        box = footprint_box(p, i, list(at[0]))
        if box is None and native_copy.has_mesh(p, i) and native_copy.touches_tiles(p, i):
            box = native_copy.piece_box(p, i, list(at[0]), list(at[1]))
        if box is not None:
            out.append(dict(actor=name, old=box, new=None))
    return out


def talk_events(p, paths, src):
    """The export of each sequence event `paths` names (its path under the persistent level, as
    Main_Sequence.SeqEvent_Touch_3), or a ValueError."""
    out = {}
    for path in paths:
        i = p.by_name.get('TheWorld.PersistentLevel.' + path)
        if i is None or not p.cls(i).startswith('SeqEvent'):
            raise ValueError(f'{Path(src).name} has no sequence event {path}')
        out[path] = i
    return out


def make(src, dst, hides, moves=(), base=None, variant=None, clear_talk=None, values=(), adds=(), waves=(), areas=(),
         script=None, removes=()):
    """<dst>: <src> with the actors `hides` (names in its persistent level, as XComLadder_11) out of its level's actor
    list, the actors `moves` names moved in place, and, with `base` and `variant` and moves, adds or waves, the Switch
    String entries naming `base` naming `variant`. `clear_talk` ({events, sight, volumes}, kismet_talk's plan of the
    level): what only speaks taken, the events switched off and the sight points and trigger volumes out of the level's
    list. `values` ([{actor, values}]) set on the level's actors, `adds` ([{name, source, location, rotation, values?}])
    arrays and drop-in points cloned into its list, `waves` ([{system, set, points}]) sets' points rewritten
    (rewrite_waves, after the adds, whose names they may give). `areas` ([{actor, centre, radius}]) a patch level's
    rework areas placed and sized (place_areas), each read back (native_copy.volume_sphere) to its centre and reach
    within AREA_SLACK. `script` ({off, events} or {skip: [edit]}, the compiler's streamScripts[level]) a patch level's
    script switched off or its changes cut (kismet_skip.skip), read back (kismet_skip.verify). `removes` ([tag]) the
    tags the level removes as it loads besides its own (landing_removals.add, read back). Returns the report:
    source, copy, hidden [{name, export}], moved, renamed, talk ({events, sight, volumes} as taken), valued, added, waves
    ([{system, set, points, waves: [[name] per group] per wave}]), areas ([{actor, export, old, new, location, scale,
    readBack}]), script (kismet_skip's record as read back, or None), removals (landing_removals' record as read back,
    or None), the list's length."""
    src, dst = Path(src), Path(dst)
    p = lighting.Package(src)
    talk = dict(dict(events=[], sight=[], volumes=[]), **(clear_talk or {}))
    gone = {name: level_actor(p, name, src) for name in list(hides) + list(talk['sight']) + list(talk['volumes'])}
    if set(gone) & {m['actor'] for m in moves}:
        raise ValueError('an actor is both moved and taken out: %s' % sorted(set(gone) & {m['actor'] for m in moves}))
    if set(gone) & {v['actor'] for v in values}:
        raise ValueError('an actor is both given values and taken out: %s' % sorted(set(gone) & {v['actor'] for v in values}))
    if set(gone) & {a['actor'] for a in areas} or {m['actor'] for m in moves} & {a['actor'] for a in areas}:
        raise ValueError('an area is both placed and moved or taken out: %s' % sorted(
            (set(gone) | {m['actor'] for m in moves}) & {a['actor'] for a in areas}))
    events = talk_events(p, talk['events'], src)
    g = package_grow.Grower(str(src))
    if gone:
        native_copy.empty_slots(g, p, set(gone.values()))
    if events:
        native_copy.switch_off(g, p, events.values())
    moved = move_actors(g, p, moves, src) if moves else []
    walker = native_copy.Walker(p, g) if values or adds or waves or areas else None
    placed = place_areas(walker, g, p, areas, src) if areas else []
    valued = [dict(actor=v['actor'], values=set_values(walker, g, p, level_actor(p, v['actor'], src), v['values']))
              for v in values]
    clones, added = add_actors(walker, g, p, adds, src) if adds else ([], [])
    if clones:
        native_copy.add_to_level(g, p, clones)
    waved = rewrite_waves(walker, g, p, waves, added, set(gone.values()), src) if waves else []
    renamed = []
    if (moves or adds or waves) and base and variant:
        import intro_copy
        renamed = intro_copy.rename_switches(g, p, base, variant)
    cut = None
    if script:
        import kismet_skip
        cut = kismet_skip.skip(g, p, script)
    removals = None
    if removes:
        import landing_removals
        removals = landing_removals.add(g, p, removes)
    dst.parent.mkdir(parents=True, exist_ok=True)
    writer = g.write(str(dst))
    q = lighting.Package(dst)
    left = [a for a in native_copy.level_actors(q) if a in gone.values()]
    if left:
        raise ValueError(f'the copy still lists {[q.name(a) for a in left]}')
    for row in moved:
        i = q.by_name[PL + row['actor']]
        at = q.own(i, 'Location', [0.0, 0.0, 0.0])
        if any(abs(at[k] - row['new']['location'][k]) > 1e-3 for k in range(3)):
            raise ValueError(f"the copy has {row['actor']} at {at}, not {row['new']['location']}")
    still = [path for path, i in events.items() if q.effective(i, 'bEnabled', True)]
    if still:
        raise ValueError(f'the copy still has {still} switched on')
    for row in valued:
        i = q.by_name[PL + row['actor']]
        for key, value in row['values'].items():
            if q.own(i, STREAM_VALUES[key][0]) != value:
                raise ValueError(f"the copy has {row['actor']}'s {key} as {q.own(i, STREAM_VALUES[key][0])!r}, not {value!r}")
    listed = set(native_copy.level_actors(q))
    for row in added:
        if row['export'] not in listed:
            raise ValueError(f"the copy does not list {row['name']}")
        row['actor'] = q.name(row['export']).rsplit('.', 1)[-1]
    check_waves(q, waved)
    for row in placed:
        c, r = native_copy.volume_sphere(q, q.by_name[PL + row['actor']])
        if abs(r - row['new']['radius']) > AREA_SLACK or any(abs(c[k] - row['new']['centre'][k]) > AREA_SLACK for k in range(3)):
            raise ValueError(f"the copy's {row['actor']} reworks {[round(v, 3) for v in c]} ± {r:.3f}, not "
                             f"{row['new']['centre']} ± {row['new']['radius']}")
        row['readBack'] = dict(centre=[round(v, 3) for v in c], radius=round(r, 3))
    if cut is not None:
        import kismet_skip
        cut = kismet_skip.verify(q, p, cut)
    if removals is not None:
        import landing_removals
        removals = landing_removals.verify(q, removals)
    return dict(source=str(src), sourceSha256=lighting.digest(src), copy=str(dst), copySha256=lighting.digest(dst),
                hidden=[dict(name=n, export=i) for n, i in sorted(gone.items()) if n in hides], moved=moved, renamed=renamed,
                talk=dict(events=sorted(events), sight=sorted(talk['sight']), volumes=sorted(talk['volumes'])),
                valued=valued, added=added, waves=waved, areas=placed, script=cut, removals=removals,
                actors=len(native_copy.level_actors(q)),
                writer=writer, tool=dict(path='tools/bake/stream_copy.py', sha256=lighting.digest(__file__)))


def main(argv=None):
    # (@FILE: arguments one a line, read from FILE; the Build hands the --hide list so, KB-30)
    a = argparse.ArgumentParser(description=__doc__.split('\n\n')[0], fromfile_prefix_chars='@')
    a.add_argument('src', type=Path, help='the streamed package, as patch_bar.upk')
    a.add_argument('dst', type=Path, help='the copy, as patch_bar_<variant>.upk')
    a.add_argument('--hide', action='append', default=[], help='an actor of its level to take out (repeat)')
    a.add_argument('--moves', type=Path, help='a JSON list of {actor, location, rotation}: actors moved in place')
    a.add_argument('--base', help='the base map whose name the copy\'s map switches name (with --moves)')
    a.add_argument('--variant', help='the variant\'s name, which they name instead')
    a.add_argument('--clear-talk', type=Path, help='a JSON record {events, sight, volumes}: what only speaks, taken')
    a.add_argument('--values', type=Path, help='a JSON list of {actor, values}: values set on the level\'s actors')
    a.add_argument('--adds', type=Path, help='a JSON list of {name, source, location, rotation, values?}: arrays and '
                   'drop-in points added')
    a.add_argument('--waves', type=Path, help='a JSON list of {system, set, points}: a wave set\'s points rewritten')
    a.add_argument('--areas', type=Path, help='a JSON list of {actor, centre, radius}: a patch level\'s rework areas placed '
                   'and sized')
    a.add_argument('--script', type=Path, help='a JSON record {off, events} or {skip: [edit]}: a patch level\'s script '
                   'switched off or some of its changes cut (tools/bake/kismet_skip.py)')
    a.add_argument('--removes', type=Path, help='a JSON list of tags the level removes as it loads besides its own: the '
                   'variant\'s own landings\' (tools/bake/landing_removals.py)')
    a.add_argument('--report', type=Path, help='write the report here too')
    args = a.parse_args(argv)
    moves = json.loads(args.moves.read_text(encoding='utf-8')) if args.moves else []
    talk = json.loads(args.clear_talk.read_text(encoding='utf-8')) if args.clear_talk else None
    values = json.loads(args.values.read_text(encoding='utf-8')) if args.values else []
    adds = json.loads(args.adds.read_text(encoding='utf-8')) if args.adds else []
    waves = json.loads(args.waves.read_text(encoding='utf-8')) if args.waves else []
    areas = json.loads(args.areas.read_text(encoding='utf-8')) if args.areas else []
    script = json.loads(args.script.read_text(encoding='utf-8')) if args.script else None
    removes = json.loads(args.removes.read_text(encoding='utf-8')) if args.removes else []
    if not args.hide and not moves and not talk and not values and not adds and not waves and not areas and not script \
            and not removes:
        a.error('nothing to do: give --hide, --moves, --clear-talk, --values, --adds, --waves, --areas, --script or '
                '--removes')
    report = make(args.src, args.dst, args.hide, moves, args.base, args.variant, clear_talk=talk, values=values, adds=adds,
                  waves=waves, areas=areas, script=script, removes=removes)
    if args.report:
        args.report.write_text(json.dumps(report, indent=1) + '\n', encoding='utf-8', newline='\n')
    said, cut = report['talk'], report['script']
    print(f"{args.dst.name}: {', '.join(h['name'] for h in report['hidden']) or 'nothing'} out of its level, "
          f"{len(report['moved'])} moved, {len(report['valued'])} given values, {len(report['added'])} added, "
          f"{len(report['waves'])} wave sets' points rewritten, {len(report['areas'])} rework areas placed, "
          f"{len(report['renamed'])} switches renamed"
          + (f", {len(said['events'])} events that only speak switched off, {len(said['sight'])} sight points and "
             f"{len(said['volumes'])} trigger volumes out" if talk else '')
          + ((f", its script off ({len(cut['off'])} events)" if cut.get('off') is not None else
              f", {len(cut['cut'])} script changes cut ({len(cut['links'])} links), {len(cut['unreached'])} ops no longer run")
             if cut else '') + f" ({report['actors']} slots)")


if __name__ == '__main__':
    main()
