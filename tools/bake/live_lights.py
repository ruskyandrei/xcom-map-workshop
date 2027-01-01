"""Bind the shadow factors of new switchable point and spot lights to the finished map.

Each reached mesh receives a ShadowMap2D per lamp, keyed by LightGuid. Existing shadow
maps and LightmapGuid lists are preserved. The lamp can still go out during play.
"""
import hashlib
from pathlib import Path
import struct
import tempfile

import frac_walls
import lighting_records as lighting
import lightmap_fields
import native_copy
import native_lights

LOAD_FLAGS = 0x0007000000000000


def texture(g, engine, mips):
    """An inline G8 shadow texture, never streamed. Bulk offsets include the export's net index."""
    cls = g.add_import('Core', 'Class', engine, 'ShadowMapTexture2D')
    out = bytearray(struct.pack('<i', g.next_net_index(0)))

    def integer(name, value):
        return frac_walls._tag(g, name, 'IntProperty', 4) + struct.pack('<i', value)

    out += integer('ShadowmapFlags', 1)
    out += integer('SizeX', mips[0][0]) + integer('SizeY', mips[0][1])
    out += frac_walls._tag(g, 'Format', 'ByteProperty', 8, 'EPixelFormat') + struct.pack('<ii', g.name('PF_G8'), 0)
    out += integer('MipTailBaseIdx', len(mips) - 1)
    out += frac_walls._tag(g, 'NeverStream', 'BoolProperty', 0) + bytes([1]) + frac_walls._none(g)
    base = g.next_offset()
    out += struct.pack('<5i', 0, 0, 0, base + len(out) + 16, len(mips))
    for w, h, payload in mips:
        count = w * h
        out += struct.pack('<4i', 0, count, count, base + len(out) + 16)
        out += payload + struct.pack('<2i', w, h)
    out += bytes(16) + struct.pack('<3i', 0, 1, 0)
    return g.new_export(cls, 0, 'ShadowMapTexture2D', bytes(out), flags=LOAD_FLAGS)


def shadow_map(g, engine, ci, guid, mask, layout):
    """The default bIsShadowFactorTexture is true for a local light, as on vanilla cars."""
    cls = g.add_import('Core', 'Class', engine, 'ShadowMap2D')
    out = bytearray(struct.pack('<i', g.next_net_index(ci)))
    out += frac_walls._tag(g, 'Texture', 'ObjectProperty', 4) + struct.pack('<i', mask)
    for name, value in [('CoordinateScale', layout['scale']), ('CoordinateBias', layout['bias'])]:
        out += frac_walls._tag(g, name, 'StructProperty', 8, 'Vector2D') + struct.pack('<2f', *value)
    out += frac_walls._tag(g, 'LightGuid', 'StructProperty', 16, 'Guid') + guid + frac_walls._none(g)
    return g.new_export(cls, ci, 'ShadowMap2D', bytes(out), flags=LOAD_FLAGS)


def append_maps(p, g, ci, fields, refs):
    """Extend the native LOD lists, updating absolute offsets for inline vertex data."""
    inserts, bulks = [], []
    entry = p.exports[ci - 1]
    off = entry['off']
    data = bytearray(p.data[off:off + entry['size']])
    for lod in fields['lods'] + fields['swaps']:
        lm = lod['lightmap']
        if lm['type'] == 1:
            bulks.extend(lm[k]['at'] for k in ('directionalSamples', 'simpleSamples'))
    extra = struct.pack(f'<{len(refs)}i', *refs)
    for lod in reversed(fields['lods']):
        array = lod['shadowMaps']
        count, at = len(array['refs']), array['at'] - off
        end = at + (1 + count) * 4
        struct.pack_into('<i', data, at, count + len(refs))
        data[end:end] = extra
        inserts.append((end, len(extra)))
    native_copy.move_bulk_offsets(p, data, bulks, off, g.next_offset(), inserts)
    g.relocate(ci, bytes(data))


def bind(st):
    """Read the final transforms, mesh edits and actor list from a temporary write. The original
    grower then writes the finished package with the shadow exports, without a second set of tables."""
    lamps = [op['after'] for op in (st.light_state or {}).get('ops', [])
             if op['role'] == 'toggleable' and native_lights.emits(op['after']['raw'])]
    if not lamps:
        return {}
    import live_shadows
    import relight
    g = st.g
    counts = st.light_result['liveShadows'] = {
        lamp['id']: dict(receivers=0, withoutUVs=[]) for lamp in lamps}
    with tempfile.TemporaryDirectory(dir=st.out) as folder:
        scene = Path(folder) / 'receivers.upk'
        g.write(str(scene))
        p = lighting.Package(scene)
    near = dict(live_shadows.receivers(p, lamps))
    if not near:
        return {}
    occ = live_shadows.occluder(p, near)
    level_scale = float(relight.world_lightmass_settings(p).get('StaticLightingLevelScale', 1.0))
    engine = g.add_import('Core', 'Package', 0, 'Engine')
    made = {}
    for ci, lights in near.items():
        fields, _ = lighting.component_lods(p, ci)
        if not fields['lods']:
            continue
        refs = {}
        lm = fields['lods'][0]['lightmap']
        for lamp, layout, image in live_shadows.maps(p, ci, lm, lights, occ, level_scale):
            guid = lamp['guids']['LightGuid']
            mips = list(live_shadows.mips(image))
            mask = texture(g, engine, mips)
            ref = shadow_map(g, engine, ci, guid, mask, layout)
            refs[ref] = (guid, mask, layout, [(w, h, hashlib.sha256(b).digest()) for w, h, b in mips])
            counts[lamp['id']]['receivers'] += 1
        if refs:
            append_maps(p, g, ci, fields, refs)
            made[ci] = refs
        else:
            for lamp in lights:
                counts[lamp['id']]['withoutUVs'].append(p.name(ci))
    return made


def verify(q, made):
    """Check every LOD binding, UV transform, light identity and mip after writing."""
    for ci, refs in made.items():
        lods = lightmap_fields.component_fields(q, ci)['lods']
        if not lods or any(not refs.keys() <= set(lod['shadowMaps']) for lod in lods):
            raise ValueError(f'{q.name(ci)} lost a live light')
        for sm, (guid, mask, layout, mips) in refs.items():
            if (not lighting.is_shadow_factor(q, sm) or q.own(sm, 'LightGuid') != guid or q.own(sm, 'Texture') != mask
                    or q.own(sm, 'CoordinateScale') != struct.pack('<2f', *layout['scale'])
                    or q.own(sm, 'CoordinateBias') != struct.pack('<2f', *layout['bias'])):
                raise ValueError(f'{q.name(ci)} has a different live shadow map')
            fields = lightmap_fields.texture_fields(q, mask)
            if fields['format'] != 'PF_G8' or len(fields['mips']) != len(mips):
                raise ValueError(f'{q.name(mask)} has the wrong shadow texture format or mip count')
            for record, (w, h, digest) in zip(fields['mips'], mips):
                start = record['offset']
                if (not record['inline'] or start != record['payloadOffset']
                        or (record['width'], record['height']) != (w, h)
                        or hashlib.sha256(q.data[start:start + record['bytes']]).digest() != digest):
                    raise ValueError(f'{q.name(mask)} lost its {w} by {h} shadow factors')
