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

    def source(layer):
        if 'source' not in layer:
            return baked_pages.game_layer(p, layer['id'])
        aid = layer['source']['asset']
        pin = pins.get(layer['id'])
        if not pin or pin.get('asset') != aid or not pin.get('digest'):
            raise ValueError('Baked layer %s needs a matching Build capture.' % layer['id'])
        return baked_pages.asset_layer(custom._material(aid, pin['digest']))

    fields = baked_pages.render(shape, source)
    nx, ny = baked_paint._grid(dict(kind='ground', ground=shape, version=3))
    maps = [{} for _ in fields]
    for role in baked_pages.ROLES:
        chains = baked_mips.encode(role, [page.pop(role) for page in fields], nx, ny, custom.pool)
        for dest, mips in zip(maps, chains):
            digest = hashlib.sha256(role.encode())
            for _, _, data in mips:
                digest.update(data)
            dest[role] = dict(key=digest.hexdigest(), mips=mips)
    return maps


def bind(custom, g, p, group, net, item, shape):
    """Keep the side slot and append one page per top section, sharing every identical output."""
    path = material_bases.master(BASE)
    master = material_source.find(p, path)
    phys = custom_materials.phys_of(g, p, baked_paint.PHYS)
    if not master or not phys:
        raise ValueError('A baked surface needs its opaque base and original grass physical material.')
    facts = material_recipe.master_facts(p, master)
    added, slots = 0, []
    for slot, page in enumerate(_maps(custom, p, shape), 1):
        key = (BASE, baked_paint.PHYS, *(v['key'] for v in page.values()))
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
                base=BASE, route='baked', use='ground', bytes=len(data), phys=baked_paint.PHYS,
                textures={k: custom_materials.material_make_name(g, i) for k, i in textures.items()}))
        slots.append(dict(slot=slot, material=dict(asset='paint', export=index)))
    item['materialSlots'] = slots
    return added
