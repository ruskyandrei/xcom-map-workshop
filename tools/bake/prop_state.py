"""Props built already broken (the broken props plan, S21, D3): a destructible prop's damaged or destroyed look written
on the piece in the map being grown, as the game's own pre-broken pieces have it.

The look comes from the prop's own events (tools/viewer/prop_looks.py, the export's reader: findings register F-260).
`apply` writes, on the piece of the map (or on its clone, through the clone's mapping):

- **a mesh look**: the component's `StaticMesh` the state's swap mesh (frac_walls.use_mesh); its material overrides
  cleared where the swap's mode is OVERRIDE_Remove (an empty `Materials` on the component, over its archetype's); its
  first LOD's lighting the state's mesh-swap record's (slot 0 damaged, slot 1 destroyed: F-261), as the game's swap
  copies it (`UStaticMeshComponent::SwapStaticMeshLODInfos`): the record's shadow maps, shadow vertex buffers, lightmap
  and painted colours, the LOD's own last array kept; with bReuseOriginalMeshLightMap the LOD keeps its own lightmap.
  `light=False` (a copy in a baked build: the relight lights it from nothing, its cloned textures being its own) keeps
  the first LOD as it is;
- **collision off** where the swap says so: the actor's `CollisionType` COLLIDE_NoCollision, `bCollideActors` and
  `bBlockActors` false, as the game's DisableCollision leaves the actor (F-262); the component as it was;
- **a material look**: the component's `Materials` with the swap's materials made;
- **the events**: built damaged, the actor's `DamagedEvents` emptied (a later hit, or a soldier running through a
  window, doesn't replay the shatter) and its `DestroyedEvents` kept (a blast still breaks it further); built
  destroyed, both emptied (a wreck never blasts, burns or fires its remote events). An empty list on the actor wins
  over its archetype's.

A car's or van's glass, built with the vehicle destroyed (the compiler gives the whole a state, every part by its own
looks), is broken out (`glass_out`): every fragment painted out on its component, as a blast that reached them all
would leave it, so the car's core stays whole (the S22 rules: a van's building follows its cab and glass).

The piece stays `_Pristine` at full health: the look and the collision, not the state, so it is in no save until it
is hit. Its tiles are worked out again by the caller (native_copy.flag_tiles in place, a copy's own seeds), over the
box of both meshes (`state_box`). `check` reads what was written back with a fresh reader.

A state the piece has no look for (none, or gone: the compiler leaves such a record out) is a ValueError, as is a
component whose lighting is per vertex (its inline samples would not move with it; none of the install's props has
one).
"""
import struct

import native_copy
import native_lights
import prop_looks
import props as legacy_props
from package import Reader

STATES = ('damaged', 'destroyed')
GLASS_CLASSES = ('XComFracLevelActor', 'XComDecoFracLevelActor')
NO_COLLISION = ('ECollisionType', 'COLLIDE_NoCollision')


class _Names:
    """What native_fields' LOD reader asks of a package, for bytes of the map being grown: any reference reads (a
    clone's textures are exports the package being read has not got yet)."""
    def __init__(self, p):
        self.header = p.header

    def name(self, index):
        return ''


def lod_spans(p, data, at):
    """The LOD records of a mesh component's native data from `at` in `data` (its bytes): (lods, swaps, end), each
    record dict(start, end, lightmapStart, lightmapEnd, colourEnd, type), `end` where the records end (the swap meshes'
    two references follow)."""
    import native_fields
    r = Reader(data, at, len(data))
    names = _Names(p)

    def one():
        start = r.pos
        rec = native_fields.lod_record(r, names)
        return dict(start=start, end=r.pos, lightmapStart=rec['lightmap']['offset'],
                    lightmapEnd=rec['overrideVertexColorsOffset'], colourEnd=rec['overrideVertexColorsEnd'],
                    type=rec['lightmap']['type'])
    lods = [one() for _ in range(r.count())]
    swaps = [one(), one()] if p.header['lic'] != 0 else []
    return lods, swaps, r.pos


def swapped_lod(data, lod, swap, reuse):
    """The first LOD record's bytes as the game's swap leaves it: the swap record's shadow maps, shadow vertex buffers,
    lightmap (the LOD's own with `reuse`) and painted colours, then the LOD's own last array."""
    if reuse:
        head = data[swap['start']:swap['lightmapStart']] + data[lod['lightmapStart']:lod['lightmapEnd']] \
            + data[swap['lightmapEnd']:swap['colourEnd']]
    else:
        head = data[swap['start']:swap['colourEnd']]
    return bytes(head) + bytes(data[lod['colourEnd']:lod['end']])


def apply(g, p, actor, mapping, state, label=None, light=True):
    """The prop `actor` of the map (its clone where `mapping` ({original export: clone export}) names one, else
    itself) written in `state` ('damaged' or 'destroyed'): its look, collision and events (the module's docstring).
    Returns its record: label, state, look, mesh and wholeMesh (the state's and its own, by path), light ('swap',
    'kept' or 'own lightmap kept'),
    collisionOff, materials ('cleared', 'kept', 'swapped'), emptied (the lists), actor and component (the exports
    written)."""
    mapping = mapping or {}
    name = label or p.name(actor).split('.')[-1]
    s = prop_looks.states(p, actor).get(state)
    if state not in STATES or not s or s['look'] not in ('mesh', 'material'):
        raise ValueError(f"{name}: it has no {state} look to be built with (its {state} state: "
                         f"{s['look'] if s else 'none'})")
    comp = prop_looks.component(p, actor)
    if not comp:
        raise ValueError(f'{name} has no static mesh component of its own')
    target_actor, target_comp = mapping.get(actor, actor), mapping.get(comp, comp)
    walker = native_copy.Walker(p, g)
    rec = dict(label=name, state=state, look=s['look'], actor=target_actor, component=target_comp,
               emptied=['DamagedEvents'] + (['DestroyedEvents'] if state == 'destroyed' else []))
    # the component: its mesh, materials and first LOD's lighting
    e = p.exports[comp - 1]
    start = legacy_props.props_start(p.data, e, p.names) - e['off']
    data = bytearray(g.export_data(target_comp))
    if s['look'] == 'mesh':
        import frac_walls
        rec.update(mesh=p.name(s['mesh']), wholeMesh=p.name(p.effective(comp, 'StaticMesh', 0)))
        data = bytearray(frac_walls.use_mesh(g, walker, data, start, s['mesh']))
        if not s['keepMaterials']:
            data = native_lights.set_property(walker, g, data, start, 'Materials', 'ArrayProperty', None, struct.pack('<i', 0))
        rec['materials'] = 'kept' if s['keepMaterials'] else 'cleared'
        at = native_copy.props_end(walker, data, start)
        lods, swaps, _ = lod_spans(p, bytes(data), at)
        if any(x['type'] == 1 for x in lods[:1] + swaps):
            raise ValueError(f'{name}: its lighting is per vertex, which the Build does not move')
        reuse = bool(p.effective(actor, 'bReuseOriginalMeshLightMap', False))
        if light and lods and s['swapLight']:
            new = swapped_lod(data, lods[0], swaps[s['slot']], reuse)
            data = data[:lods[0]['start']] + new + data[lods[0]['end']:]
            rec['light'] = 'own lightmap kept' if reuse else 'swap'
        else:
            rec['light'] = 'kept'
        rec['collisionOff'] = bool(s['collisionOff'])
    else:
        swapped = prop_looks.swapped_materials(p.refs(p.effective(comp, 'Materials')), s['materialSwaps'])
        data = native_copy.set_object_array(walker, g, data, start, 'Materials', swapped)
        rec.update(materials='swapped', light='kept', collisionOff=False)
    g.relocate(target_comp, bytes(data))
    # the actor: its events, and its collision
    e = p.exports[actor - 1]
    start = legacy_props.props_start(p.data, e, p.names) - e['off']
    data = bytearray(g.export_data(target_actor))
    tail = bytes(data[native_copy.props_end(walker, data, start):])
    for key in rec['emptied']:
        data = native_lights.set_property(walker, g, data, start, key, 'ArrayProperty', None, struct.pack('<i', 0))
    if rec['collisionOff']:
        data = native_lights.set_property(walker, g, data, start, 'CollisionType', 'ByteProperty', NO_COLLISION[0],
                                          struct.pack('<ii', g.name(NO_COLLISION[1]), 0))
        for key in ('bCollideActors', 'bBlockActors'):
            data = native_lights.set_property(walker, g, data, start, key, 'BoolProperty', None, b'\x00')
    if bytes(data[native_copy.props_end(walker, data, start):]) != tail:
        raise ValueError(f"{name}'s state: writing it changed the actor's native data")
    g.relocate(target_actor, bytes(data))
    return rec


def glass_out(g, p, actor, mapping, label=None):
    """A car's or van's glass `actor` of the map (its clone where `mapping` names one) broken out: every fragment saved
    painted out on its component, with its DestroyedChunks, and a component that keeps its fragments let go of them
    (it draws none then). Returns its record (apply's form: look 'glass out', fragments)."""
    import frac_walls
    import gen_mesh
    import made_blasts
    mapping = mapping or {}
    name = label or p.name(actor).split('.')[-1]
    comp = p.own(actor, 'FracturedStaticMeshComponent')
    if not comp or p.cls(actor) not in GLASS_CLASSES:
        raise ValueError(f'{name} is no fracturing piece: only a car\'s glass is broken out')
    frags = gen_mesh.read(p, p.effective(comp, 'StaticMesh'))['fractured']['fragments']
    out = list(range(len(frags)))
    e = p.exports[comp - 1]
    start = legacy_props.props_start(p.data, e, p.names) - e['off']
    target = mapping.get(comp, comp)
    walker = native_copy.Walker(p, g)
    data = frac_walls.painted_arrays(g, walker, g.export_data(target), start, made_blasts.visible_value(len(frags), out),
                                     made_blasts.chunks_of_bounds(frags, out))
    if frac_walls.keeps_chunks(p, comp):
        data = frac_walls.allow_chunk_removal(g, walker, data, start)
    g.relocate(target, data)
    return dict(label=name, state='destroyed', look='glass out', fragments=len(frags), actor=mapping.get(actor, actor),
                component=target, emptied=[], light='kept', collisionOff=False)


def built(g, p, actor, mapping, state, label=None, light=True):
    """A piece of the map (or its clone) in `state`: a prop by apply, a car's glass by glass_out."""
    if p.cls(actor) in GLASS_CLASSES:
        return glass_out(g, p, actor, mapping, label)
    return apply(g, p, actor, mapping, state, label=label, light=light)


def state_box(p, actor, state, location=None, rotation=None, size=None):
    """The world box [x0, x1, y0, y1, z0, z1] of a prop's whole mesh and of its state's mesh, with the actor at
    `location` and `rotation` (where the map has it, by default) and sized by `size` (a copy's sizeBy, None for
    none): the tiles of either may change."""
    import numpy as np
    import lightmap_texels
    from mesh import read_mesh
    placed = native_copy.placed_pose(p, actor)
    loc = placed[0] if location is None else location
    rot = placed[1] if rotation is None else rotation
    box = native_copy.piece_box(p, actor, loc, rot, size)
    s = prop_looks.states(p, actor).get(state) or {}
    comp = prop_looks.component(p, actor)
    if s.get('look') == 'mesh' and s['mesh'] > 0 and comp:
        m = read_mesh(p, s['mesh'])
        pts = np.array(m['positions'], float).reshape(-1, 3)[:, [0, 2, 1]]
        w = lightmap_texels.world_matrix(p, comp, loc, rot, size)
        pts = pts @ w[:3, :3].T + w[:3, 3]
        box = [f(box[2 * k + j], float(getattr(pts[:, k], ('min', 'max')[j])())) for k in range(3)
               for j, f in enumerate((min, max))]
    return box


def states_in_place(g, p, pieces, gone=(), tiles=True, volumes=True):
    """The map's own props built broken where they stand (the compiler's `pieceStates`: name, state): each one written
    by apply, its swap record's light taken in (the game's own bake of the state's mesh where it stands), and its
    tiles worked out again as a flag change's are (native_copy.flag_tiles), over both its meshes' box. A piece the edit
    takes out of the level, or that the map hasn't, is an error. Returns (record, the volumes made)."""
    level = p.by_name['TheWorld.PersistentLevel']
    gone = set(gone)
    records, boxes = [], []
    for e in pieces:
        index = p.by_name.get(native_copy.PL + e['name'])
        if index is None or p.exports[index - 1]['outer'] != level:
            raise ValueError(f"{e['name']}'s state: the map has no such actor in its persistent level")
        if index in gone:
            raise ValueError(f"{e['name']}'s state: the edit takes the piece out of the level")
        records.append(built(g, p, index, None, e['state'], label=e['name']))
        if tiles and native_copy.has_mesh(p, index):
            boxes.append((e['name'], state_box(p, index, e['state'])))
    tile_record, made = native_copy.flag_tiles(g, p, boxes, volumes) if boxes else (None, [])
    return dict(pieces=records, tiles=tile_record), made


def check(q, rec, live_shadows=()):
    """A state's record (apply) read back from the written map `q` with a fresh reader: the component draws the
    state's mesh, the emptied lists are empty on the actor, collision is off where it was turned off, and the first LOD
    holds the swap record's shadows followed by exactly the verified switchable light maps for that component."""
    actor, comp = rec['actor'], rec['component']
    if rec.get('look') == 'glass out':
        import made_blasts
        shown = made_blasts.shown_of(q.effective(comp, 'EditorPaintedVisibleFragments'), rec['fragments'])
        if any(shown):
            raise ValueError(f"{rec['label']}'s glass: {sum(shown)} of its fragments read back shown")
        rec['readBack'] = True
        return
    if rec.get('mesh') and q.name(q.own(comp, 'StaticMesh', 0)) != rec['mesh']:
        raise ValueError(f"{rec['label']}'s state: its component draws {q.name(q.own(comp, 'StaticMesh', 0))}, not "
                         f"{rec['mesh']}")
    for key in rec['emptied']:
        if q.own(actor, key) is None or q.refs(q.own(actor, key)) != []:
            raise ValueError(f"{rec['label']}'s state: its {key} read back not empty")
    if rec.get('collisionOff') and (q.own(actor, 'bCollideActors') is not False or q.own(actor, 'bBlockActors') is not False
                                    or q.own(actor, 'CollisionType') != NO_COLLISION[1]):
        raise ValueError(f"{rec['label']}'s state: its collision reads back on")
    if rec.get('light') in ('swap', 'own lightmap kept'):
        records = prop_looks.swap_records(q, comp)
        lods = (records or {}).get('lods') or []
        slot = STATES.index(rec['state'])
        if not lods or lods[0]['shadowMaps']['refs'] != records['swaps'][slot]['shadowMaps']['refs'] + list(live_shadows):
            raise ValueError(f"{rec['label']}'s state: its first LOD has unexpected shadow maps for the swap and live lights")
    rec['readBack'] = True
