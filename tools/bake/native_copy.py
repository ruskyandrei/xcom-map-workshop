"""A copy of a placed piece as a real piece of the map (baker plan step L4): new exports, by the growing writer.

The editor's copies are spawned at load by the patch and lit live, so they never look quite like the baked pieces
around them (F-52, F-56). This makes the copy in the map itself, as the level designer's copy would be:
- the piece's actor and every export under it (components, shadow maps, a destructible's damage actions and cues)
  are cloned as new exports (package_grow.py appends them), the children under the new actor;
- references among them are remapped to the clones: tagged object and component properties (also inside structs
  and arrays), and the mesh component's LOD records (shadow maps, lightmap textures);
- a piece lit per vertex (CLrgScout_Stonewall's vine, Temple Ship's door volumes) keeps its lightmap in the mesh
  component's own data: the clone owns its copy, with the samples' absolute offsets moved to where the clone lies
  (vertex_lightmaps, move_bulk_offsets). The relight writes textures only, so such a copy keeps its original's light;
- the new actor gets an unused name number and the copy's Location and Rotation (added to its properties when the
  original, at the default pose, saves none), and every clone that has a net
  index gets a fresh one (the package's net object count grows; a clone keeping its original's is a duplicate the game
  logs at every load, EXP-20 run 4b); its mesh components get VisibilityId -1, so the map's precomputed visibility, made
  for the original's place, doesn't cull them;
- the Level's actor list (its first native field: owner, count, actors) gets the new actor, the Level's export
  relocated to the end with the longer list (it holds no absolute offsets);
- the archetypes stay shared: they are exports of the map (outside the level), as the originals use them.

The copy also gets its tiles (cover, movement and line of sight), unless `--no-tiles`:
- the tiles it crosses above the ground get the seed bit 0x1 where the map's baked world data has nothing
  (`seed_tiles_under`, as tools/upk/seed_map.py plans a copy's tiles), so the game's tile rebuild re-checks them;
- an XComRebuildWorldDataVolume over them (`add_rebuild_volume`): the battle rebuilds the tiles inside every such
  volume once the level has loaded, and again after a saved game loads (XGBattle.DoWorldDataRebuild). It is a clone of
  one of the map's trigger volumes (its actor and brush component; the brush model stays shared), retyped, scaled
  and placed over the copy; the class, its default object and its brush component template become new imports.

With `--bake` the copy gets lighting of its own (`own_lighting`):
- its lightmap textures and its shadow maps' textures are cloned as new exports too (the cloned textures start as
  the original's bake), and the copy points at them;
- its lightmap lists any baked light that reaches only its new place (`extra_lights`), so that light is baked in;
- then relight.py runs on the grown map with `--native-copy`: the copy's own lightmap and shadow maps go from the
  original's light where it stands to the copy's where it stands, and the receivers around it (`--receivers-near`)
  get the copy's shadows. That writes the variant and its fixture manifest, which deploy_fixture.py deploys.
  `--edit-spec` adds an editor patch spec's hides (and posed copies) to that relight: the editor's Build makes its
  copies here and leaves its hidden pieces to the patch (tools/editor/build.py).
  The grown map, in <out dir>/grown, reads the original's texture caches through tfc-folder.txt beside it, and its
  name table holds the variant cache's name (--cache: the Build's <Map>_Lighting), which the relight writes into the
  textures it moves to that cache.
Without it, the copy reads the original's lightmap and shadow maps (EXP-20 run 2).

  python -B tools/bake/native_copy.py <map.upk> <out dir> <variant> --copy ACTOR X Y Z [YAW] [--copy ...]
      [--copies copies.json] [--no-tiles] [--bake --cache URB_BarFix_Lighting [--receivers-near 600] [--jobs N]
      [--edit-spec spec.json]]
  (or one copy as --actor NAME --at X Y Z [--yaw YAW]). copies.json is a list of {"actor", "location": [x, y, z],
  "rotation": [pitch, yaw, roll]}, as the editor's Build writes it. Copies with the same "assembly" (the compiler's: a
  car's parts, a door's leaf and frame) are one copy of it, cloned together so that they reference each other's
  clones, with one rebuild volume (clone_assembly, assembly_box). A ladder's copy carries its "ladder" ends ({foot,
  top} tiles, the compiler's): a small rebuild volume over its top tile goes first in the level's list, so the climb
  keeps both its links, and the built map's rebuild order is checked (ladder_order).
Hidden pieces leave every wall's fragment columns, and a door's copy joins the destination wall's (frac_columns.py's
edit_columns), a wall's copy among them; a fracturing piece's copy (a car's glass, a wall, a storey floor) takes its
own columns along, still listing the pieces copied with it by the same move (move_columns); a physics prop (KAsset) is
cloned as any piece is, its skeletal mesh lit live; a van takes its building and floor volumes along
(van_buildings, edit_van_building), and a moved or deleted van's go with it (hide_van_buildings): a van's building
follows its cab, and a van whose cab stands keeps its building, which lets go of the parts taken out (tidy_van_buildings);
every copy whose original is in a building floor's cutaway joins the floor it stands in (edit_floor_caches).

The editor's light edits ("lights" in copies.json: lights deleted, changed, added from a template light or the
built-in spot recipe, generated area lights following their pieces; private/plans/done/editor-lights-plan.md, 4.3 and 9.5) are
made by native_lights.py, in both modes. With --bake the added and changed placed lights join the lightmaps of the
receivers they reach (the copies' too), and the relight gets their before and after states (--light-edits).
"""
import argparse
import dataclasses
import json
import math
from pathlib import Path
import struct
import subprocess
import sys
import weakref

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'upk'))
sys.path.insert(0, str(HERE.parent / 'viewer'))
sys.path.insert(0, str(HERE))
import build_timing as bt  # noqa: E402
import lighting_records as lighting  # noqa: E402
import lightmap_fields  # noqa: E402
import lightmap_textures  # noqa: E402
import lightmap_writer  # noqa: E402
import package_grow  # noqa: E402
import piece_flags  # noqa: E402
import procs  # noqa: E402
import props as legacy_props  # noqa: E402
import scene_metadata  # noqa: E402
import seed_map  # noqa: E402
import world_links  # noqa: E402

PL = 'TheWorld.PersistentLevel.'
REF_KINDS = ('ObjectProperty', 'ComponentProperty', 'ClassProperty', 'InterfaceProperty')
# structs serialized as raw bytes, not tagged properties (UE3 immutable/native structs)
RAW_STRUCTS = {'Vector', 'Vector2D', 'Vector4', 'Rotator', 'Guid', 'Color', 'LinearColor', 'Plane', 'Quat', 'Box',
               'Matrix', 'IntPoint', 'TwoVectors', 'Sphere', 'BoxSphereBounds', 'InterpCurvePointFloat'}
MESH_COMPONENTS = ('StaticMeshComponent', 'FracturedStaticMeshComponent', 'XComMapEdMeshComponent')
# arrays of 4-byte values that hold no object references, though the Walker can't tell them from object arrays: a
# brush's convex hull data, a building's visibility group numbers, a deco component's per-instance bits (the cars,
# doors and ladders inventory found each read as references, private/plans/done/cars-doors-ladders-plan.md, step G2)
NOT_REFERENCES = ('FaceTriData', 'VisGroupIdxToHideWhenOccluding', 'PerInstanceBitfield',
                  # a fractured mesh component's painted fragments: bytes of 0 and 1, four to a value
                  'EditorPaintedVisibleFragments')
# a baked light that reaches a copy's new place joins its lightmap when its unshadowed light there peaks above this
# (flat light, the units of the lightmaps' decoded values; a lit texel is about 0.1 to 1)
EXTRA_LIGHT_MIN = 0.005
# the map's volume whose actor and brush component the rebuild volume is cloned from (a small box brush, no rotation)
REBUILD_TEMPLATE = 'TriggerVolume_0'
# where a map has no TriggerVolume_0 (URB_PoliceStation has no trigger volume at all; F-59), a plain volume of these
# classes in its persistent level, in this order: a rebuild volume of its own first (no retyping), then the classes
# with the fewest properties of their own. It must have a brush model to scale (URB_Demolition_EWI's camera blocking
# volumes have none; F-67). Act1_IntroLevel, the tutorial's map, has none of the first five with a brush: its
# lightmass importance volume, with no properties of its own, is the last resort (F-77)
REBUILD_FALLBACKS = ('XComRebuildWorldDataVolume', 'TriggerVolume', 'XComNoSpawnVolume', 'GameCameraBlockingVolume',
                     'XComCursorVolume', 'LightmassImportanceVolume')
SEED = 0x1


class Walker:
    """Tagged properties of an export's data: where each value lies, and which values are object references.

    With `g`, the growing package (package_grow.Grower) being written over the map `p`, names are read from the
    grower's table: the map's, then the ones added. A property whose name is new to the map is added there with an
    index past the end of the map's own table, so a walker of grown bytes needs it (review finding 37)."""

    def __init__(self, p, g=None):
        self.p = p
        self.names = p.names if g is None else g.names

    def name_at(self, b, at):
        i, n = struct.unpack_from('<ii', b, at)
        if not 0 <= i < len(self.names) or n < 0:
            return None
        return self.names[i] + (f'_{n - 1}' if n else '')

    def looks_tagged(self, b, at, end):
        if at + 8 > end:
            return False
        name = self.name_at(b, at)
        if name is None:
            return False
        if name == 'None':
            return True
        if at + 24 > end:
            return False
        kind = self.name_at(b, at + 8)
        return kind in legacy_props.PROP_TYPES

    def walk(self, b, at, end, path=''):
        """Yields (path, kind, subtype, value offset, size) for each tagged property from `at`; returns the offset
        after the closing None. The walk is props.tags' (bounded by `end`, with this walker's names; review finding
        52)."""
        it = legacy_props.tags(b, at, end, self.names)
        while True:
            try:
                name, kind, sub, index, v, size = next(it)
            except StopIteration as stop:
                return stop.value
            yield (f'{path}{name}[{index}]', kind, sub, v, size)

    def refs(self, b, at, end, path=''):
        """(path, offset) of every object reference in the tagged properties from `at`, nested structs and arrays
        included."""
        out = []
        for prop, kind, sub, v, size in list(self.walk(b, at, end, path)):
            if kind in REF_KINDS:
                out.append((prop, v))
            elif kind == 'DelegateProperty':
                out.append((prop, v))
            elif kind == 'StructProperty' and sub not in RAW_STRUCTS and self.looks_tagged(b, v, v + size):
                out += self.refs(b, v, v + size, prop + '.')
            elif kind == 'ArrayProperty' and size >= 4:
                count = struct.unpack_from('<i', b, v)[0]
                body, stop = v + 4, v + size
                if count and self.looks_tagged(b, body, stop):
                    pos = body
                    for k in range(count):
                        elem = []
                        gen = self.walk(b, pos, stop, f'{prop}({k}).')
                        try:
                            while True:
                                elem.append(next(gen))
                        except StopIteration as done:
                            after = done.value
                        out += self.refs(b, pos, after, f'{prop}({k}).')
                        pos = after
                elif count and size - 4 == 4 * count and prop.rsplit('.', 1)[-1].split('[')[0] not in NOT_REFERENCES:
                    for k in range(count):
                        out.append((f'{prop}({k})', body + 4 * k))
        return out

    def value(self, b, at, end, wanted):
        """Offset of the tagged property `wanted` (name[index]) value, or None."""
        for prop, kind, sub, v, size in self.walk(b, at, end):
            if prop == wanted:
                return v
        return None


def subtree(p, index):
    out = [index]
    for c in p.children.get(index, []):
        out += subtree(p, c)
    return out


def net_index_offset(p, index):
    """Where an export's NetIndex lies in its data: the 4 bytes before its tagged properties (after the state frame of
    an object that has one, and after a component's template owner class)."""
    e = p.exports[index - 1]
    return legacy_props.props_start(p.data, e, p.names) - e['off'] - 4


def lighting_textures(p, tree):
    """The textures the lighting of the exports in `tree` reads, once each in order: the mesh components' texture
    lightmaps (every LOD) and the shadow maps' textures. A skeletal mesh (a door leaf) is lit live: it has neither.
    A piece lit per vertex has no lightmap texture: its samples lie in the component's own data and go with the
    component's clone (clone_assembly, vertex_lightmaps)."""
    out = []
    for i in tree:
        cls = p.cls(i)
        if static_mesh(p, i) > 0:
            for lod in lightmap_fields.component_fields(p, i)['lods']:
                lm = lod['lightmap']
                if lm['type'] == 2:
                    out += [s['index'] for s in lm['slots'] if s['index'] > 0]
        elif cls == 'ShadowMap2D':
            t = p.own(i, 'Texture', 0)
            if t > 0:
                out.append(t)
    return list(dict.fromkeys(out))


def _atlas_size(p, index):
    """Only the dimensions are needed for placing a copy. The source package stays immutable."""
    if not hasattr(p, '_atlas_sizes'):
        p._atlas_sizes = {}
    if index not in p._atlas_sizes:
        top = lightmap_fields.texture_fields(p, index)['mips'][0]
        p._atlas_sizes[index] = top['width'], top['height']
    return p._atlas_sizes[index]


def lighting_boxes(p, tree, made=()):
    """The texture of its own a copy gets for each lighting texture the exports of `tree` read (lighting_textures):
    the box of the texture its records read (lightmap_textures.crop_box over their rectangles), so the copy carries
    the part of an atlas it uses and not the whole sheet (smaller built maps plan, F-151). A lightmap record's slots
    share one coordinate scale and bias, so the textures one record reads take one box, over every record that reads
    any of them; where they differ in size, or a shadow map saves no coordinates, they are cloned whole (box None).

    The LOD 0 lightmaps of `made` (mesh components that get a mesh made from numbers, frac_walls.made_component)
    don't count: frac_walls.add_walls gives each textures of its own. A texture only they read is not cloned at all.

    Returns (boxes {texture: (x0, y0, w, h) or None}, sizes {texture: (width, height)}, skip {texture})."""
    from lightmap_texels import rect_bounds
    sizes, fmts, rects, groups, whole, others, seen = {}, {}, {}, {}, set(), set(), set()
    records = {}        # texture -> [(coordinate scale, bias)] of the records that read it

    def size(t):
        if t not in sizes:
            sizes[t], fmts[t] = _atlas_size(p, t), p.effective(t, 'Format')
        return sizes[t]

    def find(t):
        while groups.get(t, t) != t:
            t = groups[t]
        return t

    for i in tree:
        if static_mesh(p, i) > 0:
            for lod_index, lod in enumerate(lightmap_fields.component_fields(p, i)['lods']):
                lm = lod['lightmap']
                ts = [s['index'] for s in lm.get('slots', []) if s['index'] > 0] if lm['type'] == 2 else []
                seen.update(ts)
                if not ts or (i in made and lod_index == 0):
                    continue
                others.update(ts)
                for t in ts:
                    rects.setdefault(t, []).append(rect_bounds(lm, *size(t)))
                    records.setdefault(t, []).append((lm['coordinateScale'], lm['coordinateBias']))
                    groups[find(t)] = find(ts[0])
        elif p.cls(i) == 'ShadowMap2D':
            t = p.own(i, 'Texture', 0)
            if t <= 0:
                continue
            seen.add(t)
            others.add(t)
            scale, bias = p.own(i, 'CoordinateScale'), p.own(i, 'CoordinateBias')
            if not isinstance(scale, (bytes, bytearray)) or not isinstance(bias, (bytes, bytearray)):
                whole.add(t)
                continue
            rec = dict(coordinateScale=struct.unpack('<2f', scale), coordinateBias=struct.unpack('<2f', bias))
            rects.setdefault(t, []).append(rect_bounds(rec, *size(t)))
            records.setdefault(t, []).append((rec['coordinateScale'], rec['coordinateBias']))
    members = {}
    for t in others:
        members.setdefault(find(t), []).append(t)
    boxes = {}
    for ts in members.values():
        box = None
        if len({(sizes.get(t), fmts.get(t)) for t in ts}) == 1 and not whole & set(ts) and ts[0] in sizes:
            box = lightmap_textures.crop_box([r for t in ts for r in rects.get(t, [])], *sizes[ts[0]], fmts[ts[0]])
        try:        # every record that reads them must move into the box exactly, or they are cloned whole
            for t in ts if box else ():
                for scale, bias in records.get(t, []):
                    lightmap_textures.moved_record(scale, bias, sizes[t], box)
        except ValueError:
            box = None
        boxes.update({t: box for t in ts})
    return boxes, sizes, seen - others


def vertex_lightmaps(p, index):
    """The vertex lightmaps (lightmap type 1) of mesh component `index`, one per LOD that has one, as
    lightmap_fields locates them: `ownerOffset` and `owner` (the component itself in the cooked maps), and
    `bulkOffsets`, its two bulk records (directional and simple samples). Each inline record holds the absolute
    offset of its payload, so a clone's must be moved to where the clone lies (move_bulk_offsets), as a cloned
    texture's are (lightmap_textures.clone_texture). CLrgScout_Stonewall's vine and Temple Ship's four door volumes are
    lit this way. One in a mesh-swap record is refused: none of the maps has one, and its fields aren't located."""
    if any(lod['lightmap']['type'] == 1 for lod in lighting.component_record(p, index)['swaps']):
        raise ValueError(f'{p.name(index)} has a vertex lightmap in a mesh-swap record, which the copy can\'t move')
    return [lod['lightmap'] for lod in lightmap_fields.component_fields(p, index)['lods']
            if lod['lightmap']['type'] == 1]


def move_bulk_offsets(p, data, metas, off, place, inserts=()):
    """`data` (a bytearray: an export's bytes, copied from logical offset `off`) with its inline bulk records' payload
    offsets moved to where the export will lie, logical offset `place` (package_grow's next_offset). `metas` are the
    records' absolute offsets in the source; `inserts` ((offset in the source's data, bytes added)) are what was
    put into `data` since, each moving the records after it."""
    for meta in metas:
        rel = meta - off + sum(n for at, n in inserts if at <= meta - off)
        flags, count, nbytes, offset = struct.unpack_from('<4i', data, rel)
        if flags & 1:
            continue                    # stored outside the package: nothing of the export's own to point at
        if offset != meta + 16:
            raise ValueError(f'an inline bulk record at {meta} points to {offset}, not past itself')
        struct.pack_into('<i', data, rel + 12, place + rel + 16)
    return data


def uneven(size):
    """Whether a size (sizeBy) differs between its axes, its signs aside: a mirror alone is even."""
    a = [abs(float(v)) for v in size]
    return max(a) - min(a) > 1e-6


def collision_lost(p, mapping, size_by):
    """The meshes (names) of a copy sized unevenly (`size_by`; `mapping` its cloned exports, {old: new}) whose simple
    collision has a shape the game cannot size unevenly (collision.UNSIZABLE: a box, sphere or capsule), on a component
    and actor that collide: in the battle such a copy collides with nothing (EXP-117, F-319). [] for an even size."""
    import collision
    if not size_by or not uneven(size_by):
        return []
    out = []
    for old in mapping:
        if p.cls(old) not in MESH_COMPONENTS:
            continue
        actor = p.exports[old - 1]['outer']
        if p.effective(old, 'CollideActors', True) is False or (actor > 0 and p.effective(actor, 'bCollideActors', True) is False):
            continue
        mesh = p.effective(old, 'StaticMesh', 0)
        if not mesh or mesh <= 0 or p.cls(mesh) != 'StaticMesh':
            continue
        shapes = collision.shape_counts(p, mesh)
        if any(shapes[k] for k in collision.UNSIZABLE):
            out.append(p.name(mesh))
    return sorted(set(out))


def check_sizes(q, made):
    """Each copy sized or mirrored (`made`: clone_copies' records, a sized one with its sizeBy and its clone's
    drawScale3D) read back from the written map `q`: its clone's DrawScale3D is the one written (sized_scale), to the
    float's precision, and so are a ladder's mesh scales and climb loops (ladder_loops), else a ValueError; the
    writer's own check holds the bytes, this the value the game reads."""
    for m in made:
        if not m.get('sizeBy'):
            continue
        wants = [(m['info']['actor'], 'DrawScale3D', m['info']['drawScale3D'])]
        wants += [(c, 'Scale3D', s) for c, s in (m['info'].get('meshScale3D') or {}).items()]
        for export, prop, want in wants:
            got = [float(v) for v in q.effective(export, prop, [1.0, 1.0, 1.0])]
            if any(abs(a - b) > 1e-5 * max(1.0, abs(b)) for a, b in zip(got, want)):
                raise ValueError('%s: its copy reads %s %s, not the %s written for its size %s'
                                 % (m.get('label') or m['actor'], prop, got, want, m['sizeBy']))
        if 'loopAnimations' in m['info']:
            got = q.effective(m['info']['actor'], 'LoopAnimations', 0)
            if got != m['info']['loopAnimations']:
                raise ValueError('%s: its copy reads LoopAnimations %s, not the %s written for its size %s'
                                 % (m.get('label') or m['actor'], got, m['info']['loopAnimations'], m['sizeBy']))


def check_vertex_lightmaps(q, clones):
    """The written map `q`: every cloned mesh component (`clones`, {original export: clone}) owns its vertex
    lightmaps, and their inline bulk records point at their own payloads. A clone given new data after it was made
    (relocated, as a fracturing piece's is) would have left them behind."""
    for old, new in clones.items():
        if q.cls(new) not in MESH_COMPONENTS:
            continue
        for lm in vertex_lightmaps(q, new):
            if lm['owner'] != new and lm['owner'] in clones:
                raise ValueError(f'{q.name(new)}: its vertex lightmap still belongs to {q.name(lm["owner"])}')
            for meta in lm['bulkOffsets']:
                flags, count, nbytes, offset = struct.unpack_from('<4i', q.data, meta)
                if not flags & 1 and offset != meta + 16:
                    raise ValueError(f'{q.name(new)}: a vertex lightmap\'s bulk record at {meta} points to {offset}')


def guid_field(p, lights):
    """Which of a light's GUIDs this map's texture lightmaps list, LightmapGuid or LightGuid: the one more of the
    level's lightmap lists name (LightmapGuid where neither is named). A piece brought from another map lists none of
    this map's lights, so the map's own pieces say."""
    if getattr(p, '_guid_field', None) is None:
        by = {}
        for e in lights:
            for k, v in e['guids'].items():
                by.setdefault(bytes(v).hex(), set()).add(k)
        votes = dict(LightmapGuid=0, LightGuid=0)
        for i in range(1, len(p.exports) + 1):
            if p.cls(i) not in MESH_COMPONENTS or not p.name(i).startswith(PL):
                continue
            try:
                lods = lighting.component_record(p, i)['lods']
            except Exception:
                continue
            if not lods or lods[0]['lightmap'].get('type') != 2:
                continue
            for g in lods[0]['lightmap']['lightGuids']:
                for k in by.get(g, ()):
                    if k in votes:
                        votes[k] += 1
        p._guid_field = 'LightGuid' if votes['LightGuid'] > votes['LightmapGuid'] else 'LightmapGuid'
    return p._guid_field


def extra_lights(p, ci, location, rotation, threshold=EXTRA_LIGHT_MIN, lights=None, fresh=False, box=None, size=None):
    """The baked point, spot and directional lights that component `ci`'s lightmap doesn't list but that light it at
    a new pose: each light within reach of the component there, with its unshadowed light on the component's texels. `lights` are
    the lights after the edit (native_lights registry entries: an edit's changed lights with their new values and
    places, its added lights, not its deleted ones); by default the source's own (native_lights.source_registry).
    Returns dicts of light (component path, or a new light's output name), guid (the 16 bytes its lightmap would
    list), peak (flat light), kept (peak > threshold), sorted by peak.

    `fresh`: the component is a piece of another map (transplant.py): the lights its lightmap lists are that map's,
    none of this one's, so every light of this map that lights it is found, by the GUID this map's lightmaps list
    (guid_field).

    `box`: the component gets a mesh made from numbers (frac_walls.made_component), and this is the world box that
    mesh stands in (frac_walls.wall_box). Its donor's texels at the pose say nothing of where the made piece stands (a
    roof slab's donor stood 350 units over it and 576 off), so the lights are found by that box: each that reaches it
    is kept, its peak None (F-280).

    A component whose mesh covers no texel of its lightmap gets no light: the relight leaves it as it was baked.
    `size`: the copy's sizeBy (None for none): its texels where the sized copy has them."""
    import numpy as np
    import lightmap_encode as codec
    import lightmap_texels
    import native_lights
    import relight
    lods = lightmap_fields.component_fields(p, ci)['lods']
    if not lods:
        return []
    lm = lods[0]['lightmap']
    if lm['type'] != 2:
        return []
    if lights is None:
        lights = list(native_lights.source_registry(p).values())
    listed = set() if fresh else set(lighting.component_record(p, ci)['lods'][0]['lightmap']['lightGuids'])
    world = frames = None
    if box is None:
        atlas = _atlas_size(p, lm['slots'][1]['index'])
        mesh = lightmap_texels.component_mesh(p, ci)
        geo = lightmap_texels.rasterise(mesh, lightmap_texels.world_matrix(p, ci, location, rotation, size), lm, atlas)
        world, frames = geo['world'], geo['frames']
        if not len(world):
            # its mesh covers no texel of its lightmap (Act2_Pier_Asian's two flood lights: a rectangle of 2 by 2
            # texels whose centres the lamp's UVs miss): nothing of it to light, and the relight leaves it with its
            # bake (relight.Excluded), so no light is listed for it (F-292)
            return []
        box = [v for k in range(3) for v in (float(world[:, k].min()), float(world[:, k].max()))]

    def entry(name, guid, light):
        """A light's entry: kept by its unshadowed light's peak on the texels, or, by a made piece's box, kept."""
        if world is None:
            return dict(light=name, guid=bytes(guid), peak=None, kept=True)
        peak = float(codec.encode(codec.coefficients([light], world, frames))['dmcLinear'].sum(1).max(initial=0.0))
        return dict(light=name, guid=bytes(guid), peak=peak, kept=peak > threshold)
    # which of a light's guids its lightmaps list: the field the component's listed lights match on
    field = guid_field(p, lights) if fresh else 'LightmapGuid'
    for e in lights:
        ids = {v.hex() for v in e['guids'].values()}
        if ids & listed and e['guids'].get('LightmapGuid', b'').hex() not in listed:
            field = 'LightGuid'
    out = []
    for e in lights:
        if e['role'] != 'static' or field not in e['guids']:
            continue
        light = native_lights.codec_light(e)
        if not light['enabled']:
            continue
        ids = {v.hex() for v in e['guids'].values()}
        if ids & listed or not relight.light_reaches(light, box):
            continue
        out.append(entry(e.get('component') or e['id'], e['guids'][field], light))
    # the map's baked directional lights (a DirectionalLight, not the dominant one: the blank map's only light, whose
    # light its own pieces' lightmaps hold), which reach everywhere; the registry holds point and spot lights only
    # (EXP-79 run D: a piece of another map, or a ground shape made from one, on the blank map had no light listed
    # and came out black)
    if not hasattr(p, '_copy_directionals'):
        p._copy_directionals = [light for light in relight.map_lights(p, roles=('static',))
                                if light['kind'] == 'directional' and light['enabled']]
    for light in p._copy_directionals:
        if set(light['guids']) & listed:
            continue
        guid = p.effective(p.by_name[light['component']], field)
        if not isinstance(guid, (bytes, bytearray)) or len(guid) != 16:
            continue
        out.append(entry(light['component'], guid, light))
    return sorted(out, key=lambda x: -np.inf if x['peak'] is None else -x['peak'])


def dominant_guid(p):
    """The 16 bytes of the LightGuid of the map's dominant directional light (the first enabled one), or None: what a
    shadow map of this map names."""
    if not hasattr(p, '_dominant_guid'):
        p._dominant_guid = _find_dominant_guid(p)
    return p._dominant_guid


def _find_dominant_guid(p):
    import shadowmaps
    for i in range(1, len(p.exports) + 1):
        if p.cls(i) in shadowmaps.DOMINANT and p.name(i).startswith(PL) and p.effective(i, 'bEnabled', True):
            value = p.own(i, 'LightGuid')
            if isinstance(value, (bytes, bytearray)) and len(value) == 16:
                return bytes(value)
    return None


def clone_actor(g, p, actor, location, rotation, own_lighting=False, extra_guids=None, size=None):
    """The piece `actor` (export index) cloned under the same level, at `location` (x, y, z) and `rotation` (pitch,
    yaw, roll, rotator units), sized by `size` (sized_scale; None for its own scale). With `own_lighting`, its
    lighting textures are cloned too and the copy reads the clones; `extra_guids` ({mesh component export: [16-byte
    light guids]}) adds lights to that component's texture lightmaps. Returns dict(actor: new index, mapping {old:
    new}, textures {old: new}, remapped [(export, path)])."""
    return clone_assembly(g, p, [(actor, location, rotation, size)], own_lighting, extra_guids)[0]


def mesh_sized(p, actor, size):
    """Whether a copy of `actor` sized by `size` carries its size on its mesh components' Scale3D (mesh_scale)
    rather than on its DrawScale3D: a ladder's. Long War's map patches set every ladder of the map's kinds to
    DrawScale3D (1, 1, 1.001) when the battle loads, to have it registered again (EXP-03: patch_bar's script; patch_farm
    sets 1.0001), which undid a sized ladder's size (EXP-119); the component's own scale is left alone. The game's
    ladder link builder takes the climb's points through the actor's LocalToWorld (research/native/ladder-links.md),
    so with the size on the component they stand 76 along its facing and its height plus 8 up, its height (GetHeight)
    being its scaled bounds', as the compiler's ladder check counts them. Only where every mesh component stands at
    the actor (no translation, no rotation of its own), where the two scales draw the same."""
    if size is None or p.cls(actor) != 'XComLadder':
        return False
    comps = [c for c in subtree(p, actor) if p.cls(c) in MESH_COMPONENTS]
    return bool(comps) and all(not any(float(v) for v in p.effective(c, 'Translation', [0, 0, 0]))
                               and not any(int(v) for v in p.effective(c, 'Rotation', [0, 0, 0])) for c in comps)


def mesh_scale(p, component, size):
    """The Scale3D a mesh component of a copy carrying its size there (mesh_sized) is written with: its own times the
    multiplier, axis by axis (its Scale stays)."""
    return [float(v) * float(k) for v, k in zip(p.effective(component, 'Scale3D', [1.0, 1.0, 1.0]), size)]


LADDER_STOREY = 64          # a half loop of the climb, one storey (XGAction_ClimbLadder; the census rule below)


def ladder_loops(p, actor, size, climb=None, parapet=False):
    """The LoopAnimations a copy of ladder `actor` sized by `size` is written with, or None where it keeps its
    donor's (not a ladder, not sized, or sized to the same count). The climb moves the unit by its animations alone,
    get-on, LoopAnimations half loops and get-off, and then sets it at the link's end (XGAction_ClimbLadder): a ladder
    made taller with its donor's count played the donor's climb and jumped the rest (F-325). Every ladder of the game
    has LoopAnimations = its nominal height / 64 - 3 (the invisible ladder plan's census, 453 ladders), the mesh
    standing a little over the nominal height. The copy's nominal height is its donor's times the Z multiplier, in
    storeys; of the whole storeys either side of it, the one nearer its climb (`climb`: the storeys from its foot tile
    to its top tile, the compiler's ends), a storey more over a parapet (`parapet`: the game's get-off there,
    DoClimbOverCheck's StopB, rises a storey and a half and drops one, hidden_ladders.over_parapet; the Build looks
    for it in the written map, ladder_parapets), where it has one, else the nearer; never under no loops. A donor
    with no loops under 192 tall (the game's two drain pipes of 128, the APC's of 140) has its height's whole storeys
    as its nominal height."""
    if size is None or p.cls(actor) != 'XComLadder':
        return None
    k = abs(float(size[2]))
    loops = int(p.effective(actor, 'LoopAnimations', 0) or 0)
    nominal = LADDER_STOREY * (loops + 3)
    if loops <= 0:
        box = piece_box(p, actor, *placed_pose(p, actor))
        if box[5] - box[4] < 3 * LADDER_STOREY:
            nominal = LADDER_STOREY * max(1, int((box[5] - box[4]) // LADDER_STOREY))
    storeys = nominal * k / LADDER_STOREY
    near = None if climb is None else climb + (1 if parapet else 0)
    new = loops_by_storeys(storeys, near)
    if parapet and near is not None and new + 3 < near <= math.ceil(storeys) + 1:
        # over a parapet the get-off rises the same and drops a storey: a copy sized to the roof (its nominal height
        # the climb's whole storeys, so no side reaches the storey over it) plays that storey too, as the game's own
        # ladders there stand a storey over the roof
        new = near - 3
    return new if new != loops else None


def loops_by_storeys(storeys, climb=None):
    """The LoopAnimations of a ladder whose nominal height is `storeys` storeys (a sized copy's, ladder_loops; an
    invisible ladder's, hidden_ladders.loops: its climb, a storey more over a parapet): of the whole storeys either
    side of it, the one nearer its climb (`climb`: the storeys from its foot tile to its top tile, a storey more over a
    parapet) where it has one, else the nearer; less 3 (a half loop is a storey, the get-on and get-off the other
    three: the census rule), never under 0. A whole number of storeys
    has one answer. web/ladder_path.js pathLoops is the page's twin (tests/ladder_cases.json, `loops`)."""
    below = math.floor(storeys)
    sides = [below] if below == storeys else [below, below + 1]
    near = climb if climb is not None else storeys
    return max(0, min(sides, key=lambda n: (abs(n - near), abs(n - storeys))) - 3)


def ladder_climb(c):
    """A copy's climb in storeys, from its foot tile to its top tile, as the compiler's ends give them (`ladder`:
    floor_edits.ladder_ends), for its loops (ladder_loops); None where it has none (not a ladder, or no climb)."""
    ends = c.get('ladder')
    return int(ends['top'][2]) - int(ends['foot'][2]) if ends else None


def sized_scale(p, actor, size):
    """The DrawScale3D a copy of `actor` sized by `size` (a project's sizeBy: [x, y, z] over the actor's own scale in
    its own axes, research/editor-contracts.md section 19) is written with: the actor's own (its archetype's where it
    saves none) times the multiplier, axis by axis. Its DrawScale and its components' transforms stay as they are, so
    each component stands at T(location) · R(rotation) · diag(DrawScale · DrawScale3D) · its own transform."""
    return [float(v) * float(k) for v, k in zip(p.effective(actor, 'DrawScale3D', [1.0, 1.0, 1.0]), size)]


def made_shadow_maps(p, components, fresh=(), guid=None):
    """The shadow maps a copy made from numbers does not take from its donor (follow-ups item 2.2): of each mesh
    component of `components` (the ones that get a mesh made from numbers, frac_walls.made_component), its LOD 0
    distance-field shadow maps of the map's dominant light (`guid`, dominant_guid's 16 bytes; every distance field of a
    component of `fresh`, which the copy points at that light): exports of the component, listed by no other LOD. They
    are laid out for the donor's mesh: frac_walls.add_walls gives the made piece one of its own, or lists the light
    irrelevant, in their place. A set of export indices."""
    import shadowmaps
    if guid is None:
        return set()
    out = set()
    for ci in components:
        lods = lightmap_fields.component_fields(p, ci)['lods']
        if not lods:
            continue
        others = {ref for lod in lods[1:] for ref in lod['shadowMaps']}
        for sm in shadowmaps.shadow_maps(p, ci):
            if (not sm['factor'] and (ci in fresh or sm['guid'] == guid.hex()) and sm['export'] not in others
                    and p.exports[sm['export'] - 1]['outer'] == ci):
                out.add(sm['export'])
    return out


DECORATION_ACTOR = ('bCollideActors', 'bBlockActors', 'bWorldGeometry', 'bCanStepUpOn', 'bPathColliding')
DECORATION_MESH = ('CollideActors', 'BlockActors', 'BlockZeroExtent', 'BlockNonZeroExtent', 'BlockRigidBody')


def decoration_collision(walker, g, data, start, actor):
    """Make the static copy visual only. Floor alone governs the tile test, not the ordinary line and box checks.
    Override even inherited off values on the copy itself and leave its archetype and shared mesh untouched."""
    import native_lights
    import prop_state
    if actor:
        kind, name = prop_state.NO_COLLISION
        data = native_lights.set_property(walker, g, data, start, 'CollisionType', 'ByteProperty', kind,
                                          struct.pack('<ii', g.name(name), 0))
    for key in DECORATION_ACTOR if actor else DECORATION_MESH:
        data = native_lights.set_property(walker, g, data, start, key, 'BoolProperty', None, b'\x00')
    return data


def clone_assembly(g, p, members, own_lighting=False, extra_guids=None, fresh=(), shadow_guid=None, made=(), decorative=False):
    """The pieces `members` ([(actor export index, location, rotation, size, climb)], size a copy's sizeBy or None,
    climb a ladder copy's storeys from its foot tile to its top tile, for its loops (ladder_loops); a member of three
    items has neither, of four no climb) cloned together under the level, as one copy of an assembly (a car's parts, a door's leaf
    and frame; private/plans/done/cars-doors-ladders-plan.md, step G2). Each clone is clone_actor's, and a reference
    from any member's exports to any member's (an actor or anything under it) points at that member's clone: a car
    body's HidingPartner at the glass's copy, the glass's fragment columns at the body's and the light bar's copies.
    References to anything else stay as they are. Lighting textures are each member's own clones, as clone_actor's are.
    Returns clone_actor's dict for each member, in order.

    `fresh` are mesh components (export indices) of pieces brought from another map: a clone's texture lightmaps list
    `extra_guids` alone (the lights they listed are the other map's), and its distance-field shadow maps name
    `shadow_guid`, this map's dominant light (left as they are where the map has none).

    `made` are the mesh components that get a mesh made from numbers (frac_walls.made_component): their shadow maps
    of the dominant light (made_shadow_maps) are not cloned, nor their textures. The component's clone still names the
    donor's own map there until frac_walls.add_walls writes its list; each member's dict gives them as `uncloned`.
    Their LOD 0 lightmap's textures are not cloned either where nothing else reads them (lighting_boxes): add_walls
    gives the made piece textures of its own (it must, or the relight would write into the donor's).

    A lighting texture is cloned as a texture the size of what the copy reads of it (lighting_boxes,
    lightmap_textures.cropped_texture, holding the source's bake there), and the copy's lightmap records and shadow
    maps get the coordinate scale and bias that point into it (lightmap_textures.moved_record): the same texels, so
    the relight reads and writes what it did in a clone of the whole atlas. Each member's dict gives the boxes as
    `boxes` ({original texture: (x0, y0, w, h)}, the ones cut)."""
    walker = Walker(p, g)
    fresh = set(fresh)
    made = set(made)
    extra_guids = extra_guids or {}
    uncloned = made_shadow_maps(p, made, fresh, dominant_guid(p)) if made else set()
    at = len(g.entries) + 1
    plans, everyone = [], {}
    for member in members:
        actor, location, rotation = member[:3]
        size_by = member[3] if len(member) > 3 else None
        climb = member[4] if len(member) > 4 else None
        tree = [i for i in subtree(p, actor) if i not in uncloned]
        mapping = {old: at + k for k, old in enumerate(tree)}
        at += len(tree)
        boxes, sizes, skip = lighting_boxes(p, tree, made) if own_lighting else ({}, {}, set())
        textures = [t for t in lighting_textures(p, tree) if t not in skip] if own_lighting else []
        tex_map = {t: at + j for j, t in enumerate(textures)}
        at += len(textures)
        if set(mapping) & set(everyone):
            raise ValueError(f'{p.name(actor)} is cloned twice in one assembly')
        everyone.update(mapping)
        plans.append((actor, location, rotation, size_by, climb, tree, mapping, textures, tex_map, boxes, sizes))
    infos = []
    for actor, location, rotation, size_by, climb, tree, mapping, textures, tex_map, boxes, sizes in plans:
        remap = {**everyone, **tex_map}
        remapped = []
        on_mesh = mesh_sized(p, actor, size_by)
        loops = ladder_loops(p, actor, size_by, climb)
        mesh_scales = {}
        for old in tree:
            e = p.exports[old - 1]
            off, size = e['off'], e['size']
            data = bytearray(p.data[off:off + size])
            start = legacy_props.props_start(p.data, e, p.names) - off
            for prop, ref in walker.refs(bytes(data), start, size):
                value = struct.unpack_from('<i', data, ref)[0]
                if value in remap:
                    struct.pack_into('<i', data, ref, remap[value])
                    remapped.append((p.name(old), prop))
            cls = p.cls(old)
            inserts, bulks = [], []
            if cls in MESH_COMPONENTS:
                # a vertex lightmap goes with the clone: the clone owns it, and its samples lie where the clone does
                for lm in vertex_lightmaps(p, old):
                    if lm['owner'] in everyone:
                        struct.pack_into('<i', data, lm['ownerOffset'] - off, everyone[lm['owner']])
                        remapped.append((p.name(old), 'LightMap.Owner'))
                    bulks += lm['bulkOffsets']
                f = lightmap_fields.component_fields(p, old)
                guids = [lod['lightmap'].get('lightGuids', []) for lod in lighting.component_record(p, old)['lods']]
                for lod_index, lod in enumerate(f['lods']):
                    sm = lod['shadowMapsOffset'] - off
                    n = struct.unpack_from('<i', data, sm)[0]
                    for j in range(n):
                        value = struct.unpack_from('<i', data, sm + 4 + 4 * j)[0]
                        if value in mapping:
                            struct.pack_into('<i', data, sm + 4 + 4 * j, mapping[value])
                            remapped.append((p.name(old), f'LOD{lod_index}.ShadowMaps({j})'))
                    lm = lod['lightmap']
                    if lm['type'] == 2:
                        for j, s in enumerate(lm['slots']):
                            if s['index'] in tex_map:
                                struct.pack_into('<i', data, s['textureOffset'] - off, tex_map[s['index']])
                                remapped.append((p.name(old), f'LOD{lod_index}.LightMap.Textures({j})'))
                        cut = [s['index'] for s in lm['slots'] if boxes.get(s['index']) and s['index'] in tex_map]
                        if cut and not (old in made and lod_index == 0):
                            # the record points into the copy's own texture of the box (lighting_boxes: one box for
                            # all the textures of a record)
                            scale, bias = lightmap_textures.moved_record(lm['coordinateScale'], lm['coordinateBias'],
                                                                         sizes[cut[0]], boxes[cut[0]])
                            struct.pack_into('<2f', data, lm['coordinateScaleOffset'] - off, *scale)
                            struct.pack_into('<2f', data, lm['coordinateBiasOffset'] - off, *bias)
                            remapped.append((p.name(old), f'LOD{lod_index}.LightMap.Coordinates: its own texture'))
                        if old in fresh:
                            # a piece of another map: its list is this map's lights alone
                            if bulks:
                                raise ValueError(f'{p.name(old)}: a piece of another map with a vertex lightmap '
                                                 'beside a texture lightmap can\'t take this map\'s lights')
                            inserts.append((lm['lightGuidsOffset'] - off, lm['lightGuidCount'],
                                            list(extra_guids.get(old, [])), True))
                            continue
                        new = [x for x in extra_guids.get(old, []) if x.hex() not in guids[lod_index]]
                        if new:
                            inserts.append((lm['lightGuidsOffset'] - off, lm['lightGuidCount'], new, False))
                vis = walker.value(bytes(data), start, size, 'VisibilityId[0]')
                if vis is not None:
                    struct.pack_into('<i', data, vis, -1)
            if (cls == 'ShadowMap2D' and shadow_guid and p.exports[old - 1]['outer'] in fresh
                    and not lighting.is_shadow_factor(p, old)):
                data = set_struct(walker, g, data, start, 'LightGuid', 'Guid', '<16s', [shadow_guid])
                remapped.append((p.name(old), 'LightGuid: this map\'s dominant light'))
            texture = p.own(old, 'Texture', 0) if cls == 'ShadowMap2D' else 0
            if texture in tex_map and boxes.get(texture):
                scale, bias = lightmap_textures.moved_record(struct.unpack('<2f', p.own(old, 'CoordinateScale')),
                                                             struct.unpack('<2f', p.own(old, 'CoordinateBias')),
                                                             sizes[texture], boxes[texture])
                data = set_struct(walker, g, data, start, 'CoordinateScale', 'Vector2D', '<2f', scale)
                data = set_struct(walker, g, data, start, 'CoordinateBias', 'Vector2D', '<2f', bias)
                remapped.append((p.name(old), 'Coordinates: its own texture'))
            g.fresh_net_index(old, data, at=start - 4)
            if old == actor:
                # set in place, or added before the closing None when the original stands at the default (0)
                data = set_struct(walker, g, data, start, 'Location', 'Vector', '<3f', [float(v) for v in location])
                data = set_struct(walker, g, data, start, 'Rotation', 'Rotator', '<3i', [int(v) for v in rotation])
                if size_by is not None and not on_mesh:
                    # a copy sized or mirrored: its DrawScale3D the donor's times the multiplier, set in place or
                    # added where only the archetype has one (section 19; the write is read back: check_sizes)
                    data = set_struct(walker, g, data, start, 'DrawScale3D', 'Vector', '<3f',
                                      sized_scale(p, actor, size_by))
                if loops is not None:
                    # a ladder sized taller or shorter: its climb's half loops for its new height (ladder_loops)
                    import native_lights
                    data = native_lights.set_property(walker, g, data, start, 'LoopAnimations', 'IntProperty', None,
                                                      struct.pack('<i', loops))
            # added lights last, later records first: an insertion moves what follows it (a texture lightmap's record
            # holds no offsets into the export; a vertex lightmap's bulk records are moved below). Their places were
            # measured in the donor's bytes, so nothing ahead of them may grow before they are written.
            grown = [(w + 16 * n, 16 * len(x)) for w, n, x, _ in inserts]
            for where, n, new, replace in sorted(inserts, key=lambda x: -x[0]):
                if replace:
                    struct.pack_into('<i', data, where - 4, len(new))
                    data[where:where + 16 * n] = b''.join(new)
                    remapped.append((p.name(old), f'LightMap.LightGuids: {n} of its home map out, {len(new)} of this map in'))
                    continue
                struct.pack_into('<i', data, where - 4, n + len(new))
                data[where + 16 * n:where + 16 * n] = b''.join(new)
                remapped.append((p.name(old), f'LightMap.LightGuids +{len(new)}'))
            if on_mesh and cls in MESH_COMPONENTS:
                # a ladder: the size on its mesh component, where Long War's patches leave it (mesh_sized). Written
                # after the lights: a Scale3D only the archetype has is added among the tagged properties, ahead of
                # every lightmap record, and moves them all (a sized ladder that gained a light read back corrupt
                # when it was written first); a vertex lightmap's bulk records are moved by it below
                mesh_scales[old] = mesh_scale(p, old, size_by)
                at, before = props_end(walker, data, start) - 8, len(data)
                data = set_struct(walker, g, data, start, 'Scale3D', 'Vector', '<3f', mesh_scales[old])
                if len(data) != before:
                    grown.append((at, len(data) - before))
            if decorative and (old == actor or cls in MESH_COMPONENTS):
                # As with Scale3D, grow the tags before moving a vertex lightmap's absolute offsets.
                at, before = props_end(walker, data, start) - 8, len(data)
                data = decoration_collision(walker, g, data, start, old == actor)
                grown.append((at, len(data) - before))
            place = g.next_offset()
            if bulks:
                move_bulk_offsets(p, data, bulks, off, place, grown)
                remapped.append((p.name(old), f'LightMap bulk offsets x{len(bulks)}'))
            number = g.unused_number(g.entries[old - 1].name_index) if old == actor else None
            new = g.add_export(old, bytes(data), number=number if number is not None else g.entries[old - 1].name_number)
            if new != mapping[old]:
                raise ValueError('the clones did not get the planned indices')
            if g.entries[new - 1].offset != place:
                raise ValueError('a clone did not land where its bulk offsets say')
            outer = p.exports[old - 1]['outer']
            if outer in mapping:
                g.entries[new - 1].put('<i', 8, mapping[outer])
        for t in textures:
            new = (lightmap_textures.cropped_texture(g, p, t, boxes[t]) if boxes.get(t)
                   else lightmap_textures.clone_texture(g, p, t))
            if new != tex_map[t]:
                raise ValueError('the texture clones did not get the planned indices')
        info = dict(actor=mapping[actor], mapping=mapping, textures=tex_map, remapped=remapped,
                    boxes={t: boxes[t] for t in textures if boxes.get(t)},
                    **({'drawScale3D': (sized_scale(p, actor, [1.0, 1.0, 1.0]) if on_mesh else sized_scale(p, actor, size_by))}
                       if size_by is not None else {}),
                    **({'meshScale3D': {mapping[c]: s for c, s in mesh_scales.items()}} if on_mesh else {}),
                    **({'loopAnimations': loops} if loops is not None else {}))
        left = sorted(i for i in subtree(p, actor) if i in uncloned)
        if left:
            info['uncloned'] = left
        infos.append(info)
    return infos


def set_struct(walker, g, data, start, name, struct_name, fmt, value):
    """`data` (an export's bytes, tagged properties from `start`) with the struct property `name` (a Vector, '<3f',
    or a Rotator, '<3i', or any raw struct packed by `fmt`) set to `value`: in place when the export saves it, else
    added before the closing None (the export then grows; nothing in an actor's data points past its properties). The
    tag's size is the value's own (native_lights.set_property)."""
    import native_lights
    return native_lights.set_property(walker, g, data, start, name, 'StructProperty', struct_name,
                                      struct.pack(fmt, *value))


POSE = ('Location', 'Rotation', 'RelativeLocation')


def set_pose(walker, g, p, index, location=None, rotation=None, relative=None, names=POSE, noted=None):
    """Export `index` with its place set where it stands in the map `g` grows: each of `location` (a Vector),
    `rotation` (a Rotator) and `relative` (a component's or a based actor's RelativeLocation) that is given, written in
    place or added before the closing None where the export saves none (native_lights.set_property). `names` are the
    three properties' names (a Kismet Set Location action saves LocationValue and RotationValue); `noted`, a pair of
    lists (added, written), records the properties written and those added (native_lights.put). The one way the Build
    sets a pose in place (review finding 55)."""
    import native_lights
    e = p.exports[index - 1]
    data = bytearray(g.export_data(index))
    start = legacy_props.props_start(p.data, e, p.names) - e['off']
    for name, (struct_name, fmt, kind), value in zip(names, (('Vector', '<3f', float), ('Rotator', '<3i', int),
                                                             ('Vector', '<3f', float)), (location, rotation, relative)):
        if value is None:
            continue
        raw = struct.pack(fmt, *[kind(v) for v in value])
        if noted is not None:
            data = native_lights.put(walker, g, data, start, name, 'StructProperty', struct_name, raw, *noted)
        else:
            data = native_lights.set_property(walker, g, data, start, name, 'StructProperty', struct_name, raw)
    g.relocate(index, bytes(data))


def placed_pose(p, actor):
    """Where the map places actor `actor` (an export of package `p`: a map of the game, one the Build has staged or
    grown, or a written map read back): (location [x, y, z], rotation [pitch, yaw, roll]) as the game reads them, its
    own Location and Rotation, else its archetype's (Package.effective), else the origin and no turn. A piece saves
    only what differs from its archetype: URB_Bar's stool XComDestructibleActor_100 saves no Rotation, its archetype
    turning it -24576, and so do 92 of Bar's level actors, URB_PoliceStation's XComFracLevelActor_58 its Location too
    (findings register F-108, F-317). The one reader of an actor's place for what the Build works out from it (a box,
    the start of a carried move, a base's place); what the Build writes on an actor still asks what the actor saves
    of its own (a turn that does not change is left to the archetype)."""
    return ([float(v) for v in p.effective(actor, 'Location', [0.0, 0.0, 0.0])],
            [int(v) for v in p.effective(actor, 'Rotation', [0, 0, 0])])


def set_object_array(walker, g, data, start, name, values, *, slot=0):
    """`data` (an export's bytes, tagged properties from `start`) with the object array property `name` set to
    `values` (export indices): in place when the export saves it, else added before the closing None (nothing is
    added for an empty list)."""
    payload = struct.pack('<i', len(values)) + b''.join(struct.pack('<i', v) for v in values)
    gen = walker.walk(bytes(data), start, len(data))
    try:
        while True:
            prop, kind, _, at, size = next(gen)
            if prop == f'{name}[{slot}]':
                if kind != 'ArrayProperty':
                    raise ValueError(f'{name} is a {kind}, not an array')
                struct.pack_into('<i', data, at - 8, len(payload))
                data[at:at + size] = payload
                return data
    except StopIteration as done:
        end = done.value
    if values:
        tag = struct.pack('<iiiiii', g.name(name), 0, g.name('ArrayProperty'), 0, len(payload), slot)
        data[end - 8:end - 8] = tag + payload
    return data


def object_array(walker, data, start, name, *, slot=0):
    """The export indices in the object array property `name`, or [] when the export saves none."""
    for prop, kind, _, at, size in walker.walk(bytes(data), start, len(data)):
        if prop == f'{name}[{slot}]' and kind == 'ArrayProperty':
            return list(struct.unpack_from(f'<{struct.unpack_from("<i", data, at)[0]}i', data, at + 4))
    return []


BREAKABLE = ('XComDestructibleActor', 'XComCollectible')
PART_MATCH = 32.0        # how far a part's copy may be from where its parent's copy puts it (units)


def copy_children(p, made, m, level):
    """The AffectedChildren a copy keeps from its original: a part of the same assembly (a pool table's top, a van's
    door) points at that part's copy made in this build, the one standing where this copy's move takes the part's
    original (within PART_MATCH): the original's place carried as this copy is carried, its size and mirror with it
    (carried), so parts sized or mirrored together about one pivot keep their link. It is dropped when the part wasn't
    copied with it: the original's parts are the original's. References to anything but the level's actors (a few name
    archetypes) stay as they are. Returns (children, notes)."""
    import numpy as np
    walker = Walker(p)
    old = p.by_name[PL + m['actor']]
    e = p.exports[old - 1]
    start = legacy_props.props_start(p.data, e, p.names) - e['off']
    move = carried(placed_pose(p, old), (m['location'], m['rotation'], m.get('sizeBy')))
    out, notes = [], []
    for child in object_array(walker, p.data[e['off']:e['off'] + e['size']], start, 'AffectedChildren'):
        if child == 0 and m.get('staged'):
            continue        # a piece of another map: what it listed of its home map's pieces was cut (transplant.py)
        if child <= 0 or p.exports[child - 1]['outer'] != level:
            out.append(child)
            continue
        there = (move @ np.array([*placed_pose(p, child)[0], 1.0]))[:3]
        best = None
        for other in made:
            if other is not m and p.by_name[PL + other['actor']] == child:
                off = float(np.linalg.norm(np.array(other['location'], float) - there))
                if off <= PART_MATCH and (best is None or off < best[0]):
                    best = (off, other['info']['actor'])
        if best:
            out.append(best[1])
        notes.append(dict(child=p.name(child).split('.')[-1], copy=best[1] if best else None))
    return out, notes


def assembly_children(p, m, mapping, level):
    """The AffectedChildren a copy of an assembly's member keeps: a child that is a member points at that member's
    copy in this copy of the assembly (`mapping`: every member's original exports -> clones), a child that is another
    piece of the level is dropped (the original's parts are the original's), anything else stays. Returns (children,
    notes), as copy_children."""
    walker = Walker(p)
    old = p.by_name[PL + m['actor']]
    e = p.exports[old - 1]
    start = legacy_props.props_start(p.data, e, p.names) - e['off']
    out, notes = [], []
    for child in object_array(walker, p.data[e['off']:e['off'] + e['size']], start, 'AffectedChildren'):
        if child in mapping:
            out.append(mapping[child])
            notes.append(dict(child=p.name(child).split('.')[-1], copy=mapping[child]))
        elif child == 0 and m.get('staged'):
            continue        # cut with its home map's other pieces
        elif child <= 0 or p.exports[child - 1]['outer'] != level:
            out.append(child)
        else:
            notes.append(dict(child=p.name(child).split('.')[-1], copy=None))
    return out, notes


def link_children(g, p, made, originals, blocks=(), walled=()):
    """Every copy's AffectedChildren, the game's link between pieces that break together: the state one enters
    (damaged, destroyed) is passed on to the pieces it lists (XComDestructibleActor.SyncChildStates, which skips a
    child already in that state, so links may go both ways). A copy keeps its assembly's links to the parts copied
    with it (copy_children; for a copy of one of the compiler's assemblies, its own members' copies exactly:
    assembly_children). The editor's groups that break together (compiler.py's break groups) link each member to
    every other: `made` are the copies (dicts with `info`, `breakGroup` and, for an assembly's, `assembly`), `originals`
    the map's own pieces left in place ({name, group}), which keep their own children too. `blocks` are the cover
    blocks that break with a group ((group, actor export): cover_blocks.py's hidden props): each member of the group
    lists them too, and a block lists nothing, so it follows its group and nothing follows it; with a block, one
    member is enough for a group, and so it is in a group with a made wall (`walled`: those groups' numbers), whose
    columns list its pieces (frac_walls.group_columns). Returns ({group: [members, then blocks]}, {copy: notes})."""
    walker = Walker(p, g)
    level = p.by_name['TheWorld.PersistentLevel']
    groups, kept, notes = {}, {}, {}
    together = {}       # an assembly's copy: every original export of its members -> its clone
    for m in made:
        if m.get('assembly'):
            together.setdefault(m['assembly'], {}).update(m['info']['mapping'])
    for m in made:
        new = m['info']['actor']
        if m.get('assembly'):
            kept[new], notes[new] = assembly_children(p, m, together[m['assembly']], level)
        else:
            kept[new], notes[new] = copy_children(p, made, m, level)
        if m.get('breakGroup'):
            groups.setdefault(int(m['breakGroup']), []).append(new)
    for o in originals:
        i = p.by_name.get(PL + o['name'])
        if i is None or p.cls(i) not in BREAKABLE or p.exports[i - 1]['outer'] != level:
            raise ValueError(f"break group {o['group']}: no destructible piece {o['name']} in the map's level")
        if i in groups.get(int(o['group']), []):
            raise ValueError(f"break group {o['group']} lists {o['name']} twice")
        groups.setdefault(int(o['group']), []).append(i)
    followers = {}
    for number, actor in blocks:
        if int(number) not in groups and int(number) not in walled:
            raise ValueError(f'break group {number} has a cover block and no breakable piece')
        followers.setdefault(int(number), []).append(actor)
    partners = {}
    for number, members in groups.items():
        if len(members) + len(followers.get(number, [])) < (1 if number in walled else 2):
            raise ValueError(f'break group {number} has {len(members)} piece(s)')
        for a in members:
            partners[a] = [b for b in members if b != a] + followers.get(number, [])
    for m in made:
        new = m['info']['actor']
        old = p.by_name[PL + m['actor']]
        e = p.exports[old - 1]
        start = legacy_props.props_start(p.data, e, p.names) - e['off']
        data = bytearray(g.export_data(new))
        want = kept[new] + [b for b in partners.get(new, []) if b not in kept[new]]
        if object_array(walker, data, start, 'AffectedChildren') != want:
            g.relocate(new, bytes(set_object_array(walker, g, data, start, 'AffectedChildren', want)))
    for i in sorted({i for members in groups.values() for i in members} - set(kept)):
        e = p.exports[i - 1]
        start = legacy_props.props_start(p.data, e, p.names) - e['off']
        data = bytearray(g.export_data(i))
        own = object_array(walker, data, start, 'AffectedChildren')
        g.relocate(i, bytes(set_object_array(walker, g, data, start, 'AffectedChildren',
                                             own + [b for b in partners[i] if b not in own])))
    return {number: members + followers.get(number, []) for number, members in sorted(groups.items())}, notes


def set_vector(walker, g, data, start, name, value):
    return set_struct(walker, g, data, start, name, 'Vector', '<3f', [float(v) for v in value])


def level_grid(p):
    """The map's tile grid, from its one XComLevelVolume: dict(ox, oy, oz, nx, ny, nz, tx, ty, tz) as seed_map.py
    has it (scene_metadata.game_grid; private/plans/done/game-grid-plan.md):
    - ox, oy, oz: the level volume's box's low corner, where the maps' own pieces stand on whole tiles, which the Build
      places, seeds and sizes by (seed_map's tile rules, the rebuild volumes, a grown grid's corner);
    - tx, ty, tz: the corner the game counts its tiles from (its world data's WorldBounds, a unit under ox, oy, oz),
      for what the game itself works out from it (rebuild_order);
    - nx, ny, nz: the tile counts of the map's tile data (a box can miss them: CBattleship_01's is half a level over
      its 15 levels). A package with no tile data takes the box's, rounded.
    Read once for each open package (its four scans of every export were asked for again at each copy, about a
    tenth of a large map's edit), a copy given each time."""
    found = _GRID.get(p)
    if found is None:
        found = _GRID[p] = _level_grid(p)
    return dict(found)


_GRID = weakref.WeakKeyDictionary()       # package -> its tile grid (level_grid)


def _level_grid(p):
    level = p.by_name['TheWorld.PersistentLevel']
    vols = [i for i in range(1, len(p.exports) + 1) if p.cls(i) == 'XComLevelVolume'
            and p.exports[i - 1]['outer'] == level and p.own(i, 'Brush', 0) > 0]
    if len(vols) != 1:
        raise ValueError(f'expected one XComLevelVolume with a brush, found {len(vols)}')
    lo, hi = brush_box(p, vols[0])
    grid = scene_metadata.game_grid(p, dict(min=lo, max=hi))
    if grid is None:
        n = [round((hi[0] - lo[0]) / seed_map.TILE), round((hi[1] - lo[1]) / seed_map.TILE),
             round((hi[2] - lo[2]) / seed_map.FLOOR)]
        tiles = [v - 1 for v in lo]
    else:
        n, tiles = grid['dimensions'], grid['tiles']
    return dict(ox=lo[0], oy=lo[1], oz=lo[2], nx=n[0], ny=n[1], nz=n[2], tx=tiles[0], ty=tiles[1], tz=tiles[2])


def brush_bounds(p, volume):
    """A volume's brush model's local bounds: (origin, extent)."""
    model = p.own(volume, 'Brush', 0)
    if model <= 0:
        raise ValueError(f'{p.name(volume)} has no brush')
    _, end = p.properties(model)
    v = struct.unpack_from('<6f', p.data, end)
    return list(v[:3]), list(v[3:])


def brush_sphere(p, volume):
    """A volume's brush model's local bounds' sphere radius (the float after its box's origin and extent)."""
    model = p.own(volume, 'Brush', 0)
    if model <= 0:
        raise ValueError(f'{p.name(volume)} has no brush')
    _, end = p.properties(model)
    return struct.unpack_from('<7f', p.data, end)[6]


def brush_box(p, volume, location=None, scale=None):
    """A volume's world box (lo, hi): its brush's bounds moved by its Location and scaled by its DrawScale3D and its
    brush component's Scale3D (volume_scale; an unturned volume only)."""
    if any(p.own(volume, 'Rotation', [0, 0, 0])):
        raise ValueError(f'{p.name(volume)} is turned')
    origin, extent = brush_bounds(p, volume)
    loc = location if location is not None else p.own(volume, 'Location', [0, 0, 0])
    if scale is None:
        scale = volume_scale(p, volume)
    lo = [loc[k] + scale[k] * (origin[k] - extent[k]) for k in range(3)]
    hi = [loc[k] + scale[k] * (origin[k] + extent[k]) for k in range(3)]
    return lo, hi


def hull_box(walker, p, volume):
    """A volume's world box (lo, hi) from its brush component's saved convex collision: BrushAggGeom's ConvexElems,
    each KConvexElem's ElemBox in the volume's own space, moved, scaled and turned with the volume. A cooked volume
    that saves no brush model keeps its shape there (the maps' camera blocking volumes: findings register F-252). None
    when it saves no hull."""
    import export_math
    component = p.own(volume, 'BrushComponent', 0) or p.own(volume, 'CollisionComponent', 0)
    if component <= 0:
        return None
    e = p.exports[component - 1]
    b = bytes(p.data[e['off']:e['off'] + e['size']])
    agg = find_prop(walker, b, legacy_props.props_start(p.data, e, p.names) - e['off'], len(b), 'BrushAggGeom[0]')
    if agg is None:
        return None
    convex = find_prop(walker, b, agg[2], agg[2] + agg[3], 'ConvexElems[0]')
    if convex is None:
        return None
    scale = [v * p.own(volume, 'DrawScale', 1.0) for v in p.own(volume, 'DrawScale3D', [1.0, 1.0, 1.0])]
    matrix = export_math.transform(p.own(volume, 'Location', [0.0, 0.0, 0.0]), p.own(volume, 'Rotation', [0, 0, 0]),
                                   scale)
    corners = []
    for start, end in struct_elements(walker, b, convex[2], convex[3]):
        box = find_prop(walker, b, start, end, 'ElemBox[0]')
        if box is None:
            continue
        v = struct.unpack_from('<6f', b, box[2])
        for x in (v[0], v[3]):
            for y in (v[1], v[4]):
                for z in (v[2], v[5]):
                    corners.append([sum(matrix[j][k] * c for k, c in enumerate((x, y, z))) + matrix[j][3]
                                    for j in range(3)])
    if not corners:
        return None
    return [min(c[k] for c in corners) for k in range(3)], [max(c[k] for c in corners) for k in range(3)]


def static_mesh(p, ci):
    """The static mesh a mesh component draws, or 0: a door leaf saves an unused StaticMeshComponent beside the
    skeletal one it draws with (private/plans/done/cars-doors-ladders-plan.md, 2.2 and step G4)."""
    return p.effective(ci, 'StaticMesh', 0) if p.cls(ci) in MESH_COMPONENTS else 0


def skeletal_mesh(p, ci):
    """The skeletal mesh a SkeletalMeshComponent draws (a door leaf's), or 0."""
    return p.effective(ci, 'SkeletalMesh', 0) if p.cls(ci) == 'SkeletalMeshComponent' else 0


def skeletal_points(p, ci, location, rotation, size=None):
    """World positions of a skeletal component's mesh in its reference pose (a door leaf, closed), with the actor at
    `location` and `rotation` (and `size`, a copy's sizeBy): the pose the export draws and the compiler's box
    (skeletal.read_skeletal)."""
    import numpy as np
    import lightmap_texels
    from skeletal import read_skeletal
    pos = np.array(read_skeletal(p, skeletal_mesh(p, ci))['positions'], float).reshape(-1, 3)[:, [0, 2, 1]]
    m = lightmap_texels.world_matrix(p, ci, location, rotation, size)
    return pos @ m[:3, :3].T + m[:3, 3]


def piece_box(p, actor, location, rotation, size=None):
    """The world box [x0, x1, y0, y1, z0, z1] of a piece's meshes with the actor at `location` and `rotation`, sized
    by `size` (a copy's sizeBy, None for none): its static meshes, and a door leaf's skeletal mesh in its reference
    pose."""
    import numpy as np
    import lightmap_texels
    pts = []
    for ci in subtree(p, actor):
        mi = static_mesh(p, ci)
        if mi > 0:
            positions = mesh_points(p, ci, mi)
            m = lightmap_texels.world_matrix(p, ci, location, rotation, size)
            pts.append(lightmap_texels.placed_bounds(p, mi, positions, m))
        elif skeletal_mesh(p, ci) > 0:
            pts.append(skeletal_points(p, ci, location, rotation, size))
    if not pts:
        raise ValueError(f'{p.name(actor)} has no mesh')
    pts = np.concatenate(pts)
    return [float(v) for k in range(3) for v in (pts[:, k].min(), pts[:, k].max())]


_POINTS = weakref.WeakKeyDictionary()     # package -> {static mesh: its vertices' positions} (mesh_points)


def mesh_points(p, ci, mi):
    """The game-space positions of static mesh `mi`'s vertices, as component `ci` (which draws it) has them
    (lightmap_texels.component_mesh's), read once for each mesh of an open package: piece_box asked for a copy's
    meshes again at each of its boxes, the buildings' members' too (about a quarter of a large map's edit). Not to be
    changed by who takes them."""
    held = _POINTS.setdefault(p, {})
    if mi not in held:
        import lightmap_texels
        held[mi] = lightmap_texels.component_mesh(p, ci)['positions']
    return held[mi]


_STATIC = weakref.WeakKeyDictionary()     # package -> its static flags (static_flags)


def static_flags(p):
    """(the map's one XComWorldDataContainer's export entry, its bytes, (NX, NY, NZ), {tile: the offset of its static
    flags in those bytes}), read once for each open package with world_links.static_tiles' checks (review finding
    52). They are the map's own bytes: a Build's seeds go into its grower's edits, never into the package."""
    found = _STATIC.get(p)
    if found is None:
        conts = [i for i in range(1, len(p.exports) + 1) if p.cls(i) == 'XComWorldDataContainer']
        if len(conts) != 1:
            raise ValueError(f'expected one XComWorldDataContainer, found {len(conts)}')
        e = p.exports[conts[0] - 1]
        blob = p.data[e['off']:e['off'] + e['size']]
        found = _STATIC[p] = (e, blob) + world_links.static_tiles(blob)[:2]
    return found


def seed_tiles_under(g, p, box, grid, seed=SEED, ring=1, above=1):
    """Seed bit `seed` on the tiles a piece's world `box` crosses, from level 1 up (seed_map.py's copy plan: the
    box plus a quarter tile in x and y), and on `ring` tiles around them and `above` levels over them, where the
    baked static flags have none of the low 12 bits: in-place edits of the map's XComWorldDataContainer. The ring and
    the level above are there because the bake marks them too: a lamp post's neighbours carry direction bits toward
    it at every level, and the tile over its top a bit of its own (EXP-20 run 4). Returns dict(tiles: the tile
    ranges, seeded: [(x, y, z, old, new)], already)."""
    t = seed_map.tiles_touched(box, grid, seed_map.MARGIN)
    t = seed_map.clamp((t[0] - ring, t[1] + ring, t[2] - ring, t[3] + ring, t[4], t[5] + above), grid)
    if t is None:
        return dict(tiles=None, seeded=[], already=0)
    e, blob, dims, where = static_flags(p)
    if tuple(dims) != (grid['nx'], grid['ny'], grid['nz']):
        raise ValueError(f'the world data is {dims} tiles, the level volume {grid}')
    seeded, already = [], 0
    for tile in seed_map.tile_set([('', '', '') + tuple(t)]):
        at = where[tile]
        flags, present = struct.unpack_from('<IB', blob, at)
        if flags & 0xFFF or e['off'] + at in g.edits:      # marked in the map, or seeded for another copy
            already += 1
            continue
        g.edit(e['off'] + at, struct.pack('<IB', flags | seed, 1))
        seeded.append(tile + (flags, flags | seed))
    return dict(tiles=list(t), seeded=seeded, already=already)


def plain_volume(p, index):
    """Whether an export is a plain volume: an actor whose only children are its brush component and model, and
    the component has none."""
    tc = p.own(index, 'BrushComponent', 0)
    kids = p.children.get(index, [])
    return tc > 0 and not ({p.cls(k) for k in kids} - {'BrushComponent', 'Model'}) and not p.children.get(tc)


def rebuild_template(p):
    """The volume add_rebuild_volume clones, by its name in the persistent level: REBUILD_TEMPLATE where the map has
    it, else the first plain volume with a brush model of the persistent level by REBUILD_FALLBACKS (F-59, F-67). A
    turned one would do as well: add_volume saves the clone unturned, its brush's own box stretched over the tiles."""
    if PL + REBUILD_TEMPLATE in p.by_name:
        return REBUILD_TEMPLATE
    if hasattr(p, '_rebuild_template'):
        return p._rebuild_template
    found = {}
    for path, index in p.by_name.items():
        cls = p.cls(index)
        if cls not in REBUILD_FALLBACKS or not path.startswith(PL) or '.' in path[len(PL):] or cls in found:
            continue
        if not plain_volume(p, index) or p.own(index, 'Brush', 0) <= 0:
            continue
        found[cls] = path[len(PL):]
    for cls in REBUILD_FALLBACKS:
        if cls in found:
            p._rebuild_template = found[cls]
            return p._rebuild_template
    raise ValueError('the map has no plain volume with a brush to clone a rebuild volume from')


def volume_scale(p, volume):
    """A volume's brush's scale in the world (x, y, z): its actor's DrawScale and DrawScale3D times its brush
    component's Scale and Scale3D (a capture volume the Build stretches keeps its stretch on its component:
    stretch_brush)."""
    scale = [float(v) * float(p.own(volume, 'DrawScale', 1.0) or 1.0) for v in p.own(volume, 'DrawScale3D', [1.0, 1.0, 1.0])]
    comp = p.own(volume, 'BrushComponent', 0)
    if isinstance(comp, int) and comp > 0:
        own = float(p.own(comp, 'Scale', 1.0) or 1.0)
        scale = [scale[k] * own * float(v) for k, v in enumerate(p.own(comp, 'Scale3D', [1.0, 1.0, 1.0]))]
    return scale


def stretch_brush(walker, g, p, volume, scale):
    """Volume `volume`'s brush stretched by `scale` (x, y, z: the DrawScale3D volume_pose gives) on its brush
    component's Scale3D, where the map `g` grows, its actor left unscaled (a DrawScale3D it saves put back to 1). For
    a hold area's capture volume (findings register F-365): the game draws its border with a component of the actor
    (`XComCapturePointVolume.InitVisualizationComponent`) sized and placed from the brush's bounds in the world, so a
    stretch on the actor's DrawScale3D stretches the border a second time and moves it off the box. The brush's
    collision and bounds take the component's scale as they take the actor's (a component's LocalToWorld)."""
    comp = p.own(volume, 'BrushComponent', 0)
    if not (isinstance(comp, int) and comp > 0):
        raise ValueError(f'{p.name(volume)} saves no brush component of its own')
    own = p.own(volume, 'DrawScale3D')
    if own is not None and any(abs(float(v) - 1.0) > 1e-6 for v in own):
        e = p.exports[volume - 1]
        data = bytearray(g.export_data(volume))
        data = set_vector(walker, g, data, legacy_props.props_start(p.data, e, p.names) - e['off'], 'DrawScale3D', [1.0, 1.0, 1.0])
        g.relocate(volume, bytes(data))
    uniform = float(p.own(comp, 'Scale', 1.0) or 1.0)
    e = p.exports[comp - 1]
    data = bytearray(g.export_data(comp))
    data = set_vector(walker, g, data, legacy_props.props_start(p.data, e, p.names) - e['off'], 'Scale3D',
                      [float(v) / uniform for v in scale])
    g.relocate(comp, bytes(data))


def volume_pose(p, volume, box):
    """(location, scale): the Location and DrawScale3D that stretch volume `volume`'s brush over `box` (world [x0, x1,
    y0, y1, z0, z1]), unturned, its own DrawScale kept (a capture volume takes the scale on its brush component
    instead: stretch_brush)."""
    origin, extent = brush_bounds(p, volume)
    uniform = float(p.own(volume, 'DrawScale', 1.0) or 1.0)
    centre = [(box[2 * k] + box[2 * k + 1]) / 2 for k in range(3)]
    half = [(box[2 * k + 1] - box[2 * k]) / 2 for k in range(3)]
    scale = [half[k] / (extent[k] * uniform) for k in range(3)]
    location = [centre[k] - scale[k] * uniform * origin[k] for k in range(3)]
    return location, scale


def component_imports(g, p, cls_name, component, what=None):
    """Import an XComGame actor's class and its default component. The writer can gain imports as it
    grows. Only the fallback (a unique top-level package in the original exports) belongs to the reader."""
    package = g.find_import('Package', 'XComGame', 0)
    if package is None:
        package = getattr(p, '_xcomgame_export', None)
        if package is None:
            found = [i for i, e in enumerate(p.exports, 1)
                     if e['outer'] == 0 and p.cls(i) == 'Package' and p.name(i) == 'XComGame']
            if len(found) != 1:
                raise ValueError(f'the map has no XComGame package to import {what or cls_name} from')
            p._xcomgame_export = package = found[0]
    cls = g.add_import('Core', 'Class', package, cls_name)
    default = g.add_import('XComGame', cls_name, package, f'Default__{cls_name}')
    return cls, g.add_import('Engine', component, default, f'{component}0')


def add_volume(g, p, box, cls_name, template, tag=None):
    """A volume of class `cls_name` (an XComGame class) whose bounds are `box` (world [x0, x1, y0, y1, z0, z1]): the
    map's plain volume `template` (its name in the persistent level; its actor and brush component, the brush model
    staying shared) cloned, placed and scaled, and retyped where it is of another class. Its Tag is `tag` (the class's
    name by default: the template's own tag would match what scripts look for by it). Returns dict(export, mapping
    (template export -> clone), template (its export), location, scale)."""
    walker = Walker(p, g)
    ti = p.by_name[PL + template]
    tc = p.own(ti, 'BrushComponent', 0)
    if not plain_volume(p, ti):
        raise ValueError(f'{template} is not a plain volume (an actor, a brush component and a model)')
    location, scale = volume_pose(p, ti, box)
    retype = p.cls(ti) != cls_name
    if retype:
        cls, comp_arch = component_imports(g, p, cls_name, 'BrushComponent', 'the volume class')
    first = len(g.entries) + 1
    mapping = {ti: first, tc: first + 1}
    name_index = g.name(cls_name) if retype else g.entries[ti - 1].name_index
    tag_index = g.name(tag or cls_name)
    for old in (ti, tc):
        e = p.exports[old - 1]
        off, size = e['off'], e['size']
        data = bytearray(p.data[off:off + size])
        start = legacy_props.props_start(p.data, e, p.names) - off
        for prop, at in walker.refs(bytes(data), start, size):
            value = struct.unpack_from('<i', data, at)[0]
            if value in mapping:
                struct.pack_into('<i', data, at, mapping[value])
        g.fresh_net_index(old, data, at=start - 4)
        if old == ti:
            at = walker.value(bytes(data), start, size, 'Tag[0]')
            if at is not None:
                struct.pack_into('<ii', data, at, tag_index, 0)
            data = set_vector(walker, g, data, start, 'Location', location)
            data = set_vector(walker, g, data, start, 'DrawScale3D', scale)
            if any(p.own(ti, 'Rotation', [0, 0, 0])):       # (the box is unturned)
                data = set_struct(walker, g, data, start, 'Rotation', 'Rotator', '<3i', [0, 0, 0])
            new = g.add_export(old, bytes(data), number=g.unused_number(name_index), name_index=name_index)
            if retype:
                g.entries[new - 1].put('<i', 0, cls)
            # its archetype stays the template's, none: the game's own placed volumes have none either (their class
            # default object stands in); the default object is imported for its brush component template
        else:
            new = g.add_export(old, bytes(data), number=g.entries[old - 1].name_number)
            g.entries[new - 1].put('<i', 8, mapping[ti])
            if retype:
                g.entries[new - 1].put('<i', 20, comp_arch)
        if new != mapping[old]:
            raise ValueError('the volume clones did not get the planned indices')
    return dict(export=mapping[ti], mapping=mapping, template=ti, location=location, scale=scale)


def box_reach(p, template, box):
    """The sphere radius the game gives a clone of the volume `template` (its name in the persistent level) placed
    over `box` (add_volume): the template's brush's sphere times the largest of the scales that stretch its brush
    over the box (volume_sphere's rule)."""
    ti = p.by_name[PL + template]
    _, extent = brush_bounds(p, ti)
    return brush_sphere(p, ti) * max((box[2 * k + 1] - box[2 * k]) / 2 / extent[k] for k in range(3))


def reach_box(p, template, centre, radius):
    """The box [x0, x1, y0, y1, z0, z1] to place a clone of `template` over so that the game's sphere for it has
    `radius` about `centre`: the template's brush scaled alike on every axis."""
    ti = p.by_name[PL + template]
    _, extent = brush_bounds(p, ti)
    scale = radius / brush_sphere(p, ti)
    return [centre[k // 2] + (scale if k % 2 else -scale) * extent[k // 2] for k in range(6)]


_DIAGONAL = weakref.WeakKeyDictionary()     # package -> its baked diagonal cover tiles (diagonal_tiles)
COVER_DIAGONAL = 0x10000
COVER_STORE = 1         # the container's second store: the cover flags (world_links.NAMES)
# the tiles over a floor tile that carry its standing-room mark (0x80000, research/native/cover-build.md, section 2):
# kept with a diagonal tile the rebuild leaves alone, since only the floor tile's own rebuild writes them
STANDING_ROOM = 2


def diagonal_tiles(p):
    """The tiles of the map's bake whose cover flags carry COVER_Diagonal (frozenset of (x, y, z)): where a unit in
    the corner of a slanted wall gets cover along the diagonals. The map's full build wrote the flag, from its cover
    seeds; a tile the battle rebuilds loses it for good (F-149). Empty for a package with no tile data."""
    found = _DIAGONAL.get(p)
    if found is None:
        try:
            blob = static_flags(p)[1]
        except ValueError:
            found = frozenset()
        else:
            store = world_links.parse_container(blob)['stores'][COVER_STORE]
            found = frozenset(t['tile'] for c in store['chunks'] for t in c['tiles']
                              if t['present'] and struct.unpack_from('<I', blob, t['off'])[0] & COVER_DIAGONAL)
        _DIAGONAL[p] = found
    return found


# a marked corner's cover bit: the diagonal facing (sx, sy) in game axes (research/native/cover-build.md, section 4's
# diagonal table; scene_metadata.DIAGONAL_DIRECTIONS)
DIAGONAL_BITS = {(-1, 1): 0x1, (1, -1): 0x2, (-1, -1): 0x4, (1, 1): 0x8}


def diagonal_edit(p, lane):
    """The project's diagonal cover (the native edit's `diagonalCover`: `marks` [{at, toward, low?}], `removed` [at],
    each `at` a world place in a tile, its middle; `low` the corners of `toward` that are half cover) as tiles of the
    map's grid (level_grid): dict(marks {tile: the cover bits of its corners (0x1 to 0x8), with the low bit (0x10 to
    0x80) of each half one}, removed (the map's marked tiles that lose their diagonal cover; a tile the project marks
    again is a mark), outside (the places off the grid or with no corner, left out)), or None for none. Diagonal
    cover by hand: private/plans/done/diagonal-cover-by-hand-and-views-plan.md, section 3.3."""
    if not lane or not (lane.get('marks') or lane.get('removed')):
        return None
    grid = level_grid(p)
    corner, dims = (grid['tx'], grid['ty'], grid['tz']), (grid['nx'], grid['ny'], grid['nz'])
    size = (seed_map.TILE, seed_map.TILE, seed_map.FLOOR)

    def tile(at):
        return tuple(int(math.floor((float(at[k]) - corner[k]) / size[k])) for k in range(3))
    marks, outside = {}, []
    for m in lane.get('marks') or []:
        t = tile(m['at'])
        bits = 0
        for d in m.get('toward') or []:
            bits |= DIAGONAL_BITS.get((int(d[0]), int(d[1])), 0)
        for d in m.get('low') or []:
            bits |= (DIAGONAL_BITS.get((int(d[0]), int(d[1])), 0) & bits) << 4       # (half: the corner's low bit)
        if not bits or not all(0 <= t[k] < dims[k] for k in range(3)):
            outside.append([float(v) for v in m['at']])
            continue
        marks[t] = marks.get(t, 0) | bits
    bake = diagonal_tiles(p)
    removed = {t for t in (tile(a) for a in lane.get('removed') or []) if t in bake and t not in marks}
    return dict(marks=marks, removed=removed, outside=outside)


def diagonal_marked(g, p):
    """The map's marked tiles (its bake's diagonal cover, diagonal_tiles) that the project leaves marked: less those
    its `removed` names (the grower's diagonal_edit, diagonal_edit's record). A frozenset."""
    edit = getattr(g, 'diagonal_edit', None)
    bake = diagonal_tiles(p)
    return frozenset(bake - edit['removed']) if edit else bake


def changed_tiles(boxes, grid):
    """The tiles world boxes stand on (scene_metadata.changed_tiles, the rule's one home: the compiler and the page
    count them so too), on the grid level_grid gives."""
    return scene_metadata.changed_tiles(boxes, (grid['ox'], grid['oy'], grid['oz']), (grid['nx'], grid['ny'], grid['nz']),
                                        (seed_map.TILE, seed_map.TILE, seed_map.FLOOR), seed_map.MARGIN)


def rebuild_spares(p, box, radius, spare=False, changed=None, edit=None):
    """What a rebuild volume over `box` (its bounds' sphere `radius`) must leave alone, or None when it reaches
    nothing of the kind: dict(corner: the game's tile corner, need: the tile box it is put there for (the tiles whose
    centres the box holds), forbidden: the tiles its volumes must not take, spared: the diagonal tiles among them the
    one volume would have reached, rebuilt: the diagonal tiles inside the box, which the rebuild takes, written: those
    inside it next to a change, which the Build writes itself, whole: those a change stands on, which the Build writes
    whole, on: the tiles the changes stand on).

    A diagonal tile outside the box is left alone, with the two tiles over it. Without `changed` one inside the box is
    rebuilt and loses its diagonal cover. With `changed` (the world boxes of what changed there: a copy, a hidden or
    moved piece, a piece whose flags change) every diagonal tile inside is left out of the rebuild too, with the two
    tiles over it but those a change stands on: a tile the changes do not stand on (changed_tiles) is next to them
    only, `written` (diagonal_keep.py works out what the change alters of it), and one they stand on is written
    `whole` (diagonal_keep works the tile out as the game's build would, its links included, F-154). With `spare` (a
    volume that is there for no change of the map's pieces: a grown grid's) the ones inside are left alone as they
    are. `edit` (diagonal_edit's record): the project's diagonal cover, its marks among the diagonal tiles and its
    removed ones out of them."""
    import rebuild_fit
    diagonal = diagonal_tiles(p)
    if edit:
        diagonal = (diagonal - edit['removed']) | frozenset(edit['marks'])
    if not diagonal:
        return None
    grid = level_grid(p)
    corner = (grid['tx'], grid['ty'], grid['tz'])
    need = rebuild_fit.centred(box, corner)
    if need is None:
        return None
    inside = lambda t: all(need[2 * k] <= t[k] <= need[2 * k + 1] for k in range(3))  # noqa: E731
    on = changed_tiles(changed, grid) if changed else None
    written = sorted(t for t in diagonal if not spare and inside(t) and on is not None and t not in on)
    whole = sorted(t for t in diagonal if not spare and inside(t) and on is not None and t in on)
    kept = {t for t in diagonal if spare or not inside(t)} | set(written) | set(whole)
    forbidden = set(kept)
    for x, y, z in kept:
        forbidden |= {(x, y, z + n) for n in range(1, STANDING_ROOM + 1)
                      if spare or not inside((x, y, z + n)) or on is not None and (x, y, z + n) not in on}
    reach = rebuild_fit.span([(box[2 * k] + box[2 * k + 1]) / 2 for k in range(3)], radius, corner)
    reached = lambda t: all(reach[k][0] <= t[k] <= reach[k][1] for k in range(3))  # noqa: E731
    rebuilt = sorted(t for t in diagonal if t not in kept)
    on_set = sorted(on) if on else []
    if not any(reached(t) for t in forbidden):
        return dict(corner=corner, need=need, forbidden=set(), spared=[], rebuilt=rebuilt, written=[], whole=[],
                    on=on_set) if rebuilt or on_set else None
    return dict(corner=corner, need=need, forbidden=forbidden, spared=sorted(t for t in kept if reached(t)),
                rebuilt=rebuilt, written=[t for t in written if reached(t)], whole=[t for t in whole if reached(t)],
                on=on_set)


def add_rebuild_volume(g, p, box, template=None, spare=False, changed=None):
    """An XComRebuildWorldDataVolume whose bounds are `box` (world [x0, x1, y0, y1, z0, z1]): the map's volume
    `template` (its actor and brush component) cloned, retyped, placed and scaled (add_volume). The battle rebuilds the
    tiles within the bounds' sphere radius of their centre, in x and y and in z (XGBattle.DoWorldDataRebuild), and
    that sphere is the template's brush's times the largest scale (volume_sphere), often far past the box. Returns
    dict(export, location, scale, bounds, rebuildExtent: that radius).

    Where that reach would take a tile with diagonal cover that the box is not there for (rebuild_spares; F-149), the
    box's tiles get several smaller volumes instead that reach none of them (rebuild_fit.fit). `export` is then the
    first, and add_to_level lists the others after it wherever it is listed; the record gains `fitted`
    (dict(volumes: the exports, spared: the diagonal tiles left alone)) and its location, scale and rebuildExtent are
    the first volume's. A record of a box that holds diagonal tiles names them in `diagonalRebuilt`: the rebuild takes
    their diagonal cover; with `changed` (rebuild_spares) they are left out instead, the ones next to the change named
    in `diagonalWritten` and the ones it stands on in `diagonalWhole`, and the grower gathers them (`diagonal_writes`,
    `diagonal_whole`) for the Build to write after (diagonal_keep.write). The grower gathers the `changed` boxes too
    (`change_boxes`), whose tiles the Build writes as the battle's rebuild will leave them (start_tiles.write)."""
    import rebuild_fit
    if changed:
        g.__dict__.setdefault('change_boxes', []).extend([float(v) for v in b] for b in changed)
    template = template or rebuild_template(p)
    radius = box_reach(p, template, box)
    spares = rebuild_spares(p, box, radius, spare, changed, getattr(g, 'diagonal_edit', None))
    cubes = rebuild_fit.fit(spares['need'], spares['forbidden']) if spares and spares['forbidden'] else []
    note = {'diagonalRebuilt': [list(t) for t in spares['rebuilt']]} if spares and spares['rebuilt'] else {}
    if spares and spares['written']:
        note['diagonalWritten'] = [list(t) for t in spares['written']]
        if not hasattr(g, 'diagonal_writes'):
            g.diagonal_writes = set()
        g.diagonal_writes.update(spares['written'])
    if spares and spares['whole']:
        note['diagonalWhole'] = [list(t) for t in spares['whole']]
        if not hasattr(g, 'diagonal_whole'):
            g.diagonal_whole = set()
        g.diagonal_whole.update(spares['whole'])
    if not cubes:
        made = add_volume(g, p, box, 'XComRebuildWorldDataVolume', template)
        return dict(export=made['mapping'][made['template']], template=template, location=made['location'],
                    scale=made['scale'], bounds=box, rebuildExtent=radius, **note)
    made, first = [], None
    for cube in cubes:
        centre, reach = rebuild_fit.pose(cube, spares['corner'])
        one = add_volume(g, p, reach_box(p, template, centre, reach), 'XComRebuildWorldDataVolume', template)
        made.append(one['mapping'][one['template']])
        first = first or dict(one, reach=reach)
    if not hasattr(g, 'rebuild_more'):
        g.rebuild_more = {}
    g.rebuild_more[made[0]] = made[1:]
    return dict(export=made[0], template=template, location=first['location'], scale=first['scale'], bounds=box,
                rebuildExtent=first['reach'], fitted=dict(volumes=made, spared=[list(t) for t in spares['spared']]),
                **note)


def diagonal_words(volume):
    """What a rebuild volume's record says of the map's diagonal cover, for the Build's log: '' for most."""
    fitted, lost = volume.get('fitted'), volume.get('diagonalRebuilt')
    kept = (volume.get('diagonalWritten') or []) + (volume.get('diagonalWhole') or [])
    words = ''
    if fitted:
        more = len(fitted['volumes']) - 1
        words = ((f" and {more} more" if more else '') + f" (fitted to its tiles: one volume over them would have "
                 f"reached {len(fitted['spared'])} tiles with diagonal cover, which the rebuild takes away)")
    if lost:
        words += f"; tiles {', '.join(str(tuple(t)) for t in lost)} are rebuilt and lose their diagonal cover"
    if kept:
        words += f"; tiles {', '.join(str(tuple(t)) for t in kept)} with diagonal cover written by the Build"
    return words


def diagonal_candidates(g, p, box, grid, carry):
    """The tiles a copy of one of the map's own pieces stands on (its world `box`; changed_tiles) where the Build may
    write a corner with diagonal cover the copy carries (diagonal_keep.write's `candidates`, F-155), gathered in the
    grower's `diagonal_candidates` {tile: 'carried'}. The copy (`carry`: (actor, location, rotation, size), the original
    and the copy's pose and sizeBy) carries the map's marks (diagonal cover plan, 5.4): a tile is 'carried' where its
    centre, taken back through the copy's move, falls on a tile of the original's with diagonal cover in the bake that
    the project leaves marked (diagonal_marked), and nothing elsewhere; a carried tile gets diagonal cover where a
    diagonal still gives some there, as a seeded tile would. A piece with no place of its own in the map (made from
    numbers, a cover block, a piece brought from another map) carries nothing: its diagonal cover is what the project
    marks (KB-20)."""
    import numpy as np
    from export_math import transform
    tiles = changed_tiles([box], grid)
    found = g.__dict__.setdefault('diagonal_candidates', {})
    marked = diagonal_marked(g, p)
    if not marked:
        return
    actor, location, rotation, size = carry
    src = np.array(transform(*placed_pose(p, actor), [1.0, 1.0, 1.0]), float)
    dst = np.array(transform(location, rotation, size or [1.0, 1.0, 1.0]), float)
    back = src @ np.linalg.inv(dst)
    corner = (grid['tx'], grid['ty'], grid['tz'])
    size = (seed_map.TILE, seed_map.TILE, seed_map.FLOOR)
    for t in tiles:
        centre = [corner[k] + size[k] * (t[k] + 0.5) for k in range(3)] + [1.0]
        home = back @ np.array(centre)
        if tuple(int(np.floor((home[k] - corner[k]) / size[k])) for k in range(3)) in marked:
            found[t] = 'carried'


def tile_volume(g, p, tile, grid=None):
    """A small rebuild volume over one tile (x, y, z): its bounds' sphere (radius 24) stays inside the tile, so the
    battle's rebuild of it queues that tile alone. A ladder copy's linked top tile gets one, first among the
    volumes the Build adds (research/native/ladder-links.md, "The rebuild's work set"). The volume is the template's
    brush scaled alike on every axis to that sphere (reach_box): a box of 32 by 32 by 16 gave a sphere of 24 only
    where the template's brush is a cube (F-150)."""
    import rebuild_fit
    grid = grid or level_grid(p)
    c = [grid['ox'] + (tile[0] + 0.5) * seed_map.TILE, grid['oy'] + (tile[1] + 0.5) * seed_map.TILE,
         grid['oz'] + (tile[2] + 0.5) * seed_map.FLOOR]
    return add_rebuild_volume(g, p, reach_box(p, rebuild_template(p), c, rebuild_fit.SINGLE))


def actor_list(p, data=None):
    """The persistent Level's actor list, where it lies: (the Level's export index, the list's offset in `data`, the
    actors: export indices, 0 for an empty slot, in order). `data` is the Level's export bytes as an edit has left them
    (a Grower's export_data), else the map's own (the offset then in p.data). The list is the first thing of the
    Level's native data, owned by the Level; anything else is refused. The one reader of it (review finding 55)."""
    level = p.by_name['TheWorld.PersistentLevel']
    end = p.properties(level)[1]
    at = end if data is None else end - p.exports[level - 1]['off']
    data = p.data if data is None else data
    owner, count = struct.unpack_from('<ii', data, at)
    if owner != level:
        raise ValueError('the Level does not start its native data with its actor list')
    return level, at, list(struct.unpack_from('<%di' % count, data, at + 8))


def level_actors(p):
    """The persistent Level's actor list (export indices, 0 for an empty slot), in order."""
    return actor_list(p)[2]


def volume_sphere(p, volume):
    """(origin, radius) of a volume's bounds as the game reads them: its brush's bounds moved and scaled with the
    actor, the sphere's radius the brush's own times the actor's largest scale on any axis (UE3's
    FBoxSphereBounds::TransformBy; findings register F-150: read off a battle's save to the tile). It is not the
    scaled box's diagonal: a flat brush stretched upward gets a sphere many times its box."""
    origin, extent = brush_bounds(p, volume)
    scale = [v * p.own(volume, 'DrawScale', 1.0) for v in p.own(volume, 'DrawScale3D', [1.0, 1.0, 1.0])]
    loc = p.own(volume, 'Location', [0.0, 0.0, 0.0])
    radius = brush_sphere(p, volume) * max(abs(v) for v in scale)
    if any(p.own(volume, 'Rotation', [0, 0, 0])):
        if any(abs(v) > 1e-3 for v in origin):
            raise ValueError(f'{p.name(volume)} is turned about an off-centre brush')
        return list(loc), radius
    return [loc[k] + scale[k] * origin[k] for k in range(3)], radius


def rebuild_order(p, queued=True):
    """The battle's rebuild work set at level start, in order, as {tile: place}: XGBattle.DoWorldDataRebuild calls
    RebuildTileData(Origin, SphereRadius, SphereRadius) for every XComRebuildWorldDataVolume (AllActors: the
    persistent level's actor list first, the streamed levels' after), and each call adds the tiles of the box Origin ±
    SphereRadius, X outer, Y middle, Z inner, whose static flags have a bit in 0xFFF; a tile keeps the place it was
    first added at (research/native/ladder-links.md, G5). Not read here: the streamed levels' volumes (a map's patch
    levels: KNOWN-BUGS.md KB-22), and what queues before them, LWR's meld containers (each its place ± 144 across and
    ± 64 up, at random places: F-162) and its bomb mutator. With `queued` False, every tile of the boxes whatever its
    flags: the tiles a seed bit would put in the work set (start_tiles.py)."""
    import math
    grid = level_grid(p)
    _, blob, dims, where = static_flags(p)
    size = (seed_map.TILE, seed_map.TILE, seed_map.FLOOR)
    # the game works the boxes' tiles out from its own corner (WorldBounds'), a unit under the level volume's
    lo_of = (grid['tx'], grid['ty'], grid['tz'])

    def flags(tile):
        at = where.get(tile)
        if at is None:
            return 0
        value, present = struct.unpack_from('<IB', blob, at)
        return value if present else 0

    order = {}
    # Overlapping rebuild spheres can cover the same column thousands of times.
    # Visit each Z once, including tiles whose flags keep them out of the queue.
    visited = {}
    for a in level_actors(p):
        if a <= 0 or p.cls(a) != 'XComRebuildWorldDataVolume':
            continue
        c, r = volume_sphere(p, a)
        span = [(max(0, math.floor((c[k] - r - lo_of[k]) / size[k])), min(dims[k] - 1, math.floor((c[k] + r - lo_of[k]) / size[k])))
                for k in range(3)]
        low, high = span[2]
        if low > high:
            continue
        mask = (1 << (high + 1)) - (1 << low)
        for x in range(span[0][0], span[0][1] + 1):
            for y in range(span[1][0], span[1][1] + 1):
                column = x, y
                old = visited.get(column, 0)
                todo = mask & ~old
                if not todo:
                    continue
                visited[column] = old | mask
                while todo:
                    bit = todo & -todo
                    tile = x, y, bit.bit_length() - 1
                    if not queued or flags(tile) & 0xFFF:
                        order[tile] = len(order)
                    todo ^= bit
    return order


def ladder_firsts(ladders, firsts):
    """The ladders' top tile volumes in the order they go first in the level's list: highest first, so where one
    climb's foot is another's top (two ladders stacked up a tower), that tile is queued after the top over it and the
    upper climb keeps its down link (ladder_order); then any other of `firsts`, as they were."""
    tops = [l['topVolume']['export'] for l in sorted(ladders, key=lambda l: -l['top'][2])]
    return tops + [f for f in firsts if f not in set(tops)]


def ladder_order(p, ladders):
    """Each ladder copy's climb against the built map's rebuild order (rebuild_order): `ladders` [{copy, foot, top}]
    (tiles). The rebuild makes a ladder's links from its foot tile, which must be queued; the down link survives when
    the top tile comes first, or is never queued. Returns the records with each tile's place; raises ValueError when
    a climb would lose a link."""
    order = rebuild_order(p)
    out = []
    for l in ladders:
        foot, top = order.get(tuple(l['foot'])), order.get(tuple(l['top']))
        rec = dict(l, footPlace=foot, topPlace=top)
        out.append(rec)
        if foot is None:
            raise ValueError(f"{l['copy']}'s foot tile {l['foot']} is in no rebuild volume: the game makes no climb")
        if top is not None and top > foot:
            raise ValueError(f"{l['copy']}'s top tile {l['top']} is rebuilt after its foot {l['foot']} (places {top} and "
                             f"{foot}): the top's rebuild would take the climb's down link away")
    return out


def has_mesh(p, actor):
    return any(static_mesh(p, ci) > 0 or skeletal_mesh(p, ci) > 0 for ci in subtree(p, actor))


def sky_dome(p, actor):
    """Whether the actor is a backdrop of the sky: every mesh it draws is one of the Skybox package's (a dome round the
    map, a black ground plane under it), as the export's `environment` and the library's rule have it (the time of day's
    sky, T-S6)."""
    meshes = [static_mesh(p, ci) for ci in subtree(p, actor) if static_mesh(p, ci) > 0]
    return bool(meshes) and all(p.name(m).startswith('Skybox.') for m in meshes)


# Whether the actor collides: it does (bCollideActors) and one of its mesh components does (CollideActors). The
# export's rule too. The world traces of the tile build and its floor line meet only such a piece.
collides = piece_flags.collides


def touches_tiles(p, actor, walking=None):
    """Whether a piece can touch the game's tiles: it collides, or the tile build's occupancy fills tiles with it though
    it collides with nothing (piece_flags.fills_tiles; `walking`, a copy's request, in place of its own setting:
    KB-43's corn closed its tiles on a cleared map, where every tile is rebuilt). A piece that does neither (a sky dome,
    walking off) changes no tile, so its copy seeds none and its delete rebuilds none (F-93, F-201). Nor does the sky's
    backdrop with walking on (Act1_IntroLevel's dome), which the occupancy step passes by (sky_dome; tile_world, F-384)."""
    return collides(p, actor) or (piece_flags.fills_tiles(p, actor, walking) and not sky_dome(p, actor))


# Scenery the map shows but the game ignores (F-100): the ground planes and pavements a map is seen against beyond
# its play area save their collision off (bCollideActors and bPathColliding on the actor, CollideActors and
# BlockRigidBody on its mesh), so the tile rebuild finds no floor on them. A piece no taller than this is low enough
# to be ground, a pavement or a stain. The one rule of the page, the compiler and the Build (piece_flags.low_scenery:
# the editor shows such a piece's Floor on where the Build reaches it, and its Floor off keeps it as it is, F-289).
SCENERY_LOW = piece_flags.SCENERY_LOW
SCENERY_CLASSES = piece_flags.SCENERY_CLASSES


def walkable_scenery(p, actor, box):
    """Whether a piece is low scenery that collides with nothing (F-100; piece_flags.low_scenery, with collides, the
    export's rule): a level actor of a static mesh, its world `box` ([x0, x1, y0, y1, z0, z1]) at most SCENERY_LOW
    high."""
    return (any(static_mesh(p, ci) > 0 for ci in subtree(p, actor))
            and piece_flags.low_scenery(p.cls(actor), collides(p, actor), box))


def make_walkable(g, p, actor, mapping=None):
    """The piece `actor` (or its clone, by clone_actor's `mapping` {original export: clone}) with its collision on,
    as the game's floor pieces have it: bCollideActors and bPathColliding on the actor, CollideActors and
    BlockRigidBody on each of its mesh components (F-100). Same-size writes where the export saves them false;
    added where it saves none."""
    import native_lights
    mapping = mapping or {}
    walker = Walker(p, g)
    parts = [(actor, ('bCollideActors', 'bPathColliding'))]
    parts += [(ci, ('CollideActors', 'BlockRigidBody')) for ci in subtree(p, actor) if static_mesh(p, ci) > 0]
    for source, names in parts:
        index = mapping.get(source, source)
        data = bytearray(g.export_data(index))
        start = native_lights.props_start(p, source)
        for name in names:
            data = native_lights.set_property(walker, g, data, start, name, 'BoolProperty', None, b'\x01')
        g.relocate(index, bytes(data))


# what ground_collision writes on a ground shape's clone: always (on a donor of SCENERY_CLASSES the second too), and
# where the donor saves them (piece_flags.MADE_GROUND says the flags' part of it to the page and the compiler)
GROUND_ON = ('bCollideActors', 'bPathColliding')
GROUND_SAVED = (('bIgnoreForCover', b'\x00'), ('bCanClimbOnto', b'\x01'), ('bIsValidDestination', b'\x01'),
                ('bWorldGeometry', b'\x01'), ('bCanStepUpOn', b'\x01'))


def ground_collision(g, p, actor, mapping):
    """A ground shape's copy (custom geometry plan, M6) collides, whatever its donor saves: many of the game's ground
    planes are backdrop saved with their collision off and some ignore cover (research/evidence/ground-audit.py). The
    clone (clone_actor's `mapping`) gets bCollideActors on the actor (bPathColliding too on an XComLevelActor, as
    make_walkable gives) and CollideActors and BlockRigidBody on its mesh components; bIgnoreForCover off and
    bCanClimbOnto, bIsValidDestination, bWorldGeometry and bCanStepUpOn on where the donor saves them otherwise
    (written only where saved: a class without them must not get them; EXP-79 run D: URB_Demolition_EWI's grass plane
    saves bWorldGeometry off, and a block made from it was walked into, its top never the cursor's; the asphalt
    StaticMeshActor of URB_CommercialAlley saves bCanStepUpOn off, and no soldier climbed onto a block made from it).
    Returns the names changed."""
    import native_lights
    walker = Walker(p, g)
    changed = []
    on = GROUND_ON if p.cls(actor) in SCENERY_CLASSES else GROUND_ON[:1]
    parts = [(actor, on, GROUND_SAVED)]
    parts += [(ci, ('CollideActors', 'BlockRigidBody'), ()) for ci in subtree(p, actor) if static_mesh(p, ci) > 0]
    for source, names, saved_only in parts:
        index = mapping.get(source, source)
        data = bytearray(g.export_data(index))
        start = native_lights.props_start(p, source)
        for name in names:
            if p.effective(source, name, True) is False:
                changed.append(name)
            data = native_lights.set_property(walker, g, data, start, name, 'BoolProperty', None, b'\x01')
        for name, raw in saved_only:
            at = walker.value(bytes(data), start, len(data), name + '[0]')
            if at is not None and data[at:at + 1] != raw:
                data[at:at + 1] = raw
                changed.append(name)
        g.relocate(index, bytes(data))
    return changed


def shell_collision(g, p, actor, mapping, collides=True, *, floor=False):
    """A made shape's copy (made shells plan, 6.3, 6.4): `collides`, as a ground shape's copy (bCollideActors on the
    actor; CollideActors and BlockRigidBody on its mesh components), its floor and the rest left to its role's flags
    (set_roles writes them); not `collides` (collision mode 'none': scenery), those three written off, so no trace
    meets it whatever its mesh saves. A colliding floor must also meet the engine's zero-extent line
    (tile_world.World._place): a backdrop donor can have world geometry or that trace switched off.
    Returns the names changed."""
    import native_lights
    walker = Walker(p, g)
    changed = []
    value = b'\x01' if collides else b'\x00'
    actor_keys = ('bCollideActors',)
    mesh_keys = ('CollideActors', 'BlockRigidBody')
    if collides and floor:
        actor_keys += ('bWorldGeometry',)
        mesh_keys += ('BlockZeroExtent',)
    parts = [(actor, actor_keys)]
    parts += [(ci, mesh_keys) for ci in subtree(p, actor) if static_mesh(p, ci) > 0]
    for source, names in parts:
        index = mapping.get(source, source)
        data = bytearray(g.export_data(index))
        start = native_lights.props_start(p, source)
        for name in names:
            if p.effective(source, name, True) is not collides:
                changed.append(name)
            data = native_lights.set_property(walker, g, data, start, name, 'BoolProperty', None, value)
        g.relocate(index, bytes(data))
    return changed


def show_copy(g, p, actor, mapping):
    """A copy's actor written bHidden false (a made piece's: it draws a mesh of its own)."""
    import native_lights
    index = mapping.get(actor, actor)
    data = bytearray(g.export_data(index))
    data = native_lights.set_property(Walker(p, g), g, data, native_lights.props_start(p, actor), 'bHidden',
                                      'BoolProperty', None, b'\x00')
    g.relocate(index, bytes(data))


def in_grid(box, grid):
    """Whether a world box crosses the tile grid's footprint (level_grid's)."""
    return (box[1] > grid['ox'] and box[0] < grid['ox'] + 96.0 * grid['nx']
            and box[3] > grid['oy'] and box[2] < grid['oy'] + 96.0 * grid['ny'])


def assembly_box(p, members):
    """The world box of an assembly's copy: the union of its members' piece_box ([(actor, location, rotation, size)],
    size a copy's sizeBy or None; a member of three items has none, as clone_assembly's), of those with a static mesh
    (a door's skeletal leaf is boxed by its frame until step G4)."""
    boxes = [piece_box(p, *m[:3], m[3] if len(m) > 3 else None) for m in members if has_mesh(p, m[0])]
    if not boxes:
        raise ValueError(f'no member of {[p.name(m[0]) for m in members]} has a mesh')
    return [f(b[k] for b in boxes) for k in range(6) for f in [(min, max)[k % 2]]]


def add_tiles_box(g, p, box):
    """A copy's tiles, for its world box [x0, x1, y0, y1, z0, z1] (a piece's piece_box, an assembly's assembly_box):
    seeds above the ground and a rebuild volume over every tile it crosses (level 0 has floor flags everywhere, so the
    rebuild always re-checks it). Returns the manifest's `tiles` section; its `volume` is the new actor to add to the
    level. None for a box that crosses no tile of the map (a piece outside the level volume, as the maps' own backdrop
    pieces are): it has no tiles to seed or rebuild."""
    grid = level_grid(p)
    seeds = seed_tiles_under(g, p, box, grid)
    t = seeds['tiles']
    if t is None:
        return None
    x0, x1, y0, y1, _, z1 = seed_map.world_of(t, grid)
    volume = add_rebuild_volume(g, p, [x0, x1, y0, y1, grid['oz'] - seed_map.REBUILD_PAD, z1], changed=[box])
    return dict(grid=grid, box=box, tiles=t, seeded=len(seeds['seeded']), alreadyMarked=seeds['already'],
                seededTiles=[list(x[:3]) for x in seeds['seeded']], volume=volume)


def hide_tiles(g, p, box, grid=None):
    """A rebuild volume over the tiles a hidden piece's world `box` crosses, plus a ring of one tile, so the game's
    rebuild at load re-checks them without it (they carry the bake's marks already: no seeds are needed). Returns the
    volume section, or None for a box that crosses no tile of the map (a piece outside the level volume): there is
    nothing to re-check."""
    grid = grid or level_grid(p)
    t = seed_map.tiles_touched(box, grid, seed_map.MARGIN)
    # (a piece in the ground level alone, a flat ground plane among them, reaches no level from 1 up, which seeds
    # count from: its tiles still need re-checking, and the volume reaches down to the grid's bottom anyway. EXP-78:
    # the farm's deleted ground plane at -128 kept its floors, "outside the map's tiles")
    t = t[:5] + (max(t[5], t[4] - 1),) if t else None
    t = seed_map.clamp((t[0] - 1, t[1] + 1, t[2] - 1, t[3] + 1, t[4], t[5] + 1), grid) if t else None
    if t is None:
        return None
    x0, x1, y0, y1, _, z1 = seed_map.world_of(t, grid)
    return dict(tiles=list(t), volume=add_rebuild_volume(g, p, [x0, x1, y0, y1, grid['oz'] - seed_map.REBUILD_PAD, z1],
                                                         changed=[box]))


def stream_tile_edits(g, p, stream_tiles):
    """The base map's tiles under a mission level's solid objects as the project leaves them (the native edit's
    streamTiles, stream_copy.tile_boxes: [{stream, actor, old, new}], each a world box or None): rebuilt where one
    stood (hide_tiles), seeded and rebuilt where one stands now (add_tiles_box). An added array has no old box and a
    deleted one no new box (the EXALT missions plan, Part F): that end has nothing to rebuild. Returns (the manifest's
    rows: stream, actor, old and new tiles, seeded; the rebuild volumes made)."""
    record, volumes = [], []
    for t in stream_tiles or ():
        old = hide_tiles(g, p, t['old']) if t.get('old') else None
        new = add_tiles_box(g, p, t['new']) if t.get('new') else None
        volumes += [v['volume']['export'] for v in (old, new) if v]
        record.append(dict(stream=t['stream'], actor=t['actor'], old=old['tiles'] if old else None,
                           new=new['tiles'] if new else None, seeded=new['seeded'] if new else 0))
    return record, volumes


def hidden_actor(p, name):
    """Resolve the same level actor for early lighting exclusions and later removal."""
    actor = p.by_name.get(PL + name)
    if actor is None or p.exports[actor - 1]['outer'] != p.by_name['TheWorld.PersistentLevel']:
        raise ValueError(f"no piece {name} in the map's level to hide")
    return actor


def hide_pieces(g, p, hides, volumes=True):
    """The pieces `hides` ({name, box}: actors of the map's level, as an editor delete or move hides them) taken out
    of the map as the level designer's delete takes them: each one's slot in the Level's actor list becomes None, so
    the game never spawns it into the world (no mesh, collision, cover or line of sight; the loot count,
    XComCollectible.CollectCollectibles, walks the same list, so a hidden collectible isn't loot). Every other piece's
    AffectedChildren drops it, so breaking one doesn't put it through its states. Building floor caches and visibility
    groups that list it keep a dormant object. A rebuild volume over each re-checks its tiles at load (hide_tiles); a
    piece outside the map's tiles has none (its section's `tiles` and `volume` are None), and neither has a piece that
    touches no tile (touches_tiles; its section says `collides: false`): a sky dome 127,000 units across, whose volume
    would rebuild every tile, as a copy of one seeded every tile (F-93; F-201). A piece that collides with nothing but
    fills its tiles by its walking has one (KB-43). Without `volumes` (a cleared map, whose one volume covers the whole
    grid: clear_level) none has a volume of its own.
    Returns (the manifest's sections, the volumes to add to the level)."""
    walker = Walker(p, g)
    level = p.by_name['TheWorld.PersistentLevel']
    grid = level_grid(p)
    rebuild = volumes       # (the list below takes the name)
    gone, out, volumes = set(), [], []
    for h in hides:
        i = hidden_actor(p, h['name'])
        gone.add(i)
        box = [float(v) for v in h['box']] if h.get('box') else piece_box(p, i, *placed_pose(p, i))
        touches = touches_tiles(p, i)
        if touches and not rebuild:
            # The shared clear volume replaces the individual volumes, but a deleted wall can
            # change cover on a surviving floor. Include its old bounds in the startup pass.
            g.__dict__.setdefault('change_boxes', []).append(box)
        tiles = hide_tiles(g, p, box, grid) if rebuild and touches else None
        if tiles:
            volumes.append(tiles['volume']['export'])
        out.append(dict(name=h['name'], export=i, box=box, tiles=tiles['tiles'] if tiles else None,
                        volume=tiles['volume'] if tiles else None, unlinkedFrom=[],
                        **({'collides': False} if rebuild and not touches else {})))
    empty_slots(g, p, gone)
    # the pieces that list a hidden one as a child
    by_export = {s['export']: s for s in out}
    for i in range(1, len(p.exports) + 1):
        if p.cls(i) not in BREAKABLE or p.exports[i - 1]['outer'] != level or i in gone:
            continue
        ei = p.exports[i - 1]
        start = legacy_props.props_start(p.data, ei, p.names) - ei['off']
        kids = object_array(walker, p.data[ei['off']:ei['off'] + ei['size']], start, 'AffectedChildren')
        if not set(kids) & gone:
            continue
        cur = bytearray(g.export_data(i))
        now = object_array(walker, cur, start, 'AffectedChildren')
        g.relocate(i, bytes(set_object_array(walker, g, cur, start, 'AffectedChildren', [k for k in now if k not in gone])))
        for k in set(kids) & gone:
            by_export[k]['unlinkedFrom'].append(p.name(i).split('.')[-1])
    return out, volumes


def empty_slots(g, p, gone):
    """The persistent Level's actor list with the actors `gone` (export indices) in it as empty slots (None), as the
    level designer's delete leaves them: the game never spawns them. The Level export is relocated."""
    data = bytearray(g.export_data(p.by_name['TheWorld.PersistentLevel']))
    level, at, listed = actor_list(p, data)
    found = set()
    for k, actor in enumerate(listed):
        if actor in gone:
            found.add(actor)
            struct.pack_into('<i', data, at + 8 + 4 * k, 0)
    if found != set(gone):
        raise ValueError(f'not in the Level\'s actor list: {sorted(p.name(i) for i in set(gone) - found)}')
    g.relocate(level, bytes(data))


# ---------------------------------------------------------------- a cleared map (private/plans/done/clear-map-plan.md)
# What clear_level takes out of the persistent level's actor list for each part of the map a project clears
# (private/plans/done/modular-clear-plan.md, section 4; the Clear map plan's section 7, step 1, and F-159 before it):
# what the editor never showed of that part. The pieces themselves, the lights the editor edits, the spawn points and
# the landing zones go by the project's own records. Classes are matched exactly.
CLEAR_PARTS = dict(
    # what belonged to the pieces: building and floor volumes (without pieces they would still cut away and hide at
    # their old places; the map's cursor volumes are the shell stage's, which takes them out and brings even storeys
    # over the grid: shell.py --clear); path-blocking, camera-blocking and damage volumes (EXP-08 switched Bar's off
    # for the same reason); cover seeds, the cover the old geometry gave (the C0 survey's proposal; their native side
    # is not read); the stains on them (F-50), the wires between poles and the area lights the bake made for glowing pieces
    pieces=('XComBuildingVolume', 'XComFloorVolume', 'PathBlockingVolume', 'GameCameraBlockingVolume', 'BlockingVolume',
            'XComDamageVolume', 'DynamicBlockingVolume', 'XComCameraVolume', 'XComHideVolume', 'XComCoverSeed',
            'DecalActor', 'DecalActorMovable', 'XComCable', 'XComCablePoint', 'GeneratedMeshAreaLight'),
    # the placed lights the editor cannot edit (it deletes the others by records); the directional lights and the sky
    # light stay
    lights=('PointLight', 'PointLightMovable', 'PointLightToggleable', 'SpotLight', 'SpotLightMovable',
            'SpotLightToggleable', 'XComPointLight', 'XComSpotLight'),
    # smoke, steam, fire, animals and glints (F-50), and the map's ambient sounds: the jukebox, the hum
    # (18 November 2026: Clear left them in the play area); the landing's go with its Skyranger, kept as the landing's
    effects=('Emitter', 'LensFlareSource', 'AmbientSound', 'AmbientSoundSimple', 'AmbientSoundSimpleToggleable',
             'AmbientSoundNonLoop', 'AmbientSoundMovable'),
    # the map's trigger volumes (touch triggers, water volumes units wade in, the empty ones) and sight points (F-159).
    # Left, water still makes units wade where the stream was, a crashed UFO's entry narration plays on an empty field
    # and a console's narration when its place is seen. A trigger volume taken out has its events switched off too
    # (switch_off_events). With the Build's talk plan (clear_level's `talk`: the fixes batch plan, C3), a sight point
    # whose remote events start more than talk stays (the Chryssalid Hive's, the Meld tutorial's, the Temple Ship's;
    # the Build names none to keep where the pieces are cleared too, F-285),
    # and the events of the level's script that only speak are switched off (the alien bases' closing line). A mission
    # stream's are taken by the same rule in the variant's copy of it (stream_copy.py --clear-talk).
    triggers=('TriggerVolume', 'XComSquadVisiblePoint'),
    # Long War's patch levels (project schema 13, KB-39): nothing of the map's own; the variant's records stream none of
    # them (the compiler's dropPatches, the Build's config_lines), and the compiler hands this part no clear of its own
    patches=(),
)
# every part's classes: what a clear of the whole map takes
CLEAR_OUT = tuple(c for classes in CLEAR_PARTS.values() for c in classes)
# What of CLEAR_OUT a part that keeps the scenery outside the play area leaves when it stands outside (the compiler's
# `keepOutside` box): the lights, smoke, stains, glints, sounds and triggers of the pieces kept there. Volumes go
# wherever they stand. Wires use the span between their ends (outside_cables), not the actor's pivot.
KEEP_OUTSIDE = ('Emitter', 'DecalActor', 'DecalActorMovable', 'LensFlareSource', 'PointLight', 'PointLightMovable',
                'AmbientSound', 'AmbientSoundSimple', 'AmbientSoundSimpleToggleable', 'AmbientSoundNonLoop', 'AmbientSoundMovable',
                'PointLightToggleable', 'SpotLight', 'SpotLightMovable', 'SpotLightToggleable', 'GeneratedMeshAreaLight',
                'XComPointLight', 'XComSpotLight', 'TriggerVolume', 'XComSquadVisiblePoint')
# What a clear leaves (section 2's "Stay" rows), so an actor of a class on neither list is named in the report
CLEAR_KEEP = (
    'DominantDirectionalLight', 'DirectionalLight', 'DirectionalLightToggleable', 'SkyLight', 'SkyLightToggleable',
    'XComLevelVolume', 'XComCursorVolume', 'LightmassImportanceVolume', 'PostProcessVolume', 'WorldInfo', 'PlayerStart', 'PointInSpace',
    'XComSpawnPoint', 'XComSpawnPoint_Alien', 'XComAlienPod', 'XComAlienPod_Abduction', 'XComAlienPathNode',
    'XComMeldContainerSpawnPoint', 'XComNoSpawnVolume', 'XComRebuildWorldDataVolume',
    'XComAlienPod_Terror', 'XComAlienPod_Hunter', 'XComAlienSpawnVolume', 'XComWaveSystem', 'XComRainVolume',
    'XComWeatherControl',
    # a prefab's instance stays: the native picks the squad's spawn group from the points prefabs hold (F-96)
    'PrefabInstance', 'VisGroupActor', 'Note', 'KActor', 'CameraActor', 'XComCapturePointVolume',
    'XComDropshipAudioActor', 'XComTacticalSoundManager', 'XComInteractPoint', 'XComExtractionVolume',
    # the pieces: the editor's delete records take each one out, and the page shows them
    'XComLevelActor', 'StaticMeshActor', 'XComDestructibleActor', 'XComCollectible', 'XComFracLevelActor',
    'XComDecoFracLevelActor', 'KAsset', 'XComInteractiveLevelActor', 'XComLadder', 'XComMergedLevelActor',
    'XComOpacityFadeLevelActor', 'SkeletalMeshActor', 'SkeletalMeshActorMAT',
)


def archetype_path(p, i):
    """The archetype an actor was placed from (an import or an export's path), or ''."""
    a = p.exports[i - 1]['arch']
    return p.name(a) if a else ''


def landing_actor(p, i):
    """Whether a level actor is one of the landing's prefabs' (by its archetype; section 4): never taken out (LWR spawns
    the landing from them, a plain install plays them), the evac volume among them, which is a building volume, and
    the grounded Skyranger's dust, an emitter placed beside its prefab (the C0 survey: 17 landing actors on Bar)."""
    return scene_metadata.landing_archetype(archetype_path(p, i))


def cable_outside(a, b, box):
    """Is the whole span outside? Clip the interval along the wire to the play area's x and y ranges."""
    start, end = 0.0, 1.0
    for axis in (0, 1):
        low, high = box[axis], box[axis + 2]
        step = b[axis] - a[axis]
        if not step:
            if not low <= a[axis] <= high:
                return True
        else:
            u, v = sorted(((low - a[axis]) / step, (high - a[axis]) / step))
            start, end = max(start, u), min(end, v)
    return start > end


def outside_cables(p, listed, box, keep):
    """Wires left by a clear that keeps outside scenery. Trainyard shares end points between cables and a point's
    Owner can be a different wire. Keep each point used by a surviving span, even if another span loses it."""
    outside = set()
    for i in listed:
        if i <= 0 or p.cls(i) != 'XComCable':
            continue
        ends = [p.effective(i, key, 0) for key in ('PointA', 'PointB')]
        points = [j if j > 0 and p.cls(j) == 'XComCablePoint' else i for j in ends]
        a, b = (placed_pose(p, j)[0] for j in points)
        if i in keep or cable_outside(a, b, box):
            outside.update((i, *points))
    return outside


def clear_level(g, p, gone=(), keep=(), parts=None, talk=None):
    """The parts of the map a project clears (the clear-by-parts plan, section 4): every actor of each part's classes
    (CLEAR_PARTS) in the persistent level's actor list taken out (empty_slots, as a delete is made), a trigger volume's
    touch events switched off with it (switch_off_events), but for the landing's prefabs' actors and those already gone
    (`gone`: export indices the edit takes out itself) and those the edit keeps on purpose (`keep`: edited buildings'
    volumes, moved effects and lights edited in place). `parts`: {part: [x0, y0, x1, y1] or None}, the parts
    cleared, each with the play area its clear keeps the scenery outside of (an actor of KEEP_OUTSIDE's classes whose
    Location is outside that box stays), or None for every part, none keeping the outside. With the Pieces part, one
    rebuild volume over the whole tile grid, all its levels, in place of one for each delete: the tiles the old pieces
    stood on carry the bake's marks, so the battle works them out again. Returns (the report: {parts: [the parts],
    out: {class: count}, kept: {class: count}, odd (with the pieces: {class: [names]} of classes on no list),
    landing: [names], outside: {class: count}, taken, eventsOff: [names], rebuildVolume (with the pieces)}, the
    volume's export to add to the level, or None without the pieces). `talk` (the Build's, with the triggers part:
    {events, keepSight}, tools/viewer/kismet_talk.py's plan of the map's own level): the events that only speak
    (paths under the level) switched off too, and the sight points it names kept; the report then has talkOff (their
    short names) and sightKept."""
    parts = {k: None for k in CLEAR_PARTS} if parts is None else dict(parts)
    unknown = set(parts) - set(CLEAR_PARTS)
    if unknown:
        raise ValueError('no part of a clear is called %s' % ', '.join(sorted(unknown)))
    part_of = {c: k for k in parts for c in CLEAR_PARTS[k]}
    gone = set(gone)
    talk = talk if 'triggers' in parts and talk else None
    keep_sight = set((talk or {}).get('keepSight') or [])
    talk_events = []
    for path in (talk or {}).get('events') or []:
        i = p.by_name.get(PL + path)
        if i is None or not p.cls(i).startswith('SeqEvent'):
            raise ValueError('the map has no sequence event %s to switch off' % path)
        talk_events.append(i)
    out, kept, odd, landing, take, beyond = {}, {}, {}, [], set(), {}
    sight_kept = []
    # the actor list as the edit has left it so far (a van's or an emptied building's volumes may be out already)
    level, _, listed = actor_list(p, g.export_data(p.by_name['TheWorld.PersistentLevel']))
    wires = outside_cables(p, listed, parts['pieces'], keep) if parts.get('pieces') else set()
    for i in listed:
        if i <= 0 or i in gone or p.exports[i - 1]['outer'] != level:
            continue
        cls = p.cls(i)
        if i in keep:
            kept[cls] = kept.get(cls, 0) + 1
            continue
        if landing_actor(p, i):
            landing.append(p.name(i).split('.')[-1])
            continue
        part = part_of.get(cls)
        if part == 'triggers' and cls == 'XComSquadVisiblePoint' and p.name(i).split('.')[-1] in keep_sight:
            # what it starts does more than speak (the talk rule): it stays
            sight_kept.append(p.name(i).split('.')[-1])
            kept[cls] = kept.get(cls, 0) + 1
            continue
        box = parts.get(part)
        if i in wires:
            beyond[cls] = beyond.get(cls, 0) + 1
            continue
        if box and cls in KEEP_OUTSIDE:
            x, y = placed_pose(p, i)[0][:2]
            if x < box[0] or x > box[2] or y < box[1] or y > box[3]:
                beyond[cls] = beyond.get(cls, 0) + 1
                continue
        if part:
            take.add(i)
            out[cls] = out.get(cls, 0) + 1
        elif cls in CLEAR_KEEP or cls in CLEAR_OUT or 'pieces' not in parts:
            kept[cls] = kept.get(cls, 0) + 1
        else:
            odd.setdefault(cls, []).append(p.name(i).split('.')[-1])
    if take:
        empty_slots(g, p, take)
    events_off = switch_off_events(g, p, [i for i in take if p.cls(i) == 'TriggerVolume'])
    talk_off = switch_off(g, p, talk_events) if talk_events else []
    report = dict(parts=[k for k in CLEAR_PARTS if k in parts], out=dict(sorted(out.items())),
                  kept=dict(sorted(kept.items())), landing=sorted(landing),
                  **({'odd': {k: sorted(v) for k, v in sorted(odd.items())}} if 'pieces' in parts else {}),
                  **({'outside': dict(sorted(beyond.items()))} if any(parts.values()) else {}),
                  taken=sorted(p.name(i).split('.')[-1] for i in take), eventsOff=sorted(set(events_off) | set(talk_off)),
                  **({'talkOff': talk_off, 'sightKept': sorted(sight_kept)} if talk else {}))
    if 'pieces' not in parts:
        return report, None
    grid = level_grid(p)
    box = [grid['ox'], grid['ox'] + seed_map.TILE * grid['nx'], grid['oy'], grid['oy'] + seed_map.TILE * grid['ny'],
           grid['oz'] - seed_map.REBUILD_PAD, grid['oz'] + seed_map.FLOOR * grid['nz']]
    volume = add_rebuild_volume(g, p, box)
    report['rebuildVolume'] = dict(bounds=volume['bounds'], extent=volume['rebuildExtent'])
    return report, volume['export']


def switch_off_events(g, p, volumes):
    """The sequence events whose Originator is one of `volumes` (export indices of the map `p`, grown by `g`) switched
    off (bEnabled false, written in place or added): a trigger volume out of the level's list can no longer be touched,
    and its events then cannot fire by any other road either. Returns their short names, sorted."""
    volumes = set(volumes)
    if not volumes:
        return []
    return switch_off(g, p, [i for i in range(1, len(p.exports) + 1)
                             if p.cls(i).startswith('SeqEvent') and p.own(i, 'Originator') in volumes])


def switch_off(g, p, events):
    """The sequence events `events` (export indices of the package `p`, grown by `g`) switched off: bEnabled false,
    written in place or added, the one writer of an event's bEnabled (a trigger volume's events, switch_off_events; an
    event that only speaks, by the talk rule: clear_level, stream_copy.py). It holds across a save (F-159, EXP-94).
    Returns their short names, sorted."""
    import native_lights
    walker = Walker(p, g)
    off = []
    for i in sorted(set(events)):
        e = p.exports[i - 1]
        data = bytearray(g.export_data(i))
        start = legacy_props.props_start(p.data, e, p.names) - e['off']
        data = native_lights.set_property(walker, g, data, start, 'bEnabled', 'BoolProperty', None, b'\x00')
        g.relocate(i, bytes(data))
        off.append(p.name(i).split('.')[-1])
    return sorted(off)


FRACTURING = ('XComDecoFracLevelActor', 'XComFracLevelActor')


def find_prop(walker, b, at, end, wanted):
    """(kind, tag offset, value offset, size) of the tagged property `wanted` (name[index]) in b[at:end], or None."""
    for prop, kind, sub, v, size in walker.walk(bytes(b), at, end):
        if prop == wanted:
            return kind, v - 24 - (8 if kind in ('StructProperty', 'ByteProperty') else 0), v, size
    return None


def array_at(w, data, start, name):
    """(value offset, size) of the export data's array property `name`."""
    for prop, kind, _, at, size in w.walk(bytes(data), start, len(data)):
        if prop == name + '[0]' and kind == 'ArrayProperty':
            return at, size
    raise ValueError('no %s' % name)


def intro_elements(w, data, at, size):
    """Keep the landing intro's wording for a struct array length mismatch."""
    return struct_elements(w, data, at, size, mismatch='an array ends where its elements do not')


def struct_elements(walker, b, at, size, *, mismatch='a struct array whose elements do not fill it'):
    """(start, end) of each struct in the array value b[at:at + size] (its count first)."""
    count = struct.unpack_from('<i', b, at)[0]
    pos, stop, out = at + 4, at + size, []
    for _ in range(count):
        gen = walker.walk(bytes(b), pos, stop)
        try:
            while True:
                next(gen)
        except StopIteration as done:
            out.append((pos, done.value))
            pos = done.value
    if pos != stop:
        raise ValueError(mismatch)
    return out


def struct_entries(walker, b, field, ref):
    """The structs of an array property found as `field` (find_prop's) of export bytes `b`, each dict(raw: its bytes,
    actor: its object property `ref`, and where in raw that reference, MinZ and CutdownFloor lie, or None)."""
    if field is None:
        return []
    out = []
    for s, e in struct_elements(walker, b, field[2], field[3]):
        raw = bytes(b[s:e])
        at = {name: find_prop(walker, raw, 0, len(raw), name + '[0]') for name in (ref, 'MinZ', 'CutdownFloor')}
        out.append(dict(raw=raw, actor=struct.unpack_from('<i', raw, at[ref][2])[0] if at[ref] else 0,
                        actorAt=at[ref][2] if at[ref] else None, minZAt=at['MinZ'][2] if at['MinZ'] else None,
                        cutdownAt=at['CutdownFloor'][2] if at['CutdownFloor'] else None))
    return out


def entry_for(entry, actor, dz=0.0, floors=0, zscale=1.0):
    """A copy of a struct entry (struct_entries') naming `actor`, its MinZ taken to MinZ · zscale + dz (a copy's
    height_carry; raised by `dz` alone for a move) and its CutdownFloor moved by `floors`, where it saves them.
    CutdownFloor names a floor of the building (walls of floor 0 that rise through floor 1 name 2, those of floor 2
    name 3) and 0 names none (a door's, on any floor): only one it names moves."""
    raw = bytearray(entry['raw'])
    struct.pack_into('<i', raw, entry['actorAt'], actor)
    if entry['minZAt'] is not None:
        struct.pack_into('<f', raw, entry['minZAt'], struct.unpack_from('<f', raw, entry['minZAt'])[0] * zscale + dz)
    if entry['cutdownAt'] is not None and raw[entry['cutdownAt']]:
        raw[entry['cutdownAt']] = max(1, min(255, raw[entry['cutdownAt']] + floors))
    return bytes(raw)


def floor_entry(g, actor, cut=0):
    """A building floor's entry (an m_aCachedActors struct) naming `actor` (an export index), written from its fields:
    a tagged ResidentActor, then for a piece cut down (`cut` not 0) a tagged CutdownFloor byte naming that floor, then
    the closing None. These are the only two shapes the game's maps save (36 and 69 bytes), and the written bytes equal
    every saved entry of the install's maps (F-234). `g` (package_grow.Grower) gives the names' indices and adds
    CutdownFloor to a map that saves no cut-down entry."""
    raw = struct.pack('<iiiiiii', g.name('ResidentActor'), 0, g.name('ObjectProperty'), 0, 4, 0, actor)
    if cut:
        raw += struct.pack('<iiiiiiii', g.name('CutdownFloor'), 0, g.name('ByteProperty'), 0, 1, 0,
                           g.name('None'), 0) + bytes([max(1, min(255, cut))])
    return raw + struct.pack('<ii', g.name('None'), 0)


def with_array(g, b, element, field, name, entries):
    """The struct element b[s:e] (`element`) with its array property `name` (found as `field`, or None when it saves
    none) holding the struct bytes `entries`: set in place, or added before the element's closing None."""
    s, e = element
    payload = struct.pack('<i', len(entries)) + b''.join(entries)
    if field is not None:
        _, tag, at, size = field
        piece = bytearray(b[s:at]) + payload + bytes(b[at + size:e])
        struct.pack_into('<i', piece, tag - s + 16, len(payload))
        return bytes(piece)
    if not entries:
        return bytes(b[s:e])
    tag = struct.pack('<iiiiii', g.name(name), 0, g.name('ArrayProperty'), 0, len(payload), 0)
    return bytes(b[s:e - 8]) + tag + payload + bytes(b[e - 8:e])


def rebuilt(b, field, pieces):
    """Export bytes `b` with the array property found as `field` holding the struct bytes `pieces`."""
    _, tag, at, size = field
    body = struct.pack('<i', len(pieces)) + b''.join(pieces)
    out = bytearray(b[:at]) + body + bytes(b[at + size:])
    struct.pack_into('<i', out, tag + 16, len(body))
    return bytes(out)


def carried(before, after):
    """The 4 x 4 matrix (numpy) carrying what a piece holds as the piece is carried from the pose `before` to `after`
    ((location, rotation) each; `after` may hold a third item, the copy's sizeBy, or None): its world points go to M
    times where they stood, M = A(after) · K · A(before)⁻¹ (research/editor-contracts.md section 19), a rigid move
    with no size."""
    import numpy as np
    from export_math import transform
    size = after[2] if len(after) > 2 and after[2] is not None else [1, 1, 1]
    return np.array(transform(after[0], after[1], size), float) @ np.linalg.inv(
        np.array(transform(before[0], before[1], [1, 1, 1]), float))


def height_carry(before, after):
    """(scale, shift): a world height z a piece saves (a fragment's MinZ, a fracturing mesh's FragmentBoundsMinZ)
    carried as carried() carries the piece is z · scale + shift: a rise or fall by the storeys it moved, (1, dz), with
    no size; with one, the vertical line through the piece's own place carried (exact for a piece standing upright,
    as the game's fracturing pieces all stand)."""
    if len(after) < 3 or after[2] is None:
        return 1.0, float(after[0][2]) - float(before[0][2])
    m = carried(before, after)
    return float(m[2][2]), float(m[2][0] * before[0][0] + m[2][1] * before[0][1] + m[2][3])


def moved_box(box, before, after):
    """The world box `box` [x0, x1, y0, y1, z0, z1] carried as a piece is carried from the pose `before` to `after`
    ((location, rotation) each, `after` with its sizeBy as a third item where it has one: carried): the box of its
    carried corners."""
    import numpy as np
    m = carried(before, after)
    corners = np.array([[x, y, z, 1.0] for x in box[0:2] for y in box[2:4] for z in box[4:6]]) @ m.T
    return [float(v) for k in range(3) for v in (corners[:, k].min(), corners[:, k].max())]


def building_floors(walker, g, p):
    """The level's building volumes' floors: {building export: (its bytes, the Floors property, [dict(element,
    volumes: world boxes of its floor volumes, field: its m_aCachedActors property or None, entries)])}."""
    import scene_metadata
    level = p.by_name['TheWorld.PersistentLevel']
    out = {}
    for i in range(1, len(p.exports) + 1):
        if p.cls(i) != 'XComBuildingVolume' or p.exports[i - 1]['outer'] != level:
            continue
        b = g.export_data(i)
        e = p.exports[i - 1]
        found = find_prop(walker, b, legacy_props.props_start(p.data, e, p.names) - e['off'], len(b), 'Floors[0]')
        if found is None:
            continue
        floors = []
        for s, end in struct_elements(walker, b, found[2], found[3]):
            vols = find_prop(walker, b, s, end, 'FloorVolumes[0]')
            refs = list(struct.unpack_from(f'<{struct.unpack_from("<i", b, vols[2])[0]}i', b, vols[2] + 4)) if vols else []
            boxes = [scene_metadata.volume_bounds(p, r) for r in refs if r > 0]
            field = find_prop(walker, b, s, end, 'm_aCachedActors[0]')
            floors.append(dict(element=(s, end), volumes=[x for x in boxes if x], field=field,
                               entries=struct_entries(walker, b, field, 'ResidentActor')))
        out[i] = (b, found, floors)
    return out


def floor_at(buildings, box):
    """(building, floor index) whose floor volumes overlap the world box `box` [x0, x1, y0, y1, z0, z1] most, or None
    when none does. A door stands in its building's outer wall, where a floor volume often ends: URB_PoliceStation's
    end on the back wall's line, so a door's centre lies on their face."""
    best, most = None, 0.0
    for i, (_, _, floors) in buildings.items():
        for k, floor in enumerate(floors):
            got = 0.0
            for v in floor['volumes']:
                inter = 1.0
                for j in range(3):
                    inter *= max(0.0, min(box[2 * j + 1], v['max'][j]) - max(box[2 * j], v['min'][j]))
                got += inter
            if got > most:
                best, most = (i, k), got
    return best


def moved_cutdown(cut, floors):
    """A CutdownFloor moved by `floors` floors, as entry_for moves it: 0 names none and stays."""
    return max(1, min(255, cut + floors)) if cut else 0


def copy_floors(listings, here, there, floor_count):
    """A copy's building-floor listings (edit_floor_caches' rule; the editor's view has its twin, floors.js
    copyFloors, and both pass the cases in tests/floor_membership_cases.json). listings: the original's [(building,
    floor, cutdown)]; here and there: the (building, floor) the original and the copy stand in (floor_at), or None;
    floor_count(building): its floors. A piece listed nowhere stays so; one listed though it stands in no floor volume
    (a ladder on a building's outer wall), copied to none either, keeps its listings as they are; any other copy standing
    in no floor gets none; else each listing moves to the floor the copy stands in, as far above it as the original's
    listing is above the floor the original stands in (clamped to the building's floors), its CutdownFloor moved by as
    many floors. Returns [(n, building, floor, cutdown)], n the index of the listing each comes from; [] for none."""
    if not listings:
        return []
    if there is None and here is None:
        return [(n, b, k, cut) for n, (b, k, cut) in enumerate(listings)]
    if there is None:
        return []
    out = []
    for n, (b, k, cut) in enumerate(listings):
        rise = k - here[1] if here and here[0] == b else 0
        floor = max(0, min(floor_count(there[0]) - 1, there[1] + rise))
        out.append((n, there[0], floor, moved_cutdown(cut, floor - k)))
    return out


def edit_floor_caches(g, p, copies, replaced=None):
    """Copies join the cutaway of the building floor they stand in (private/plans/done/cars-doors-ladders-plan.md, 6.4 and step
    G7). A piece listed in a building floor's m_aCachedActors hides with that floor and cuts down with it; a copy is in
    no list, so it would stay drawn (F-31). Each copy in `copies` ([(original, copy) export indices, (location,
    rotation) of the original, of the copy, with its sizeBy as a third item where it has one]) whose original is listed
    gets its original's entry in the building floor the copy stands in, as far above it as the original's listing is
    above the floor the original stands in (CutdownFloor moved by as many floors); a copy of a piece listed though it
    stands in no floor volume (a ladder on a building's outer wall), standing in none either, keeps its original's
    listing; any other copy standing in no building floor gets none. (The floor is the one whose floor volumes overlap
    the copy's box most: floor_at.) The copy keeps its original's floor component and cutout flag (cloned with it).
    Hidden originals stay listed (dormant, F-58). `replaced`: the map's buildings the Build edits in place ({building
    export: its new floors' boxes [[x0, y0, z0, x1, y1, z1]] per floor, or None for a deleted one}; buildings.edit): a
    copy standing in one is left to that edit, which lists it by the carried rule, and the copy's floor is found with
    their new boxes. Returns the manifest's section: [{copy, building, floor} or {copy, outside: true} or {copy,
    building, edited: true}]."""
    walker = Walker(p, g)
    buildings = building_floors(walker, g, p)
    replaced = replaced or {}
    after_floors = {i: (b, field, floors) for i, (b, field, floors) in buildings.items() if i not in replaced}
    for i, new in replaced.items():
        if new is not None and i in buildings:
            after_floors[i] = (None, None, [dict(volumes=[dict(min=x[:3], max=x[3:]) for x in boxes]) for boxes in new])
    lists = {i: [[x['raw'] for x in floor['entries']] for floor in floors] for i, (_, _, floors) in buildings.items()}
    out, changed = [], set()
    for original, copy, before, after in copies:
        listings = [(i, k, x) for i, (_, _, floors) in buildings.items() for k, floor in enumerate(floors)
                    for x in floor['entries'] if x['actor'] == original]
        if not listings:
            continue
        box = piece_box(p, original, before[0], before[1])
        there = floor_at(after_floors, moved_box(box, before, after))
        name = p.name(original).split('.')[-1]
        if there is not None and there[0] in replaced:
            out.append(dict(copy=name, building=p.name(there[0]).split('.')[-1], edited=True))
            continue
        here = floor_at(buildings, box)
        # listed though it stands in no floor volume (a ladder on a shed's outer wall, CSmallScout_Farm), and the copy
        # outside them too: it keeps its original's listing
        kept = there is None and here is None
        placed = copy_floors([(i, k, 0) for i, k, _ in listings], here, there, lambda b: len(after_floors[b][2]))
        if not placed:
            out.append(dict(copy=name, outside=True))
            continue
        for n, b, floor, _ in placed:
            _, k, entry = listings[n]
            lists[b][floor].append(entry_for(entry, copy, floors=floor - k))
            changed.add(b)
            out.append(dict(copy=name, building=p.name(b).split('.')[-1], floor=floor, **({'kept': True} if kept else {})))
    for i in changed:
        b, field, floors = buildings[i]
        parts = [with_array(g, b, f['element'], f['field'], 'm_aCachedActors', new) for f, new in zip(floors, lists[i])]
        g.relocate(i, rebuilt(b, field, parts))
    return out


def list_made_walls(g, p, walls, replaced=None):
    """Walls made from numbers (frac_walls.add_walls' records) in the cutaway of the map's own buildings they stand in
    (custom geometry plan, M3 item 7): each is listed in every floor the game editor's rule gives for its own box
    (buildings.rule: the floors whose volumes it touches, with their CutdownFloor), as a piece placed there in the
    game's editor would be; a two-storey wall lands in both floors' lists. A copy's original's listing (edit_floor_caches)
    is no guide here: the donor is another shape, often of another map. A placed model is listed so too, by its own box
    and its asset's collision (KB-170). Buildings the Build edits in place (`replaced`)
    and buildings made from nothing list them by the same rule themselves. Returns the manifest's section: [dict(wall,
    building, floors: [[floor, CutdownFloor]])]."""
    import buildings as building_tools
    # (ground shapes too, M6: their donor is a ground plane, in no building; and made shapes of the structure role,
    # made shells plan 6.5: a made shape of the ground role is no building's, on no floor's list, 6.8; and placed
    # models, as a made shape of the structure role: KB-170)
    walls = [w for w in walls if w.get('kind') in ('fracWall', 'fracSlab', 'ground', 'model')
             or (w.get('kind') == 'shell' and w.get('role', 'structure') == 'structure')]
    if not walls:
        return []
    walker = Walker(p, g)
    found = building_floors(walker, g, p)
    replaced = replaced or {}
    out, changed = [], {}
    for i, (b, field, floors) in found.items():
        if i in replaced:
            continue
        boxes = [[list(x['min']) + list(x['max']) for x in f['volumes']] for f in floors]
        lists = None
        for w in walls:
            # Ground always collides. Shapes and models have their own modes. Fracturing pieces use the donor's.
            listed = building_tools.rule(p, w['original'], w['box'], boxes, collides=w.get('collides'))
            if not listed:
                continue
            if lists is None:
                lists = [[x['raw'] for x in f['entries']] for f in floors]
            for k, cut in listed:
                lists[k].append(floor_entry(g, w['copy'], cut))
            out.append(dict(wall=w['copy'], building=i, floors=[[k, cut] for k, cut in listed]))
        if lists is not None:
            changed[i] = lists
    for i, lists in changed.items():
        b, field, floors = found[i]
        parts = [with_array(g, b, f['element'], f['field'], 'm_aCachedActors', new) for f, new in zip(floors, lists)]
        g.relocate(i, rebuilt(b, field, parts))
    return out


def list_forced(g, p, pieces, replaced=None):
    """The pieces the project asks to hide with their building's floor though they collide with nothing (F-148: the
    spec's floorListings for the map's own where they stand, a copy's hidesWithFloor), listed in the map's own
    buildings the Build does not edit, which nothing else lists them in: each in the floors the game editor's rule
    gives without its collision test (buildings.rule, forced), its entry written from its fields (floor_entry), in a
    building that does not list it already (a copy edit_floor_caches gave its original's listing keeps that). Buildings
    edited in place (`replaced`) and those made from nothing list such a piece by the same rule themselves. Only that
    floor's list grows: no volume, box, tile or light changes. `pieces`: make()'s candidates (actor: the export to
    name, source, location, rotation, name). Returns the manifest's section: [dict(piece, building, floors: [[floor,
    CutdownFloor]])]."""
    import buildings as building_tools
    if not pieces:
        return []
    walker = Walker(p, g)
    found = building_floors(walker, g, p)
    replaced = replaced or {}
    out, changed, meshes = [], {}, {}
    for i, (b, field, floors) in found.items():
        if i in replaced:
            continue
        boxes = [[list(x['min']) + list(x['max']) for x in f['volumes']] for f in floors]
        lists = None
        for piece in pieces:
            if any(x['actor'] == piece['actor'] for f in floors for x in f['entries']):
                continue
            box = building_tools.piece_box(p, piece, meshes)
            listed = building_tools.rule(p, piece['source'], box, boxes, forced=True) if box else []
            if not listed:
                continue
            if lists is None:
                lists = [[x['raw'] for x in f['entries']] for f in floors]
            for k, cut in listed:
                lists[k].append(floor_entry(g, piece['actor'], cut))
            out.append(dict(piece=piece.get('name'), building=p.name(i).split('.')[-1], floors=[[k, cut] for k, cut in listed]))
        if lists is not None:
            changed[i] = lists
    for i, lists in changed.items():
        b, field, floors = found[i]
        parts = [with_array(g, b, f['element'], f['field'], 'm_aCachedActors', new) for f, new in zip(floors, lists)]
        g.relocate(i, rebuilt(b, field, parts))
    return out


def shape_candidates(records):
    """Each generated piece's own world box, even for a forced listing. Fracturing pieces keep the donor's
    collision. `made` prevents buildings.edit carrying a donor's saved listing, and `cls` records the retyped
    class where a StaticMeshActor became an XComLevelActor."""
    return {r['copy']: dict(box=list(r['box']), collides=r.get('collides'), made=True,
                            **({'cls': r['retyped']} if r.get('retyped') else {}))
            for r in records if r.get('kind') in ('fracWall', 'fracSlab', 'ground', 'model', 'shell')}


def building_lists(p, i):
    """A building volume's (export index) residents (every Floors(k).m_aCachedActors(j).ResidentActor) and floor
    volumes (Floors(k).FloorVolumes), as (set, list) of export indices. A resident of none (a van of another map staged
    without some of its parts: its building's references to them cut) is no resident."""
    residents, volumes = set(), []
    for floor in p.structs(p.own(i, 'Floors')):
        cached = floor.get(('m_aCachedActors', 0), {}).get('value')
        residents |= {e[('ResidentActor', 0)]['value'] for e in p.structs(cached)} if cached else set()
        listed = floor.get(('FloorVolumes', 0), {}).get('value')
        volumes += [v for v in (p.refs(listed) if listed else []) if v > 0]
    residents.discard(0)
    return residents, volumes


_VANS = weakref.WeakKeyDictionary()     # package -> its cars and vans' cores and parts (level_cars)


def level_cars(p):
    """The level's cars and vans as the Build tells a van's own building (findings register F-257): {cab: (glass,
    parts)}, each cab an actor of the level naming its glass (HidingPartner), its parts the cab, the glass and every
    piece of the prefab instance that placed the cab (export indices). A van's building does not always list its cab
    (a moving van's lists neither cab nor glass), so its parts are what tell whose it is. Read once a package."""
    found = _VANS.get(p)
    if found is None:
        level = p.by_name['TheWorld.PersistentLevel']
        placed = scene_metadata.prefab_members(p)
        by_prefab = {}
        for actor, prefab in placed.items():
            by_prefab.setdefault(prefab, set()).add(actor)
        found = {}
        for i in range(1, len(p.exports) + 1):
            if p.exports[i - 1]['outer'] != level or p.cls(i) not in ('XComDestructibleActor', 'XComCollectible'):
                continue
            glass = p.own(i, 'HidingPartner', 0) or 0
            if glass > 0 and p.exports[glass - 1]['outer'] == level:
                found[i] = (glass, {i, glass} | by_prefab.get(placed.get(i), set()))
        _VANS[p] = found
    return found


def van_buildings(p, pieces, copied=False):
    """The vans' own buildings that go with `pieces` (export indices; private/plans/done/cars-doors-ladders-plan.md, 2.3 and
    7.6; the broken props and car parts plan, S22): each of the level's XComBuildingVolumes that is a van's own
    (piece_flags.van_building: more than half of what its floors list is the van's parts, level_cars) and follows its
    van's cab (piece_flags.van_building_fate): taken out with the hidden `pieces` when they hold the cab; with `copied`
    (the pieces of one copy of a van, which may be a van of another map staged with no prefab instance, so they count
    as its parts too), carried by the copy when they hold the cab and its glass. [dict(building, volumes: its floor
    volumes, residents, cab)]. A van's building lists its parts on floor 0 (its cargo floor) and its roof on floor 1, and
    whatever else stands in its floor volumes (on Bar, a skid mark and litter under the delivery van); a van's parts
    deleted one by one leave it its building while its cab stands."""
    level = p.by_name['TheWorld.PersistentLevel']
    pieces, out = set(pieces), []
    cars = {cab: car for cab, car in level_cars(p).items() if cab in pieces}
    if not cars:
        return out
    want = 'moved' if copied else 'gone'
    for i in range(1, len(p.exports) + 1):
        if p.cls(i) != 'XComBuildingVolume' or p.exports[i - 1]['outer'] != level:
            continue
        residents, volumes = building_lists(p, i)
        for cab, (glass, parts) in cars.items():
            if (piece_flags.van_building(residents, parts | pieces if copied else parts)
                    and piece_flags.van_building_fate([cab, glass], () if copied else pieces, pieces if copied else ()) == want):
                out.append(dict(building=i, volumes=volumes, residents=sorted(residents), cab=cab))
                break
    return out


def own_vans(p):
    """Every van's own building of the level, as van_buildings tells them: {building: (cab, glass, its floor volumes)}
    (export indices)."""
    level = p.by_name['TheWorld.PersistentLevel']
    out = {}
    for i in range(1, len(p.exports) + 1):
        if p.cls(i) != 'XComBuildingVolume' or p.exports[i - 1]['outer'] != level:
            continue
        residents, volumes = building_lists(p, i)
        for cab, (glass, parts) in level_cars(p).items():
            if piece_flags.van_building(residents, parts):
                out[i] = (cab, glass, volumes)
                break
    return out


def van_lists(walker, p, data, i):
    """What a van's building (export `i`, its bytes `data`) or one of its floor volumes lists of the level's pieces: each
    floor's m_aCachedActors residents, each ExternalMeshGroups' m_aActors, a floor volume's m_aInclusionActors and
    m_aExclusionActors. [(the list's name, [export indices])]."""
    e = p.exports[i - 1]
    start = legacy_props.props_start(p.data, e, p.names) - e['off']
    out = []
    if p.cls(i) == 'XComBuildingVolume':
        floors = find_prop(walker, data, start, len(data), 'Floors[0]')
        for k, (s_, e_) in enumerate(struct_elements(walker, data, floors[2], floors[3]) if floors else []):
            field = find_prop(walker, data, s_, e_, 'm_aCachedActors[0]')
            out.append(('Floors[%d].m_aCachedActors' % k, [x['actor'] for x in struct_entries(walker, data, field, 'ResidentActor')]))
        groups = find_prop(walker, data, start, len(data), 'ExternalMeshGroups[0]')
        for k, (s_, e_) in enumerate(struct_elements(walker, data, groups[2], groups[3]) if groups else []):
            listed = find_prop(walker, data, s_, e_, 'm_aActors[0]')
            n = struct.unpack_from('<i', data, listed[2])[0] if listed else 0
            out.append(('ExternalMeshGroups[%d].m_aActors' % k,
                        list(struct.unpack_from(f'<{n}i', data, listed[2] + 4)) if listed else []))
    else:
        for name in ('m_aInclusionActors', 'm_aExclusionActors'):
            out.append((name, object_array(walker, data, start, name)))
    return out


def tidy_van_buildings(g, p, gone, edited=()):
    """The buildings of vans whose cab stands let go of the van's parts that are hidden (`gone`, export indices; the
    broken props and car parts plan, S22): each floor's m_aCachedActors, each ExternalMeshGroups' m_aActors and the
    floor volumes' m_aInclusionActors and m_aExclusionActors drop them, as the game's own vans without a part list none
    (F-256). `edited`: the map's buildings the Build edits in place (buildings.edit), left to that edit. Returns
    [{building, dropped: [names]}]; write_and_verify reads back that no van's building lists a hidden piece."""
    walker = Walker(p, g)
    gone, out = set(gone), []
    for building, (cab, _, volumes) in sorted(own_vans(p).items()):
        if cab in gone or building in edited:
            continue
        dropped = []
        for i in [building] + volumes:
            b = g.export_data(i)
            e = p.exports[i - 1]
            start = legacy_props.props_start(p.data, e, p.names) - e['off']
            names = [x for name, listed in van_lists(walker, p, b, i) for x in listed if x in gone]
            if not names:
                continue
            dropped += [p.name(x).split('.')[-1] for x in names]
            if p.cls(i) == 'XComBuildingVolume':
                floors = find_prop(walker, b, start, len(b), 'Floors[0]')
                if floors:
                    parts = []
                    for element in struct_elements(walker, b, floors[2], floors[3]):
                        field = find_prop(walker, b, element[0], element[1], 'm_aCachedActors[0]')
                        parts.append(with_array(g, b, element, field, 'm_aCachedActors',
                                                [x['raw'] for x in struct_entries(walker, b, field, 'ResidentActor')
                                                 if x['actor'] not in gone]))
                    b = rebuilt(b, floors, parts)
                groups = find_prop(walker, b, start, len(b), 'ExternalMeshGroups[0]')
                if groups:
                    parts = []
                    for element in struct_elements(walker, b, groups[2], groups[3]):
                        listed = find_prop(walker, b, element[0], element[1], 'm_aActors[0]')
                        n = struct.unpack_from('<i', b, listed[2])[0] if listed else 0
                        kept = [v for v in (struct.unpack_from(f'<{n}i', b, listed[2] + 4) if listed else ()) if v not in gone]
                        parts.append(with_array(g, b, element, listed, 'm_aActors', [struct.pack('<i', v) for v in kept]))
                    b = rebuilt(b, groups, parts)
            else:
                data = bytearray(b)
                for name in ('m_aInclusionActors', 'm_aExclusionActors'):
                    listed = object_array(walker, data, start, name)
                    if any(x in gone for x in listed):
                        data = bytearray(set_object_array(walker, g, data, start, name, [x for x in listed if x not in gone]))
                b = bytes(data)
            g.relocate(i, bytes(b))
        if dropped:
            out.append(dict(building=p.name(building).split('.')[-1], dropped=sorted(dropped)))
    return out


def verify_van_lists(q, gone, edited=()):
    """The written map `q` read back (write_and_verify): no van's building still in the level, nor its floor volumes,
    lists a hidden piece (`gone`, names). `edited`: the names of the map's buildings the Build edited in place, left
    out. ValueError otherwise."""
    walker = Walker(q)
    names, listed = {PL + n for n in gone}, set(level_actors(q))
    for building, (cab, _, volumes) in own_vans(q).items():
        if building not in listed or q.name(building).split('.')[-1] in edited:
            continue
        for i in [building] + volumes:
            e = q.exports[i - 1]
            for name, listed in van_lists(walker, q, q.data[e['off']:e['off'] + e['size']], i):
                held = sorted(q.name(x).split('.')[-1] for x in listed if x > 0 and q.name(x) in names)
                if held:
                    raise ValueError(f"{q.name(i).split('.')[-1]}'s {name} still lists {', '.join(held)}, taken out of "
                                     'the level')


def moved_pose(location, rotation, before, after):
    """The pose (location, rotation) of a piece at `location`, `rotation` carried as another is carried from the pose
    `before` to `after` ((location, rotation) each; `after` may hold the other's sizeBy, which carries the place but
    not the turn: carried): a van's volumes go with its parts, a quarter turn turning them; a piece's effects follow
    it."""
    import numpy as np
    m = carried(before, after)
    at = m @ np.array([*location, 1.0])
    return [float(v) for v in at[:3]], [int(r) + int(a) - int(b) for r, a, b in zip(rotation, after[1], before[1])]


def volume_fit(corners, origin, extent, uniform, rotation):
    """(location, scale): the Location and DrawScale3D that lay a volume's brush (its local bounds' `origin` and
    `extent`, its DrawScale `uniform`) turned by `rotation` over the world points `corners` (N x 3): its box in its own
    turned axes is the one the points span, each scale positive. volume_pose's rule for a turned volume. Points that
    are a box's corners in those axes give that box exactly, a mirrored box too (the same box, laid the right way
    round); points that are not (a box slanted off those axes) give the box in those axes that holds them."""
    import numpy as np
    from export_math import transform
    turn = np.array(transform([0, 0, 0], rotation, [1, 1, 1]), float)[:3, :3]
    own = np.asarray(corners, float) @ turn             # the points in the volume's own turned axes
    lo, hi = own.min(0), own.max(0)
    scale = (hi - lo) / 2 / (np.array(extent, float) * uniform)
    location = turn @ ((lo + hi) / 2 - scale * uniform * np.array(origin, float))
    return [float(v) for v in location], [float(v) for v in scale]


def moved_volume(p, volume, before, after):
    """(location, rotation, size): a volume (a van's building or floor volume) carried as another piece is carried
    from the pose `before` to `after` (moved_pose's poses; `after` with the piece's sizeBy as a third item, or None),
    `size` the multiplier of the volume's own DrawScale3D that clone_assembly writes (sized_scale). With no size, the
    place and turn moved_pose gives and size None, as before sizes. With one, the move sizes the volume's box too: its
    turn is still moved_pose's, and its Location and DrawScale3D lay its brush over its corners carried by the whole
    move (carried, volume_fit), so its world box is the donor's carried. Under quarter turns and mirrors a box stays a
    box, and a mirror is laid as the same box with positive scales (a brush that is not a box, which no van's is, would
    stand unmirrored within its mirror image's bounds). A size that slants the box off the volume's own axes (an uneven size of a van whose
    volume is turned off its parts' axes by other than a quarter turn: the editor warns of such a pose) can't be saved as
    a volume's place, turn and scale: the clone takes the box in its own axes that holds the slanted one."""
    import numpy as np
    from export_math import transform
    location, rotation = moved_pose(*placed_pose(p, volume), before, after)
    if len(after) < 3 or after[2] is None:
        return location, rotation, None
    origin, extent = brush_bounds(p, volume)
    uniform = float(p.effective(volume, 'DrawScale', 1.0) or 1.0)
    own = [float(v) for v in p.effective(volume, 'DrawScale3D', [1.0, 1.0, 1.0])]
    if not all(own):
        raise ValueError(f'{p.name(volume)} has a DrawScale3D of 0: its box can\'t be sized')
    world = carried(before, after) @ np.array(transform(*placed_pose(p, volume), [uniform * v for v in own]), float)
    local = [[origin[k] + (extent[k] if bit >> k & 1 else -extent[k]) for k in range(3)] + [1.0] for bit in range(8)]
    location, scale = volume_fit((np.array(local) @ world.T)[:, :3], origin, extent, uniform, rotation)
    return location, rotation, [s / v for s, v in zip(scale, own)]


def edit_van_building(g, p, original, copy, own):
    """A van's copied building (`copy`, the clone of `original`, export indices; private/plans/done/cars-doors-ladders-plan.md,
    7.6): each floor's m_aCachedActors keeps the residents among `own` (the assembly's clones, which clone_assembly
    points it at) and drops the rest (pieces under the original van, which stay where they stand), and
    VisGroupIdxToHideWhenOccluding is emptied (visibility groups of the original's place). Its floor volumes and
    ExternalMeshGroups already point at the clones; an actor of its ExternalMeshGroups the copy was made without (a
    van copied without its roof, S22) is dropped too. Returns dict(dropped: the residents dropped, outside: the actors
    of its ExternalMeshGroups dropped)."""
    walker = Walker(p, g)
    e = p.exports[original - 1]
    start = legacy_props.props_start(p.data, e, p.names) - e['off']
    b = g.export_data(copy)
    dropped = []
    found = find_prop(walker, b, start, len(b), 'Floors[0]')
    if found is not None:
        pieces = []
        for element in struct_elements(walker, b, found[2], found[3]):
            field = find_prop(walker, b, element[0], element[1], 'm_aCachedActors[0]')
            entries = struct_entries(walker, b, field, 'ResidentActor')
            # (a resident cut when its van was staged without it, S22, names none: dropped with no name)
            dropped += [p.name(x['actor']).split('.')[-1] for x in entries if x['actor'] not in own and x['actor'] > 0]
            pieces.append(with_array(g, b, element, field, 'm_aCachedActors',
                                     [x['raw'] for x in entries if x['actor'] in own]))
        b = rebuilt(b, found, pieces)
    vis = find_prop(walker, b, start, len(b), 'VisGroupIdxToHideWhenOccluding[0]')
    if vis is not None:
        _, tag, at, size = vis
        out = bytearray(b[:at]) + struct.pack('<i', 0) + bytes(b[at + size:])
        struct.pack_into('<i', out, tag + 16, 4)
        b = bytes(out)
    outside = []
    groups = find_prop(walker, b, start, len(b), 'ExternalMeshGroups[0]')
    if groups:
        pieces = []
        for element in struct_elements(walker, b, groups[2], groups[3]):
            listed = find_prop(walker, b, element[0], element[1], 'm_aActors[0]')
            n = struct.unpack_from('<i', b, listed[2])[0] if listed else 0
            actors = struct.unpack_from(f'<{n}i', b, listed[2] + 4) if listed else ()
            outside += [p.name(v).split('.')[-1] for v in actors if v not in own and v > 0]
            pieces.append(with_array(g, b, element, listed, 'm_aActors', [struct.pack('<i', v) for v in actors
                                                                         if v in own or v <= 0]))
        if outside:
            b = rebuilt(b, groups, pieces)
    g.relocate(copy, bytes(b))
    return dict(dropped=dropped, outside=outside)


def edit_van_volume(g, p, original, copy, own):
    """A van's copied floor volume (`copy`, the clone of `original`): its m_aInclusionActors and m_aExclusionActors keep
    the van's parts copied with it (`own`, which clone_assembly points them at) and drop the rest, parts the copy was
    made without (the broken props and car parts plan, S22). Returns the names dropped."""
    walker = Walker(p, g)
    e = p.exports[original - 1]
    start = legacy_props.props_start(p.data, e, p.names) - e['off']
    data, dropped = bytearray(g.export_data(copy)), []
    for name in ('m_aInclusionActors', 'm_aExclusionActors'):
        listed = object_array(walker, data, start, name)
        gone = [v for v in listed if v > 0 and v not in own]
        if gone:
            dropped += [p.name(v).split('.')[-1] for v in gone]
            data = bytearray(set_object_array(walker, g, data, start, name, [v for v in listed if v not in gone]))
    if dropped:
        g.relocate(copy, bytes(data))
    return dropped


def hide_van_buildings(g, p, gone, edited=()):
    """The buildings of vans moved or deleted (`gone`: the hidden pieces, export indices) taken out of the map with their
    floor volumes, as hide_pieces takes pieces out (empty slots in the Level's actor list): van_buildings' rule, by which
    a van's building goes with its cab (a van whose walls are deleted keeps it). The parts' hides rebuild the tiles. `edited`: the map's buildings the Build edits in place (buildings.edit), never a
    van's though all their pieces moved. Returns [{building, volumes}] (names)."""
    out, slots = [], set()
    for van in van_buildings(p, gone):
        if van['building'] in edited:
            continue
        slots |= {van['building'], *van['volumes']}
        out.append(dict(building=p.name(van['building']).split('.')[-1],
                        volumes=[p.name(v).split('.')[-1] for v in van['volumes']]))
    if slots:
        empty_slots(g, p, slots)
    return out


def add_to_level(g, p, actors, *, before_rebuild=(), reordering=()):
    """Append actors and place any priority volumes before the first existing rebuild volume. A rebuild volume made
    as several (add_rebuild_volume's `fitted`) is listed with the others right after it."""
    more = getattr(g, 'rebuild_more', {})
    actors = [b for a in actors for b in [a] + more.get(a, [])]
    before_rebuild = [b for a in before_rebuild for b in [a] + more.get(a, [])]
    data = bytearray(g.export_data(p.by_name['TheWorld.PersistentLevel']))
    level, at, listed = actor_list(p, data)
    count = len(listed)
    tail = at + 8 + 4 * count
    original = tuple(a for a in listed if a not in reordering)
    where = next((k for k, a in enumerate(original) if a > 0 and p.cls(a) == 'XComRebuildWorldDataVolume'),
                 count) if before_rebuild else count
    after = original[:where] + tuple(before_rebuild) + original[where:] + tuple(actors)
    struct.pack_into('<i', data, at + 4, len(after))
    data[at + 8:tail] = struct.pack(f'<{len(after)}i', *after)
    g.relocate(level, bytes(data))
    return dict(level=level, actorsBefore=count, actorsAfter=len(after))


# ---------------------------------------------------------------- pieces' flags (piece flags plan, P5)
# More separate tile regions than this for the map's own pieces whose flags change, and one rebuild volume covers
# them all (their seeds stay each piece's own)
FLAG_REGIONS = 48


def props_end(walker, data, start):
    """Where an export's tagged properties end (after their closing None)."""
    gen = walker.walk(bytes(data), start, len(data))
    try:
        while True:
            next(gen)
    except StopIteration as done:
        return done.value


def set_struct_bool(walker, g, data, start, outer, struct_name, field, value):
    """(data, how) with the bool `field` of the struct property `outer` (of struct `struct_name`, saved as tagged
    fields) set to `value`, its other fields left as they are: the field changed in place ('changed'), added to the
    struct the export saves ('field added': the struct's tag grows by it), or, where the export saves no such struct,
    a struct of that one field added ('struct added'): the game loads a struct field by field over the actor's
    archetype, so the fields it doesn't save keep what the archetype or the class gives them (as cover_blocks' low
    cover saves VisibilityBlockingData)."""
    import native_lights
    raw = b'\x01' if value else b'\x00'
    for prop, kind, sub, at, size in walker.walk(bytes(data), start, len(data)):
        if prop != f'{outer}[0]':
            continue
        if kind != 'StructProperty' or sub != struct_name:
            raise ValueError(f'{outer} is saved as a {kind} {sub}, not a StructProperty {struct_name}')
        if not walker.looks_tagged(bytes(data), at, at + size):
            raise ValueError(f'{outer} is not saved as tagged fields')
        had = native_lights.saves(walker, data[:at + size], at, field)
        before = len(data)
        data = native_lights.set_property(walker, g, data, at, field, 'BoolProperty', None, raw)
        grown = len(data) - before
        if grown:
            struct.pack_into('<i', data, at - 16, size + grown)
        return data, 'changed' if had else 'field added'
    body = (struct.pack('<iiiiii', g.name(field), 0, g.name('BoolProperty'), 0, 0, 0) + raw
            + struct.pack('<ii', g.name('None'), 0))
    data = native_lights.set_property(walker, g, data, start, outer, 'StructProperty', struct_name, body)
    return data, 'struct added'


def set_roles(g, p, source, index, request, known=None, label=None, made=None, shell=None):
    """A piece's flags (piece flags plan, 3.2) written on the export `index` of the map being built: the source actor
    `source` (the same export for a piece of the map left where it stands, the original for a copy) has its settings
    resolved from the package (piece_flags.resolve: the actor, its archetypes in the map, the class default), with
    `known` ({property: value}) the writes this build has made on it already (make_walkable's bPathColliding), and
    the request {role: bool} planned against them (piece_flags.plan). Each planned write goes on the actor itself:
    a bool in place or added, VisibilityBlockingData's field patched in its struct (set_struct_bool); nothing on an
    archetype or a component, and the bytes after the properties (the actor's native tail) stay as they were. A
    request that a prop's gate makes ambiguous here is refused (nothing written). made: the generated kind of a piece
    made from numbers, planned on what the Build makes of its donor (piece_flags.made_settings: a ground shape's
    class, retyped later by frac_walls, and ground_collision's writes; `shell`, a made shape's numbers, whose ground
    role takes them too). Returns the manifest's record."""
    import native_lights
    import piece_flags
    # Resolve one immutable source per grower. Build-specific settings
    # are overlaid on copies below, including a shell's own role flags.
    if not hasattr(g, '_roles_by_source'):
        g._roles_by_source = {}
    if source not in g._roles_by_source:
        g._roles_by_source[source] = piece_flags.resolve(p, source)
    r = g._roles_by_source[source]
    cls, raw, sources = piece_flags.made_settings(r['cls'], r['raw'], r['source'], made, shell) if made else \
        (r['cls'], dict(r['raw']), dict(r['source']))
    for k, v in (known or {}).items():
        if k in raw:
            raw[k], sources[k] = v, 'build'
    assumed = sorted(k for k, v in sources.items() if v == 'assumed')
    plan = piece_flags.plan(cls, raw, request, assumed)
    rec = dict(actor=p.name(source).split('.')[-1], label=label, export=index, actorClass=cls, requested=dict(request),
               applied={k: v for k, v in request.items() if k not in plan['unsupported']},
               before=plan['before'], after=plan['after'], companions=list(plan['companions']),
               settings={k: [raw[k], sources[k]] for k in raw}, assumed=assumed, written=[], tiles=False)
    if plan['unsupported']:
        rec['unsupported'] = dict(plan['unsupported'])
    if plan['unmet']:
        rec['unmet'] = dict(plan['unmet'])
    if plan['conflicts']:
        rec.update(refused=dict(plan['conflicts']), applied={}, after=plan['before'])
        return rec
    if not plan['writes']:
        return rec
    walker = Walker(p, g)
    data = bytearray(g.export_data(index))
    start = native_lights.props_start(p, source)
    tail = bytes(data[props_end(walker, data, start):])
    for prop, value in plan['writes']:
        if prop in piece_flags.STRUCT_FIELDS:
            outer, struct_name = piece_flags.STRUCT_FIELDS[prop]
            data, how = set_struct_bool(walker, g, data, start, outer, struct_name, prop, value)
        else:
            how = 'changed' if native_lights.saves(walker, data, start, prop) else 'added'
            data = native_lights.set_property(walker, g, data, start, prop, 'BoolProperty', None,
                                              b'\x01' if value else b'\x00')
        rec['written'].append([prop, bool(value), how])
    if bytes(data[props_end(walker, data, start):]) != tail:
        raise ValueError(f"{rec['actor']}'s flags: writing them changed the actor's native data")
    g.relocate(index, bytes(data))
    rec['tiles'] = bool(plan['tiles'])
    return rec


def verify_roles(q, rec):
    """A flags record (set_roles) read back from the written map `q` with a fresh reader: every property written is
    saved by the actor with its value, and each role asked for and each companion is in the state planned. Raises
    ValueError where not: the edit is not in the map, and the build must not say it is."""
    import piece_flags
    if rec.get('decoration'):
        import prop_state
        actor = rec['export']
        if q.own(actor, 'CollisionType') != prop_state.NO_COLLISION[1]:
            raise ValueError(f"{rec['actor']}: the decorative copy still has a collision type")
        for i in subtree(q, actor):
            keys = DECORATION_ACTOR if i == actor else DECORATION_MESH if q.cls(i) in MESH_COMPONENTS else ()
            for key in keys:
                if q.own(i, key) is not False:
                    raise ValueError(f"{q.name(i)}: {key} did not read back off on the decorative copy")
    if not rec['written'] and not rec.get('decoration'):
        return
    r = piece_flags.resolve(q, rec['export'])
    for prop, value, _ in rec['written']:
        if r['source'].get(prop) != 'actor' or r['raw'].get(prop) is not value:
            raise ValueError(f"{rec['actor']}'s flags: {prop} reads back as {r['raw'].get(prop)!r} "
                             f"({r['source'].get(prop)}), not {value!r} on the actor")
    now = piece_flags.states(rec['actorClass'], r['raw'])
    for role in list(rec['applied']) + rec['companions']:
        if now[role] != rec['after'][role]:
            raise ValueError(f"{rec['actor']}'s flags: {role} reads back {now[role]}, not {rec['after'][role]}")
    rec['readBack'] = True


def merge_ranges(ranges):
    """Tile ranges (x0, x1, y0, y1, z0, z1) merged where they overlap or touch in x and y (each region's volume
    reaches down to the ground, so the levels just join)."""
    out = [list(t) for t in ranges]
    merged = True
    while merged:
        merged = False
        for i in range(len(out)):
            for j in range(i + 1, len(out)):
                a, b = out[i], out[j]
                if a[0] <= b[1] + 1 and b[0] <= a[1] + 1 and a[2] <= b[3] + 1 and b[2] <= a[3] + 1:
                    out[i] = [min(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), max(a[3], b[3]),
                              min(a[4], b[4]), max(a[5], b[5])]
                    del out[j]
                    merged = True
                    break
            if merged:
                break
    return [tuple(t) for t in sorted(out)]


def flag_tiles(g, p, boxes, volumes=True, max_regions=FLAG_REGIONS):
    """The tiles of the map's own pieces whose flags change where they stand (`boxes`: [(name, world box)]): each
    piece's tiles seeded as a copy's are (seed_tiles_under: its box, the ring round it and the level over it, where
    the bake left no mark), and a rebuild volume over each region those tiles make (merge_ranges), from the ground up,
    or one over them all past `max_regions`; none with `volumes` False (a cleared map's own volume covers the grid).
    Returns (the manifest's record, the volumes' exports)."""
    grid = level_grid(p)
    ranges, seeded, already, outside = [], 0, 0, []
    changed = []
    for name, box in boxes:
        s = seed_tiles_under(g, p, box, grid)
        if s['tiles'] is None:
            outside.append(name)
            continue
        changed.append(box)
        ranges.append(tuple(s['tiles']))
        seeded += len(s['seeded'])
        already += s['already']
    regions = merge_ranges(ranges)
    joined = len(regions) > max_regions
    if joined:
        regions = [tuple(f(t[k] for t in regions) for k in range(6) for f in [(min, max)[k % 2]])]
    made, listed = [], []
    for t in regions:
        v = None
        if volumes:
            x0, x1, y0, y1, _, z1 = seed_map.world_of(t, grid)
            v = add_rebuild_volume(g, p, [x0, x1, y0, y1, grid['oz'] - seed_map.REBUILD_PAD, z1], changed=changed)
            made.append(v['export'])
        listed.append(dict(tiles=list(t), **({'volume': v['export']} if v else {})))
    record = dict(regions=listed, seeded=seeded, alreadyMarked=already, outside=outside, joined=joined,
                  volumes='own' if volumes else "the cleared map's", bounds='drawn')
    return record, made


def break_component(g, p, actor, mapping, blasts, label=None, breaks_further=False):
    """The fracturing piece `actor` of the map (its component cloned as `mapping` says, or itself) broken by `blasts`
    (custom geometry editing plan, E6; made_blasts): the fragments they reach saved painted out on its component with
    any holes the game already shows. A piece whose component keeps its fragments (bPreventChunkRemoval: most roofs and
    floors) draws them all whatever is painted out (F-138): it stays whole in battle, as the game keeps it, its
    component drawing a copy of its mesh with every fragment out cut away (frac_walls.cut_copy, F-139); with
    `breaks_further` the setting is turned off instead and it breaks further, as a wall does. Returns its record:
    label, fragments, knocked (those newly out), hidden (all out), chunksLet or keptWhole (the cut mesh's name)."""
    import frac_walls
    import gen_mesh
    import made_blasts
    from mesh import fragment_visibility
    comp = p.own(actor, 'FracturedStaticMeshComponent')
    if not comp:
        raise ValueError('%s is no fracturing piece: only one breaks' % (label or p.name(actor)))
    mesh = gen_mesh.read(p, p.effective(comp, 'StaticMesh'))
    frags = mesh['fractured']['fragments']
    protected, visible = fragment_visibility(p, comp)
    shown = made_blasts.shown_of(visible, len(frags))
    hit = made_blasts.hidden_at(made_blasts.fragment_centres(mesh['lods'][0], len(frags)), blasts)
    before = {i for i, s in enumerate(shown) if not s}
    out = sorted(before | set(hit))
    e = p.exports[comp - 1]
    start = legacy_props.props_start(p.data, e, p.names) - e['off']
    target = mapping.get(comp, comp) if mapping else comp
    walker = Walker(p, g)
    data = frac_walls.painted_arrays(g, walker, g.export_data(target), start, made_blasts.visible_value(len(frags), out),
                                     made_blasts.chunks_of_bounds(frags, out))
    # a piece that keeps its fragments: kept whole, its hole cut into its own mesh (F-139), or, asked to break further,
    # let go of them (F-138)
    keeps = protected and bool(out)
    whole = None
    if keeps and not breaks_further:
        whole = frac_walls.cut_copy(g, p, p.effective(comp, 'StaticMesh'), out)
        data = frac_walls.use_mesh(g, walker, data, start, whole['export'], whole['mesh'])
    elif keeps:
        data = frac_walls.allow_chunk_removal(g, walker, data, start)
    g.relocate(target, data)
    return dict(label=label or p.name(actor).split('.')[-1], fragments=len(frags), knocked=len(set(hit) - before),
                hidden=len(out), **({'keptWhole': whole['name']} if whole else {'chunksLet': True} if keeps else {}))


def blasts_in_place(g, p, pieces, gone=(), tiles=True, volumes=True, durability=()):
    """The map's own fracturing pieces broken where they stand (the compiler's `pieceBlasts`: name, blasts; E6): each
    one's component written by break_component, and its tiles worked out again as a flag change's are (flag_tiles). A
    piece the edit takes out of the level, or that the map hasn't, is an error. Returns (record, the volumes made)."""
    import frac_walls
    values = {r['name']: r['durability'] for r in durability}
    level = p.by_name['TheWorld.PersistentLevel']
    gone = set(gone)
    records, boxes = [], []
    for e in pieces:
        index = p.by_name.get(PL + e['name'])
        if index is None or p.exports[index - 1]['outer'] != level:
            raise ValueError(f"{e['name']}'s blasts: the map has no such actor in its persistent level")
        if index in gone:
            raise ValueError(f"{e['name']}'s blasts: the edit takes the piece out of the level")
        records.append(break_component(g, p, index, None, e['blasts'], label=e['name'],
                                       breaks_further=frac_walls.breaks_further(e, values.get(e['name']))))
        if tiles and has_mesh(p, index):
            boxes.append((e['name'], piece_box(p, index, *placed_pose(p, index))))
    tile_record, made = flag_tiles(g, p, boxes, volumes) if boxes else (None, [])
    return dict(pieces=records, tiles=tile_record), made


def flags_in_place(g, p, pieces, ladders=(), gone=(), tiles=True, volumes=True):
    """The map's own pieces whose flags change where they stand (the compiler's `pieceFlags`: name, flags): each
    written on the actor (set_roles), after the copies are made from the map's pieces, so a copy never takes a flag
    meant for its original. A piece whose tile flags change gets its tiles worked out again (flag_tiles); the mouse
    alone, or a request that writes nothing, needs no tile work. A map ladder whose foot or top tile such a change
    reaches (the compiler's `ladders`: actor, foot, top) gets its top tile rebuilt first and its foot after, as a
    moved ladder's are. A piece the edit takes out of the level, or that the map hasn't, is an error. Returns (record,
    the volumes to add after the copies', the volumes to rebuild first, the ladders for ladder_order)."""
    level = p.by_name['TheWorld.PersistentLevel']
    gone = set(gone)
    records, boxes = [], []
    for e in pieces:
        index = p.by_name.get(PL + e['name'])
        if index is None or p.exports[index - 1]['outer'] != level:
            raise ValueError(f"{e['name']}'s flags: the map has no such actor in its persistent level")
        if index in gone:
            raise ValueError(f"{e['name']}'s flags: the edit takes the piece out of the level")
        rec = set_roles(g, p, index, index, e['flags'], label=e['name'])
        records.append(rec)
        if not (rec['tiles'] and tiles):
            continue
        if not has_mesh(p, index):
            rec['tileWork'] = 'none: the piece has no mesh to box'
            continue
        boxes.append((e['name'], piece_box(p, index, *placed_pose(p, index))))
    tile_record, volumes_made = flag_tiles(g, p, boxes, volumes) if boxes else (None, [])
    firsts, after, ladder_records = [], [], []
    for l in ladders if boxes else ():
        index = p.by_name.get(PL + l['actor'])
        if index is None or index in gone:
            continue
        top, foot = tile_volume(g, p, l['top']), tile_volume(g, p, l['foot'])
        firsts.append(top['export'])
        after.append(foot['export'])
        ladder_records.append(dict(actor=l['actor'], export=index, foot=list(l['foot']), top=list(l['top']),
                                   topVolume=top, footVolume=foot['export'], inPlace=True))
    return dict(pieces=records, tiles=tile_record), volumes_made + after, firsts, ladder_records


def flags_summary(rec):
    """One line of a flags record (set_roles) for the log."""
    words = ', '.join(f"{k} {'on' if v else 'off'}" for k, v in rec['applied'].items()) or 'nothing'
    if rec.get('refused'):
        return f"{rec['actor']}: flags refused ({'; '.join(rec['refused'].values())})"
    wrote = ', '.join(f"{p}={'true' if v else 'false'} ({how})" for p, v, how in rec['written']) or 'no write needed'
    return (f"{rec['actor']}: {words}: {wrote}" + (f"; companions {', '.join(rec['companions'])}" if rec['companions'] else '')
            + (f"; not a setting of it: {', '.join(rec['unsupported'])}" if rec.get('unsupported') else ''))


def by_assembly(copies):
    """The copies in their order, as [(assembly id or None, [copies])]: the copies of one assembly together, at the
    place of its first; every other copy alone."""
    out, where = [], {}
    for c in copies:
        a = c.get('assembly')
        if not a:
            out.append((None, [c]))
        elif a in where:
            out[where[a]][1].append(c)
        else:
            where[a] = len(out)
            out.append((a, [c]))
    return out


def filled(factory=None):
    """A field of BuildState that build fills, not an input: None, or empty (`factory`), until its step."""
    return dataclasses.field(init=False, **({'default_factory': factory} if factory else {'default': None}))


@dataclasses.dataclass(eq=False)
class BuildState:
    """A Build of the copy tool: what it is given, and what it has done so far that its later steps and its record
    read (review finding 51). Its caller makes it with the inputs (main from the command line and the native edit, a
    test with its own); build() takes it and fills the rest. build's docstring says what each input does.

    gone() is the one answer to what the edit has taken out: the pieces hidden, the slots the building edits emptied,
    the lights the light edits deleted, the effects, sounds, flares and spawn points the lanes took out (and the
    carried effects of deleted pieces), the landings no zone holds, and what the clear took. The manifest (manifest_parts) and the relight
    command (relight_command) are made from its fields once build has filled them."""
    src: object                     # the pristine map (its path)
    out: object                     # the folder the variant map and its fixture manifest go to
    variant: str                    # the variant's name
    copies: list                    # the copies: the native edit's `copies`
    bake: bool = False              # the copies lit of their own and the relight run (--bake)
    cache: object = None            # with bake: the variant texture cache's name (--cache)
    receivers_near: float = 600.0   # with bake: the relight's receivers within this many units of a copy
    jobs: object = None             # with bake: the relight's worker processes
    tiles: bool = True              # the copies seeded in the tiles, under rebuild volumes (not --no-tiles)
    edit_spec: object = None        # with bake: an editor patch spec whose hides the relight models too
    # the native edit's other lanes (compiler.native_split's keys, in the names build takes them by)
    break_originals: tuple = ()     # breakOriginals
    break_effects: tuple = ()       # explicit switches on the group's destructible prop
    effect_copy_groups: tuple = ()  # which placements belong to the same copy
    hides: tuple = ()               # hides
    assemblies: tuple = ()          # assemblies
    lights: object = None           # lights
    covers: tuple = ()              # covers
    hidden_ladders: tuple = ()      # hiddenLadders (the invisible ladders: hidden_ladders.py)
    buildings: tuple = ()           # buildings
    building_edits: tuple = ()      # buildingEdits
    cleared: object = None          # cleared ({grid?, parts: {part: {keepOutside?}}}: the compiler's)
    landing_zones: object = None    # landingZones
    skyranger: object = None        # skyranger ({shown, takenOut, keep?, place?, flight?}: the map's one Skyranger, the
                                    # compiler's skyranger_edits.py)
    retag: object = None            # retag ({actors, tags: {actor: tag}, keep?}: the map's own landings an added EXALT
                                    # kind's level removes, KB-72; keep {tags, tag, skip}: its other actors that level
                                    # would remove, kept)
    carried_effects: object = None  # carriedEffects
    piece_cache: object = None      # with bake: the folder of the project's last baked pieces (--piece-cache)
    base: object = None             # with piece_cache: the SHA-256 of the map before any of the edit (--base)
    # with bake: the dominant light points another way than the map was baked for (the native edit's
    # sun.directionChanged, --sun-turned): the relight traces its shadows again for the whole map (sun_bake.py)
    sun_turned: bool = False
    stream_tiles: tuple = ()        # streamTiles (the Build's, from streamMoves)
    piece_flags: tuple = ()         # pieceFlags
    flag_ladders: tuple = ()        # pieceFlagLadders
    effects: object = None          # effects
    sounds: object = None           # sounds
    flares: object = None           # flares
    spawns: object = None           # spawns
    background_sound: object = None     # backgroundSound
    piece_blasts: tuple = ()        # pieceBlasts
    piece_states: tuple = ()        # pieceStates (the map's props built broken where they stand: prop_state.py)
    diagonal_cover: object = None   # diagonalCover (the project's diagonal cover marks, diagonal_edit)
    kismet_cuts: tuple = ()         # kismetCuts (compiler hints only, the actual level removals govern the cut)
    atmosphere: object = None       # atmosphere (the project's fog and post-process members: native_world.py)
    sun: object = None              # sun (the project's time of day: native_lights.apply_sun)
    floor_listings: tuple = ()      # floorListings (the map's pieces listed with their floor where they stand: F-148)
    piece_durability: tuple = ()    # pieceDurability (the map's own pieces)
    # the placed models' captured assets (asset_pins.py: the folder the Build captured them into, --assets) and the
    # viewer cache their geometry and textures' mips are kept in (--asset-cache); None: the edit places no model
    assets: object = None
    asset_cache: object = None
    paint256: bool = False
    paint_inputs: object = None     # game and index roots of this Build, including game-only brushes
    preview_environment: object = None   # private Bake preview only, the open map's static sky (F-895)
    new_map: bool = False              # generated starter: link new floors for startup without a Pieces clear
    starter_actors: tuple = ()         # original planes whose drawing meshes and light charts changed
    # what build fills, as it goes
    p: object = filled()                # the pristine map read (build, first)
    g: object = filled()                # the variant map's growing writer (build, first)
    light_state: object = filled()      # the light edits resolved against the pristine map, or None (build)
    sun_record: object = filled()       # the map's sun or moon and sky light set in place (sun_in_place), or None
    # with bake and sun_turned: the pieces wholly in the old sun's shadow given shadow maps of the new one, in the
    # written map before the relight (sun_bake.own_shadow_maps), or None
    sun_maps: object = filled()
    hidden: list = filled(list)         # hide_pieces' records
    edit_slots: set = filled(set)       # the building edits' emptied slots
    lights_gone: set = filled(set)      # the light edits' deletes
    effects_gone: set = filled(set)     # the lanes' deletes (effects, sounds, flares, spawns), the carried effects'
    cleared_record: object = filled()   # clear_level's record
    # the copies made (clone_copies)
    made: list = filled(list)           # each copy's record: its original, clone, pose, extra lights and tiles
    actors: list = filled(list)         # what the level's list gets: the clones, their volumes (and the cover blocks)
    firsts: list = filled(list)         # the ladders' top tile volumes, first in the level's list
    ladders: list = filled(list)        # each ladder's copy: its ends and top tile volume
    vans: list = filled(list)           # each van's building and floor volumes, carried with it
    flag_copies: list = filled(list)    # the copies' flags written on their clones (set_roles)
    blast_copies: list = filled(list)   # the copies broken by their blasts (break_component)
    state_copies: list = filled(list)   # the copies of props built broken (prop_state.apply)
    # the fracturing copies and the walls made from numbers (fracturing_copies)
    poses: list = filled(list)          # each copy's (original, clone, its pose before, after, family)
    fracturing: list = filled(list)     # the fracturing copies, as (original, clone), their columns moved with them
    generated_records: list = filled(list)  # the pieces made from numbers (frac_walls.add_walls' records)
    model_report: dict = filled(dict)       # the placed models' meshes, instances and textures (model_writer.Models)
    durability_record: dict = filled()  # the durability written on copies and originals (native_durability.apply)
    # the walls' columns (wall_columns), and what it reads that build made
    walled: set = filled(set)           # the break groups that hold a wall made from numbers
    cover_records: list = filled(list)  # the cover blocks made (cover_blocks.add_blocks' records)
    ladder_records: list = filled(list)     # the invisible ladders made (hidden_ladders.add_ladders' records)
    parapets: list = filled(list)       # the climbs' parapets in the written map (ladder_parapets)
    columns: dict = filled(dict)       # each wall's columns changed by the hides and the door copies (edit_columns)
    door_listings: list = filled(list)  # doors in a made wall's opening, listed in its columns
    group_listings: list = filled(list)     # a made wall's break group's pieces, listed in its columns
    neighbour_listings: list = filled(list)     # made walls and the fracturing pieces they meet, listing each other
    # the building floors (edit_buildings)
    floor_caches: list = filled(list)   # each copy in its building floor's cutaway (edit_floor_caches)
    made_floors: list = filled(list)    # the made walls in the map's buildings' cutaways (list_made_walls)
    forced_listings: list = filled(list)    # the pieces listed with their floor though they collide with nothing (list_forced)
    building_actors: list = filled(list)    # the buildings' new volumes, for the level's list
    building_records: list = filled(list)   # the buildings made from nothing (buildings.make)
    edit_records: list = filled(list)   # the map's own buildings edited (buildings.edit)
    # the map's own actors edited in place (edits_in_place), and what it reads that build made
    light_result: object = filled()     # what the light edits made in the map (native_lights.apply), or None (build)
    hide_volumes: list = filled(list)   # the rebuild volumes of the pieces taken out, the clear's and the tiles' edits
    effect_moved: set = filled(set)     # the effects moved (carried or by a lane), which a clear keeps
    registration: object = filled()     # the light edits listed in the receivers' lightmaps (baked), or None
    landing_record: object = filled()   # the map's landings moved (native_spawns.apply), or None
    retag_record: object = filled()     # the map's actors tagged anew (native_spawns.retag), or None
    landing_out: object = filled()      # the map's landings no zone holds taken out (native_spawns.take_out), or None
    landing_gone: set = filled(set)     # their actors (export indices)
    skyranger_record: object = filled() # the map's one Skyranger: its own move and the group lists it joined, or None
    sound_record: object = filled()     # the map's background sound written (native_sounds.background), or None
    atmosphere_record: object = filled()    # the map's fog and post-process settings written (native_world.apply)
    flag_record: object = filled()      # the map's own pieces' flags written (flags_in_place), or None
    blast_record: object = filled()     # the map's own pieces broken where they stand (blasts_in_place), or None
    state_record: object = filled()     # the map's own props built broken where they stand (states_in_place), or None
    stream_record: list = filled(list)  # a mission's pieces' tiles moved in their stream
    priority: tuple = filled(tuple)     # the ladders' top tile volumes the rebuild queues first, on a resized map
    # the floors' effect lists and the cursor floors (floors_and_cursors), and what it reads that build made
    effect_record: list = filled(list)  # the effects carried with the moved, copied and deleted pieces
    switches: list = filled(list)       # changed break actions, verified after writing
    switch_report: list = filled(list)  # their resolved targets and any detached references
    lane_effects: list = filled(list)   # the effects lane's records (native_effects.apply)
    floor_emitters: list = filled(list)     # the effects listed in, or taken out of, the building floors' lists
    cursor_record: object = filled()    # the made slabs' cursor floors (made_cursors.apply), or None
    kismet_record: object = filled()    # the map's Kismet let go of removed actors (kismet_cut.cut), or None
    cursor_clones: list = filled(list)  # the cursor volumes made, for the level's list
    # the map written and read back (write_and_verify), and what it reads that build made
    effect_clones: list = filled(list)  # the effects, sounds, flares and spawn points copied, for the level's list
    lane_sounds: list = filled(list)    # the sounds lane's records (native_sounds.apply)
    lane_flares: list = filled(list)    # the flares lane's records (native_flares.apply)
    lane_spawns: list = filled(list)    # the spawns lane's records (native_spawns.apply_lane)
    level: object = filled()            # the level's actor list written (add_to_level)
    dst: object = filled()              # the map written: <out>/<variant>.upk, or the grown map in <out>/grown
    report: object = filled()           # the growing writer's report of the write
    q: object = filled()                # the written map, read again
    diagonal: object = filled()         # the diagonal cover tiles next to a change, written (diagonal_keep.write)
    original_ladders: dict = filled(dict)   # final queue and descents checked after rewriting tiles
    start_tiles: object = filled()      # the tiles near the changes written as the rebuild leaves them (start_tiles)
    forgot: object = filled()           # the tiles' references to actors taken out of the level, cleared (F-156)
    # what build makes between its steps
    groups: dict = filled(dict)         # the break groups linked (link_children): each group's clones
    children: dict = filled(dict)       # each clone's parts linked to it (link_children)
    hidden_buildings: list = filled(list)   # the moved or deleted vans' buildings taken out (hide_van_buildings)
    van_tidied: list = filled(list)     # the vans' buildings that let go of their hidden parts (tidy_van_buildings)
    van_edited: set = filled(set)       # the names of the map's buildings edited in place, left to that edit
    # the record (manifest_parts)
    sections: list = filled(list)       # the manifest's section of each copy
    copy_members: dict = filled(dict)   # the lights listed in the copies' lightmaps by membership

    def pins(self):
        """The captured assets (asset_pins.Pins) of `assets`, read once; None where none were given."""
        if self.assets is None:
            return None
        if getattr(self, '_pins', None) is None:
            import asset_pins
            self._pins = asset_pins.Pins(self.assets, cache=self.asset_cache)
        return self._pins

    @property
    def pieces_cleared(self):
        """Whether the project clears the map's pieces: clear_level then puts one rebuild volume over the whole grid,
        and no other edit makes one of its own."""
        return bool(self.cleared) and 'pieces' in (self.cleared.get('parts') or {})

    def has_edit(self):
        """Whether the native edit asks anything of the map itself: a copy, a hidden piece, a building, light or effect
        edit, flags, the clear, landing lines, tiles under a mission's moved objects, the Skyranger taken out or put
        somewhere (as build.py's skyranger_edit asks it: a project whose only edit of the map is its Skyranger hidden
        after the landing), and the rest. main refuses an edit with none."""
        import native_lights
        sky = self.skyranger or {}
        return bool(self.starter_actors or self.copies or self.hides or self.covers or self.buildings or self.building_edits or self.cleared
                    or self.landing_zones or self.stream_tiles or self.piece_flags or not native_lights.is_empty(self.lights)
                    or self.effects or self.sounds or self.flares or self.spawns or self.background_sound or self.piece_blasts
                    or self.break_effects
                    or self.piece_states or self.piece_durability or self.atmosphere or self.sun
                    or (self.diagonal_cover or {}).get('marks') or (self.diagonal_cover or {}).get('removed')
                    or self.sun_turned or self.floor_listings or self.retag
                    or sky.get('takenOut') or (sky.get('shown') and sky.get('place')))

    def gone(self):
        """Every actor (export index) the edit has taken out so far."""
        out = ({h['export'] for h in self.hidden} | self.edit_slots | self.lights_gone | set(self.effects_gone)
               | self.landing_gone)
        if self.cleared_record:
            out |= {self.p.by_name[PL + n] for n in self.cleared_record['taken'] if PL + n in self.p.by_name}
        return out


def manifest_parts(st, q, bake):
    """The manifest's nativeCopies section of the Build `st` (BuildState, its results kept) whose map was written and
    read again as `q`: (the copies' sections, the rest of it, the lights section or None). Kept on `st` too, for the
    relight command: the sections and the lights listed in the copies by membership."""
    import native_lights
    p, made, hidden, cleared_record = st.p, st.made, st.hidden, st.cleared_record
    src, level, report, children, groups = st.src, st.level, st.report, st.children, st.groups
    assemblies, ladders, columns, effect_record = st.assemblies, st.ladders, st.columns, st.effect_record
    lane_effects, lane_sounds = st.lane_effects, st.lane_sounds
    lane_flares, lane_spawns = st.lane_flares, st.lane_spawns
    floor_emitters, floor_caches, hidden_buildings = st.floor_emitters, st.floor_caches, st.hidden_buildings
    van_tidied = st.van_tidied
    building_records, edit_records, cover_records = st.building_records, st.edit_records, st.cover_records
    generated_records, door_listings, group_listings = st.generated_records, st.door_listings, st.group_listings
    made_floors, neighbour_listings, landing_record = st.made_floors, st.neighbour_listings, st.landing_record
    cursor_record, stream_record = st.cursor_record, st.stream_record
    flag_copies, flag_record = st.flag_copies, st.flag_record
    blast_copies, blast_record, vans = st.blast_copies, st.blast_record, st.vans
    state, light_result, registration = st.light_state, st.light_result, st.registration
    # the copies' components and the lights listed in them by membership
    copy_members = {q.name(m['info']['mapping'][ci]): [(x['guid'].hex(), x['light']) for x in found
                                                        if x.get('membership')]
                    for m in made for ci, found in m['extra'].items()}
    copy_members = {k: v for k, v in copy_members.items() if v}
    sections = []
    for m in made:
        info, new = m['info'], m['info']['actor']
        sections.append(dict(actor=m['actor'], label=m.get('label'), copy=q.name(new), export=new, location=m['location'],
                             rotation=m['rotation'], exports={p.name(o): n for o, n in info['mapping'].items()},
                             textures={p.name(o): q.name(n) for o, n in info['textures'].items()},
                             extraLights={p.name(ci): [dict(light=x['light'], peak=x['peak'], kept=x['kept'],
                                                            **({'membership': True} if x.get('membership') else {}))
                                                       for x in found] for ci, found in m['extra'].items()},
                             remapped=info['remapped'], tiles=m['tiles'], breakGroup=m['breakGroup'],
                             **({'walkable': 'collision turned on: low scenery of the map (F-100)'} if m['walkable'] else {}),
                             **({'staged': True, 'donor': m['donor'], 'lighting': 'fresh' if bake else 'its home map\'s'}
                                if m['staged'] else {}),
                             **({'columns': info['columns']} if info.get('columns') else {}),
                             **({'generated': m['generated']['kind']} if m.get('generated') else {}),
                             **({'state': m['state']} if m.get('state') else {}),
                             **({'durability': m['durability']} if 'durability' in m else {}),
                             **({'sizeBy': m['sizeBy'], 'drawScale3D': info['drawScale3D']} if m.get('sizeBy') else {}),
                             **({'meshScale3D': {q.name(c): s for c, s in info['meshScale3D'].items()}}
                                if info.get('meshScale3D') else {}),
                             **({'loopAnimations': info['loopAnimations']} if 'loopAnimations' in info else {}),
                             **({'collisionLost': lost} if (lost := collision_lost(p, info['mapping'], m.get('sizeBy'))) else {}),
                             parts=children[new],
                             **({'assembly': m['assembly'], 'family': m['family']} if m.get('assembly') else {})))
    tool = dict(path='tools/bake/native_copy.py', sha256=lighting.digest(__file__))
    lights_record = None
    if state:
        lights_record = native_lights.record(state, light_result, 'baked' if bake else 'unbaked', registration,
                                             copy_members, names=q.name)
        lights_record['tool'] = dict(path='tools/bake/native_lights.py', sha256=lighting.digest(native_lights.__file__))
    common = dict(level=level, writer=report, source=str(src), sourceSha256=lighting.digest(src), tool=tool,
                  **({'breakEffects': st.switch_report} if st.switch_report else {}),
                  breakGroups={str(k): [q.name(i).split('.')[-1] for i in v] for k, v in groups.items()},
                  hidden=hidden, assemblies=list(assemblies), ladders=ladders, columns=columns,
                  **({'originalLadders': st.original_ladders} if st.original_ladders else {}),
                  carriedEffects=[dict(r, copy=q.name(r['copy']).split('.')[-1]) if 'copy' in r else r
                                  for r in effect_record],
                  **{key: [dict({k: v for k, v in r.items() if k not in ('export', 'mapping', 'template')},
                                **({'copy': q.name(r['export']).split('.')[-1],
                                    'exports': {p.name(o): q.name(n) for o, n in r['mapping'].items()}}
                                   if r['how'] == 'copied' else {}))
                           for r in lane]
                     for key, lane in (('effects', lane_effects), ('sounds', lane_sounds), ('flares', lane_flares),
                                       ('spawns', lane_spawns))
                     if lane},
                  **({'floorEmitters': [dict(effect=q.name(f['effect']).split('.')[-1],
                                             building=q.name(f['building']).split('.')[-1], floor=f['floor'],
                                             how=f['how']) for f in floor_emitters]} if floor_emitters else {}),
                  **({'backgroundSound': st.sound_record} if st.sound_record else {}),
                  **({'atmosphere': st.atmosphere_record} if st.atmosphere_record else {}),
                  **({'sun': st.sun_record} if st.sun_record else {}),
                  floorCaches=floor_caches, hiddenBuildings=hidden_buildings,
                  **({'vanBuildingsTidied': van_tidied} if van_tidied else {}),
                  buildings=[dict(b, copy=q.name(b['building']).split('.')[-1],
                                  floors=[dict(f, volumes=[q.name(v).split('.')[-1] for v in f['volumes']],
                                               members=[dict(m, actor=q.name(m['actor']).split('.')[-1])
                                                        for m in f['members']]) for f in b['floors']])
                             for b in building_records],
                  buildingEdits=[dict(r, **({'volumes': dict(r['volumes'], made=[q.name(v).split('.')[-1] for v in r['volumes']['made']])}
                                            if not r['deleted'] else {}),
                                      **({'floors': [dict(f, volumes=[q.name(v).split('.')[-1] for v in f['volumes']])
                                                     for f in r['floors']]} if not r['deleted'] else {}))
                                 for r in edit_records],
                  coverBlocks=[dict(c, copy=q.name(c['actor'])) for c in cover_records],
                  **({'ladderParapets': st.parapets} if st.parapets else {}),
                  **({'hiddenLadders': [dict(r, copy=q.name(r['actor']), mesh=q.name(r['mesh']))
                                        for r in st.ladder_records]} if st.ladder_records else {}),
                  **({'diagonalCover': st.diagonal} if st.diagonal else {}),
                  **({'kismetCuts': st.kismet_record} if st.kismet_record else {}),
                  **({'startTiles': st.start_tiles} if st.start_tiles else {}),
                  **({'tilesForgot': st.forgot} if st.forgot else {}),
                  **({'generatedWalls': [dict(r, copy=q.name(r['copy']).split('.')[-1],
                                              **({'mesh': q.name(r['mesh'])} if r.get('mesh') else {}),
                                              **({'materials': [q.name(i) for i in r['materials']]}
                                                 if r.get('materials') else {}))
                                         for r in generated_records]} if generated_records else {}),
                  # (the placed models' meshes, instances and textures, each written once: model_writer.Models)
                  **({'models': st.model_report['models']} if st.model_report.get('models') else {}),
                  # (and the materials made from pictures: custom_materials.CustomMaterials)
                  **({'customMaterials': st.model_report['customMaterials']}
                     if st.model_report.get('customMaterials') else {}),
                  **({'doorListings': [dict(door=p.name(d['original']).split('.')[-1], copy=q.name(d['door']).split('.')[-1],
                                            wall=q.name(d['wall']).split('.')[-1], columns=d['columns'])
                                       for d in door_listings]} if door_listings else {}),
                  **({'groupListings': [dict(piece=q.name(d['piece']).split('.')[-1], wall=q.name(d['wall']).split('.')[-1],
                                             columns=d['columns']) for d in group_listings]} if group_listings else {}),
                  **({'madeWallFloors': [dict(wall=q.name(d['wall']).split('.')[-1], building=p.name(d['building']).split('.')[-1],
                                              floors=d['floors']) for d in made_floors]} if made_floors else {}),
                  **({'forcedListings': st.forced_listings} if st.forced_listings else {}),
                  **({'neighbourListings': [dict(wall=q.name(d['wall']).split('.')[-1], other=q.name(d['other']).split('.')[-1],
                                                 lists=d['lists'], listed=d['listed']) for d in neighbour_listings]}
                     if neighbour_listings else {}),
                  **({'cleared': cleared_record} if cleared_record else {}),
                  **({'landings': landing_record} if landing_record else {}),
                  **({'retagged': st.retag_record} if st.retag_record else {}),
                  **({'landingsOut': st.landing_out} if st.landing_out else {}),
                  **({'skyranger': st.skyranger_record} if st.skyranger_record else {}),
                  **({'madeCursors': dict(cursor_record, added=[dict({k: v for k, v in a.items() if k != 'export'},
                                                                     copy=q.name(a['export']).split('.')[-1])
                                                                for a in cursor_record['added']])}
                     if cursor_record else {}),
                  **({'streamTiles': stream_record} if stream_record else {}),
                  **({'pieceFlags': dict(
                      onCopies=[dict(r, copy=q.name(r['export']).split('.')[-1]) for r in flag_copies],
                      inPlace=(flag_record or {}).get('pieces') or [], tiles=(flag_record or {}).get('tiles'),
                      written=sum(len(r['written']) for r in flag_copies + ((flag_record or {}).get('pieces') or [])),
                      refused=[r['actor'] for r in flag_copies + ((flag_record or {}).get('pieces') or []) if r.get('refused')])}
                     if flag_copies or flag_record else {}),
                  **({'pieceBlasts': dict(onCopies=blast_copies, inPlace=(blast_record or {}).get('pieces') or [],
                                          tiles=(blast_record or {}).get('tiles'))}
                     if blast_copies or blast_record else {}),
                  **({'pieceDurability': st.durability_record} if st.durability_record else {}),
                  **({'pieceStates': dict(
                      onCopies=[dict({k: v for k, v in r.items() if k not in ('actor', 'component', 'copy')},
                                     copy=q.name(r['copy']).split('.')[-1]) for r in st.state_copies],
                      inPlace=[{k: v for k, v in r.items() if k not in ('actor', 'component')}
                               for r in (st.state_record or {}).get('pieces') or []],
                      tiles=(st.state_record or {}).get('tiles'))}
                     if st.state_copies or st.state_record else {}),
                  vans=[dict(v, building=dict(v['building'], copy=q.name(v['building']['export'])),
                             floorVolumes=[dict(f, copy=q.name(f['export'])) for f in v['floorVolumes']]) for v in vans])
    st.sections, st.copy_members = sections, copy_members
    return sections, common, lights_record


def cleared_lights(st):
    """The baked lights the clear took out of the level by their class (BuildState `st`, clear_level's record): the
    enabled static lights among its taken actors, by their actors' short names, sorted. The lights the editor edits
    are deleted by the project's records and go to the relight as light edits; these no edit names (a light that
    lights only its own channels, one the map's script names), and without them the relight would keep their light
    on the pieces that stay (KB-24). Toggleable lights are lit live and an area light goes with its piece: neither is
    one."""
    if not st.cleared_record or not st.cleared_record['taken']:
        return []
    import relight
    taken = set(st.cleared_record['taken'])
    return sorted({relight.short_name(l['component']) for l in relight.map_lights(st.p, roles=('static',))
                   if l['enabled'] and relight.short_name(l['component']) in taken})


def relight_command(st, dst, out, variant, cache, receivers_near, edit_spec, jobs, piece_cache, base):
    """The relight's command line for the Build `st` (BuildState, its manifest made: manifest_parts) whose grown map is
    `dst`, and the files it names: <out>/<variant>.relight-args.txt, every per-piece argument one a line (the copies,
    the removed casters and lights, the pieces moved in place), which the command names as @FILE (relight.arguments;
    a command line holds 32,767 characters at most, and a project that moves whole buildings copies hundreds of
    pieces: KB-30, F-235), and <out>/<variant>.light-edits.json. The fixed arguments stay on the command line."""
    import native_lights
    p, sections, hidden, landing_record = st.p, st.sections, st.hidden, st.landing_record
    state, registration, copy_members = st.light_state, st.registration, st.copy_members
    cmd = [sys.executable, '-B', '-u', str(HERE / 'relight.py'), str(dst), str(out), variant, '--cache', cache,
           '--receivers-near', str(receivers_near)]
    pieces = []     # the per-piece arguments, for the file
    # Original actors, but their new charts need the same full lighting as newly made geometry.
    for actor in st.starter_actors:
        pieces += ['--fresh-copy', actor.rsplit('.', 1)[-1]]
    for sec in sections:
        if sec.get('generated') or sec.get('state'):
            # a generated wall (or its reference beside it), or a copy of a prop built broken (prop_state.py): its
            # cloned lightmap holds its donor's bake on another shape, so it is lit from nothing
            pieces += ['--fresh-copy', sec['copy'].split('.')[-1]]
            # (a placed model: its sun's shadow field searched within each chart of its lightmap alone, KB-139)
            if sec.get('generated') == 'model':
                pieces += ['--charted-copy', sec['copy'].split('.')[-1]]
            continue
        pieces += ['--foreign-copy' if sec.get('staged') else '--native-copy',
                   f"{sec['copy'].split('.')[-1]}={sec['actor']}"]
    # (a sky dome taken out for the project's sky is no edit of the baked light: it stands round the map, a dome turned
    # over under it among them, and shadows none of its pieces, but its box holds the whole map, whose every piece the
    # relight would take for one it reaches; T-S6, F-202)
    hidden = [h for h in hidden if not sky_dome(p, h['export'])]
    for h in hidden:
        pieces += ['--remove-caster', h['name']]
    # the map's own props built broken where they stand: each keeps the game's own bake of its state's mesh (its swap
    # record), and its old mesh leaves the receivers' shadows for the new one (the broken props plan, S21)
    for r in (st.state_record or {}).get('pieces') or []:
        if r.get('mesh'):
            pieces += ['--swapped-in-place', '%s=%s' % (r['label'], r['wholeMesh'])]
    if edit_spec:
        cmd += ['--edit-spec', str(edit_spec)]
    # the baked lights the clear took out by their class (the lights the editor only shows, which no light edit
    # names): taken away in the relight too, so their light leaves the pieces that stay (KNOWN-BUGS.md KB-24, F-166)
    for n in cleared_lights(st):
        pieces += ['--remove-light', n]
    # the map's landings no zone holds, taken out whole: each piece with a mesh (the grounded Skyranger, the frame) a
    # removed caster, as a deleted piece is (native_spawns.take_out; KB-38)
    for n in (st.landing_out or {}).get('casters') or []:
        pieces += ['--remove-caster', n]
    # the map's own landings moved in place (native_spawns.py): each piece with a mesh (the grounded Skyranger)
    # goes to the relight with its old pose, so its shadow leaves the old place and falls at the new one (F-98)
    for move in landing_record or []:
        for a in move['actors']:
            if a.get('skipped') or a['path'] not in p.by_name or not has_mesh(p, p.by_name[a['path']]):
                continue
            (loc0, rot0), _ = a['old'], a['new']
            pieces += ['--moved-in-place', '%s=%s' % (a['path'].split('.')[-1],
                                                      ','.join('%r' % float(v) for v in list(loc0) + list(rot0)))]
    listing = Path(out) / f'{variant}.relight-args.txt'
    if any(not x or '\n' in x or '\r' in x or x.startswith('@') for x in pieces):
        raise ValueError('a piece\'s name the relight\'s argument file can\'t hold')
    listing.write_text(''.join(x + '\n' for x in pieces), encoding='utf-8', newline='\n')
    cmd.append('@' + str(listing))
    static_sun = (st.sun or {}).get('static')
    if state or static_sun:
        # the resolved light states and the memberships this build added (plan 4.4): the relight never rebuilds
        # them from the grown map
        registered = {p.name(ci): [h for h, _ in v] for ci, v in registration['registered'].items()} if state else {}
        for path, v in copy_members.items():
            registered.setdefault(path, []).extend(h for h, _ in v)
        edits_file = out / f'{variant}.light-edits.json'
        edits = native_lights.relight_edits(state or dict(ops=[]), registered)
        if static_sun:
            edits['edits'].append(native_lights.baked_sun_edit(p, st.sun))
        edits_file.write_text(json.dumps(edits, indent=1) + '\n',
                              encoding='utf-8', newline='\n')
        cmd += ['--light-edits', str(edits_file)]
    if jobs:
        cmd += ['--jobs', str(jobs)]
    if piece_cache and base:
        # the pieces of this project's last baked build, for those the new edit leaves as they were
        cmd += ['--piece-cache', str(piece_cache), '--base', base]
    if st.sun_turned:
        cmd.append('--sun-turned')
    if st.new_map and st.preview_environment is None:
        cmd.append('--new-map')
    if st.preview_environment is not None:
        cmd += ['--preview-environment', *st.preview_environment]
    return cmd


def sun_in_place(st):
    """The project's time of day made in the map (BuildState `st`, its `sun`): the map's sun or moon and its sky light
    set where they stand, their names and GUIDs kept (native_lights.apply_sun), beside the light edits and before the
    copies. Fills the state's sun_record (None for no lane)."""
    import native_lights
    st.sun_record = native_lights.apply_sun(st.g, st.p, st.sun)
    if st.sun_record:
        rec = st.sun_record
        print('    the time of day: %s%s%s' % (
            rec['light']['actor'].split('.')[-1],
            ' turned' if rec['directionChanged'] else ' (its direction kept)',
            ''.join('; %s %s' % (r['actor'].split('.')[-1], ', '.join(r['written']) or 'as the map has it')
                    for r in (rec['light'], rec['sky']) if r)))


def clone_copies(st):
    """The Build `st`'s copies (BuildState) made as new actors, an assembly's together (clone_assembly), each with
    the lights its lightmap may list, its tiles and rebuild volume, a van's building, a ladder's top tile, its flags
    and its blasts, a prop's state: build's first step after the light edits. Fills the state's made, actors, firsts,
    ladders, vans, flag_copies, blast_copies and state_copies."""
    import frac_walls
    import native_lights
    import prop_state
    p, g, copies, bake, tiles, state = st.p, st.g, st.copies, st.bake, st.tiles, st.light_state
    # the lights a copy's lightmap may list: the after registry (plan 4.3, step 3)
    after_lights = None
    if bake and copies:
        after_lights = list(state['after'].values()) if state else list(native_lights.source_registry(p).values())
    meshes = {}
    made, actors, firsts, ladders, vans = [], [], [], [], []
    flag_copies, blast_copies, state_copies = [], [], []
    scenery_grid = None     # the tile grid, read when a copy of low scenery needs it (F-100)
    for assembly, group in by_assembly(copies):
        bt.progress('Copying map pieces', len(made), len(copies))
        members = []
        for c in group:
            ai = p.by_name[PL + c['actor']]
            # (a copy given no turn, or a yaw alone, keeps its original's: the archetype's where it saves none)
            rot = placed_pose(p, ai)[1]
            if c.get('rotation') is not None:
                rotation = [int(v) for v in c['rotation']]
            else:
                rotation = [rot[0], int(c['yaw']) if c.get('yaw') is not None else rot[1], rot[2]]
            location = [float(v) for v in c['location']]
            size = c.get('sizeBy')      # (copy_record: three floats, or None for none)
            extra = {}
            if bake:
                # the component that gets a mesh made from numbers takes the lights that reach the made piece's own
                # box, not its donor's mesh at the pose: the roof slabs' donor stood far from them, and no lamp of
                # their roof was listed, so none was baked into them (F-280)
                made_ci = frac_walls.made_component(p, ai, c['generated']) if c.get('generated') else None
                made_box = frac_walls.wall_box(p, ai, location, rotation, c['generated']) if made_ci else None
                for ci in subtree(p, ai):
                    if static_mesh(p, ci) > 0:
                        own_box = made_box if ci == made_ci else None
                        extra[ci] = extra_lights(p, ci, location, rotation, lights=after_lights,
                                                 fresh=bool(c.get('staged')), box=own_box, size=size)
                        # an added or changed light reaching the copy's place is listed by membership, whatever
                        # its brightness there (plan 4.3)
                        for guid, light in native_lights.copy_registrations(p, state, ci, location, rotation, meshes,
                                                                            box=own_box, size=size):
                            same = [x for x in extra[ci] if x['guid'] == guid]
                            for x in same:
                                x.update(kept=True, membership=True)
                            if not same:
                                extra[ci].append(dict(light=light, guid=guid, peak=None, kept=True, membership=True))
            members.append((c, ai, location, rotation, extra, size))
        guids = {ci: list(dict.fromkeys(x['guid'] for x in found if x['kept']))
                 for *_, extra, _ in members for ci, found in extra.items()}
        # a van's building and floor volumes go with its parts, carried by the same move (plan section 7.6), when the
        # copy has its cab and glass (S22: a van copied without some walls still takes its building); a sized van's
        # boxes sized with it (moved_volume)
        found = (van_buildings(p, [ai for _, ai, *_ in members], copied=True)
                 if any(c.get('family') == 'van' for c, *_ in members) else [])
        van = found[0] if found else None
        volumes = []
        if van:
            _, a0, loc0, rot0, _, size0 = members[0]
            before = placed_pose(p, a0)
            for v in [van['building']] + van['volumes']:
                volumes.append((v, *moved_volume(p, v, before, (loc0, rot0, size0))))
        # the mesh components of pieces brought from another map: lit from nothing in a baked build
        fresh = {ci for c, ai, *_ in members if c.get('staged') and bake
                 for ci in subtree(p, ai) if p.cls(ci) in MESH_COMPONENTS}
        # the components that get a mesh made from numbers: the donor's shadow map of the dominant light, laid out for
        # the donor's mesh, is not cloned (frac_walls.add_walls gives each its own)
        made_components = {ci for c, ai, *_ in members if c.get('generated')
                           for ci in [frac_walls.made_component(p, ai, c['generated'])] if ci}
        decorative = (not assembly and not group[0].get('generated') and not group[0].get('breakGroup')
                      and piece_flags.decorative_static(p.cls(members[0][1]), group[0].get('flags')))
        infos = clone_assembly(g, p, [(ai, location, rotation, size, ladder_climb(c))
                                      for c, ai, location, rotation, _, size in members]
                               + volumes,
                               own_lighting=bake, extra_guids=guids, fresh=fresh,
                               shadow_guid=dominant_guid(p) if fresh else None, made=made_components, decorative=decorative)
        infos, volume_infos = infos[:len(members)], infos[len(members):]
        own = {info['actor'] for info in infos}
        for info in infos:
            info['own'] = own
        if van:
            change = edit_van_building(g, p, van['building'], volume_infos[0]['actor'], own)
            # (its floor volumes let go of the parts the copy was made without, S22)
            listed = [n for (v, *_), info in zip(volumes[1:], volume_infos[1:]) for n in edit_van_volume(g, p, v, info['actor'], own)]
            if listed:
                change['volumesDropped'] = listed
            placed = [dict(original=p.name(v).split('.')[-1], export=info['actor'], location=loc, rotation=rot,
                           **({'drawScale3D': info['drawScale3D']} if size is not None else {}))
                      for (v, loc, rot, size), info in zip(volumes, volume_infos)]
            vans.append(dict(assembly=assembly, **change, building=placed[0], floorVolumes=placed[1:]))
        # low scenery the map turned the collision off on (a ground plane or pavement of its backdrop), copied into
        # the play area, gets its collision on: it is floor there, as the map's own floor pieces are (F-100)
        walked = set()
        for c, ai, location, rotation, _, size in members:
            # (collides: the export's rule, which the page reads, F-289; a made shape's collision and floor are its own,
            # its collision mode's and its flags', whatever its donor: below)
            if p.cls(ai) not in SCENERY_CLASSES or collides(p, ai) or not has_mesh(p, ai) \
                    or (c.get('generated') or {}).get('kind') in ('shell', 'model'):
                continue
            # (the user's Floor off gives way to nothing: such a copy keeps its collision off, piece flags plan 6.2;
            # the editor shows the Floor on for such a copy until it is turned off)
            if (c.get('flags') or {}).get('floor') is False:
                continue
            box = piece_box(p, ai, location, rotation, size)
            scenery_grid = scenery_grid or level_grid(p)
            if walkable_scenery(p, ai, box) and in_grid(box, scenery_grid):
                make_walkable(g, p, ai, infos[[m[1] for m in members].index(ai)]['mapping'])
                walked.add(ai)
        # ground shapes made from numbers collide and take cover, whatever their donor (a backdrop plane) saves
        for c, ai, location, rotation, *_ in members:
            if (c.get('generated') or {}).get('kind') == 'ground':
                changed = ground_collision(g, p, ai, infos[[m[1] for m in members].index(ai)]['mapping'])
                walked.add(ai)
                if changed:
                    print('    %s: a ground shape on %s, which saves its collision or cover off: on for the shape (%s)'
                          % (c.get('label') or c['actor'], p.name(ai).split('.')[-1], ', '.join(changed)))
        # made shapes (made shells plan, 6.4): the ground role collides as a ground shape does; the structure role
        # collides with its floor off (its flags, below, written always); collision mode 'none' collides with nothing,
        # whatever its role (piece_flags.shell_ground and shell_collides say the same to the flags)
        for c, ai, location, rotation, *_ in members:
            gen = c.get('generated') or {}
            if gen.get('kind') == 'model':
                # (a placed model collides by its asset's collision mode, its floor as its flags say: written below)
                shell_collision(g, p, ai, infos[[m[1] for m in members].index(ai)]['mapping'],
                                collides=bool(gen['build']['collides']))
                continue
            if gen.get('kind') != 'shell':
                continue
            mapping = infos[[m[1] for m in members].index(ai)]['mapping']
            if piece_flags.shell_ground(gen['shell']):
                ground_collision(g, p, ai, mapping)
                walked.add(ai)
            else:
                shell_collision(g, p, ai, mapping, collides=piece_flags.shell_collides(gen['shell']),
                                floor=(c.get('flags') or {}).get('floor', False))
        # a made piece draws a mesh of its own, so its copy is shown whatever its donor was: the blank stage's floor
        # plates, which a made shape may take as its donor, are hidden by its equipping (shell.py --hide-ground), and
        # the S0 game check found its made shapes hidden with them
        for c, ai, location, rotation, *_ in members:
            if (c.get('generated') or {}).get('kind') in ('shell', 'ground', 'model') and p.effective(ai, 'bHidden', False):
                show_copy(g, p, ai, infos[[m[1] for m in members].index(ai)]['mapping'])
        # the copies' flags, on their clones (the bPathColliding make_walkable wrote counts as theirs; a ground
        # shape's writes are made_settings')
        for (c, ai, *_), info in zip(members, infos):
            kind = (c.get('generated') or {}).get('kind')
            if kind == 'model':
                # (a placed model's flags are written always: its roles as the compiler resolved them from its asset, a
                # structure's with the asset's flags over them, the copy's own over those; the asset library plan, 6.6)
                b = c['generated']['build']
                request = dict(b['roles'], **(c.get('flags') or {}))
                facts = dict(collision=dict(mode='hulls' if b['collides'] else 'none'), flags=dict(b['roles']))
                flag_copies.append(set_roles(g, p, ai, info['actor'], request, label=c.get('label') or c['actor'],
                                             made=kind, shell=facts))
                continue
            if kind == 'shell':
                # (a made shape's flags are written always: its role's defaults, the copy's own over them, planned on
                # what the Build made of its donor, ground_collision's writes on one of the ground role among them)
                request = dict(piece_flags.shell_roles(c['generated']['shell']), **(c.get('flags') or {}))
                flag_copies.append(set_roles(g, p, ai, info['actor'], request, label=c.get('label') or c['actor'],
                                             made=kind, shell=c['generated']['shell']))
                continue
            if c.get('flags'):
                flag_copies.append(set_roles(g, p, ai, info['actor'], c['flags'],
                                             known={'bPathColliding': True} if ai in walked and kind != 'ground' else None,
                                             label=c.get('label') or c['actor'], made=kind))
                if decorative:
                    flag_copies[-1]['decoration'] = True
        # a moved piece of the map's broken by blasts: on its clone (E6)
        for (c, ai, *_), info in zip(members, infos):
            if c.get('blasts') and not c.get('generated'):
                further = frac_walls.breaks_further(c, c.get('durability'))
                blast_copies.append(break_component(g, p, ai, info['mapping'], c['blasts'], label=c.get('label') or c['actor'],
                                                    breaks_further=further))
        # a prop built broken (the broken props plan, S21): its state on its clone, with its swap record's light on a
        # quick build (the bake its original had); a baked build lights it from nothing (relight_command: its cloned
        # textures are its own)
        for (c, ai, *_), info in zip(members, infos):
            if c.get('state'):
                state_copies.append(dict(prop_state.built(g, p, ai, info['mapping'], c['state'],
                                                          label=c.get('label') or c['actor'], light=not bake),
                                         copy=info['actor']))
        # (a piece that touches no tile, a sky dome 127,000 units across, changes none: seeding the whole grid under it
        # only made the game re-check every tile, F-93; a made shape that collides touches them whatever its donor)
        box = None
        if tiles and any(touches_tiles(p, ai, (c.get('flags') or {}).get('walking')) or ai in walked
                         or ((c.get('generated') or {}).get('kind') == 'shell'
                             and piece_flags.shell_collides(c['generated']['shell']))
                         or ((c.get('generated') or {}).get('kind') == 'model' and c['generated']['build']['collides'])
                         for c, ai, *_ in members):
            box = assembly_box(p, [(ai, loc, rot, size) for _, ai, loc, rot, _, size in members])
            # a generated wall (frac_walls.py) stands in its own box, not its donor's
            gen = [(c, ai, loc, rot) for c, ai, loc, rot, *_ in members if c.get('generated')]
            if gen:
                box = frac_walls.wall_box(p, gen[0][1], gen[0][2], gen[0][3], gen[0][0]['generated']) or box
            # a prop built broken stands in the box of both its meshes
            for c, ai, loc, rot, _, size in members:
                if c.get('state'):
                    b = prop_state.state_box(p, ai, c['state'], loc, rot, size)
                    box = [f(box[k], b[k]) for k, f in zip(range(6), (min, max) * 3)]
        tile_info = add_tiles_box(g, p, box) if box is not None else None
        if tile_info:
            # where a copy of the map's own piece carries a slanted corner with diagonal cover (diagonal_keep.write)
            for c, ai, location, rotation, _, size in members:
                if has_mesh(p, ai) and (collides(p, ai) or ai in walked) and not (c.get('generated') or c.get('staged')) \
                        and getattr(g, 'diagonal_carries', True):
                    diagonal_candidates(g, p, piece_box(p, ai, location, rotation, size), tile_info['grid'],
                                        (ai, location, rotation, size))
        actors += ([info['actor'] for info in infos] + [info['actor'] for info in volume_infos]
                   + ([tile_info['volume']['export']] if tile_info else []))
        # a ladder's linked top tile rebuilt before anything reaches its foot (plan section 5.2, recipe 1)
        for (c, *_), info in zip(members, infos):
            if c.get('ladder') and tiles:
                top = tile_volume(g, p, c['ladder']['top'])
                firsts.append(top['export'])
                ladders.append(dict(actor=c['actor'], export=info['actor'], foot=list(c['ladder']['foot']),
                                    top=list(c['ladder']['top']), topVolume=top))
        for k, ((c, ai, location, rotation, extra, size), info) in enumerate(zip(members, infos)):
            made.append(dict(actor=c['actor'], label=c.get('label'), location=location, rotation=rotation, info=info, extra=extra,
                             **({'switchSources': c['switchSources']} if c.get('switchSources') else {}),
                             **({'switchLights': c['switchLights']} if c.get('switchLights') else {}),
                             **({'sizeBy': size} if size is not None else {}),
                             staged=bool(c.get('staged')), donor=c.get('donor'), generated=c.get('generated'),
                             **({'flags': c['flags']} if c.get('generated') and c.get('flags') else {}),
                             **({'durability': c['durability']} if 'durability' in c else {}),
                             **({'faceFiles': c['faceFiles']} if c.get('faceFiles') else {}),
                             **({'materialSlots': c['materialSlots']} if c.get('materialSlots') else {}),
                             breakGroup=c.get('breakGroup') or 0, wallGroup=c.get('wallGroup') or 0,
                             tiles=tile_info if k == 0 else None, state=c.get('state'),
                             walkable=ai in walked,
                             **({'hidesWithFloor': True} if c.get('hidesWithFloor') else {}),
                             **({'assembly': assembly, 'family': c.get('family')} if assembly else {})))
    if copies:
        bt.progress('Copying map pieces', len(made), len(copies))
    st.made, st.actors, st.firsts, st.ladders, st.vans = made, actors, firsts, ladders, vans
    st.flag_copies, st.blast_copies, st.state_copies = flag_copies, blast_copies, state_copies


def fracturing_copies(st):
    """The Build `st`'s fracturing copies (BuildState: a car's glass, a wall, a storey floor) with their columns,
    and the walls, slabs and ground shapes made from numbers (frac_walls.py), after the copies are made
    (clone_copies) and the cover blocks. Fills the state's poses (each copy's original, clone, the original's pose
    and its own, and its family), fracturing (the fracturing copies, as (original, clone)) and generated_records."""
    import frac_columns
    p, g, bake, made = st.p, st.g, st.bake, st.made
    # each copy: its original, its clone, the original's pose (where the map places it, F-317) and its own (with its
    # sizeBy, None for none: carried)
    poses = []
    for m in made:
        original = p.by_name[PL + m['actor']]
        poses.append((original, m['info']['actor'], placed_pose(p, original), (m['location'], m['rotation'], m.get('sizeBy')),
                      m.get('family')))
    # a fracturing copy (a car's glass, a wall, a storey floor): its columns go with it, still listing the pieces
    # copied with it, its assembly's and those carried by the same move (move_columns)
    fracturing = []
    moves = None
    for i, (m, (original, copy, before, after, _)) in enumerate(zip(made, poses)):
        own = m['info'].pop('own')
        if p.cls(original) not in FRACTURING:
            continue
        # A piece made indestructible keeps none of the donor's columns. Its saved heights still follow the move.
        if m.get('durability') != 'indestructible':
            if moves is None:
                import numpy as np
                moves = np.asarray([carried(b0, a0) for _, _, b0, a0, _ in poses])
            partners = {}
            for k in np.flatnonzero(frac_columns.matching_moves(moves[i], moves)):
                o, c = poses[k][:2]
                if c not in own:
                    partners.setdefault(o, c)
            m['info']['columns'] = frac_columns.move_columns(g, p, original, copy, before, after, own, partners)
        # the fragments' saved world heights go up or down with a storey move (and stretch with a size)
        frac_columns.shift_fragment_heights(g, p, m['info']['mapping'], *reversed(height_carry(before, after)))
        fracturing.append((original, copy))
    # generated walls (frac_walls.py, plan section 0): a fracturing copy's mesh and columns made from numbers
    generated = [dict(original=original, info=m['info'], generated=m['generated'], location=after[0], rotation=after[1],
                      durability=m.get('durability'), flags=m.get('flags'),
                      label=m.get('label') or m['actor'], wallGroup=m.get('wallGroup') or 0,
                      faceFiles=m.get('faceFiles') or {},
                      **({'materialSlots': m['materialSlots']} if m.get('materialSlots') else {}))
                 for m, (original, copy, before, after, _) in zip(made, poses) if m.get('generated')]
    generated_records = []
    if generated:
        import frac_walls
        # The old actors are still listed while the generated meshes are made.
        skip_light = frozenset(hidden_actor(p, h['name']) for h in st.hides) if not bake else frozenset()
        with bt.measure('generatedMeshes'):
            generated_records = frac_walls.add_walls(g, p, generated, level_grid(p), bake=bake, assets=st.pins(),
                                                     cache=st.asset_cache, report=st.model_report,
                                                     paint_inputs=st.paint_inputs, paint256=st.paint256, skip_light=skip_light)
        for r in generated_records:
            light = r.get('light') or {}
            lit = ('%d x %d texels of its own' % tuple(light['rect']) if light.get('kind') == 'rect'
                   else 'one even light, from %s' % light['piece'].split('.')[-2] if light.get('kind') == 'even'
                   else 'as its donor\'s')
            if r['kind'] in frac_walls.MADE:
                print('    %s: made from numbers as %s, %d fragments%s, %d triangles, %d collision boxes; %s; its '
                      'lightmap %s' % (
                          r['label'], r['meshName'], r['fragments'],
                          (' (%d knocked out by its blasts%s)' % (r['broken'], '; bPreventChunkRemoval turned off'
                                                                  if r.get('chunksLet') else '; kept whole in battle, the '
                                                                  'hole cut into its mesh' if r.get('keptWhole') else ''))
                          if r.get('broken') else '',
                          r['triangles'], r['solids'],
                          # (a made slab that holds has none: the holding floors plan, B1)
                          'no columns: it holds in battle' if r.get('holds') else 'its columns are its own (%d)' % r['columns'],
                          lit))
            elif r['kind'] == 'ground':
                print('    %s: a ground shape made from numbers as %s, %d triangles, one collision element; its lightmap %s'
                      % (r['label'], r['meshName'], r['triangles'], lit))
            elif r['kind'] == 'model':
                print('    %s: the model %s (cut %d of %d) as %s, %d triangles, %d section%s, %d collision element%s; its '
                      'lightmap %s' % (r['label'], r['asset'], r['cut'][0] + 1, r['cut'][1], r['meshName'], r['triangles'],
                                       r['sections'], '' if r['sections'] == 1 else 's', r['solids'],
                                       '' if r['solids'] == 1 else 's', lit))
            elif r['kind'] == 'shell':
                # (its collision elements beside the game's own large pieces' counts: made shells plan, 6.3)
                print('    %s: a made shape (%s) as %s, %d triangles, %d skin%s, %d collision element%s%s; its lightmap %s'
                      % (r['label'], r.get('role', 'structure'), r['meshName'], r['triangles'], r['skins'],
                         '' if r['skins'] == 1 else 's', r['solids'], '' if r['solids'] == 1 else 's',
                         ', simple collision flags saved true' if r.get('simpleCollision') else ', no collision', lit))
    st.poses, st.fracturing, st.generated_records = poses, fracturing, generated_records


def wall_columns(st):
    """The walls' fragment columns after the hides and the lanes (BuildState `st`): the hidden pieces left out and
    the door copies added (frac_columns.edit_columns), and the walls made from numbers listing a door in their
    opening, a group that breaks with them and the fracturing pieces they meet (frac_walls.py). Fills the state's
    columns, door_listings, group_listings and neighbour_listings."""
    import frac_columns
    p, g, made, poses, fracturing = st.p, st.g, st.made, st.poses, st.fracturing
    generated_records, hidden, walled = st.generated_records, st.hidden, st.walled
    break_originals, cover_records = st.break_originals, st.cover_records
    # An indestructible fracturing piece loses its columns. Drop every link to those columns along with links to
    # pieces taken out of the level, before any new neighbours are listed.
    import native_durability
    holding = native_durability.apply(st)
    columns = frac_columns.edit_columns(g, p, {h['export'] for h in hidden} | holding,
                                        [x[:4] for x in poses if x[4] == 'door'], fracturing)
    # a door in a made wall's opening that nothing lists yet (a door of another map): in the wall's columns by it
    door_listings = []
    if any(r['kind'] == 'fracWall' for r in generated_records):
        import frac_walls
        door_listings = frac_walls.door_columns(
            g, p, generated_records, [(copy, piece_box(p, original, *after), original)
                                      for original, copy, before, after, family in poses if family == 'door'])
        for d in door_listings:
            print("    %s's copy: in a made wall's doorway, listed in %d of its columns"
                  % (p.name(d['original']).split('.')[-1], len(d['columns'])))
    # a group that breaks together with a made wall: its props and cover blocks in the wall's columns by them
    group_listings = []
    if walled:
        members, labels = {}, {}
        for m, (original, copy, before, after, _) in zip(made, poses):
            if m.get('breakGroup') in walled:
                members.setdefault(m['breakGroup'], []).append((copy, piece_box(p, original, *after), original))
                labels[copy] = m.get('label') or m['actor']
        for o in break_originals:
            if int(o['group']) in walled:
                i = p.by_name[PL + o['name']]
                members.setdefault(int(o['group']), []).append((i, piece_box(p, i, *placed_pose(p, i)), i))
                labels[i] = o['name']
        # (a cover block that breaks is a hidden prop: its entry copies a prop's)
        prop_class = next((i for i in range(1, len(p.exports) + 1) if p.cls(i) == 'XComDestructibleActor'), None)
        for c in cover_records:
            if c.get('breakGroup') in walled and prop_class:
                members.setdefault(c['breakGroup'], []).append((c['actor'], c['box'], prop_class))
                labels[c['actor']] = c['name']
        import frac_walls
        group_listings = frac_walls.group_columns(g, p, generated_records, members)
        for d in group_listings:
            print("    %s: listed in %d wall columns for group damage"
                  % (labels.get(d['piece'], d['piece']), len(d['columns'])))
    # made walls and slabs and the fracturing pieces they touch list each other's columns, by the game's rule (M3 item 3)
    neighbour_listings = []
    if any(r['kind'] in ('fracWall', 'fracSlab') for r in generated_records):
        import frac_walls
        gone = {h['export'] for h in hidden}
        level_index = p.by_name['TheWorld.PersistentLevel']

        def heights(i, carry=(1.0, 0.0)):
            comp = p.own(i, 'FracturedStaticMeshComponent')
            lo, hi = (p.own(comp, 'FragmentBoundsMinZ'), p.own(comp, 'FragmentBoundsMaxZ')) if comp else (None, None)
            lo, hi = [None if v is None else v * carry[0] + carry[1] for v in (lo, hi)]
            if carry[0] < 0:
                lo, hi = hi, lo     # (mirrored upside down: the top is the bottom now)
            return [None, None, None, None, lo, hi]
        others = [dict(export=i, original=i, bounds=heights(i)) for i in range(1, len(p.exports) + 1)
                  if p.cls(i) in FRACTURING and p.exports[i - 1]['outer'] == level_index and i not in gone
                  and not p.effective(i, 'bHidden', False)]
        made_copies = {r['copy'] for r in generated_records}
        others += [dict(export=copy, original=original, bounds=heights(original, height_carry(before, after)))
                   for original, copy, before, after, family in poses
                   if p.cls(original) in FRACTURING and copy not in made_copies]
        neighbour_listings = frac_walls.neighbour_columns(g, p, generated_records, others)
        named = {x['export']: p.name(x['original']).split('.')[-1] + ('' if x['export'] == x['original'] else "'s copy")
                 for x in others}
        named.update({r['copy']: r['label'] for r in generated_records if r['kind'] in ('fracWall', 'fracSlab')})
        for d in neighbour_listings:
            print('    %s and %s list each other\'s columns where they meet (%d and %d listings)'
                  % (named[d['wall']], named.get(d['other'], d['other']), d['lists'], d['listed']))
    st.columns, st.door_listings = columns, door_listings
    st.group_listings, st.neighbour_listings = group_listings, neighbour_listings


def edit_buildings(st):
    """The building floors after the copies, the hides and the walls' columns (BuildState `st`): each copy in the
    cutaway of the map's building floor it stands in (edit_floor_caches), the walls made from numbers in the map's
    buildings they stand in (list_made_walls), the buildings made from nothing (buildings.make) and the map's own
    edited in place (buildings.edit), with the slots they empty. Fills the state's floor_caches, made_floors,
    building_actors, building_records, edit_records and edit_slots."""
    p, g, made, poses, generated_records, hidden = st.p, st.g, st.made, st.poses, st.generated_records, st.hidden
    buildings, building_edits = st.buildings, st.building_edits
    # the map's own buildings edited in place (their new boxes), for the copies' floors
    replaced = {}
    for e in building_edits:
        bi = p.by_name.get(PL + e['actor'])
        if bi is not None:
            replaced[bi] = None if e.get('deleted') else [x for f in e['floors'] for x in [f['boxes']]]
    # a van's parts are in its own building's cutaway, which comes with them
    own = shape_candidates(generated_records)
    floor_caches = edit_floor_caches(g, p, [x[:4] for x in poses if x[4] != 'van' and x[1] not in own], replaced)
    # walls made from numbers in the map's own buildings they stand in, by their own boxes (M3 item 7)
    made_floors = list_made_walls(g, p, generated_records, replaced) if own else []
    for d in made_floors:
        print('    %s: in %s\'s cutaway, %s' % (
            next(r['label'] for r in generated_records if r.get('copy') == d['wall']), p.name(d['building']).split('.')[-1],
            ', '.join('floor %d%s' % (k, ', CutdownFloor %d' % cut if cut else '') for k, cut in d['floors'])))
    # the pieces asked to hide with their floor though they collide with nothing (F-148): the map's own where they stand
    # (the spec's floorListings) and the copies that carry hidesWithFloor, put through the rule without its collision
    # test, in the buildings made and edited (`forced` on a candidate) and in the map's others (list_forced)
    listed_names = {e['name'] for e in st.floor_listings}
    gone = {h['export'] for h in hidden}
    # A ground-role shape stays off every floor list, including a forced listing in an unchanged building.
    land = {r['copy'] for r in generated_records if r['kind'] == 'shell' and r.get('role') == 'ground'}
    forced_pieces = [dict(actor=i, source=i, name=p.name(i).split('.')[-1], forced=True)
                     for i in (p.by_name.get(PL + n) for n in sorted(listed_names)) if i and i not in gone]
    forced_pieces += [dict(actor=copy, source=original, location=after[0], rotation=after[1], label=m['label'],
                           name=m['label'] if copy in own else 'copy of ' + p.name(original).split('.')[-1], forced=True,
                           **({'sizeBy': after[2]} if after[2] is not None else {}), **own.get(copy, {}))
                      for m, (original, copy, _, after, _) in zip(made, poses) if m.get('hidesWithFloor') and copy not in land]
    st.forced_listings = list_forced(g, p, forced_pieces, replaced)
    for d in st.forced_listings:
        print("    %s: hides with %s's %s" % (d['piece'], d['building'], ', '.join(
            'floor %d%s' % (k, ', CutdownFloor %d' % cut if cut else '') for k, cut in d['floors'])))
    # the buildings made from nothing: their volumes, and in each floor the pieces that stand in it after the edit
    building_actors, building_records, edit_records, edit_slots = [], [], [], set()
    if buildings or building_edits:
        import buildings as new_buildings
        level_index = p.by_name['TheWorld.PersistentLevel']
        candidates = [dict(actor=i, source=i, name=p.name(i).split('.')[-1],
                           **({'forced': True} if p.name(i).split('.')[-1] in listed_names else {}))
                      for i in level_actors(p)
                      if i > 0 and i not in gone and p.exports[i - 1]['outer'] == level_index
                      and not p.effective(i, 'bHidden', False)]
        candidates += [dict(actor=copy, source=original, location=after[0], rotation=after[1], label=m['label'],
                            name=m['label'] if copy in own else 'copy of ' + p.name(original).split('.')[-1],
                            **({'sizeBy': after[2]} if after[2] is not None else {}),
                            **own.get(copy, {}),
                            **({'forced': True} if m.get('hidesWithFloor') else {}))
                       for m, (original, copy, _, after, _) in zip(made, poses) if copy not in land]
        if buildings:
            building_actors, building_records = new_buildings.make(g, p, buildings, candidates)
        if building_edits:
            # a moved piece's copy stands in for it in the building's external mesh groups
            moved_copies = {original: copy for original, copy, *_ in poses if original in gone}
            edit_actors, edit_slots, edit_records = new_buildings.edit(g, p, building_edits, candidates, gone,
                                                                       moved_copies)
            building_actors += edit_actors
            if edit_slots:
                empty_slots(g, p, edit_slots)
    st.edit_slots = set(edit_slots)
    st.floor_caches, st.made_floors = floor_caches, made_floors
    st.building_actors, st.building_records, st.edit_records = building_actors, building_records, edit_records


def edits_in_place(st):
    """The map's own actors edited in place once every copy is made from them (BuildState `st`): the added and
    changed lights listed in the receivers they reach (native_lights.register), the clear (clear_level), the map's
    landings moved (native_spawns.apply), pieces' flags (flags_in_place), blasts (blasts_in_place) and props' states
    (prop_state.states_in_place) where they stand, a mission's pieces' tiles moved in their stream, and the ladders'
    top tiles first in the rebuild order, and before all but the light edits the map's landings no zone holds taken
    out (native_spawns.take_out). Fills the state's registration, cleared_record, landing_record, landing_out and
    landing_gone, flag_record, blast_record, state_record, stream_record and priority, and adds to its hide_volumes,
    firsts and ladders."""
    import native_lights
    p, g, bake, tiles, state, light_result = st.p, st.g, st.bake, st.tiles, st.light_state, st.light_result
    cleared, building_edits, landing_zones, stream_tiles = (st.cleared, st.building_edits, st.landing_zones,
                                                            st.stream_tiles)
    piece_flags, flag_ladders, piece_blasts = st.piece_flags, st.flag_ladders, st.piece_blasts
    hidden, hide_volumes, effect_moved = st.hidden, st.hide_volumes, st.effect_moved
    firsts, ladders = st.firsts, st.ladders
    flag_record = blast_record = None
    # the added and changed placed lights in the lightmaps of the map's own receivers they reach (baked builds only;
    # plan 4.3, step 4); the copies' are in their clones already
    registration = None
    if state and bake:
        registration = native_lights.register(g, p, state, native_lights.Registrar(p),
                                              exclude={h['export'] for h in hidden})
    if light_result and light_result['gone']:
        empty_slots(g, p, light_result['gone'])
    # the map's landings no zone holds taken out whole (native_spawns.take_out; KB-38, F-264), and the grounded
    # Skyrangers the Skyranger lane takes out (the Skyranger place plan, S10): before the clear, which keeps a landing's
    # actors, and the moves, which never move these
    import native_spawns
    taken = native_spawns.taken_out(landing_zones, st.skyranger)
    if taken:
        st.landing_out, st.landing_gone, out_volumes = native_spawns.take_out(g, p, taken, st.gone(),
                                                                             volumes=not st.pieces_cleared)
        hide_volumes = hide_volumes + out_volumes
        if st.landing_out:
            print("    the map's landings no zone holds taken out (%s): %d actors" % (
                ', '.join(st.landing_out['prefabs']), len(st.landing_out['taken'])))
    cleared_record = None
    if cleared:
        taken = st.gone()
        # the map's buildings the edit changes in place keep their volumes
        keep = {p.by_name[PL + n] for e in building_edits if not e.get('deleted')
                for n in [e['actor']] + [v for f in e.get('floors') or [] for v in f.get('volumes') or [] if v]
                if PL + n in p.by_name} | effect_moved      # a moved piece's effects stay with it
        # A glowing piece moves its generated light in place before a Pieces clear.
        # Likewise a placed light changed in place must survive a Lights clear.
        if light_result:
            keep.update(r['exports']['actor'] for r in light_result['records'] if r['op'] in ('area-move', 'change'))
        parts = {k: (v or {}).get('keepOutside') for k, v in (cleared.get('parts') or {}).items()}
        for name in cleared.get('keepVolumes') or []:
            actor = p.by_name.get(PL + name)
            if actor and p.cls(actor) in ('XComBuildingVolume', 'XComFloorVolume'):
                keep.add(actor)
        cleared_record, clear_volume = clear_level(g, p, taken, keep, parts, talk=cleared.get('talk'))
        st.cleared_record = cleared_record
        if clear_volume:
            hide_volumes = hide_volumes + [clear_volume]
    # All removals have happened, including clear_level's decals and effects (F-399).
    # Cut once, before share_skyranger adds the kept Skyranger to the remaining object lists.
    import kismet_cut
    st.kismet_record = kismet_cut.cut_removed(g, p)
    if st.kismet_record:
        print("    Kismet: %d references to removed actors emptied, %d events switched off" % (
            len(st.kismet_record['cut']), len(st.kismet_record['off'])))
    # the map's background sound: its level-loaded sound given another cue, none, or another volume
    import native_sounds
    st.sound_record = native_sounds.background(g, p, st.background_sound)
    # the map's atmosphere: its WorldInfo's height fog and post-process settings with the project's members over the
    # map's own (game-likeness plan, C5)
    import native_world
    st.atmosphere_record = native_world.apply(g, p, st.atmosphere)
    landing_record = None
    # the kept Skyranger moved to its place on its own (the Skyranger place plan, S6): the zone that holds landing 1 no
    # longer carries it
    own_move = native_spawns.skyranger_move(p, st.skyranger, st.gone())
    if landing_zones:
        landing_record, landing_volumes = native_spawns.apply(
            g, p, landing_zones, st.gone(), skip={a['path'] for m in own_move for a in m['actors']})
        hide_volumes = hide_volumes + landing_volumes
    if own_move:
        sky_record, sky_volumes = native_spawns.move_actors(g, p, own_move, st.gone())
        landing_record = (landing_record or []) + sky_record
        hide_volumes = hide_volumes + sky_volumes
        print("    the map's Skyranger moved to its place: %d actors" % len(own_move[0]['actors']))
    # on a map of several landings, the one Skyranger kept joins each group's list in place of that group's own (S7)
    if st.skyranger and st.skyranger.get('shown') and st.skyranger.get('keep'):
        shared = native_spawns.share_skyranger(g, p, st.skyranger['keep'], st.skyranger.get('takenOut') or ())
        st.skyranger_record = dict(moved=bool(own_move), groupLists=shared) if (own_move or shared) else None
        if shared:
            print("    the map's Skyranger joins the group lists %s" % ', '.join(shared))
    elif own_move:
        st.skyranger_record = dict(moved=True, groupLists=[])
    # the map's own landings tagged for an added EXALT kind's level to remove, a tag a landing which that level's copy
    # removes as it loads (the EXALT missions plan, D1; F-328; KB-72, F-383)
    if st.retag:
        import native_spawns
        st.retag_record = []
        tags = st.retag.get('tags') or {}
        for tag in sorted(set(tags.values())):
            done = native_spawns.retag(g, p, [a for a in st.retag['actors'] if tags.get(a) == tag], tag, st.gone())
            st.retag_record += [dict(r, tag=tag) for r in done]
            print("    the map's own landings tagged %s: %d actors" % (tag, len(done)))
        # and the map's other actors that level would remove (its terror dressing, its fog pods) kept as they stand,
        # tagged anew (F-343); the landings just tagged left to it
        if st.retag.get('cleanup'):
            import exalt_cleanup
            st.retag_record += exalt_cleanup.apply(st, st.retag['cleanup'])
        keep = st.retag.get('keep')
        if keep:
            kept = native_spawns.kept(g, p, keep['tags'], keep['tag'], set(keep.get('skip') or ()) | set(st.retag['actors']), st.gone())
            st.retag_record = st.retag_record + [dict(r, tag=keep['tag']) for r in kept]
            print("    the map's actors an EXALT level would remove kept, tagged %s: %d actors" % (keep['tag'], len(kept)))
            # and the actors the edit adds so tagged: a copy has its source's tag (a copied fog pod, F-373)
            added = native_spawns.kept_added(g, p, list(st.firsts) + list(st.actors) + list(st.effect_clones)
                                             + list(st.building_actors) + list((light_result or {}).get('actors') or ()),
                                             keep['tags'], keep['tag'])
            st.retag_record = st.retag_record + [dict(r, tag=keep['tag'], added=True) for r in added]
            if added:
                print("    the copies an EXALT level would remove kept, tagged %s: %d actors" % (keep['tag'], len(added)))
    # the map's own pieces whose flags change where they stand: after every copy is made from them and the clear
    # has run, so neither a copy nor a piece the clear takes out gets them
    if piece_flags:
        gone_now = st.gone()
        flag_record, flag_volumes, flag_firsts, flag_ladder_records = flags_in_place(
            g, p, piece_flags, flag_ladders, gone_now, tiles=tiles, volumes=not st.pieces_cleared)
        hide_volumes = hide_volumes + flag_volumes
        firsts += flag_firsts
        ladders += flag_ladder_records
    # the map's own fracturing pieces broken where they stand (E6): after every copy is made from them
    if piece_blasts:
        gone_now = st.gone()
        blast_record, blast_volumes = blasts_in_place(g, p, piece_blasts, gone_now, tiles=tiles, volumes=not st.pieces_cleared,
                                                     durability=st.piece_durability)
        hide_volumes = hide_volumes + blast_volumes
    # the map's own props built broken where they stand (the broken props plan, S21): after every copy is made from
    # them, so a copy of one is made whole unless it asks for its own state
    if st.piece_states:
        import prop_state
        st.state_record, state_volumes = prop_state.states_in_place(g, p, st.piece_states, st.gone(), tiles=tiles,
                                                                    volumes=not st.pieces_cleared)
        hide_volumes = hide_volumes + state_volumes
    # a mission's solid pieces moved in their stream (mission types plan, Part E; stream_copy.tile_boxes): the map's
    # baked tiles rebuilt where each stood, and seeded and rebuilt where it stands now, as a moved landing's are
    stream_record, stream_volumes = stream_tile_edits(g, p, stream_tiles)
    hide_volumes = hide_volumes + stream_volumes
    priority = ()
    if ladders and any(a > 0 and p.cls(a) == 'XComRebuildWorldDataVolume' for a in level_actors(p)):
        # A resized map (the blank map, a grown or cleared one: shell.py's ground volume) already has a rebuild
        # volume. It would queue the ladders' newly seeded tiles before their top volumes. Queue the top tiles
        # first, highest first when two climbs share a tile. A map of the game's as it is has none.
        priority = ladder_firsts(ladders, [])
        firsts = []
    elif ladders:
        # (on a map of the game's as it is, the top volumes go first in the level's list in the same order)
        firsts = ladder_firsts(ladders, firsts)
    st.registration, st.landing_record, st.stream_record = registration, landing_record, stream_record
    st.flag_record, st.blast_record, st.priority = flag_record, blast_record, priority
    st.hide_volumes, st.firsts, st.ladders = hide_volumes, firsts, ladders


def floors_and_cursors(st):
    """The building floors' effect lists against the final effects and floors (native_effects.floor_lists), and the
    made floors' and roofs' own cursor floors and the buildings' whose floors are the cursor's (made_cursors.py), after
    the copies, the buildings, the clear and the landings (BuildState `st`). Fills the state's floor_emitters,
    cursor_record and cursor_clones."""
    import native_effects
    p, g, building_edits, building_records = st.p, st.g, st.building_edits, st.building_records
    effect_record, lane_effects, generated_records = st.effect_record, st.lane_effects, st.generated_records
    # the building floors' effect lists, once, against the final effects and floors (plan Part D): after the copies'
    # cutaways, the buildings made and edited, the clear and the landings
    moved_now = {r['export']: r['location'] for r in lane_effects if r['how'] == 'moved'}
    moved_now.update({p.by_name[PL + r['effect']]: r['location'] for r in effect_record if r['how'] == 'moved'})
    new_now = {r['export']: r['location'] for r in lane_effects if r['how'] == 'copied'}
    new_now.update({r['copy']: r['location'] for r in effect_record if r['how'] == 'copied'})
    gone_effects = ({r['export'] for r in lane_effects if r['how'] == 'deleted'}
                    | {p.by_name[PL + r['effect']] for r in effect_record if r['how'] == 'deleted'})
    # and the emitters a clear took out (clear_level): a building that stays (its pieces not cleared, or edited in
    # place) lists them no longer (the clear-by-parts plan: a clear of the effects alone keeps every building)
    if st.cleared_record:
        gone_effects |= {p.by_name[PL + n] for n in st.cleared_record['taken']
                         if PL + n in p.by_name and p.cls(p.by_name[PL + n]) == 'Emitter'}
    floor_emitters = native_effects.floor_lists(g, p, moved_now, new_now, gone_effects, building_edits,
                                                building_records)
    # the made floors' and roofs' own cursor floors over their footprints (made_cursors.py; custom geometry plan M5b,
    # F-128): the map's cursor volumes they cross taken out and stood again round them, and floors breaking at
    # their tops over them (a slab turned off the quarter turns: in steps, made_cursors.build_slabs); and the floors
    # of the buildings whose floors are the cursor's over theirs (the building cursor floors plan)
    cursor_record, cursor_clones = None, []
    import made_cursors
    areas = made_cursors.build_areas(st.buildings)
    # (a made floor, or a made shape that is a deck, made_cursors.is_deck, alone is enough: build_slabs gives the
    # floors of both, and a deck with no made floor beside it brought none)
    made_slabs = made_cursors.build_slabs(p, generated_records, st.copies)
    if areas or made_slabs:
        cursor_record, cursor_clones = made_cursors.apply(g, p, made_slabs, areas)
        if cursor_record:
            print("    the made floors' and buildings' cursor floors: %d of the map's cursor volumes taken out (%s), %d made "
                  '(%d over the made slabs, %d the buildings\')' % (
                      len(cursor_record['hidden']), ', '.join(cursor_record['hidden']) or 'none', len(cursor_record['added']),
                      sum(a['over'] and 'building' not in a for a in cursor_record['added']),
                      sum('building' in a for a in cursor_record['added'])))
            for c in cursor_record['crossed']:
                print("    %s is over the map's %s cursor volume %s, left as it is" % (
                    c.get('slab') or c.get('building'), 'stair' if c['why'] == 'stair' else 'turned', c['volume']))
    st.floor_emitters, st.cursor_record, st.cursor_clones = floor_emitters, cursor_record, cursor_clones


def taken_out(p):
    """The exports directly under the persistent level that are not in its actor list: the actors the Build took out
    of the level (a deleted piece, building, floor volume, light or effect), and the few objects the game's maps
    keep there that are no actors (its Kismet's main sequence)."""
    level = p.by_name['TheWorld.PersistentLevel']
    listed = set(level_actors(p))
    return {i for i in range(1, len(p.exports) + 1) if p.exports[i - 1]['outer'] == level and i not in listed}


def rewrite_tiles(path, boxes, *, pieces_cleared=False, new_map=False, loaded=None):
    """The written map at `path` with its tile data rewritten once (written in place when anything changed):
    - the tiles near its changes (`boxes`: the grower's change_boxes) and round the floors of the pieces taken out of
      the level as the battle's rebuild will leave them (start_tiles.apply): the game places the terror civilians and
      the pods' other aliens from the stored tiles before that rebuild runs (F-157). On New maps and with pieces
      cleared, new floors get their links for Long War Rebalance's spawn checks too.
    - then no tile naming an actor the Build took out of the level (world_grid.forget): the game frees such an actor
      once the map has loaded, and a tile that still named it made saving the battle crash (F-156: a deleted
      building's floor volumes, deleted floor pieces, outside every rebuild volume).
    Returns (start_tiles.apply's record, world_grid.forget's counts), each {} when it changed nothing."""
    import os
    import package_grow
    import start_tiles
    import world_grid
    p = loaded.p if loaded is not None else lighting.Package(Path(path))
    if not any(p.cls(i) == 'XComWorldDataContainer' for i in range(1, len(p.exports) + 1)):
        return {}, {}
    index, blob = world_grid.container_of(p)
    model, start = start_tiles.apply(p, boxes, pieces_cleared=pieces_cleared, new_map=new_map, loaded=loaded)
    if model is None:
        model = loaded.model if loaded is not None else world_grid.decode(blob)
    bt.phase('tileCleanup')
    counts = world_grid.forget(model, taken_out(p))
    counts = {k: v for k, v in counts.items() if v}
    if not start and not counts:
        return {}, {}
    bt.phase('tileEncode', 'Encoding gameplay tiles')
    encoded = world_grid.encode(model)
    if encoded[:world_links.HEADER] != blob[:world_links.HEADER]:
        raise ValueError('the tile data was not written back with its header')
    g = package_grow.Grower(str(path))
    g.relocate(index, encoded)
    bt.phase('tileRewrite')
    tmp = Path(str(path) + '.tiles')
    g.write(str(tmp))
    del g, p
    os.replace(tmp, path)
    return start, counts


def ladder_parapets(st, dst):
    """The climbs of the invisible ladders and the sized ladder copies (the Build's `ladders` records of them) against
    a parapet at their top: the game's two lines (hidden_ladders.parapets) traced in the map written at `dst`, its
    every piece there (the project's walls and copies among them). Where either line meets one, the get-off
    drops a storey after it rises, so the loops count a storey more (hidden_ladders.loops, ladder_loops), but for
    an alien lift, whose ride has no get-off over a parapet (XGAction_ClimbLadder.ChooseAnims); where that
    changes the count written, it is set again in the map (hidden_ladders.set_loops), and the records the read-backs
    check (an invisible ladder's `loops`, a sized copy's `loopAnimations`) take it. Returns the record: one entry a
    climb, [] for none. A ladder copy that is not sized keeps its donor's count, and the map's own ladders theirs.
    Where only one line meets the parapet the count fits that way and the other way ends set a storey off, as the
    game's own such ladders do."""
    import hidden_ladders
    p = st.p
    invisible = {r['actor']: r for r in st.ladder_records if r.get('ends')}
    sized = {m['info']['actor']: m for m in st.made if m.get('sizeBy') and p.cls(p.by_name[PL + m['actor']]) == 'XComLadder'}
    climbs = [l for l in st.ladders if l['export'] in invisible or l['export'] in sized]
    if not climbs:
        return []
    found = hidden_ladders.parapets(dst, climbs)
    changes, record = {}, []
    for l in climbs:
        f = found[l['export']]
        climb = int(l['top'][2]) - int(l['foot'][2])
        # (the alien lift's ride has no get-off over a parapet: its three animations each way are its own)
        lift = (invisible[l['export']]['type'] == 'lift' if l['export'] in invisible
                else p.effective(p.by_name[PL + sized[l['export']]['actor']], 'eType', None) == 'eLadderType_AirLift')
        # either line: one count serves both ways, and the game's own ladders fit it best (the census: 372 of 389
        # climbing ladders and pipes, against 368 by the line going up; every line up that meets one, the line down
        # meets too)
        parapet = bool(f['up'] or f['down']) and not lift
        if l['export'] in invisible:
            r = invisible[l['export']]
            old, new = r['loops'], hidden_ladders.loops(r['height'], climb, parapet)
            r['loops'], r['parapet'] = new, f
        else:
            m = sized[l['export']]
            original = p.by_name[PL + m['actor']]
            donor = int(p.effective(original, 'LoopAnimations', 0) or 0)
            old = m['info'].get('loopAnimations', donor)
            want = ladder_loops(p, original, m['sizeBy'], climb, parapet)
            new = donor if want is None else want
            if new != old:
                m['info']['loopAnimations'] = new
        if new != old:
            changes[l['export']] = new
        # (a sized copy by its own label and its export, as two copies of one donor name the same actor)
        label = invisible[l['export']]['name'] if l['export'] in invisible else sized[l['export']].get('label')
        record.append(dict(ladder=l['actor'], export=l['export'], **({'copy': label} if label else {}),
                           up=f['up'], down=f['down'], floorZ=round(f['floorZ'], 3), loops=new,
                           **({'was': old} if new != old else {}), **({'lift': True} if lift else {}),
                           **({'disagree': True} if bool(f['up']) != bool(f['down']) and not lift else {})))
    hidden_ladders.set_loops(dst, changes)
    for rec in record:
        if rec.get('disagree'):
            print('ladder %s: the game\'s line at its top meets %s going up and %s going down: its loops count the '
                  'parapet, so the climb the other way ends set a storey off' % (rec['ladder'], rec['up'] or 'nothing',
                                                                                rec['down'] or 'nothing'))
    return record


def write_and_verify(st):
    """The variant map written and read back (BuildState `st`): every new actor in the level's list (add_to_level),
    the map written by the growing writer (<out>/<variant>.upk, or with bake the grown map in <out>/grown, its name
    table holding the variant cache's name), then what was written checked from a fresh read: the copies' vertex
    lightmaps, the light edits, the lanes and the floors' effect lists, the made cursors, the flags; the ladders'
    rebuild order read from it. Fills the state's level, dst, report and q, and the ladders' records read back."""
    import live_lights
    import native_effects
    import native_flares
    import native_lights
    import native_sounds
    import native_spawns
    p, g, src, out, variant, bake, cache = st.p, st.g, st.src, st.out, st.variant, st.bake, st.cache
    firsts, actors, hide_volumes, priority, made = st.firsts, st.actors, st.hide_volumes, st.priority, st.made
    building_actors, effect_clones, cursor_clones = st.building_actors, st.effect_clones, st.cursor_clones
    state, light_result, cursor_record = st.light_state, st.light_result, st.cursor_record
    floor_emitters, lane_effects, lane_sounds = st.floor_emitters, st.lane_effects, st.lane_sounds
    lane_flares, lane_spawns = st.lane_flares, st.lane_spawns
    flag_copies, flag_record, ladders = st.flag_copies, st.flag_record, st.ladders
    level = add_to_level(g, p, firsts + actors + hide_volumes + building_actors + effect_clones + cursor_clones
                         + (light_result['actors'] if light_result else []), before_rebuild=priority)
    dst = out / ('grown' if bake else '') / (src.name if bake else f'{variant}.upk')
    dst.parent.mkdir(parents=True, exist_ok=True)
    if bake:
        # the variant texture cache's name in the table (the Build's <Map>_Lighting), so the relight's fixture,
        # reading the grown map afresh, can write it into the textures it redirects (lightmap_writer.cache_fname)
        g.name(lightmap_writer.cache_table_name(cache))
    live_receivers = live_lights.bind(st)
    report = g.write(str(dst))
    # the diagonal cover tiles next to a change, left out of the rebuild: written now, against the built map
    # (diagonal_keep.py; findings register F-149)
    loaded = None
    if getattr(g, 'diagonal_writes', None) or getattr(g, 'diagonal_whole', None) or \
            getattr(g, 'diagonal_candidates', None) or g.diagonal_edit:
        import diagonal_keep
        bt.phase('diagonal', 'Checking diagonal cover')
        st.diagonal, loaded = diagonal_keep.write(
            dst, getattr(g, 'diagonal_writes', set()), getattr(g, 'diagonal_whole', set()),
            getattr(g, 'diagonal_candidates', set()), g.diagonal_edit,
            pieces_cleared=st.pieces_cleared, for_rebuild=True)
    # the tile data rewritten once: the tiles near the changes as the battle's rebuild will leave them (the game
    # places the terror civilians and the pods' other aliens from the stored tiles before it runs that rebuild,
    # F-157), and no tile naming an actor taken out of the level (the game frees those, and saving crashed, F-156)
    bt.phase('tileRead', 'Reading gameplay tiles')
    st.start_tiles, st.forgot = rewrite_tiles(dst, getattr(g, 'change_boxes', []),
                                              pieces_cleared=st.pieces_cleared, new_map=st.new_map, loaded=loaded)
    del loaded
    if st.pieces_cleared and st.start_tiles:
        import rebuild_ground
        saved = rebuild_ground.trim(dst, rebuild_ground.ground_plates(made),
                                    {l['topVolume']['export'] for l in ladders})
        if saved:
            st.start_tiles['rebuild'] = saved
            print('Startup rebuild: %s tiles instead of %s. Kept the stored data for %s tiles inside solid ground.'
                  % (saved['after'], saved['before'], saved['skipped']))
    # the climbs over a parapet: the game's line at each top looked for in the written map, and an invisible ladder's
    # or a sized copy's loops set again where it changes them (ladder_parapets)
    bt.phase('ladders', 'Checking ladder exits')
    st.parapets = ladder_parapets(st, dst)
    if st.tiles:
        import ladder_rebuild
        st.original_ladders = ladder_rebuild.protect(p, dst, ladders)
    if st.start_tiles:
        print('tiles: %s near the changes written as the battle\'s rebuild will leave them (%s)'
              % (st.start_tiles['written'], ', '.join('%s %s' % (k, v) for k, v in st.start_tiles.items()
                                                      if k not in ('written', 'rebuild'))))
    if st.forgot:
        print('tiles: %s' % ', '.join('%s %d' % (k, v) for k, v in st.forgot.items()) + ' named actors taken out of '
              'the level: cleared (a link or interact point dropped)')
    bt.phase('verification', 'Verifying the map')
    q = lighting.Package(dst)
    live_lights.verify(q, live_receivers)
    if st.switches:
        import break_links
        break_links.verify(q, st.switches)
    if st.original_ladders:
        level['actorsAfter'] = len(level_actors(q))
    for m in made:
        check_vertex_lightmaps(q, m['info']['mapping'])
    check_sizes(q, made)
    if st.retag and st.retag.get('cleanup'):
        import exalt_cleanup
        exalt_cleanup.verify(q, st.retag_record)
    if st.ladder_records:
        import hidden_ladders
        hidden_ladders.read_back(q, st.ladder_records)
    if state:
        native_lights.verify(q, state, light_result)
    # the time of day read back: the sun or moon's and the sky light's values, their GUIDs and the shadow map of the
    # level kept
    if st.sun_record:
        native_lights.verify_sun(q, p, st.sun_record, st.sun)
    # the effects' and sounds' lanes and the floors' effect lists read back
    if lane_effects or lane_sounds or lane_flares or floor_emitters or lane_spawns:
        from package import Package as Reader
        r = Reader(dst)
        native_effects.verify(r, lane_effects, floor_emitters)
        native_sounds.verify(r, lane_sounds)
        native_flares.verify(r, lane_flares)
        native_spawns.verify(r, lane_spawns, p)
    if st.sound_record:
        from package import Package as Reader
        native_sounds.verify_background(Reader(dst), st.sound_record)
    if st.atmosphere_record:
        import native_world
        from package import Package as Reader
        native_world.read_back(Reader(dst), st.atmosphere_record, st.atmosphere)
    # the landings no zone holds read back: none of their actors on the level's list
    if st.landing_out:
        native_spawns.verify_taken(q, st.landing_out)
    # Check the written level independently, even when the cut found nothing.
    import kismet_cut
    kismet_cut.verify_removed(p, q, st.kismet_record)
    # the made floors' cursor volumes read back
    if cursor_record and cursor_record['added']:
        import made_cursors
        from package import Package as Reader
        made_cursors.verify(Reader(dst), cursor_record)
    # the flags read back with a fresh reader: an edit not in the map is an error, never a success
    for rec in flag_copies + (flag_record['pieces'] if flag_record else []):
        verify_roles(q, rec)
    if st.durability_record:
        import native_durability
        native_durability.verify(q, st.durability_record, st.gone())
    # the props built broken read back the same way (prop_state.check)
    if st.state_copies or st.state_record:
        import prop_state
        for rec in st.state_copies + ((st.state_record or {}).get('pieces') or []):
            prop_state.check(q, rec, live_receivers.get(rec['component'], ()))
    # no van's building still in the level lists a piece taken out of it (S22)
    if st.hidden:
        verify_van_lists(q, {h['name'] for h in st.hidden}, st.van_edited)
    ladders = ladder_order(q, [dict(l, copy=q.name(l['export']).split('.')[-1]) for l in ladders]) if ladders else []
    st.level, st.dst, st.report, st.q, st.ladders = level, dst, report, q, ladders


def build(st):
    """The Build `st` (BuildState), made by its caller with its inputs: the fields named here (src, out, variant,
    copies, bake...), which build reads once, and the state build fills as it goes.

    The map `src` with `copies` made as new actors: <out>/<variant>.upk, or with `bake` the grown map in
    <out>/grown and the relit variant (relight.py), and the fixture manifest <out>/<variant>.fixture.json, with a
    `nativeCopies` section. A copy is a dict of actor (as XComLevelActor_37), location, and rotation [pitch, yaw, roll]
    or yaw alone (the original's pitch and roll); with neither, the original's rotation. `edit_spec`, with `bake`: an
    editor patch spec whose exact hides (and posed copies) relight models too (relight.py --edit-spec), for an edit
    whose hidden pieces stay in a patch. `sun_turned`, with `bake`: the map's sun points another way than it was baked
    for: the pieces wholly in its old shadow that the new one reaches get shadow maps of their own in the written map
    (sun_bake.own_shadow_maps, the manifest's `sunShadowMaps`), and the relight traces its shadows again for the whole
    map (relight.py --sun-turned). A copy's `breakGroup`
    (a number) and `break_originals` ({name, group}: the map's own pieces left in place) link the editor's groups that break together (link_children). `hides` ({name,
    box}) are taken out of the map (hide_pieces), after the copies are made (a moved piece is the source of its copy)
    and before the relight, which leaves them out of the scene after the edit (--remove-caster).

    Copies with the same `assembly` (the compiler's assemblies: a car's parts, a door's leaf and frame) are one copy of
    it: cloned together, so their references to each other point at each other's clones (clone_assembly), with one
    rebuild volume over them all (assembly_box), its tiles recorded on the first. `assemblies` (the compiler's moves:
    id, family, members, turns, translation) go into the manifest.

    `lights` is the native edit's light edits (editor lights plan, 9.5; native_lights.py): resolved against the
    pristine map once, made in the map before the copies (a light gets no tiles), and recorded in the manifest's
    `lights` section. With `bake`, the copies' extra lights come from the lights after the edit, each added or changed
    placed light that emits is listed in the texture lightmaps of the receivers it reaches at their final poses (the
    copies' too), and the relight gets the resolved before and after lights (relight.py --light-edits,
    <out>/<variant>.light-edits.json). Without, every receiver's lightmap list stays as it is.

    `covers` are the editor's cover blocks (the compiler's: name, kind, location, rotation, size, heights, box):
    invisible pieces that give cover, a hidden level actor and a box mesh made from a recipe (cover_blocks.py), each
    in its tiles as a copy is. The manifest's `coverBlocks` lists them.

    `hidden_ladders` are the editor's invisible ladders (the compiler's: name, type, location, rotation, height,
    climb, ends): a climb with no ladder to see, a hidden XComLadder with its collision off on a box mesh of its
    height, made from a recipe (hidden_ladders.py), its foot tile queued and its top tile rebuilt first as a ladder
    copy's (its climb in the manifest's `ladders`, checked by ladder_order). Each is read back (type, loops, height);
    the manifest's `hiddenLadders` lists them.

    `buildings` are buildings made from nothing (buildings.py: id, name, kind, floors of boxes): a building volume
    and floor volumes cloned from the map's, each floor listing the pieces that stand in it after the edit (the map's
    own that are not hidden, and the copies), by the game editor's own rule. The manifest's `buildings` lists them.
    `building_edits` are the map's own buildings changed or deleted (the compiler's buildingEdits; buildings.edit),
    edited in place after the copies and hides: the manifest's `buildingEdits` lists what each kept, moved, made and
    took out.

    A copy with `staged` is a piece of another map, staged in `src` by transplant.py (its `actor` the staged actor,
    which no level lists). Without `bake` it keeps its home map's lighting. With `bake` it is lit from nothing: its
    lightmaps list this map's lights alone, its shadow maps name this map's dominant light, and the relight gives
    it the light of where it stands (relight.py --foreign-copy), with the staged actor left out of both scenes.

    `cleared` (the compiler's: {grid?, parts: {part: {keepOutside?: box}}}) names the parts of the map the project
    cleared (the clear-by-parts plan, section 4): clear_level takes out of each what the editor never showed, after
    the hides and the building edits; with the pieces, the hides get no rebuild volume of their own and it puts one
    over the grid. The manifest's `cleared` section names the parts and counts what it took by class.

    `carried_effects` (the compiler's `carriedEffects`, {piece: [effect]}: export 23's carriedBy) are the effects
    that follow their piece's move, copy or delete (native_effects.py).

    `effects` and `sounds` (the compiler's lanes: {moves, deletes, copies}; the effects and sounds plan, stage FX3) are
    the effects and ambient sounds the project moves in place, takes out of the level's list or copies
    (native_effects.apply, native_sounds.apply); after every other writer, native_effects.floor_lists lists the moved
    and new effects (the lanes' and the carried ones) in the building floors whose boxes hold them and takes the moved
    and deleted ones out of the lists that named them. A directly moved effect stays on a cleared map. The manifest's
    `effects`, `sounds` and `floorEmitters` sections say what was done, read back (native_effects.verify).

    `flares` is the same lane for the lens flares (LensFlareSource actors; stage FX6b, native_flares.apply): a move in
    place, a delete off the level's list, a copy cloned with its LensFlareComponent, the flare template shared. A
    flare is in no floor's list; a clear of the effects takes the map's flares out (CLEAR_PARTS) but for one the
    project moves itself, and a copy is made after the clear. The manifest's `flares` section says what was done, read back.

    `spawns` (the compiler's lane: {moves, values}; the editor spawns plan, SP6) moves the base map's pods, Meld points
    and drop-in points in place and sets their values (native_spawns.apply_lane); the manifest's `spawns` section
    says what was done, read back (native_spawns.verify).

    `background_sound` (the compiler's `backgroundSound`: {op, cue, volume?}) gives the map's level-loaded sound another
    cue, none or another volume (native_sounds.background), read back (native_sounds.verify_background); the manifest's
    `backgroundSound` says what was written.

    `atmosphere` (the compiler's: {fog?, postProcess?}, each {member: value}) puts the project's members of the map's
    height fog and post-process settings over those the map saves, on its WorldInfo (native_world.apply), read back
    (native_world.read_back); the manifest's `atmosphere` says what was written and what was added.

    `sun` (the compiler's: {actor, component, rotation, color, brightness, directionChanged, sky}) is the project's
    time of day: the map's sun or moon given the rotation (where the direction changed), colour and brightness, and its
    sky light the sky's colours and brightnesses, in place, the lights keeping their names and GUIDs
    (native_lights.apply_sun), read back (native_lights.verify_sun); the manifest's `sun` says what was written. The
    dominant light's shadow map of the level and the map's shadow maps stay the old light's (a relight makes no new
    ones).

    `landing_zones` (the compiler's: {zones, own, ownLandings}) moves the map's own landings to the zones that are also
    theirs (native_spawns.py), in place; the manifest's `landings` section lists what moved.

    Pieces' flags (piece flags plan): a copy's `flags` ({role: bool}) are written on its clone once it is made
    (set_roles; a copy of low scenery whose Floor is off is not made walkable), and `piece_flags` (the compiler's
    `pieceFlags`: the map's own pieces whose flags change where they stand) on the map's actors after every copy is
    made and the clear has run (flags_in_place), their tiles worked out again, with `flag_ladders`' top tiles first.
    Each is read back from the written map. The manifest's `pieceFlags` section lists what was asked, written and
    read back.

    Broken pieces (custom geometry editing plan, E6): a copy's `blasts` (a moved piece of the map's) are written on its
    clone, and `piece_blasts` (the compiler's `pieceBlasts`: the map's own fracturing pieces broken where they stand) on
    the map's components after every copy is made (blasts_in_place), their tiles worked out again: the fragments each
    blast reaches saved painted out with any existing visible holes. A piece the game keeps whole (most roofs and floors)
    draws a copy of its mesh with those fragments cut away and stays whole in battle, unless its `breaksFurther` asks
    it to break further (break_component). The manifest's `pieceBlasts` section lists them.

    A copy's `durability` and an original's `piece_durability` entry set the health or make the piece indestructible.
    native_durability writes the actor's own toughness or empties the damage columns of a fracturing piece that holds.
    The manifest's `pieceDurability` section lists both and their readback.

    Props built broken (the broken props plan, S21): a copy's `state` is written on its clone, and `piece_states` (the
    compiler's `pieceStates`: the map's own props built damaged or destroyed where they stand) on the map's pieces after
    every copy is made (prop_state.py): the state's mesh with its swap record's light, or its materials, collision off
    where its swap says, its events emptied, its tiles worked out again. The manifest's `pieceStates` section lists
    them; a baked build's relight lights a copy so built from nothing and swaps a piece's old shadow for its new one's."""
    import cover_blocks
    import native_lights
    st.src, st.out = Path(st.src), Path(st.out)
    st.out.mkdir(parents=True, exist_ok=True)
    if st.bake and not st.cache:
        raise ValueError('a baked copy needs a variant texture cache name (--cache)')
    if st.bake:
        lightmap_writer.cache_fname(st.cache)     # a cache name that can be a file and an FName, before any work
    p = lighting.Package(st.src)
    g = package_grow.Grower(str(st.src))
    # the project's diagonal cover marks, as tiles: every rebuild volume keeps off its marks, and the writer writes them
    # and the tiles it takes diagonal cover from (diagonal_keep.write)
    g.diagonal_edit = diagonal_edit(p, st.diagonal_cover)
    # (a project whose page worked out the marks its pieces carry, pageCarries: the Build carries none of its own)
    g.diagonal_carries = not (st.diagonal_cover or {}).get('pageCarries')
    # the light edits: resolved against the pristine map, then made in the map (plan 4.3, steps 1 and 2)
    import break_links
    st.lights = break_links.live_copies(p, st)
    st.light_state = None if native_lights.is_empty(st.lights) else native_lights.prepare(p, st.lights)
    st.light_result = native_lights.apply(g, p, st.light_state) if st.light_state else None
    # what the edit takes out, added to as each step takes something (BuildState.gone)
    st.p = p
    st.lights_gone = set((st.light_result or {}).get('gone') or ())
    st.g = g
    # the project's time of day: the map's sun or moon and sky light set in place (sun_in_place)
    sun_in_place(st)
    # the copies (clone_copies)
    bt.phase('copies', 'Copying map pieces')
    clone_copies(st)
    # the cover blocks: hidden level actors on box meshes, made from a recipe (cover_blocks.py), each in its tiles
    cover_actors, st.cover_records = cover_blocks.add_blocks(g, p, st.covers) if st.covers else ([], [])
    st.actors += cover_actors
    # the invisible ladders: hidden ladder actors on box meshes, made from a recipe (hidden_ladders.py), each with its
    # foot tile queued and its top tile's volume first, as a ladder copy's
    if st.hidden_ladders:
        import hidden_ladders
        ladder_actors, ladder_firsts, ladder_climbs, st.ladder_records = hidden_ladders.add_ladders(
            g, p, st.hidden_ladders, tiles=st.tiles)
        st.actors += ladder_actors
        st.firsts += ladder_firsts
        st.ladders += ladder_climbs
    # the fracturing copies and the walls made from numbers (fracturing_copies)
    bt.phase('shapes', 'Building shapes and collision')
    fracturing_copies(st)
    bt.phase('edits', 'Applying map edits')
    st.walled = {m['wallGroup'] for m in st.made if m.get('wallGroup')}
    st.groups, st.children = link_children(
        g, p, st.made, st.break_originals,
        [(c['breakGroup'], c['actor']) for c in st.cover_records if c.get('breakGroup')], walled=st.walled)
    st.hidden, st.hide_volumes = hide_pieces(g, p, st.hides, volumes=not st.pieces_cleared) if st.hides else ([], [])
    # the effects the moved, copied and deleted pieces carry (native_effects.py: a Skyranger's lights go with it)
    import native_effects
    st.effect_clones, effect_gone, st.effect_record = native_effects.carry(
        g, p, [(original, m.get('label'), before, after)
               for m, (original, _, before, after, _) in zip(st.made, st.poses) if m.get('staged') is not True],
        {h['export'] for h in st.hidden}, st.carried_effects, break_links.explicit_effects(st))
    # the effects and sounds the project edits itself (the effects and sounds plan, Part D): moved in place, deleted
    # from the level's list, copied with what they own
    import native_sounds
    lane_clones, lane_gone, st.lane_effects = native_effects.apply(g, p, st.effects)
    sound_clones, sound_gone, st.lane_sounds = native_sounds.apply(g, p, st.sounds)
    import native_flares
    flare_clones, flare_gone, st.lane_flares = native_flares.apply(g, p, st.flares)
    # the base map's spawn points the project moves or gives values (the editor spawns plan, SP6)
    import native_spawns
    spawn_clones, spawn_gone, st.lane_spawns = native_spawns.apply_lane(g, p, st.spawns)
    effect_gone = set(effect_gone) | lane_gone | sound_gone | flare_gone | spawn_gone
    st.effect_clones = list(st.effect_clones) + lane_clones + sound_clones + flare_clones + spawn_clones
    st.effects_gone = effect_gone
    if effect_gone:
        empty_slots(g, p, effect_gone)
    st.effect_moved = ({p.by_name[PL + r['effect']] for r in st.effect_record if r['how'] == 'moved'}
                       | {r['export'] for r in st.lane_effects + st.lane_flares + st.lane_sounds
                          if r['how'] == 'moved'})
    # a moved or deleted van's building and floor volumes go with it
    edited = {p.by_name[PL + e['actor']] for e in st.building_edits if PL + e['actor'] in p.by_name}
    st.hidden_buildings = hide_van_buildings(g, p, {h['export'] for h in st.hidden}, edited) if st.hidden else []
    # a van whose cab stands keeps its building, which lets go of the parts deleted or moved off it (S22)
    st.van_tidied = tidy_van_buildings(g, p, {h['export'] for h in st.hidden}, edited) if st.hidden else []
    st.van_edited = {p.name(i).split('.')[-1] for i in edited}
    # the walls' columns (wall_columns)
    wall_columns(st)
    # the building floors: the copies', the made walls', the buildings made and edited (edit_buildings)
    edit_buildings(st)
    # the map's own actors edited in place: lights registered, the clear, landings, flags, blasts (edits_in_place)
    edits_in_place(st)
    # All target actors now have their final export, including carried effects and live lights.
    break_links.apply(st)
    # the building floors' effect lists and the made slabs' cursor floors (floors_and_cursors)
    bt.phase('cursors', 'Fitting floor volumes')
    floors_and_cursors(st)
    # the map written and read back (write_and_verify)
    bt.phase('initialWrite', 'Writing the map')
    write_and_verify(st)
    # what the record is made from (manifest_parts, relight_command)
    bt.phase('records', 'Preparing map records')
    sections, common, lights_record = manifest_parts(st, st.q, st.bake)
    tool = common['tool']
    if not st.bake:
        files = {str(st.dst): lightmap_writer.sha256(st.dst.read_bytes())}
        manifest = dict(source=str(st.src), sourceSha256=lighting.digest(st.src), variant=st.variant, cache=None,
                        outputs=files, nativeCopies=dict(common, copies=sections), tool=tool)
    else:
        # the readers find the original's texture caches through tfc-folder.txt beside the grown map (nothing copied)
        lighting.link_caches(st.dst.parent, st.src.parent)
        if st.sun_turned:
            # the pieces wholly in the old sun's shadow that the new one reaches: shadow maps of their own (F-198)
            import sun_bake
            st.sun_maps = sun_bake.own_shadow_maps(st.dst)
        cmd = relight_command(st, st.dst, st.out, st.variant, st.cache, st.receivers_near, st.edit_spec, st.jobs,
                              st.piece_cache, st.base)
        import relight
        if not relight.edit_given(relight.arguments().parse_args([str(c) for c in cmd[4:]])):
            # nothing the relight models (KB-2: a clear of the lights that took no baked light, a landing moved with
            # no piece that has a mesh): it would refuse, so it is not started, and the map keeps its own lighting
            why = 'the edit changes nothing the relight models: the map keeps its own lighting'
            print(why, flush=True)
            relight.nothing_to_relight(st.dst, st.out, st.variant, why)
        else:
            print(' '.join(cmd) + '  (its per-piece arguments in the file it names)', flush=True)
            too_long = procs.command_too_long(cmd)
            if too_long:
                raise ValueError('the relight can\'t be started: %s' % too_long)
            with bt.measure('relightProcess'):
                subprocess.run(cmd, check=True)
        bt.phase('fixture', 'Recording the finished map')
        manifest = json.loads((st.out / f'{st.variant}.fixture.json').read_text(encoding='utf-8'))
        manifest['nativeCopies'] = dict(common, copies=sections, grown=str(st.dst),
                                        editSpec=str(st.edit_spec) if st.edit_spec else None,
                                        **({'sunShadowMaps': st.sun_maps} if st.sun_maps else {}))
    if lights_record:
        manifest['lights'] = lights_record
    (st.out / f'{st.variant}.fixture.json').write_text(json.dumps(manifest, indent=1) + '\n', encoding='utf-8',
                                                       newline='\n')
    bt.phase('summary')
    return manifest


def copy_record(c):
    """A copy as build reads it, from a copy of the native edit (or one main makes from the command line): the record
    whole, as the compiler (and transplant.py) wrote it, since build reads its fields (a made wall's wallGroup among
    them: review finding 36, a copy's field dropped on the way); only the pose and the group are read as numbers."""
    out = dict(c, location=[float(v) for v in c['location']],
               rotation=[int(v) for v in c['rotation']] if c.get('rotation') is not None else None,
               breakGroup=int(c.get('breakGroup') or 0))
    if c.get('sizeBy') is not None:
        # (a copy sized or mirrored, section 19: three numbers, none zero; 1 each way builds as the donor stands)
        size = [float(v) for v in c['sizeBy']]
        if len(size) != 3 or 0.0 in size:
            raise ValueError('%s: sizeBy must be three numbers, none of them zero (%r)' % (c.get('label') or c['actor'],
                                                                                       c['sizeBy']))
        out['sizeBy'] = None if size == [1.0, 1.0, 1.0] else size
    return out


def edit_state(src, out, variant, doc, **options):
    """The Build (BuildState) of the native edit `doc` on the map `src`, into `out` as `variant`: `doc` as the Build
    writes it (native-edit.json: compiler.native_split's dict of lanes), or a list of copies alone; `options` are the
    state's other inputs (bake, cache, receivers_near, jobs, tiles, edit_spec, piece_cache, base). Each lane goes to
    its field as it is, and each copy through copy_record."""
    if not isinstance(doc, dict):
        doc = {'copies': doc}
    copies = [copy_record(c) for c in doc.get('copies') or []]
    return BuildState(
        src, out, variant, copies, break_originals=doc.get('breakOriginals') or [], hides=doc.get('hides') or [],
        break_effects=doc.get('breakEffects') or [], effect_copy_groups=doc.get('effectCopyGroups') or [],
        assemblies=doc.get('assemblies') or [], lights=doc.get('lights'), covers=doc.get('covers') or [],
        hidden_ladders=doc.get('hiddenLadders') or [], buildings=doc.get('buildings') or [],
        building_edits=doc.get('buildingEdits') or [], cleared=doc.get('cleared'), landing_zones=doc.get('landingZones'),
        skyranger=doc.get('skyranger'), retag=doc.get('retag'), carried_effects=doc.get('carriedEffects'),
        effects=doc.get('effects'), sounds=doc.get('sounds'), flares=doc.get('flares'), spawns=doc.get('spawns'),
        background_sound=doc.get('backgroundSound'), stream_tiles=doc.get('streamTiles') or [],
        piece_flags=doc.get('pieceFlags') or [], flag_ladders=doc.get('pieceFlagLadders') or [],
        piece_blasts=doc.get('pieceBlasts') or [], piece_states=doc.get('pieceStates') or [],
        piece_durability=doc.get('pieceDurability') or [], diagonal_cover=doc.get('diagonalCover'),
        kismet_cuts=doc.get('kismetCuts') or [], atmosphere=doc.get('atmosphere'), sun=doc.get('sun'),
        floor_listings=doc.get('floorListings') or [], starter_actors=tuple((doc.get('starterGround') or {}).get('actors') or []),
        **options)


def main():
    a = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    a.add_argument('src', type=Path)
    a.add_argument('out', type=Path)
    a.add_argument('variant')
    a.add_argument('--copy', action='append', nargs='+', default=[], metavar='ACTOR X Y Z [YAW]',
                   help='a piece to copy and where (yaw in rotator units, 65536 a turn; default the original\'s); '
                        'repeat for more copies')
    a.add_argument('--actor', help='one piece to copy, as XComLevelActor_37 (with --at and --yaw)')
    a.add_argument('--at', nargs=3, type=float, metavar=('X', 'Y', 'Z'))
    a.add_argument('--yaw', type=int, help='rotator units (65536 a turn); default: the original\'s')
    a.add_argument('--copies', type=Path, metavar='FILE',
                   help='a JSON list of copies, each {"actor", "location": [x, y, z], "rotation": [pitch, yaw, roll], '
                        '"breakGroup": n}, or {"copies": [...], "breakOriginals": [{"name", "group"}], '
                        '"breakEffects": [{"parent", "kind", "target"}], "hides": '
                        '[{"name", "box"}], "lights": {"deletes", "changes", "adds", "area"}, "covers": [{"name", '
                        '"kind", "location", "rotation", "size", "heights", "box"}], "buildings": [{"id", "name", "kind", "floors": '
                        '[{"boxes"}]}], "pieceFlags": [{"name", "flags"}], "pieceFlagLadders": [{"actor", "foot", '
                        '"top"}], "pieceDurability": [{"name", "durability"}]}. A copy can have "flags" {role: bool} '
                        'and "durability" (positive integer HP or "indestructible", omitted for the original setting).')
    a.add_argument('--no-tiles', action='store_true', help='leave the copies out of the tiles (no seeds or rebuild)')
    a.add_argument('--bake', action='store_true', help='give the copies their own lighting (relight.py --native-copy)')
    a.add_argument('--cache', help='with --bake: the variant texture cache\'s name (the Build\'s <Map>_Lighting; added to '
                                   'the grown map\'s name table), or <Name>_<n> with <Name> in the map\'s')
    a.add_argument('--receivers-near', type=float, default=600.0,
                   help='with --bake: relight the receivers within this many units of a copy (default %(default)s)')
    a.add_argument('--jobs', type=int, help='with --bake: relight worker processes')
    a.add_argument('--edit-spec', type=Path,
                   help='with --bake: an editor patch spec whose hides the relight models too (relight.py --edit-spec)')
    a.add_argument('--piece-cache', type=Path, metavar='DIR',
                   help="with --bake: keep the relit pieces in DIR for the project's next build (relight.py "
                        '--piece-cache; needs --base)')
    a.add_argument('--base', metavar='SHA', help='with --piece-cache: the SHA-256 of the map before any of the edit')
    a.add_argument('--assets', type=Path, metavar='DIR',
                   help="the build's captured assets (tools/viewer/asset_pins.py: a folder with pins.json), which its "
                        'placed models are made from')
    a.add_argument('--asset-cache', type=Path, metavar='DIR',
                   help="with --assets: the viewer cache, where a model's geometry and its textures' mips are kept")
    a.add_argument('--sun-turned', action='store_true',
                   help="with --bake: the map's sun points another way than it was baked for: the relight traces its "
                        'shadows again for the whole map (relight.py --sun-turned)')
    a.add_argument('--preview-environment', nargs=4, help=argparse.SUPPRESS)
    a.add_argument('--paint-256', action='store_true', help='Limit baked ground pages to 256 pixels per side.')
    a.add_argument('--paint-game', type=Path, help='Read ground brush pictures from this install.')
    a.add_argument('--paint-cache', type=Path, help='Material index for ground brush pictures.')
    a.add_argument('--paint-imported', type=Path, help='Imported maps holding ground brush pictures.')
    a.add_argument('--new-map', action='store_true',
                   help='the base is a generated New map: connect replacement floors before the spawn check')
    args = a.parse_args()
    doc = json.loads(args.copies.read_text(encoding='utf-8')) if args.copies else []
    st = edit_state(args.src, args.out, args.variant, doc, bake=args.bake, cache=args.cache,
                    receivers_near=args.receivers_near, jobs=args.jobs, tiles=not args.no_tiles,
                    edit_spec=args.edit_spec, piece_cache=args.piece_cache, base=args.base,
                    sun_turned=args.sun_turned, assets=args.assets, asset_cache=args.asset_cache,
                    paint256=args.paint_256, paint_inputs=dict(game=args.paint_game, cache=args.paint_cache, imported=args.paint_imported),
                    preview_environment=args.preview_environment, new_map=args.new_map)
    for item in args.copy:
        if len(item) not in (4, 5):
            a.error(f'--copy takes ACTOR X Y Z [YAW], not {item}')
        st.copies.append(copy_record(dict(actor=item[0], location=item[1:4],
                                          yaw=int(item[4]) if len(item) == 5 else None)))
    if args.actor:
        if not args.at:
            a.error('--actor needs --at')
        st.copies.append(copy_record(dict(actor=args.actor, location=args.at, yaw=args.yaw)))
    import native_lights
    if not st.has_edit():
        a.error('give --copy, --copies (or --actor with --at)')
    if args.edit_spec and not args.bake:
        a.error('--edit-spec needs --bake')
    if args.sun_turned and not args.bake:
        a.error('--sun-turned needs --bake')
    # (this process ends with its map: a large map's made shapes all keep their faces between the copies' boxes
    # and their meshes, clone_copies' and frac_walls.add_walls')
    import made_shell
    made_shell.MADE_KEPT = made_shell.BUILD_KEPT
    m = build(st)
    # one line per copy; the whole record is the manifest's nativeCopies section
    volume_label = ('volume before ground refit' if (m['nativeCopies'].get('startTiles') or {}).get('rebuild')
                    else 'rebuild volume')
    for c in m['nativeCopies']['copies']:
        t = c['tiles']
        print(f"{c['actor']} -> {c['copy'].split('.')[-1]} at {[round(v, 1) for v in c['location']]} {c['rotation']}: "
              f"{len(c['exports'])} exports, {len(c['textures'])} lighting textures"
              + (f", tiles {t['tiles']} ({t['seeded']} seeded, {t['alreadyMarked']} already marked), {volume_label} "
                 f"{t['volume']['export']}{diagonal_words(t['volume'])}" if t
                 else ', tiles with its assembly' if c.get('assembly') else ', no tiles')
              + (f" (a {c['family']}, {c['assembly']})" if c.get('assembly') else '')
              + (f"; its {c['columns']['columns']} columns moved with it, {c['columns']['dropped']} entries of other "
                 f"pieces dropped" + (f", {c['columns']['carried']} now naming the copies made with it"
                                      if c['columns'].get('carried') else '')
                 + (f", {c['columns']['neighbours']['dropped']} neighbouring columns dropped"
                    + (f" and {c['columns']['neighbours']['kept']} kept" if c['columns']['neighbours']['kept'] else '')
                    if c['columns'].get('neighbours') else '') if c.get('columns') else ''))
    for c in m['nativeCopies']['coverBlocks']:
        t = c['tiles']
        print(f"{'invisible floor' if c['kind'] == 'floor' else 'cover block'} {c['name']} ({c['kind']}) -> "
              f"{c['copy'].split('.')[-1]}" + (f" and {len(c['cells']) - 1} more" if len(c.get('cells', [])) > 1 else '')
              + " at "
              f"{[round(v, 1) for v in c['location']]} {c['rotation']}: "
              + (f"tiles {t['tiles']} ({t['seeded']} seeded, {t['alreadyMarked']} already marked), rebuild volume "
                 f"{t['volume']['export']}{diagonal_words(t['volume'])}" if t
                 else 'outside the map\'s tiles, no rebuild volume'))
    for h in m['nativeCopies']['hidden']:
        print(f"hidden {h['name']}: out of the Level's list, "
              + (f"tiles {h['tiles']} rebuilt by volume {h['volume']['export']}{diagonal_words(h['volume'])}" if h['volume']
                 else 'it collides with nothing, no rebuild volume' if h.get('collides') is False
                 else 'outside the map\'s tiles, no rebuild volume')
              + (f", unlinked from {', '.join(h['unlinkedFrom'])}" if h['unlinkedFrom'] else ''))
    whole = (m['nativeCopies'].get('diagonalCover') or {}).get('whole', [])
    corners = [r['tile'] for r in whole if r.get('newCorner')]
    marks = [r for r in whole if r.get('mark')]
    removed = [r['tile'] for r in whole if r.get('removed')]
    refitted = (m['nativeCopies'].get('diagonalCover') or {}).get('refitted') or []
    if corners:
        print(f"diagonal cover carried to new slanted corners: tiles {', '.join(str(tuple(t)) for t in corners)}")
    if marks:
        print("diagonal cover marked by the project: " + '; '.join(
            f"tile {tuple(r['tile'])} toward {', '.join(str(tuple(c)) for c in r['mark'])}"
            + (f" (no wall toward {', '.join(str(tuple(c)) for c in r['noWall'])})" if r.get('noWall') else '')
            + (' (no floor of its own)' if r.get('noFloor') else '') for r in marks))
    if removed:
        print(f"diagonal cover taken away by the project: tiles {', '.join(str(tuple(t)) for t in removed)}")
    if refitted:
        print(f"rebuild volumes refitted round them: {', '.join(r['volume'] + ' into ' + str(r['into']) for r in refitted)}")
    for key in ('effects', 'sounds', 'flares', 'spawns'):
        for r in m['nativeCopies'].get(key) or []:
            print(f"{key[:-1]} {r['actor']} {r['how']}" + (f" from {r['source']} -> {r['copy']}" if r['how'] == 'copied' else '')
                  + (f" at {[round(v, 1) for v in r['location']]} {r['rotation']}" if 'location' in r else '')
                  + (f" values {r['values']}" if r.get('values') else ''))
    for f in m['nativeCopies'].get('floorEmitters') or []:
        print(f"effect {f['effect']} {f['how']} floor {f['floor']} of {f['building']}")
    for r in m['nativeCopies'].get('carriedEffects') or []:
        print(f"effect {r['effect']} ({r['template']}) {r['how']} with {r['piece']}"
              + (f" -> {r['copy']}" if r.get('copy') else '')
              + (f" at {[round(v, 1) for v in r['location']]} {r['rotation']}" if r['how'] != 'deleted' else ''))
    for r in m['nativeCopies'].get('breakEffects') or []:
        print(f"break action {r['parent']}: {r['kind']} {r['target']} ({r['how']})")
    flagged = m['nativeCopies'].get('pieceFlags')
    for rec in (flagged or {}).get('onCopies') or []:
        print(f"flags of copy {rec['copy']} ({rec['label']}): {flags_summary(rec)}")
    for rec in (flagged or {}).get('inPlace') or []:
        print(f"flags in place: {flags_summary(rec)}" + (f" ({rec['tileWork']})" if rec.get('tileWork') else ''))
    if flagged and flagged.get('tiles'):
        t = flagged['tiles']
        print(f"flags' tiles: {len(t['regions'])} region{'s' if len(t['regions']) != 1 else ''}"
              + (' (joined)' if t['joined'] else '') + f", {t['seeded']} seeded, {t['alreadyMarked']} already marked"
              + (f", outside the map's tiles: {', '.join(t['outside'])}" if t['outside'] else '')
              + f"; rebuild volumes: {t['volumes']}")
    durability = m['nativeCopies'].get('pieceDurability')
    if durability:
        for rec in durability['inPlace'] + durability['onCopies']:
            value = rec['durability']
            if isinstance(value, int):
                value = f"{value} HP" + (' per fragment' if rec['kind'] == 'fracture' else '')
            print(f"{rec['label']} durability read back as {value}")
    broken = m['nativeCopies'].get('pieceBlasts')
    for how, rec in [('copy', r) for r in (broken or {}).get('onCopies') or []] + [
            ('in place', r) for r in (broken or {}).get('inPlace') or []]:
        print(f"broken ({how}) {rec['label']}: {rec['knocked']} of its {rec['fragments']} fragments knocked out by its blasts, "
              f"{rec['hidden']} painted out in all" + ('; bPreventChunkRemoval turned off' if rec.get('chunksLet') else
                                                       f"; kept whole in battle, drawing {rec['keptWhole']} (the hole cut "
                                                       f"into a copy of its mesh)" if rec.get('keptWhole') else ''))
    if broken and broken.get('tiles'):
        t = broken['tiles']
        print(f"broken pieces' tiles: {len(t['regions'])} region{'s' if len(t['regions']) != 1 else ''}"
              + (' (joined)' if t['joined'] else '') + f", {t['seeded']} seeded, {t['alreadyMarked']} already marked"
              + (f", outside the map's tiles: {', '.join(t['outside'])}" if t['outside'] else '')
              + f"; rebuild volumes: {t['volumes']}")
    for l in m['nativeCopies']['ladders']:
        print(f"ladder {l['copy']}: foot {l['foot']} rebuilt at place {l['footPlace']}, top {l['top']} at "
              f"{l['topPlace']} (volume {l['topVolume']['export']} first)")
    for piece, change in m['nativeCopies']['columns'].items():
        print(f"{piece}'s columns: {change['dropped']} entries of hidden pieces dropped"
              + (f", {change['neighboursDropped']} of hidden pieces' columns beside them"
                 if change.get('neighboursDropped') else '')
              + (f", {len(change['added'])} added for {', '.join(sorted({a['copy'] for a in change['added']}))}'s copies"
                 if change['added'] else ''))
    for f in m['nativeCopies']['floorCaches']:
        print(f"{f['copy']}'s copy: " + ('in no building floor' if f.get('outside') else
                                         f"in {f['building']}, edited in place (its lists carried)" if f.get('edited') else
                                         f"in {f['building']}'s floor {f['floor']} cutaway"))
    for v in m['nativeCopies']['vans']:
        b = v['building']
        print(f"{v['assembly']}: building {b['original']} -> {b['copy'].split('.')[-1]} at "
              f"{[round(x, 1) for x in b['location']]} {b['rotation']}, floor volumes "
              + ', '.join(f"{f['original']} -> {f['copy'].split('.')[-1]}" for f in v['floorVolumes'])
              + (f"; residents not of the van dropped: {', '.join(v['dropped'])}" if v['dropped'] else '')
              + (f"; its external mesh groups' actors not copied with it dropped: {', '.join(v['outside'])}" if v['outside'] else ''))
    for h in m['nativeCopies']['hiddenBuildings']:
        print(f"hidden building {h['building']} with floor volumes {', '.join(h['volumes'])}")
    for t in m['nativeCopies'].get('vanBuildingsTidied') or []:
        print(f"van building {t['building']} kept with its cab, its hidden parts let go of: {', '.join(t['dropped'])}")
    for b in m['nativeCopies']['buildings']:
        print(f"building {b['name'] or b['id']} ({b['kind']}) -> {b['copy']}: " + '; '.join(
            f"floor {k}: {', '.join(f['volumes'])}, {len(f['members'])} pieces"
            + (f" ({sum(1 for x in f['members'] if x['cutdown'])} cut down)" if any(x['cutdown'] for x in f['members']) else '')
            for k, f in enumerate(b['floors']))
              + (f"; no box read for {', '.join(b['unread'])}" if b['unread'] else ''))
    for e in m['nativeCopies']['buildingEdits']:
        if e['deleted']:
            print(f"building {e['actor']} deleted: it and its floor volumes {', '.join(e['volumes'])} out of the level")
            continue
        v = e['volumes']
        print(f"building {e['actor']} edited in place{' (moved whole)' if e['moved'] else ''}: volumes "
              + ', '.join(f"{len(v[k])} {k}" for k in ('kept', 'moved', 'stretched', 'replaced', 'made', 'removed') if v[k])
              + f"; pieces: {e['pieces']['kept']} keep the map's listing, {e['pieces']['rule']} listed by the rule"
              + (f", {e['pieces']['unread']} with no box kept as saved" if e['pieces']['unread'] else '')
              + (f"; emitters dropped: {', '.join(e['emittersDropped'])}" if e['emittersDropped'] else '')
              + ('; visibility groups emptied' if e['visGroupsEmptied'] else '')
              + (f"; mesh groups point at the copies of {', '.join(e['meshGroupsRepointed'])}" if e['meshGroupsRepointed'] else ''))
    for number, names in m['nativeCopies']['breakGroups'].items():
        print(f'break group {number}: {", ".join(names)} (each lists the others in AffectedChildren; a cover block '
              'is listed and lists none)')
    lit = m.get('lights')
    for e in (lit or {}).get('edits', []):
        print(f"light {e['op']} {e['name']}" + (f" -> {e['actor'].split('.')[-1]}" if e['op'] in ('add', 'area-copy')
                                                else '')
              + (f": wrote {', '.join(e['written'])}" if e['written'] else '')
              + (f"; tags added {', '.join(e['tagsAdded'])}" if e['tagsAdded'] else ''))
    if lit:
        print(f"lights ({lit['policy']}): listed in {len(lit['registered'])} receivers' lightmaps"
              + (f", {len(lit['unregistered'])} in reach without a texture lightmap" if lit['unregistered'] else ''))
    print(f"manifest: {Path(args.out) / (args.variant + '.fixture.json')}")


if __name__ == '__main__':
    with bt.recording('native'):
        main()
