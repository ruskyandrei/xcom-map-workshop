"""A material instance written from names and values (the asset library plan, 8.3 "Test a recipe alongside it";
F-432): a MaterialInstanceConstant whose every byte this module makes, from its parent master's facts as the map
saves them and the slot's values, with nothing of any game instance copied into it. The copy route
(material_make.instance_data) stays the default; material_bases names the route each base is built by.

    master_facts(p, master) -> dict      what an instance of the master Material export `master` of the map `p` (a
                                         Package) needs from it: its path, LightingGuid, the count of its
                                         ReferencedTextureGuids, its PhysMaterial and its parameters {name: dict(kind,
                                         guid)} read from its Expressions (the first expression of a name: the game's
                                         editor gives every expression of one name the same GUID)
    instance_data(g, net, parent, facts, values, stem, phys) -> bytes
                                         the instance's data: net index `net`; `values` dict(scalars {name: float},
                                         textures {name: export}, vectors {name: [r, g, b, a]}) in the order given
                                         (each array written only when it has a value); PhysMaterial `phys` (an object
                                         index, None: left to the master's); Parent `parent`; ReferencedTextureGuids
                                         as the master's count of zero GUIDs; ParentLightingGuid the master's;
                                         LightingGuid material_make.lighting_guid(stem). A name the master has no
                                         parameter of is refused (ValueError).
    write(g, outer, name, data) -> index an export of class MaterialInstanceConstant under `outer` holding `data`,
                                         with the object and export flags a game instance inside a forced-export
                                         package has (MIC_FLAGS, FORCED), and no archetype
    write_texture(g, outer, name, data) -> index
                                         a Texture2D export so (TEXTURE_FLAGS, FORCED): a recipe's texture, whose data
                                         material_make.texture_data makes
    class_import(g, name) -> index       the map's import of the Engine class `name`, added where it lacks one
    phys_import(g, path) -> index        the import of a physical material by path ('PhysicalMaterials.PM_Metal',
                                         XComGame's), added with its package where the map lacks it

An instance's data (the install's, read from URB_Bar's: research/editor-contracts.md section 26.6): a net index, then
tagged properties in this order, then None, and no native data: ScalarParameterValues, TextureParameterValues,
VectorParameterValues (each an array of {ParameterName, ParameterValue, ExpressionGUID}), PhysMaterial, Parent,
ReferencedTextureGuids, ParentLightingGuid, LightingGuid.
"""
import struct

MIC_FLAGS = 0x000F000500000000       # a material instance's object flags in the game's content packages
TEXTURE_FLAGS = 0x000F000400000000   # a texture's
FORCED = 1                           # the export flag of an object inside a forced-export package
PARAMETER_CLASSES = {
    'MaterialExpressionScalarParameter': 'scalar',
    'MaterialExpressionVectorParameter': 'vector',
    'MaterialExpressionTextureSampleParameter2D': 'texture',
    'MaterialExpressionTextureSampleParameterNormal': 'texture',
    'MaterialExpressionTextureSampleParameterCube': 'texture',
    'MaterialExpressionStaticSwitchParameter': 'switch',
    'MaterialExpressionStaticComponentMaskParameter': 'mask',
}
ARRAYS = (('scalars', 'ScalarParameterValues', 'scalar'), ('textures', 'TextureParameterValues', 'texture'),
          ('vectors', 'VectorParameterValues', 'vector'))


def master_facts(p, master):
    """The facts of a master (the module's notes), or ValueError where `master` is no Material."""
    if not master or master <= 0 or p.cls(master) != 'Material':
        raise ValueError('a recipe instance has a master Material for its parent (not %s)'
                         % (p.cls(master) if master else 'nothing'))
    props = p.properties(master)[0]
    lighting = (props.get(('LightingGuid', 0)) or {}).get('value')
    if not isinstance(lighting, (bytes, bytearray)) or len(lighting) != 16:
        raise ValueError('the master %s saves no LightingGuid' % p.name(master))
    rtg = (props.get(('ReferencedTextureGuids', 0)) or {}).get('value')
    count = struct.unpack_from('<i', rtg, 0)[0] if rtg else 0
    parameters = {}
    for expr in p.refs((props.get(('Expressions', 0)) or {}).get('value')):
        if expr <= 0:
            continue
        kind = PARAMETER_CLASSES.get(p.cls(expr))
        if kind is None:
            continue
        name = p.own(expr, 'ParameterName')
        guid = p.own(expr, 'ExpressionGUID')
        if not name or not isinstance(guid, (bytes, bytearray)):
            continue
        parameters.setdefault(name, dict(kind=kind, guid=bytes(guid)))
    return dict(path=p.name(master), lighting=bytes(lighting), textures=count,
                phys=(props.get(('PhysMaterial', 0)) or {}).get('value') or 0, parameters=parameters)


def _tag(g, name, kind, size, index=0):
    return struct.pack('<iiiiii', g.name(name), 0, g.name(kind), 0, size, index)


def _fname(g, text):
    """An FName's 8 bytes: its name index and number (a trailing _<n> is number n + 1, as the game's names)."""
    stem, _, tail = text.rpartition('_')
    if stem and tail.isdigit() and not (len(tail) > 1 and tail[0] == '0'):
        return struct.pack('<ii', g.name(stem), int(tail) + 1)
    return struct.pack('<ii', g.name(text), 0)


def _guid(g, name, value):
    return _tag(g, name, 'StructProperty', 16) + struct.pack('<ii', g.name('Guid'), 0) + bytes(value)


def _element(g, kind, name, value, guid):
    out = _tag(g, 'ParameterName', 'NameProperty', 8) + _fname(g, name)
    if kind == 'scalar':
        out += _tag(g, 'ParameterValue', 'FloatProperty', 4) + struct.pack('<f', float(value))
    elif kind == 'texture':
        out += _tag(g, 'ParameterValue', 'ObjectProperty', 4) + struct.pack('<i', int(value))
    else:
        out += (_tag(g, 'ParameterValue', 'StructProperty', 16) + struct.pack('<ii', g.name('LinearColor'), 0)
                + struct.pack('<4f', *[float(v) for v in value]))
    out += _guid(g, 'ExpressionGUID', guid)
    return out + struct.pack('<ii', g.name('None'), 0)


def instance_data(g, net, parent, facts, values, stem, phys=None):
    """The instance's data (the module's notes)."""
    import material_make
    out = bytearray(struct.pack('<i', net))
    for key, prop, kind in ARRAYS:
        rows = list((values.get(key) or {}).items())
        if not rows:
            continue
        body = bytearray(struct.pack('<i', len(rows)))
        for name, value in rows:
            p = facts['parameters'].get(name)
            if p is None or p['kind'] != kind:
                raise ValueError('the master %s has no %s parameter %s' % (facts['path'], kind, name))
            body += _element(g, kind, name, value, p['guid'])
        out += _tag(g, prop, 'ArrayProperty', len(body)) + body
    if phys is not None:
        out += _tag(g, 'PhysMaterial', 'ObjectProperty', 4) + struct.pack('<i', int(phys))
    out += _tag(g, 'Parent', 'ObjectProperty', 4) + struct.pack('<i', int(parent))
    out += _tag(g, 'ReferencedTextureGuids', 'ArrayProperty', 4 + 16 * facts['textures'])
    out += struct.pack('<i', facts['textures']) + bytes(16 * facts['textures'])
    out += _guid(g, 'ParentLightingGuid', facts['lighting'])
    out += _guid(g, 'LightingGuid', material_make.lighting_guid(stem))
    out += struct.pack('<ii', g.name('None'), 0)
    return bytes(out)


def class_import(g, name):
    """The import of the Engine class `name` (the module's notes)."""
    found = g.find_import('Class', name)
    if found is not None:
        return found
    engine = g.find_import('Package', 'Engine')
    if engine is None:
        engine = g.add_import('Core', 'Package', 0, 'Engine')
    return g.add_import('Core', 'Class', engine, name)


def phys_import(g, path):
    """The import of the physical material `path` (the module's notes): found by its name under any outer (a map
    may hold its package as an export, as URB_Bar holds PhysicalMaterials)."""
    package, _, name = path.rpartition('.')
    found = g.find_import('PhysicalMaterial', name)
    if found is not None:
        return found
    outer = g.find_import('Package', package)
    if outer is None:
        outer = g.add_import('Core', 'Package', 0, package)
    return g.add_import('Engine', 'PhysicalMaterial', outer, name)


def _new(g, cls_name, outer, name, data, flags):
    index = g.new_export(class_import(g, cls_name), outer, name, data, 0, flags, number=0)
    g.entries[index - 1].put('<I', 40, FORCED)
    return index


def write(g, outer, name, data):
    """A recipe instance's export (the module's notes)."""
    return _new(g, 'MaterialInstanceConstant', outer, name, data, MIC_FLAGS)


def write_texture(g, outer, name, data):
    """A recipe texture's export (the module's notes)."""
    return _new(g, 'Texture2D', outer, name, data, TEXTURE_FLAGS)


__all__ = ['ARRAYS', 'FORCED', 'MIC_FLAGS', 'PARAMETER_CLASSES', 'TEXTURE_FLAGS', 'class_import', 'instance_data',
           'master_facts', 'phys_import', 'write', 'write_texture']
