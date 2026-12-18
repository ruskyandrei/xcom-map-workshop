"""What a game material, texture, mesh and placed mesh component are, read from a package (the viewer's Package),
and which compiled shaders a material draws with: the records the asset library plan's audits read
(tools/upk/audit_bases.py, a research tool) and the material index the editor keeps (tools/viewer/material_index.py)
both make, in one place.

  material_record(p, i)          a material's or an instance's own record: its flags (a Material's), parent, own
                                 permutation, parameters, physical material, GUID lists, compiled texture list
  texture_record(p, i)           a texture's settings, size and mips (in the package, in a texture cache, unused)
  mesh_record(p, i)              a mesh's first level of detail's counts, sections, box, lightmap and collision
  component_record(p, i, meshes) a placed mesh component: its kind, its mesh, the material each section draws with
  chain(materials, path)         a material's parents to its root, over records by path
  matched_map(cache, materials, path)   the shader map a material draws with (material_programs' rule)
  shader_maps(cache, base), uniform_defaults(cache, index)   a base material's compiled maps, a map's uniforms

Moved here unchanged from audit_bases.py (18 December 2026), which imports them back.
"""
from collections import Counter
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))     # tools/, for paths
import paths  # noqa: E402
paths.use('upk', 'viewer')


MATERIAL_CLASSES = ('Material', 'MaterialInstanceConstant', 'MaterialInstanceTimeVarying')
TEXTURE_CLASSES = ('Texture2D', 'TextureCube')
PLAIN = ('StaticMeshComponent', 'XComDebrisStaticMeshComponent')
DEBRIS = 'XComDebrisStaticMeshComponent'       # a plain mesh the game shows once a piece breaks: counted apart
FRACTURING = ('FracturedStaticMeshComponent',)
INSTANCED = ('InstancedStaticMeshComponent',)
LEVEL = 'TheWorld.PersistentLevel.'
MATERIAL_FLAGS = ('BlendMode', 'LightingModel', 'TwoSided', 'OpacityMaskClipValue', 'bIsMasked')
TEXTURE_FIELDS = (('format', 'Format', None), ('srgb', 'SRGB', True), ('compression', 'CompressionSettings', 'TC_Default'),
                  ('noAlpha', 'CompressionNoAlpha', False), ('group', 'LODGroup', 'TEXTUREGROUP_World'),
                  ('neverStream', 'NeverStream', False), ('cache', 'TextureFileCacheName', None),
                  ('mipTail', 'MipTailBaseIdx', None), ('lodBias', 'LODBias', 0), ('addressX', 'AddressX', None),
                  ('addressY', 'AddressY', None), ('filter', 'Filter', None))
FACES = ('FacePosX', 'FaceNegX', 'FacePosY', 'FaceNegY', 'FacePosZ', 'FaceNegZ')



def hexed(raw):
    return bytes(raw).hex() if isinstance(raw, (bytes, bytearray)) else None


def parameters(p, i):
    """What a material instance saves of its parameters: {'textures': {name: texture path or None}, 'scalars':
    {name: value}, 'vectors': {name: [r, g, b, a]}, 'guids': {name: its ExpressionGUID in hex}}."""
    out = dict(textures={}, scalars={}, vectors={}, guids={})
    for key, kind in (('TextureParameterValues', 'textures'), ('ScalarParameterValues', 'scalars'),
                      ('VectorParameterValues', 'vectors')):
        for row in p.structs(p.own(i, key)):
            name = row.get(('ParameterName', 0), {}).get('value')
            if name is None:
                continue
            value = row.get(('ParameterValue', 0), {}).get('value')
            if kind == 'textures':
                value = p.name(value) if isinstance(value, int) and value else None
            out[kind][name] = value
            guid = hexed(row.get(('ExpressionGUID', 0), {}).get('value'))
            if guid:
                out['guids'][name] = guid
    return out


def guid_list(raw):
    """A saved array of GUIDs (immutable structs, saved raw: a count, then 16 bytes each) as hex."""
    if not raw:
        return []
    from package import Reader
    r = Reader(raw)
    n = r.count()
    out = [bytes(r.take(16)).hex() for _ in range(n)]
    if r.pos != r.end:
        raise ValueError('a GUID array of the wrong size')
    return out


def expressions(p, material):
    """{parameter name: dict(cls, guid, default)} of a Material's parameter expressions (its children the cooker
    keeps: texture samples, scalars, vectors, static switches and masks)."""
    out = {}
    for child in p.children.get(material, []):
        cls = p.cls(child)
        if not (cls.startswith('MaterialExpression') and 'Parameter' in cls):
            continue
        name = p.own(child, 'ParameterName')
        if not name:
            continue
        default = p.own(child, 'Texture') if 'Texture' in cls else p.own(child, 'DefaultValue')
        if 'Texture' in cls:
            default = p.name(default) if isinstance(default, int) and default else None
        elif isinstance(default, (bytes, bytearray)):
            default = hexed(default)
        out[name] = dict(cls=cls[len('MaterialExpression'):], guid=hexed(p.own(child, 'ExpressionGUID')),
                         default=default)
    return out


def material_record(p, i):
    """A material's record: what the audits ask of it (MATERIAL_FLAGS and the usage flags of a Material, an
    instance's parent, own permutation, parameters, physical material and GUID lists, the compiled resource's ID and
    textures where it has one)."""
    import materials
    import shader_cache
    cls = p.cls(i)
    own = p.properties(i)[0]
    rec = dict(cls=cls, size=p.exports[i - 1]['size'], saved=[k for k, slot in own if slot == 0])
    phys = p.own(i, 'PhysMaterial')
    rec['phys'] = p.name(phys) if isinstance(phys, int) and phys else None
    rec['refGuids'] = guid_list(p.own(i, 'ReferencedTextureGuids'))
    if cls == 'Material':
        for key in MATERIAL_FLAGS:
            rec[key] = p.own(i, key)
        rec['usage'] = sorted(k for k, slot in own if k.startswith('bUsedWith') and own[(k, slot)]['value'])
        rec['resource'] = shader_cache.guid_text(materials.resource_id(p, i))
        rec['compiled'] = [p.name(t) if t else None for t in materials.resource_textures(p, i)]
        rec['expressions'] = expressions(p, i)
        return rec
    parent = p.own(i, 'Parent', 0) or 0
    rec['parent'] = p.name(parent) if parent else None
    rec['parentImported'] = parent < 0
    if cls == 'MaterialInstanceConstant':
        rec.update(parameters(p, i))
        perm = materials.static_parameters(p, i)
        if perm is not None:
            rec['permutation'] = dict(base=shader_cache.guid_text(perm['base']),
                                      switches=[[n, v, o] for n, v, o in perm['switches']])
            rec['compiled'] = [p.name(t) if t else None for t in materials.resource_textures(p, i)]
    return rec


def texture_record(p, i):
    """A texture's record: TEXTURE_FIELDS as it or its archetypes save them (the class's default where unsaved), its
    size, UnpackMin and UnpackMax as saved, its LightingGuid, and its mips (how many, kept in the package, in a
    texture cache, unused); a cube's faces."""
    import native_fields
    rec = dict(cls=p.cls(i), saved=[k for k, slot in p.properties(i)[0] if slot == 0])
    for field, key, default in TEXTURE_FIELDS:
        rec[field] = p.effective(i, key, default)
    props = p.properties(i)[0]
    for key in ('UnpackMin', 'UnpackMax'):
        got = {slot: v['value'] for (k, slot), v in props.items() if k == key}
        if got:
            rec[key] = [got.get(k) for k in range(4)]
    rec['lightingGuid'] = hexed(p.own(i, 'LightingGuid'))
    if rec['cls'] == 'TextureCube':
        faces = [p.own(i, f, 0) for f in FACES]
        rec['faces'] = [p.name(f) if f else None for f in faces]
        rec['size'] = [p.effective(faces[0], 'SizeX'), p.effective(faces[0], 'SizeY')] if faces[0] > 0 else None
        rec['format'] = p.effective(faces[0], 'Format') if faces[0] > 0 else None
        return rec
    rec['size'] = [p.effective(i, 'SizeX'), p.effective(i, 'SizeY')]
    r = p.native(i)
    native_fields.bulk_record(r)                     # the source art: empty when cooked
    mips = Counter()
    inline_bytes = 0
    for _ in range(r.count()):
        b = native_fields.bulk_record(r)
        r.unpack('2i')
        if b['flags'] & 32 or b['bytes'] <= 0:
            mips['unused'] += 1
        elif b['inline']:
            mips['inline'] += 1
            inline_bytes += b['bytes']
        else:
            mips['cached'] += 1
    rec['mips'] = dict(mips, inlineBytes=inline_bytes)
    return rec


def mesh_record(p, i):
    """A mesh's record: its first level of detail's triangles, vertices, sections (each with its material) and UV sets,
    its levels of detail, its box (the longest side, in units), its lightmap resolution and coordinate index, its
    simple collision's pieces by shape and the line, box and rigid-body checks as saved (unsaved: on)."""
    import collision
    import mesh
    m = mesh.read_mesh(p, i)
    bounds = m['bounds']
    rec = dict(cls=p.cls(i), triangles=len(m['indices']) // 3, vertices=len(m['positions']) // 3, lods=m['lods'],
               uvs=len(m['uvs']), sections=[p.name(s['material']) if s['material'] else None for s in m['sections']],
               slots=[s['slot'] for s in m['sections']], longest=round(2 * max(bounds[3:6]), 1),
               lightmapResolution=p.effective(i, 'LightMapResolution'),
               lightmapCoordinate=p.effective(i, 'LightMapCoordinateIndex'),
               collision=collision.shape_counts(p, i),
               simple={k: p.own(i, k) for k in ('UseSimpleLineCollision', 'UseSimpleBoxCollision',
                                               'UseSimpleRigidBodyCollision')})
    return rec


def component_record(p, i, meshes):
    """A placed mesh component's record: its kind (plain, debris, fracturing, instanced), its mesh, the material each of its
    mesh's sections draws with (the component's own Materials over the mesh's), and its lightmap's texels (its first
    level of detail's coordinate scale times its atlas's size) where it has one."""
    import lighting_records
    cls = p.cls(i)
    kind = ('debris' if cls == DEBRIS else 'plain' if cls in PLAIN else 'fracturing' if cls in FRACTURING
            else 'instanced')
    ref = p.effective(i, 'StaticMesh', 0) or 0
    rec = dict(cls=cls, kind=kind, mesh=p.name(ref) if ref else None)
    if ref <= 0:
        return rec
    if ref not in meshes:
        try:
            meshes[ref] = mesh_record(p, ref)
        except (ValueError, KeyError, IndexError) as error:
            meshes[ref] = dict(cls=p.cls(ref), error=str(error)[:160])
    m = meshes[ref]
    own = [p.name(x) if x else None for x in p.refs(p.effective(i, 'Materials'))]
    if 'sections' in m:
        rec['materials'] = [own[s] if s < len(own) and own[s] else m['sections'][k] for k, s in enumerate(m['slots'])]
    try:
        lods = lighting_records.component_record(p, i)['lods']
    except (ValueError, KeyError, IndexError):
        lods = []
    lm = lods[0]['lightmap'] if lods else {}
    if lm.get('type') == 2 and lm['slots'][0]['index'] > 0:
        atlas = lm['slots'][0]['index']
        w, h = p.effective(atlas, 'SizeX', 0), p.effective(atlas, 'SizeY', 0)
        rec['lightmap'] = [round(lm['coordinateScale'][0] * w), round(lm['coordinateScale'][1] * h)]
    elif lm.get('type') == 1:
        rec['lightmap'] = 'vertex'
    return rec


def chain(materials, path, limit=32):
    """[path, its parent, ..., its root] by the merged records (the root a Material, or the first parent no map
    holds)."""
    out = [path]
    while len(out) < limit:
        rec = materials.get(out[-1])
        parent = rec.get('parent') if rec else None
        if not parent or parent in out:
            return out
        out.append(parent)
    return out


def shader_maps(cache, base):
    """[dict(index, switches, factories: {vertex factory: shaders})] of a base material ID's compiled shader maps."""
    out = []
    for m in cache.by_base.get(_raw(base), []):
        refs = cache.shader_refs(m)
        out.append(dict(index=m.index, switches=[[n, v, o] for n, v, o in m.switches],
                        factories={f: len(s) for f, s in sorted(refs.items()) if f not in ('', 'None')}))
    return out


def _raw(base):
    import struct
    return struct.pack('<4I', *(int(base[k:k + 8], 16) for k in range(0, 32, 8)))


def matched_map(cache, materials, path):
    """(how it matched, the index of the shader map a material draws with): material_programs.shader_key's rule, the
    nearest permutation up its parents (its static parameter set), else its root's resource ID with no switches; then
    material_programs.match. (None, None) when its root is no Material any map holds."""
    import material_programs
    found = None
    for link in chain(materials, path):
        rec = materials.get(link, {})
        if 'permutation' in rec:
            found = (_raw(rec['permutation']['base']), [tuple(s) for s in rec['permutation']['switches']])
            break
        if rec.get('cls') == 'Material':
            found = (_raw(rec['resource']), [])
    if found is None:
        return None, None
    base, switches = found
    how, m = material_programs.match(cache, base, switches)
    return how, (m.index if m is not None else None)


def uniform_defaults(cache, index):
    """{'textures': {parameter: index into the compiled texture list}, 'scalars': {name: default}, 'vectors': {name:
    default}} of a shader map's uniform expressions."""
    m = cache.maps[index]
    u = cache.uniforms(m)
    out = dict(textures={}, scalars={}, vectors={})
    for key in ('textures2d', 'texturesCube'):
        for e in u[key]:
            if e.kind == 'TextureParameter':
                out['textures'][e.fields['name']] = e.fields['index']
    for key in ('pixelScalars', 'vertexScalars'):
        for e in u[key]:
            for leaf in _leaves(e):
                if leaf.kind == 'ScalarParameter':
                    out['scalars'][leaf.fields['name']] = leaf.fields['default']
    for key in ('pixelVectors', 'vertexVectors'):
        for e in u[key]:
            for leaf in _leaves(e):
                if leaf.kind == 'VectorParameter':
                    out['vectors'][leaf.fields['name']] = leaf.fields['default']
                elif leaf.kind == 'ScalarParameter':
                    out['scalars'][leaf.fields['name']] = leaf.fields['default']
    return out


def _leaves(e):
    yield e
    for a in e.args:
        yield from _leaves(a)
