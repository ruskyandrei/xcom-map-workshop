"""A material of a model's own (model_file.py) written into the map being built: textures made from the model's
pictures, and an instance of a game material that draws with them. A proof of concept
(research/experiments/EXP-146-a-blender-model-in-the-game.md).

The game compiles no shaders, and a material whose shader is not in its shader cache draws as the default material
(EU-3). So a new material is an instance of one of the game's: a copy of a game instance (the skin's look, the
`base`) with its texture parameters pointed at new textures. The base here is an instance of PROP_Objects with no
shader permutation of its own (URB_Bar's ArcadeMachine: Diffuse, Normal, Spc_Ems_Mpc_Opc and the scalar EmsValue),
so the copy is its tagged properties alone.

A skin asks for it with `custom`:

  model     the model's id (made_shell_mesh.py's folder): the pictures are its material's
  hash      the first 16 hex digits of the model file's SHA-256 (as the mesh part's)
  material  which of the model's materials (left out, 0)
  size      the longest side the colour and normal textures are made at (left out, SIZE; a power of two, 64 to 2048);
            the packed texture is made at half
  glow      the instance's EmsValue: how bright its glowing parts are (left out, the base's)

What the pictures become (glTF's metal and roughness model against the game's older one, so by eye):

  Diffuse          the base colour, with the emission's colour where the model glows (the game's glow is the Diffuse
                   times the mask below); DXT1, sRGB
  Normal           the normal map with its green channel turned round (glTF's points up the picture, the game's
                   down); DXT1, linear, UnpackMin -1 as the game's
  Spc_Ems_Mpc_Opc  red the shine (1 - roughness, raised where metallic), green the glow mask (the emission's
                   brightest channel), blue nothing; DXT1, linear

Each texture is a Texture2D with every mip in the map, never streamed, laid out as the game's own (read from
URB_Bar's ArcadeMachine textures: the mips down to 4 x 4 three times over, MipTailBaseIdx the last mip's number).
"""
import hashlib
import io
import struct

import numpy as np

import dxt1
import made_shell_mesh
import model_file

SIZE = 1024
SIZES = (64, 128, 256, 512, 1024, 2048)
FIELDS = {'model', 'hash', 'material', 'size', 'glow'}
ROLES = ('Diffuse', 'Normal', 'Spc_Ems_Mpc_Opc')
SUFFIX = dict(Diffuse='DIF', Normal='NRM', Spc_Ems_Mpc_Opc='SPC')


def check(custom):
    """Why a skin's `custom` can't be made, or None."""
    if not isinstance(custom, dict) or set(custom) - FIELDS:
        return 'its custom is {model, hash, material?, size?, glow?}'
    if not made_shell_mesh._valid_id(custom.get('model')):
        return "its custom's model is an id"
    if not isinstance(custom.get('hash'), str):
        return "its custom's hash is the model file's"
    if custom.get('size', SIZE) not in SIZES:
        return "its custom's size is one of %s" % ', '.join(map(str, SIZES))
    m = custom.get('material', 0)
    if not (isinstance(m, int) and not isinstance(m, bool) and m >= 0):
        return "its custom's material is a number"
    g = custom.get('glow')
    if g is not None and not (isinstance(g, (int, float)) and not isinstance(g, bool) and 0 <= g <= 100):
        return "its custom's glow is 0 to 100"
    return None


# ---------------------------------------------------------------- the pictures
def _picture(image, size):
    """A picture's bytes (PNG or JPEG) as (size, size, 3) floats in 0..1 (its alpha dropped)."""
    from PIL import Image
    with Image.open(io.BytesIO(image['data'])) as im:
        im = im.convert('RGB')
        if im.size != (size, size):
            im = im.resize((size, size), Image.LANCZOS if max(im.size) < size else Image.BOX)
        return np.asarray(im, np.float64) / 255.0


def pictures(custom):
    """{role: (size, size, 3) floats} of the three textures the instance takes, from the model's material's
    pictures (the module's notes). ValueError where the model or its material can't be read."""
    path = made_shell_mesh.path_of(custom['model'])
    if path is None or not path.is_file():
        raise ValueError("the model %s is not in the models' folder" % custom['model'])
    if made_shell_mesh.file_hash(path) != custom['hash']:
        raise ValueError("the model %s's file is not the one the skin was made with" % custom['model'])
    model = model_file.read(path)
    index = custom.get('material', 0)
    if index >= len(model['materials']):
        raise ValueError('the model %s has no material %d' % (custom['model'], index))
    material = model['materials'][index]
    size = custom.get('size', SIZE)
    half = max(size // 2, 64)

    def role(name, at, default):
        if name not in material['images']:
            return np.full((at, at, 3), default, np.float64)
        return _picture(model['images'][material['images'][name]], at)
    f = material['factors']
    base = role('baseColor', size, 1.0) * np.array(f['baseColor'][:3], np.float64)
    glow = role('emissive', size, 1.0) * np.array(f['emissive'], np.float64)
    if 'emissive' not in material['images'] and not any(f['emissive']):
        glow = np.zeros_like(base)
    diffuse = np.clip(np.maximum(base, glow), 0.0, 1.0)
    normal = role('normal', size, (0.5, 0.5, 1.0))
    normal[:, :, 1] = 1.0 - normal[:, :, 1]
    mr = role('metallicRoughness', half, 1.0)
    rough, metal = mr[:, :, 1] * f['roughness'], mr[:, :, 2] * f['metallic']
    glow_half = role('emissive', half, 1.0) * np.array(f['emissive'], np.float64) if glow.any() else np.zeros((half, half, 3))
    packed = np.zeros((half, half, 3))
    packed[:, :, 0] = np.clip((1.0 - rough) * (0.35 + 0.65 * metal), 0.0, 1.0)
    packed[:, :, 1] = np.clip(glow_half.max(2), 0.0, 1.0)
    return dict(Diffuse=diffuse, Normal=normal, Spc_Ems_Mpc_Opc=packed)


def mip_chain(image, normal=False):
    """[(width, height, DXT1 bytes)] of a square picture whose side is a power of two: each mip the mean of four
    texels of the one before (a normal map's made unit length again), down to one texel; the two under 4 x 4 are
    saved as one block, as the game's are."""
    out = []
    level = image
    while True:
        side = level.shape[0]
        block = level if side >= 4 else np.repeat(np.repeat(level, 4 // side, 0), 4 // side, 1)
        out.append((max(side, 4), max(side, 4), dxt1.encode_blocks(dxt1.image_blocks(block).reshape(-1, 16, 3))))
        if side == 1:
            return out
        level = level.reshape(side // 2, 2, side // 2, 2, 3).mean((1, 3))
        if normal:
            v = level * 2.0 - 1.0
            length = np.linalg.norm(v, axis=2, keepdims=True)
            level = (v / np.where(length > 1e-9, length, 1.0)) * 0.5 + 0.5


# ---------------------------------------------------------------- the exports
def _tag(g, name, kind, size, index=0):
    return struct.pack('<iiiiii', g.name(name), 0, g.name(kind), 0, size, index)


def texture_data(g, mips, role, net, at):
    """A texture export's data for a place at the logical offset `at` (each mip's record saves its own position):
    the net index, the properties as the game's textures of the role save them (without a texture cache: NeverStream
    in its place), the native data with every mip in the package."""
    side = mips[0][0]
    out = bytearray(struct.pack('<i', net))
    for name in ('SizeX', 'SizeY', 'OriginalSizeX', 'OriginalSizeY'):
        out += _tag(g, name, 'IntProperty', 4) + struct.pack('<i', side)
    out += _tag(g, 'Format', 'ByteProperty', 8) + struct.pack('<iiii', g.name('EPixelFormat'), 0, g.name('PF_DXT1'), 0)
    out += _tag(g, 'MipTailBaseIdx', 'IntProperty', 4) + struct.pack('<i', len(mips) - 1)
    if role != 'Diffuse':
        out += _tag(g, 'SRGB', 'BoolProperty', 0) + b'\x00'
    out += _tag(g, 'NeverStream', 'BoolProperty', 0) + b'\x01'
    out += _tag(g, 'CompressionNoAlpha', 'BoolProperty', 0) + b'\x01'
    if role == 'Normal':
        for k in range(3):
            out += _tag(g, 'UnpackMin', 'FloatProperty', 4, k) + struct.pack('<f', -1.0)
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


def add(g, p, base, custom, walker):
    """The custom material made in the map being grown (`g`, a package_grow.Grower over the map `p`): three textures
    and a copy of the instance `base` (an export of the map: the skin's look's material) that names them, all
    top-level objects named from the model and its file's hash. Returns dict(material: the instance's export,
    textures {role: export}, bytes: what they add to the map). ValueError where the base can't take them."""
    import props as legacy_props
    if base <= 0 or p.cls(base) != 'MaterialInstanceConstant':
        raise ValueError("a custom skin's look names a material instance the map holds (not %s)" % (
            p.cls(base) if base else 'nothing'))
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
        raise ValueError('the base instance %s sets no texture for %s' % (p.name(base), ', '.join(missing)))
    made = pictures(custom)
    stem = 'XMW_%s_%s' % (custom['model'].replace('-', '_'), custom['hash'][:8])
    template = struct.unpack_from('<i', data, slots['Diffuse']['value'])[0]
    if template <= 0 or p.cls(template) != 'Texture2D':
        raise ValueError("the base instance %s's Diffuse is no texture of the map's" % p.name(base))
    entry = g.entries[template - 1]
    cls, flags = entry.get('<i', 0), entry.get('<Q', 24)
    textures, added = {}, 0
    for role in ROLES:
        mips = mip_chain(made[role], normal=role == 'Normal')
        body = texture_data(g, mips, role, g.next_net_index(0), g.next_offset())
        textures[role] = g.new_export(cls, 0, '%s_%s' % (stem, SUFFIX[role]), body, flags=flags, number=0)
        struct.pack_into('<i', data, slots[role]['value'], textures[role])
        added += len(body)
    if custom.get('glow') is not None:
        row = next((r for r in arrays.get('ScalarParameterValues[0]', []) if r['name'] == 'EmsValue'), None)
        if row is None or row['kind'] != 'FloatProperty':
            raise ValueError('the base instance %s sets no EmsValue to change' % p.name(base))
        struct.pack_into('<f', data, row['value'], float(custom['glow']))
    if 'guid' in arrays:
        data[arrays['guid']:arrays['guid'] + 16] = hashlib.md5((stem + '|lighting').encode()).digest()
    own = g.entries[base - 1]
    struct.pack_into('<i', data, 0, g.next_net_index(0))
    material = g.new_export(own.get('<i', 0), 0, stem, bytes(data), flags=own.get('<Q', 24), number=0)
    return dict(material=material, textures=textures, bytes=added + len(data))
