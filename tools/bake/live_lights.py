"""Live point and spot receiver masks for Workshop destruction groups.

Use the map's normal light pass, never its baked LightmapGuid list. Each receiver
names its LightGuid on a ShadowMap2D, pointing at one shared neutral white mask.
The light still supplies its colour, radius, falloff and cone at run time.
"""
import struct

import frac_walls
import native_copy
import lightmap_fields
import native_fields
import native_lights
from package import Reader

LOAD_FLAGS = 0x0007000000000000


def texture(g, engine):
    """A new neutral, never streamed 4x4 G8 texture with its whole mip chain in the map."""
    cls = g.add_import('Core', 'Class', engine, 'ShadowMapTexture2D')
    out = bytearray(struct.pack('<i', g.next_net_index(0)))
    def integer(name, value):
        return frac_walls._tag(g, name, 'IntProperty', 4) + struct.pack('<i', value)
    out += integer('ShadowmapFlags', 1)
    out += integer('SizeX', 4) + integer('SizeY', 4)
    out += frac_walls._tag(g, 'Format', 'ByteProperty', 8, 'EPixelFormat') + struct.pack('<ii', g.name('PF_G8'), 0)
    out += integer('MipTailBaseIdx', 2)
    out += frac_walls._tag(g, 'NeverStream', 'BoolProperty', 0) + bytes([1]) + frac_walls._none(g)
    base = g.next_offset()
    out += struct.pack('<5i', 0, 0, 0, base + len(out) + 16, 3)
    for size in (4, 2, 1):
        count = size * size
        out += struct.pack('<4i', 0, count, count, base + len(out) + 16)
        out += b'\xff' * count + struct.pack('<2i', size, size)
    out += bytes(16) + struct.pack('<3i', 0, 1, 0)
    return g.new_export(cls, 0, 'ShadowMapTexture2D', bytes(out), flags=LOAD_FLAGS)


def shadow_map(g, engine, ci, guid, mask):
    """A component's live light binding, shared by all its LODs."""
    cls = g.add_import('Core', 'Class', engine, 'ShadowMap2D')
    out = bytearray(struct.pack('<i', g.next_net_index(ci)))
    out += frac_walls._tag(g, 'Texture', 'ObjectProperty', 4) + struct.pack('<i', mask)
    for name, value in [('CoordinateScale', 0.), ('CoordinateBias', .5)]:
        out += frac_walls._tag(g, name, 'StructProperty', 8, 'Vector2D') + struct.pack('<2f', value, value)
    out += frac_walls._tag(g, 'LightGuid', 'StructProperty', 16, 'Guid') + guid + frac_walls._none(g)
    return g.new_export(cls, ci, 'ShadowMap2D', bytes(out), flags=LOAD_FLAGS)


def receivers(st):
    """Original mesh, destination component, optional authored bounds, destination pose."""
    p = st.p
    kept = set(native_copy.level_actors(p)) - st.gone()
    for ci, entry in enumerate(p.exports, 1):
        if entry['outer'] in kept and native_copy.static_mesh(p, ci) > 0:
            yield ci, ci, None, ()
    for copy in st.made:
        ai = p.by_name[native_copy.PL + copy['actor']]
        pose = copy['location'], copy['rotation'], copy.get('sizeBy')
        generated = copy.get('generated')
        made = frac_walls.made_component(p, ai, generated) if generated else None
        for ci, target in copy['info']['mapping'].items():
            if p.exports[ci - 1]['outer'] == ai and native_copy.static_mesh(p, ci) > 0:
                box = frac_walls.wall_box(p, ai, *pose[:2], generated) if ci == made else None
                yield ci, target, box, pose


def append_maps(p, g, ci, data, fields, refs):
    """Extend the native LOD lists, updating absolute offsets for inline vertex data."""
    inserts, bulks = [], []
    off = g.entries[ci - 1].offset
    for lod in fields['lods'] + fields['swaps']:
        lm = lod['lightmap']
        if lm['type'] == 1:
            bulks.extend(off + lm[k]['at'] for k in ('directionalSamples', 'simpleSamples'))
    extra = struct.pack(f'<{len(refs)}i', *refs)
    for lod in reversed(fields['lods']):
        array = lod['shadowMaps']
        count, at = len(array['refs']), array['at']
        end = at + (1 + count) * 4
        struct.pack_into('<i', data, at, count + len(refs))
        data[end:end] = extra
        inserts.append((end, len(extra)))
    native_copy.move_bulk_offsets(p, data, bulks, off, g.next_offset(), inserts)
    g.relocate(ci, bytes(data))


def bind(st):
    """Add only directly reachable receiver bindings, before the normal write of either build."""
    lights = [op['after'] for op in (st.light_state or {}).get('ops', [])
              if op['role'] == 'toggleable' and native_lights.emits(op['after']['raw'])]
    if not lights:
        return {}
    p, g = st.p, st.g
    walker = native_copy.Walker(p, g)
    objects = frac_walls.GrownObjects(g)
    engine = g.add_import('Core', 'Package', 0, 'Engine')
    meshes, made, mask = {}, {}, None
    for source, ci, box, pose in receivers(st):
        if box is None:
            try:
                box = native_lights.mesh_box(p, source, meshes, *pose)
            except Exception:
                continue
        guids = [lamp['guids']['LightGuid'] for lamp in lights if native_lights.sphere_meets(lamp['raw'], box)]
        if not guids:
            continue
        data = bytearray(g.export_data(ci))
        start = native_lights.props_start(p, source)
        fields = native_fields.mesh_lods(Reader(data, native_copy.props_end(walker, data, start)), objects)
        if not fields['lods']:
            continue
        if mask is None:
            mask = texture(g, engine)
        refs = [shadow_map(g, engine, ci, guid, mask) for guid in guids]
        append_maps(p, g, ci, data, fields, refs)
        made[ci] = dict(zip(refs, guids))
    return made


def verify(q, made):
    """Every receiver keeps the expected live lights in each detail level."""
    for ci, refs in made.items():
        lods = lightmap_fields.component_fields(q, ci)['lods']
        if not lods or any(not refs.keys() <= set(lod['shadowMaps']) for lod in lods):
            raise ValueError(f'{q.name(ci)} lost a live light')
        if any(q.own(sm, 'LightGuid') != guid for sm, guid in refs.items()):
            raise ValueError(f'{q.name(ci)} has a different live light')
