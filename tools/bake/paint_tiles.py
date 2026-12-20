"""EXP-217's exact tiled permutation. Keep both the named and compiled bindings in sync.

The staged Rock Plateaus component still owns slot zero, including the physical response.
Only the new top section sees this instance. Identical sets of pictures share an instance
across placements, while the texture cache is shared with ordinary material assignments.
"""
import hashlib
import struct

import paint_strokes

ROOT = 'GEN_MaterialParents.Master_Materials.ENV_ForestGround'
BASE_ID = '172d031942d928ea4848ee82989329c6'
PHYS = 'PhysicalMaterials.PM_Grass'
TEXTURES = dict(Dirt='Rock_A.Textures.RockA_DIFF', Dirt_Normal='Rock_A.Textures.RockA_NORM',
                Grass='GroundCemetery.Textures.Grass_New_DIFF', Leaves='GroundForest.Textures.GroundLeaves_DIFF',
                Leaves_Normal='GroundForest.Textures.GroundLeaves_NORM')
COMPILED = ['GroundForest.Textures.GroundForestDirt_NORM', 'GroundForest.Textures.GroundForestDirt_DIFF',
            TEXTURES['Leaves_Normal'], TEXTURES['Leaves'], TEXTURES['Grass'], TEXTURES['Dirt_Normal'], TEXTURES['Dirt']]


def layers(item):
    """Only custom sources allocate new textures and a second slot."""
    g = item.get('generated') or {}
    ground = g.get('ground') if g.get('kind') == 'ground' else None
    if ground and 'surfacePaint' in ground:
        spec = ground['surfacePaint']['surfaces'][0]['palette']
        if spec['mode'] == 'tiled':
            return [layer for layer in spec['layers'] if 'source' in layer]
    return []


def check_material(p, mat):
    """Refuse a same-named but different permutation after donor staging."""
    import material_facts
    import material_programs
    import materials
    import shader_cache
    if (not mat or mat <= 0 or p.name(mat) != paint_strokes.ROCK or p.cls(mat) != 'MaterialInstanceConstant'
            or p.name(p.own(mat, 'Parent')) != ROOT or p.name(p.own(mat, 'PhysMaterial')) != PHYS):
        raise ValueError('Tiled paint needs the original Rock Plateaus instance and its grass physical material.')
    how, base, switches, owner = material_programs.shader_key(p, mat)
    if (how != 'instance' or owner != mat or switches != [('Rock_DifNrm', False, False)]
            or shader_cache.guid_text(base) != BASE_ID):
        raise ValueError('Tiled paint needs the tested ENV_ForestGround shader with Rock_DifNrm off.')
    if (material_facts.parameters(p, mat)['textures'] != TEXTURES
            or [p.name(j) for j in materials.resource_textures(p, mat)] != COMPILED):
        raise ValueError('Tiled paint needs the original named and compiled Rock Plateaus textures.')


def _field(tags, key, kind):
    matches = [(offset, size) for k, t, _, index, offset, size in tags if k == key and t == kind and not index]
    if len(matches) != 1:
        raise ValueError('The Rock Plateaus instance needs a single %s.' % key)
    return matches[0]


def instance_data(p, mat, net, stem, bindings):
    """Rebind the validated instance without assuming export offsets or package indices."""
    import material_make
    import materials
    import props
    e = p.exports[mat - 1]
    if props.props_start(p.data, e, p.names) != e['off'] + 4:
        raise ValueError('Unexpected Rock Plateaus instance header.')
    data = bytearray(p.data[e['off']:e['off'] + e['size']])
    tags, native = props.read_tags(data, 4, len(data), p.names)
    refs = materials.resource_textures(p, mat)
    table = struct.pack('<%di' % (len(refs) + 1), len(refs), *refs)
    if data.count(table, native) != 1:
        raise ValueError('Cannot identify the Rock Plateaus uniform texture array.')
    first = data.index(table, native) + 4
    at, n = _field(tags, 'LightingGuid', 'StructProperty')
    if n != 16:
        raise ValueError('Unexpected Rock Plateaus lighting GUID.')
    data[at:at + n] = material_make.lighting_guid(stem)
    struct.pack_into('<i', data, 0, net)
    at, n = _field(tags, 'TextureParameterValues', 'ArrayProperty')
    end, at = at + n, at + 4
    written = set()
    for row in p.structs(p.own(mat, 'TextureParameterValues')):
        tags, at = props.read_tags(data, at, end, p.names)
        key = row[('ParameterName', 0)]['value']
        if key not in bindings:
            continue
        pos, size = _field(tags, 'ParameterValue', 'ObjectProperty')
        before = row[('ParameterValue', 0)]['value']
        if (size != 4 or struct.unpack_from('<i', data, pos)[0] != before or p.name(before) != TEXTURES[key]
                or refs.count(before) != 1 or key in written):
            raise ValueError('Unexpected binding for the Rock Plateaus %s parameter.' % key)
        for offset in (pos, first + 4 * refs.index(before)):
            struct.pack_into('<i', data, offset, bindings[key])
        written.add(key)
    if at != end or written != bindings.keys():
        raise ValueError('Incomplete Rock Plateaus texture substitution.')
    return bytes(data)


def bind(custom, g, p, group, net, item, sources):
    """Build or reuse the top's private blend. Return the number of net objects added."""
    import custom_materials
    import material_pictures
    import material_recipe
    import material_source
    captured = item['generated']['ground'].get('paintMaterials', {})
    inputs = {}
    for layer in sources:
        aid = layer['source']['asset']
        pin = captured.get(layer['id'])
        if not pin or pin.get('asset') != aid or not pin.get('digest'):
            raise ValueError('Tiled layer %s has no matching Build capture.' % layer['id'])
        inputs[layer['slot']] = (aid, custom._material(aid, pin['digest']))
    key = (paint_strokes.ROCK, PHYS, tuple((k, m['digest']) for k, (_, m) in sorted(inputs.items())))
    aid = sources[0]['source']['asset']
    added = 0
    if key in custom.instances:
        custom.written['shared']['instances'] += 1
        index = custom.instances[key]
    else:
        base = material_source.find(p, paint_strokes.ROCK)
        check_material(p, base)
        bindings = {}
        for slot, (asset, m) in inputs.items():
            pictures = material_pictures.textures(m['record'], m['files'])
            for role in ('Diffuse',) if slot == 'Grass' else ('Diffuse', 'Normal'):
                param = slot if role == 'Diffuse' else slot + '_Normal'
                bindings[param], n = custom.texture(g, group, net + added, asset, role, pictures[role])
                added += n
        digest = hashlib.sha256(repr(key).encode()).hexdigest()
        name = 'XMW_Paint_' + digest[:20]
        data = instance_data(p, base, net + added, name, bindings)
        index = material_recipe.write(g, group, name, data)
        added += 1
        custom.instances[key] = index
        custom.written['instances'].append(dict(name=name, export=index, asset=aid, digest=digest[:16],
            base='ENV_ForestGround', route='tiled', use='ground', bytes=len(data), phys=PHYS,
            layers={k: a for k, (a, _) in inputs.items()},
            textures={k: custom_materials.material_make_name(g, i) for k, i in bindings.items()}))
    item['materialSlots'] = [dict(slot=1, material=dict(asset=aid, export=index))]
    return added
