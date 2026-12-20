"""Private opaque page instances on PROP_Objects with the receiver's physical material."""
import hashlib

import baked_mips
import baked_pages
import baked_paint
import custom_materials
import material_bases
import material_pictures
import material_recipe
import material_source

BASE = material_pictures.MADE_BASE


def _maps(custom, p, shape):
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

    fields = baked_pages.iter_render(shape, source)
    nx, ny = baked_paint._grid(dict(kind='ground', ground=shape, version=3))
    maps = baked_mips.stream(fields, baked_pages.ROLES, nx, ny, custom.pool)
    for dest in maps:
        for role, mips in dest.items():
            digest = hashlib.sha256(role.encode())
            for _, _, data in mips:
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
    for slot, page in enumerate(_maps(custom, p, shape), first):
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
