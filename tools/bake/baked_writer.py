"""Private opaque page instances on PROP_Objects with the receiver's physical material."""
import hashlib

import baked_pages
import baked_paint
import custom_materials
import material_bases
import material_make
import material_pictures
import material_recipe
import material_source
import paint_layout

BASE = material_pictures.MADE_BASE


def _sources(custom, p, shape):
    pins = shape.get('paintMaterials') or {}
    texture = baked_paint.is_texture(shape['surfacePaint'])

    def source(layer):
        if 'source' not in layer:
            return baked_pages.game_layer(p, layer['id'])
        if 'game' in layer['source']:
            import paint_pictures
            return paint_pictures.load(path=layer['source']['game'], **custom.paint_inputs)
        aid = layer['source']['asset']
        pin = pins.get(layer['id'])
        if not pin or pin.get('asset') != aid or not pin.get('digest'):
            raise ValueError('Baked layer %s needs a matching Build capture.' % layer['id'])
        return baked_pages.asset_layer(custom._material(aid, pin['digest']), flatten=texture)

    return source


def prepare(custom, p, item, shape):
    """Plan matching geometry and material slots for ordinary opaque Workshop ground.

    Game materials can use complex shaders. Only the opaque picture recipe also
    renders the same channels directly on the original UVs.
    """
    import paint_reuse
    paint = shape.get('surfacePaint')
    if not baked_paint.is_texture(paint):
        return None
    base = paint['surfaces'][0]['palette']['material'].get('asset')
    if not base or not any(r['material'].get('asset') == base for r in item.get('materialSlots', [])):
        return None
    m = custom._material(base)
    if material_pictures.glows(m['record'], m['files']):
        return None
    key = paint_layout.shape_key(shape)
    if key not in custom.paint_pages:
        sections, maps = paint_reuse.layout(shape, *_grid(custom, p, shape, sparse=True))
        layout = [(rects, pixels is None) for rects, pixels in zip(sections, maps)]
        custom.paint_pages[key] = layout, _maps(custom, p, shape, maps)
    return custom.paint_pages[key][0]


def _grid(custom, p, shape, *, sparse):
    cache = custom.cache or custom.paint_inputs.get('cache')
    return paint_layout.get(cache, shape, _sources(custom, p, shape), custom.pool,
                            sparse=sparse, paint256=custom.paint256)


def _compact(mips):
    """A solid DXT1 colour can use the same minimum-sized chain on any size of page."""
    block = mips[0][2][:8]
    # A single repeated two-bit selector, identical endpoints and selectors at every level.
    if block[4:] in (b'\x00'*4, b'\x55'*4, b'\xaa'*4, b'\xff'*4):
        if all(blob == block * (len(blob)//8) for _, _, blob in mips):
            return [m for m in mips if m[0] <= material_make.MIN_SIDE]
    return mips


def _maps(custom, p, shape, maps=None):
    if maps is None:
        _, maps = _grid(custom, p, shape, sparse=False)
    for dest in maps:
        if dest is None:
            continue
        for role, mips in dest.items():
            mips = _compact(mips)
            # The linked mip writer already matched the gutters. Keep its bytes, including the
            # smallest levels, and derive material and texture keys only after selecting the chain.
            if custom.paint256:
                mips = [level for level in mips if max(level[:2]) <= 256]
                if not mips:
                    raise ValueError('Paint has no mip at 256 pixels or smaller.')
            digest = hashlib.sha256(role.encode())
            for w, h, data in mips:
                digest.update(w.to_bytes(4, 'little') + h.to_bytes(4, 'little'))
                digest.update(data)
            dest[role] = dict(key=digest.hexdigest(), mips=mips)
    return maps


def _surface(g, p, item, shape):
    """Inherit the staged base's physical material, including custom zone assignments."""
    if not baked_paint.is_texture(shape['surfacePaint']):
        return baked_paint.PHYS, custom_materials.phys_of(g, p, baked_paint.PHYS)
    ref = shape['surfacePaint']['surfaces'][0]['palette']['material']
    if 'asset' in ref:
        for row in item.get('materialSlots', []):
            m = row['material']
            if m.get('asset') == ref['asset']:
                path = m.get('phys')
                return path, custom_materials.phys_of(g, p, path) if path else None
        raise ValueError('The painted base material was not assigned to the ground.')
    index = material_source.find(p, ref['game'])
    seen = set()
    while index and index > 0 and index not in seen:
        seen.add(index)
        physical = p.own(index, 'PhysMaterial')
        if physical:
            return p.name(physical), physical
        index = p.own(index, 'Parent')
    return None, None


def bind(custom, g, p, group, net, item, shape):
    """Keep the side slot and append one page per top section, sharing every identical output."""
    path = material_bases.master(BASE)
    master = material_source.find(p, path)
    physical, phys = _surface(g, p, item, shape)
    if not master or (physical and not phys):
        raise ValueError('A baked surface needs its opaque base and the selected physical material.')
    facts = material_recipe.master_facts(p, master)
    added, slots = 0, list(item.get('materialSlots') or [])
    first = baked_paint.first_slot(shape)
    # shape_of reads the authored record. Only the resolved ground used to build
    # the mesh has its donor's recipe and therefore the same shape as prepare.
    resolved = (item.get('resolved') or {}).get('ground')
    prepared = custom.paint_pages.get(paint_layout.shape_key(resolved)) if resolved else None
    maps = prepared[1] if prepared else _maps(custom, p, shape)
    for slot, page in enumerate(maps, first):
        if page is None:
            aid = shape['surfacePaint']['surfaces'][0]['palette']['material']['asset']
            material = next(r['material'] for r in slots if r['material'].get('asset') == aid)
            slots.append(dict(slot=slot, material=material.copy()))
            continue
        key = (BASE, physical, *(v['key'] for v in page.values()))
        digest = hashlib.sha256(repr(key).encode()).hexdigest()
        if key in custom.instances:
            custom.written['shared']['instances'] += 1
            index = custom.instances[key]
        else:
            textures = {}
            for role, mips in page.items():
                textures[role], n = custom.texture(g, group, net + added, 'paint', role, mips)
                added += n
            values = material_pictures.values({})
            values['textures'] = {param: textures[role] for param, role in material_bases.BASES[BASE]['textures']}
            name = 'XMW_Page_' + digest[:20]
            data = material_recipe.instance_data(g, net + added, master, facts, values, name, phys)
            index = material_recipe.write(g, group, name, data)
            added += 1
            custom.instances[key] = index
            custom.written['instances'].append(dict(name=name, export=index, asset='paint', digest=digest[:16],
                base=BASE, route='baked', use='ground', bytes=len(data), phys=physical,
                textures={k: custom_materials.material_make_name(g, i) for k, i in textures.items()}))
        slots.append(dict(slot=slot, material=dict(asset='paint', export=index)))
    item['materialSlots'] = slots
    return added
