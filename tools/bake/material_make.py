"""A placed model's materials written into the map being built (the asset library plan, 8.2 to 8.4): for each of its
slots, textures made from the model's own pictures (its .glb's, as the build captured it) and an instance of a game
material that draws with them. First played as a proof (research/experiments/EXP-146-a-blender-model-in-the-game.md);
L0's audits (F-433) fixed what its textures carry.

The game compiles no shaders, and a material whose shader is not in its shader cache draws as the default material
(EU-3). So a model's material is a copy of a game instance: the control (material_control.resolve: URB_Bar's
ArcadeMachine.Materials.ArcadeMachine, an instance of PROP_Objects with no shader permutation of its own, which reads
Diffuse, Normal, Spc_Ems_Mpc_Opc and the scalar EmsValue), its texture parameters pointed at the new textures. A map that
is not URB_Bar has the control brought in by the Build's staging (transplant, wall_faces.skin_donors), as a made shape's
skin of another map is.

What a slot's pictures become (glTF's metal and roughness model against the game's older one; the plan's 8.4):

  Diffuse          the base colour times its factor times the vertex colours (model_slots: one colour into the
                   factor, varying ones painted through the texture coordinates), and where the model glows the
                   emission's hue at full value (the game's glow is the Diffuse times the mask below by EmsValue,
                   F-483: model_slots.glow_colour), filtered in linear light and stored sRGB: DXT1, TC_Default,
                   TEXTUREGROUP_World (both the class's defaults, saved as the game saves them: not)
  Normal           the normal map with its green channel turned round (glTF's points up the picture, the game's
                   down), each mip's normals made unit length again: DXT1, linear (SRGB false), TC_Normalmap,
                   TEXTUREGROUP_WorldNormalMap, UnpackMin -1 on its first three channels, as the game's own
  Spc_Ems_Mpc_Opc  red the shine (1 - roughness, raised where metallic: model_slots.shine), green the glow mask (the
                   emission's brightest channel, its factor and strength applied, clipped to 1), blue nothing: values
                   filtered as they are and stored sRGB as the game's packed masks are
                   (514 of 516 for PROP_Objects, F-433), each value v saved as the sRGB code of v, so the shader, which
                   reads the texture through sRGB, reads v: DXT1, TC_Default, World
  EmsValue         the slot's glow strength, 1 unless its record says (the proof's 3 clipped: the plan's 8.4)

Sides: a power of two from MIN_SIDE up to the role's limit (LIMITS: 1024 colour and normal, 512 the packed mask; F-388's
cap for the world groups), the largest under the longer side of the role's largest picture; square in this stage
(a rectangular picture is stretched to the square; rectangles are a later stage's). A role with no picture is made at
MIN_SIDE of its constant. Every mip in the map, never streamed (`NeverStream`, no texture cache), laid out as the proof's
played: each mip down to 1 by 1, the ones under 4 by 4 saved as one 4 by 4 block each, MipTailBaseIdx the last mip's
number. Mips are encoded by the threaded dxt1.encode_mips and kept under <cache>/materials/custom/<key>/ (cached), the
key a SHA-256 of what they are made from (the pictures' bytes, the factors, the side, the role and WRITER_VERSION), so
an asset placed again, in any map, encodes nothing.

    slot_textures(model, source)  {role: dict(key, side, make)}: what a slot's textures are made from (`source` the
                                  file's material index, None for triangles with none: white, flat, dull; the
                                  model's vertex colours, where it has any, those of the slot's triangles)
    encoded(cache, role, key, make, pool)
                                  [(width, height, DXT1 bytes)] a texture's mips, from the cache or made and kept
    texture_data(g, mips, role, net, at)
                                  a Texture2D's export data
    instance_data(g, p, base, walker, textures, net, stem, glow)
                                  the control's copy, naming `textures` ({role: export}), EmsValue `glow` (1), a
                                  lighting GUID of its own
"""
import hashlib
import json
import os
import struct
import tempfile
from pathlib import Path

import numpy as np

import dxt1
import model_slots
from model_slots import to_linear, to_srgb  # noqa: F401  (this module's names since the proof)

WRITER_VERSION = 2          # 2: the glow's hue in the Diffuse, vertex colours (the asset library's L1c)
ROLES = ('Diffuse', 'Normal', 'Spc_Ems_Mpc_Opc')
SUFFIX = dict(Diffuse='DIF', Normal='NRM', Spc_Ems_Mpc_Opc='SPC')
LIMITS = dict(Diffuse=1024, Normal=1024, Spc_Ems_Mpc_Opc=512)
MIN_SIDE = 64
GLOW = model_slots.GLOW     # the instance's EmsValue unless the slot's record gives its glow
FOLDER = ('materials', 'custom')
# what each role's texture saves beyond its sizes and format, as the game's own of the role save it (F-433): a colour
# texture and a packed mask save none (sRGB on, TC_Default and TEXTUREGROUP_World are the class's defaults)
ROLE_PROPERTIES = dict(
    Diffuse=dict(srgb=True, compression=None, group=None, unpack=None),
    Normal=dict(srgb=False, compression='TC_Normalmap', group='TEXTUREGROUP_WorldNormalMap', unpack=-1.0),
    Spc_Ems_Mpc_Opc=dict(srgb=True, compression=None, group=None, unpack=None))


# ---------------------------------------------------------------- the pictures
_picture = model_slots.picture


def side_of(role, images):
    """The role's side (the module's notes) for the pictures `images` ([model_file image]) it is made from."""
    longest = max([max(int(i.get('width') or 0), int(i.get('height') or 0)) for i in images] or [0])
    side = MIN_SIDE
    while side * 2 <= min(longest, LIMITS[role]):
        side *= 2
    return side


def slot_textures(model, source):
    """{role: dict(key, side, make)} of a slot (the module's notes): `make()` gives the top mip as the role's values,
    colour in linear light, the normal as unit vectors in 0..1, the mask as its values."""
    material = model_slots.material_of(model, source)
    images = model['images']
    f = model_slots.factors(material)
    named = (material or {}).get('images') or {}

    def pic(name):
        return images[named[name]] if name in named else None

    def digest(*pics):
        return [hashlib.sha256(p['data']).hexdigest() if p else None for p in pics]
    base, glow, normal, mr = pic('baseColor'), pic('emissive'), pic('normal'), pic('metallicRoughness')
    glows = glow is not None or any(f['emissive'])
    colours = model_slots.vertex_colours(model, source)
    factor = np.array(f['baseColor'][:3], np.float64)
    painted = None
    if colours is not None and colours[0] == 'one':
        factor = factor * np.array(colours[1])
    elif colours is not None:
        painted = colours
    sides = dict(Diffuse=side_of('Diffuse', [p for p in (base, glow) if p]),
                 Normal=side_of('Normal', [p for p in (normal,) if p]),
                 Spc_Ems_Mpc_Opc=side_of('Spc_Ems_Mpc_Opc', [p for p in (mr, glow) if p]))
    if painted is not None:
        sides['Diffuse'] = max(sides['Diffuse'], min(model_slots.colour_side(len(painted[1])), LIMITS['Diffuse']))

    def colour(p, side, default):
        return to_linear(_picture(p['data'], side)) if p else np.full((side, side, 3), default, np.float64)

    def emission(side):
        return colour(glow, side, 1.0) * np.array(f['emissive'], np.float64)

    def diffuse():
        s = sides['Diffuse']
        lit = colour(base, s, 1.0) * factor
        if painted is not None:
            lit = lit * model_slots.paint_colours(painted[1], painted[2], s)[0]
        if not glows:
            return np.clip(lit, 0.0, 1.0)
        return model_slots.glow_colour(lit, emission(s))[0]

    def normal_map():
        s = sides['Normal']
        if normal is None:
            out = np.zeros((s, s, 3))
            out[:, :, 2] = 1.0
            return out * 0.5 + 0.5
        n = _picture(normal['data'], s)
        n[:, :, 1] = 1.0 - n[:, :, 1]
        return _unit(n)

    def mask():
        s = sides['Spc_Ems_Mpc_Opc']
        values = _picture(mr['data'], s) if mr else np.ones((s, s, 3))
        out = np.zeros((s, s, 3))
        out[:, :, 0] = model_slots.shine(values[:, :, 1] * f['roughness'], values[:, :, 2] * f['metallic'])
        if glows:
            out[:, :, 1] = model_slots.glow_colour(np.zeros((s, s, 3)), emission(s))[1]
        return out
    painted_key = None
    if painted is not None:
        painted_key = hashlib.sha256(np.ascontiguousarray(painted[1], np.float64).tobytes()
                                     + np.ascontiguousarray(painted[2], np.float64).tobytes()).hexdigest()
    inputs = dict(Diffuse=(diffuse, dict(pictures=digest(base, glow), base=[float(v) for v in factor],
                                         glow=f['emissive'] if glows else None, painted=painted_key)),
                  Normal=(normal_map, dict(pictures=digest(normal))),
                  Spc_Ems_Mpc_Opc=(mask, dict(pictures=digest(mr, glow), roughness=f['roughness'], metallic=f['metallic'],
                                              glow=f['emissive'] if glows else None)))
    out = {}
    for role, (make, what) in inputs.items():
        key = hashlib.sha256(json.dumps([WRITER_VERSION, role, sides[role], what], sort_keys=True).encode()).hexdigest()
        out[role] = dict(key=key, side=sides[role], make=make)
    return out


def _unit(n):
    """Codes 0..1 of vectors made unit length again (a flat normal where one is nothing)."""
    v = n * 2.0 - 1.0
    length = np.linalg.norm(v, axis=2, keepdims=True)
    flat = np.zeros_like(v)
    flat[:, :, 2] = 1.0
    return np.where(length > 1e-9, v / np.where(length > 1e-9, length, 1.0), flat) * 0.5 + 0.5


def levels(role, top):
    """Each mip's codes in 0..1 as the texture stores them, down to 1 by 1: colour halved in linear light then
    stored sRGB, a normal map's vectors halved and made unit again, a mask's values halved and stored sRGB."""
    out, level = [], top
    while True:
        out.append(_unit(level) if role == 'Normal' else to_srgb(level))
        side = level.shape[0]
        if side == 1:
            return out
        level = level.reshape(side // 2, 2, side // 2, 2, 3).mean((1, 3))


def encode(role, top, pool=None):
    """[(width, height, DXT1 bytes)] (the module's notes: under 4 by 4 one 4 by 4 block)."""
    images = []
    for level in levels(role, top):
        side = level.shape[0]
        images.append(level if side >= 4 else np.repeat(np.repeat(level, 4 // side, 0), 4 // side, 1))
    blocks = dxt1.encode_mips(images, pool)
    return [(max(i.shape[1], 4), max(i.shape[0], 4), b) for i, b in zip(images, blocks)]


def _cache_file(cache, key):
    return Path(cache).joinpath(*FOLDER, key, 'mips')


def encoded(cache, role, key, make, pool=None):
    """A texture's mips (encode), read from the cache under `key` or made and kept there (None: kept nowhere). An
    entry cut off or of another writer is made again."""
    path = _cache_file(cache, key) if cache else None
    if path is not None:
        try:
            raw = path.read_bytes()
            head, _, body = raw.partition(b'\n')
            meta = json.loads(head)
            if meta.get('version') == WRITER_VERSION and meta.get('key') == key and meta.get('role') == role:
                out, at = [], 0
                for w, h, n in meta['mips']:
                    out.append((w, h, body[at:at + n]))
                    at += n
                if at == len(body) and all(len(b) == n for (_, _, b), (_, _, n) in zip(out, meta['mips'])):
                    return out
        except (OSError, ValueError, KeyError, TypeError):
            pass
    mips = encode(role, make(), pool)
    if path is not None:
        head = json.dumps(dict(version=WRITER_VERSION, key=key, role=role,
                               mips=[[w, h, len(b)] for w, h, b in mips])).encode() + b'\n'
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            fd, temp = tempfile.mkstemp(dir=path.parent, prefix='.mips-')
            with os.fdopen(fd, 'wb') as out:
                out.write(head + b''.join(b for _, _, b in mips))
            os.replace(temp, path)
        except OSError:
            pass        # (a cache that can't be written costs only the next build's encoding)
    return mips


# ---------------------------------------------------------------- the exports
def _tag(g, name, kind, size, index=0):
    return struct.pack('<iiiiii', g.name(name), 0, g.name(kind), 0, size, index)


def _enum(g, name, enum, value):
    return _tag(g, name, 'ByteProperty', 8) + struct.pack('<iiii', g.name(enum), 0, g.name(value), 0)


def texture_data(g, mips, role, net, at):
    """A texture export's data for a place at the logical offset `at` (each mip's record saves its own position):
    the net index, the properties as the game's textures of the role save them (ROLE_PROPERTIES; without a texture
    cache: NeverStream in its place), the native data with every mip in the package."""
    rp = ROLE_PROPERTIES[role]
    side = mips[0][0]
    out = bytearray(struct.pack('<i', net))
    for name in ('SizeX', 'SizeY', 'OriginalSizeX', 'OriginalSizeY'):
        out += _tag(g, name, 'IntProperty', 4) + struct.pack('<i', side)
    out += _enum(g, 'Format', 'EPixelFormat', 'PF_DXT1')
    out += _tag(g, 'MipTailBaseIdx', 'IntProperty', 4) + struct.pack('<i', len(mips) - 1)
    if not rp['srgb']:
        out += _tag(g, 'SRGB', 'BoolProperty', 0) + b'\x00'
    out += _tag(g, 'NeverStream', 'BoolProperty', 0) + b'\x01'
    out += _tag(g, 'CompressionNoAlpha', 'BoolProperty', 0) + b'\x01'
    if rp['unpack'] is not None:
        for k in range(3):
            out += _tag(g, 'UnpackMin', 'FloatProperty', 4, k) + struct.pack('<f', rp['unpack'])
    if rp['compression']:
        out += _enum(g, 'CompressionSettings', 'TextureCompressionSettings', rp['compression'])
    if rp['group']:
        out += _enum(g, 'LODGroup', 'TextureGroup', rp['group'])
    out += struct.pack('<ii', g.name('None'), 0)
    out += struct.pack('<iiii', 0, 0, 0, at + len(out) + 16)            # the source art: none
    out += struct.pack('<i', len(mips))
    digest = hashlib.sha256(b'XComMapEd model texture|' + role.encode())
    for width, height, pixels in mips:
        out += struct.pack('<iiii', 0, len(pixels), len(pixels), at + len(out) + 16)
        out += pixels + struct.pack('<ii', width, height)
        digest.update(pixels)
    out += digest.digest()[:16] + struct.pack('<3i', 0, 1, 0)
    return bytes(out)


def _elements(walker, data, at, size):
    """The elements of an array of parameter structs whose value lies at data[at:at + size]: [dict(name, value: the
    offset of its ParameterValue's value, kind)]."""
    count = struct.unpack_from('<i', data, at)[0]
    pos, stop, out = at + 4, at + size, []
    for _ in range(count):
        row = dict(name=None, value=None, kind=None)
        gen = walker.walk(bytes(data), pos, stop)
        try:
            while True:
                prop, kind, _sub, v, _size = next(gen)
                if prop == 'ParameterName[0]':
                    index, number = struct.unpack_from('<ii', data, v)
                    row['name'] = walker.names[index] + ('_%d' % (number - 1) if number else '')
                elif prop == 'ParameterValue[0]':
                    row['value'], row['kind'] = v, kind
        except StopIteration as done:
            pos = done.value
        out.append(row)
    return out


def control_rows(g, p, base, walker):
    """(data, rows) of the control instance `base` (an export of the map): its data as the grower holds it, and the
    offsets of its texture parameters' values ({role: offset}), its EmsValue's and its LightingGuid's. ValueError
    where it is not the control the module's notes name."""
    import props as legacy_props
    if base <= 0 or p.cls(base) != 'MaterialInstanceConstant':
        raise ValueError("a model's material is copied from a material instance the map holds (not %s)"
                         % (p.cls(base) if base else 'nothing'))
    e = p.exports[base - 1]
    start = legacy_props.props_start(p.data, e, p.names) - e['off']
    data = bytearray(g.export_data(base))
    arrays = {}
    for prop, kind, _sub, v, size in walker.walk(bytes(data), start, len(data)):
        if kind == 'ArrayProperty' and prop in ('TextureParameterValues[0]', 'ScalarParameterValues[0]'):
            arrays[prop] = _elements(walker, data, v, size)
        elif prop == 'LightingGuid[0]':
            arrays['guid'] = v
    slots = {row['name']: row for row in arrays.get('TextureParameterValues[0]', [])}
    missing = [role for role in ROLES if role not in slots or slots[role]['kind'] != 'ObjectProperty']
    if missing:
        raise ValueError('the control instance %s sets no texture for %s' % (p.name(base), ', '.join(missing)))
    ems = next((r for r in arrays.get('ScalarParameterValues[0]', []) if r['name'] == 'EmsValue'), None)
    if ems is None or ems['kind'] != 'FloatProperty':
        raise ValueError('the control instance %s sets no EmsValue' % p.name(base))
    return data, dict(textures={role: slots[role]['value'] for role in ROLES}, ems=ems['value'], guid=arrays.get('guid'))


def instance_data(g, p, base, walker, textures, net, stem, glow=GLOW):
    """The control's copy (its data) for a slot: its texture parameters `textures` ({role: export}), EmsValue `glow`
    (the slot's glow strength, GLOW unless its record gives one), a lighting GUID of its own (from `stem`), net index
    `net`."""
    data, rows = control_rows(g, p, base, walker)
    for role in ROLES:
        struct.pack_into('<i', data, rows['textures'][role], textures[role])
    struct.pack_into('<f', data, rows['ems'], float(glow))
    if rows['guid'] is not None:
        data[rows['guid']:rows['guid'] + 16] = hashlib.md5((stem + '|lighting').encode()).digest()
    struct.pack_into('<i', data, 0, net)
    return bytes(data)


def control_texture(g, p, base, walker):
    """The control's Diffuse texture (an export of the map): the entry a new texture's is copied from."""
    data, rows = control_rows(g, p, base, walker)
    template = struct.unpack_from('<i', data, rows['textures']['Diffuse'])[0]
    if template <= 0 or p.cls(template) != 'Texture2D':
        raise ValueError("the control instance %s's Diffuse is no texture of the map's" % p.name(base))
    return template


__all__ = ['GLOW', 'LIMITS', 'MIN_SIDE', 'ROLES', 'ROLE_PROPERTIES', 'SUFFIX', 'WRITER_VERSION', 'control_rows',
           'control_texture', 'encode', 'encoded', 'instance_data', 'levels', 'side_of', 'slot_textures', 'texture_data',
           'to_linear', 'to_srgb']
