"""Give the extra starter planes independent lightmap rectangles in a baked build's scratch copy.

The shell repeats one stock 9 × 9 plane, including its exact rectangle in the lightmap atlas.
The relighter writes into those rectangles, so sharing would repeat the shadows on every copy.
Keep the first reader in place. Move only duplicate readers to cropped copies of the same texels,
without changing actor, component or tile indices. The generated source and its digest stay intact.
"""
import struct

import lighting_records
import lightmap_fields
import lightmap_textures
import native_copy
import package_grow


PLANE = 'Level_Design_Construction_Kit.Meshes.CFloor_864'


def planes(p):
    """Live starter floor components and their single texture lightmap."""
    live = set(native_copy.level_actors(p))
    for i, entry in enumerate(p.exports, 1):
        if entry['outer'] not in live or p.cls(i) != 'StaticMeshComponent':
            continue
        if p.name(native_copy.static_mesh(p, i)) != PLANE:
            continue
        lods = lightmap_fields.component_fields(p, i)['lods']
        if len(lods) != 1 or lods[0]['shadowMaps'] or lods[0]['lightmap']['type'] != 2:
            raise ValueError(f'{p.name(i)} has unexpected starter plane lighting')
        yield i, lods[0]['lightmap']


def separate(src, dst):
    """Write a new package only when rectangles are shared. Return the number of planes separated."""
    p = lighting_records.Package(src)
    seen = set()
    grow = None
    count = 0
    for i, lm in planes(p):
        slots = [s for s in lm['slots'] if s['index'] > 0]
        key = tuple(s['index'] for s in slots), tuple(lm['coordinateScale']), tuple(lm['coordinateBias'])
        if not slots or key not in seen:
            seen.add(key)
            continue
        if grow is None:
            grow = package_grow.Grower(str(src))
        boxes, sizes, _ = native_copy.lighting_boxes(p, [i])
        offset = p.exports[i - 1]['off']
        data = bytearray(grow.export_data(i))
        for slot in slots:
            t = slot['index']
            texture = (lightmap_textures.cropped_texture(grow, p, t, boxes[t]) if boxes.get(t)
                       else lightmap_textures.clone_texture(grow, p, t))
            struct.pack_into('<i', data, slot['textureOffset'] - offset, texture)
        t = slots[0]['index']
        if boxes.get(t):
            scale, bias = lightmap_textures.moved_record(lm['coordinateScale'], lm['coordinateBias'], sizes[t], boxes[t])
            struct.pack_into('<2f', data, lm['coordinateScaleOffset'] - offset, *scale)
            struct.pack_into('<2f', data, lm['coordinateBiasOffset'] - offset, *bias)
        grow.relocate(i, bytes(data))
        count += 1
    if grow:
        grow.write(str(dst))
    return count
