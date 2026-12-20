"""A placed model's materials written into the map being built (the asset library plan, 8.2 to 8.4): for each of its
slots, textures made from the model's own pictures (its .glb's, as the build captured it) and an instance of a game
material that draws with them. First played as a proof (research/experiments/EXP-146-a-blender-model-in-the-game.md);
L0's audits (F-433) fixed what its textures carry; L1d added the bases beyond PROP_Objects (material_bases.py), DXT5
textures for an alpha the game reads (dxt5.py) and instances written from a recipe (material_recipe.py).

The game compiles no shaders, and a material whose shader is not in its shader cache draws as the default material
(EU-3). So a model's material is an instance of a game master with no permutation of its own: the control
(material_control.resolve: URB_Bar's ArcadeMachine.Materials.ArcadeMachine, an instance of PROP_Objects) copied with its
texture parameters pointed at the new textures (`instance_data`, the played route), or an instance of the slot's base
written from names and values (material_recipe.instance). A map that is not URB_Bar has the control, or the recipe's
master, brought in by the Build's staging (transplant, wall_faces.skin_donors), as a made shape's skin of another map is.

What a slot's pictures become (glTF's metal and roughness model against the game's older one; the plan's 8.4), by role
(a role is a kind of texture; the base names the parameter each fills, material_bases.BASES):

  Diffuse          the base colour times its factor times the vertex colours (model_slots: one colour into the
                   factor, varying ones painted through the texture coordinates), and where the model glows the
                   emission's hue at full value (the game's glow is the Diffuse times the mask below by EmsValue,
                   F-483: model_slots.glow_colour), filtered in linear light and stored sRGB: DXT1, TC_Default,
                   TEXTUREGROUP_World (both the class's defaults, saved as the game saves them: not). Where its base
                   reads an alpha from it (PROP_DifOpc_Nrm's cut-out, PROP_DifEms_Nrm's glow) DXT5, the alpha linear,
                   with no CompressionNoAlpha (the install's DXT5 colour textures save none: F-690)
  Normal           the normal map with its green channel turned round (glTF's points up the picture, the game's
                   down), its x and y times the file's normal scale where it gives one (glTF's normalTexture.scale,
                   before the normal is made unit), each mip's normals made unit length again: DXT1, linear (SRGB
                   false), TC_Normalmap, TEXTUREGROUP_WorldNormalMap, UnpackMin -1 on its first three channels, as the
                   game's own
  Spc_Ems_Mpc_Opc  red the shine (1 - roughness, raised where metallic: model_slots.shine), green the glow mask (the
                   emission's brightest channel, its factor and strength applied, clipped to 1), blue nothing: values
                   filtered as they are and stored sRGB as the game's packed masks are
                   (514 of 516 for PROP_Objects, F-433), each value v saved as the sRGB code of v, so the shader, which
                   reads the texture through sRGB, reads v: DXT1, TC_Default, World; DXT5 with the cut-out's alpha
                   where PROP_Objects cuts by it
  Tint             PROP_Glass's ReflectionMap: one colour (the base colour's factor times its picture's mean, linear,
                   stored sRGB), a single 4 by 4 block and its mips, which the glass samples by the view's direction
  EmsValue         the slot's glow strength, 1 unless its record says (the proof's 3 clipped: the plan's 8.4)

A cut-out's alpha (the base colour picture's alpha times its factor's times its vertex colours' alpha, as glTF's
COLOR_0 multiplies it: one value into the factor, varying ones painted through the texture coordinates as varying
colours are, the texture's side raised for them as for colours: vertex_alpha) is mapped so that the file's cutoff
falls on the masters' folded threshold of 1/3 (`cut`): below the cutoff a to a / c / 3, above it
1/3 + (a - c) / (1 - c) * 2/3; a cutoff of 0 keeps every texel (a to 1/3 + a * 2/3) and one past 1 none (a to a / 6),
as glTF's alphaCutoff does. Each mip below the first is box filtered and then scaled so that the share of its texels
at or past 1/3 is the first mip's (`keep_coverage`), so a fence's bars thin no further at a distance than they are
(the plan's 8.2).

Sides: a power of two from MIN_SIDE up to the role's limit (LIMITS: 1024 colour and normal, 512 the packed mask; F-388's
cap for the world groups), the largest under the longer side of the role's largest picture; square in this stage
(a rectangular picture is stretched to the square; rectangles are a later stage's). A role with no picture is made at
MIN_SIDE of its constant. Every mip in the map, never streamed (`NeverStream`, no texture cache): each mip down to 1 by
1, the ones under 4 by 4 saved as one 4 by 4 block each with their texels at the block's top left and the rest
repeating their last row and column (dxt5.pad: WRITER_VERSION 3; version 2 spread a 2 by 2 mip's texels over the
block, F-691), MipTailBaseIdx the last mip's number. Mips are encoded by the threaded dxt1.encode_mips or
dxt5.encode_mips and kept under <cache>/materials/custom/<key>/ (cached), the key a SHA-256 of what they are made from
(the pictures' bytes, the factors, the side, the role, its alpha and WRITER_VERSION), so an asset placed again, in any
map, encodes nothing.

    slot_textures(model, source, plan)  {role: dict(key, side, make, alpha, format)}: what a slot's textures are made
                                  from (`source` the file's material index, None for triangles with none: white, flat,
                                  dull; the model's vertex colours, where it has any, those of the slot's triangles;
                                  `plan` material_bases.plan's, None: PROP_Objects opaque)
    slot_values(model, source, plan, glow)  {'scalars': {...}, 'vectors': {...}}: the values the slot's base takes
    picture_textures(colour, normal, flip_green)  a material's textures made from two pictures (a later stage's
                                  materials from pictures: the groundwork, BLDG_Enterable's recipe)
    encoded(cache, role, key, make, pool, alpha)
                                  [(width, height, block bytes)] a texture's mips, from the cache or made and kept
    texture_data(g, mips, role, net, at, fmt)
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
import dxt5
import material_bases
import model_slots
from model_slots import to_linear, to_srgb  # noqa: F401  (this module's names since the proof)

WRITER_VERSION = 3          # 2: the glow's hue in the Diffuse, vertex colours (L1c); 3: small mips at the block's top
                            # left, DXT5 alphas, the glass's tint, the bases of L1d
ROLES = ('Diffuse', 'Normal', 'Spc_Ems_Mpc_Opc')    # the control's (instance_data's), in material_control's order
SUFFIX = dict(Diffuse='DIF', Normal='NRM', Spc_Ems_Mpc_Opc='SPC', Tint='TNT')
LIMITS = dict(Diffuse=1024, Normal=1024, Spc_Ems_Mpc_Opc=512, Tint=4)
MIN_SIDE = 64
TINT_SIDE = 4               # the glass's one colour: one block
GLOW = model_slots.GLOW     # the instance's EmsValue unless the slot's record gives its glow
POWER = 10.0                # the highlight's power a recipe gives SpcColor_SpcGloss (the masters' default)
FOLDER = ('materials', 'custom')
# what each role's texture saves beyond its sizes and format, as the game's own of the role save it (F-433): a colour
# texture and a packed mask save none (sRGB on, TC_Default and TEXTUREGROUP_World are the class's defaults)
ROLE_PROPERTIES = dict(
    Diffuse=dict(srgb=True, compression=None, group=None, unpack=None),
    Normal=dict(srgb=False, compression='TC_Normalmap', group='TEXTUREGROUP_WorldNormalMap', unpack=-1.0),
    Spc_Ems_Mpc_Opc=dict(srgb=True, compression=None, group=None, unpack=None),
    Tint=dict(srgb=True, compression=None, group=None, unpack=None))
FORMATS = ('PF_DXT1', 'PF_DXT5')



# ---------------------------------------------------------------- the pictures
_picture = model_slots.picture


def side_of(role, images):
    """The role's side (the module's notes) for the pictures `images` ([model_file image]) it is made from."""
    longest = max([max(int(i.get('width') or 0), int(i.get('height') or 0)) for i in images] or [0])
    side = MIN_SIDE
    while side * 2 <= min(longest, LIMITS[role]):
        side *= 2
    return side


def cut(alpha, cutoff, threshold=material_bases.THRESHOLD):
    """A cut-out's alpha with the file's `cutoff` mapped onto the base's `threshold` (the module's notes): a texel the
    file keeps (alpha >= cutoff) is at or past the threshold, one it cuts is below it. A cutoff of 0 keeps every texel
    and one past 1 none, as glTF's alphaCutoff does (KB-174)."""
    a = np.clip(np.asarray(alpha, np.float64), 0.0, 1.0)
    if float(cutoff) <= 0.0:
        return threshold + a * (1.0 - threshold)
    if float(cutoff) > 1.0:
        return a * threshold * 0.5
    c = min(max(float(cutoff), 1e-4), 1.0 - 1e-4)
    return np.where(a < c, a / c * threshold, threshold + (a - c) / (1.0 - c) * (1.0 - threshold))


def _cut_changed(cutoff):
    """Whether the cut's texels at `cutoff` are other than before KB-174's fix (0 kept nothing at 0 alpha, past 1 kept
    a whole alpha): its textures' keys then say so, so a texture the cache holds from then is made again."""
    return float(cutoff) <= 0.0 or float(cutoff) > 1.0


def coverage(alpha, threshold=material_bases.THRESHOLD):
    """The share of texels the game keeps (alpha at or past the threshold)."""
    return float((np.asarray(alpha) >= threshold).mean())


EQUAL = 1e-9             # (alphas this close are one value to keep_coverage: float noise, not a picture's own)


def keep_coverage(alpha, target, threshold=material_bases.THRESHOLD):
    """`alpha` scaled (and clipped to 1) so that its coverage is as near `target` as a scale makes it (the module's
    notes): the texels kept are the highest ones, as many as the target asks (a run of equal values kept or cut whole,
    whichever share comes nearer the target), and the threshold falls midway between the lowest kept and the highest
    cut, so the encoding's rounding moves none across it. Values within EQUAL of each other are one value: a box
    filter of even bars leaves a small mip's texels equal but for float noise, which no scale can split."""
    a = np.asarray(alpha, np.float64)
    if a.size == 0 or a.max() <= 0:
        return a
    order = np.sort(a.ravel())[::-1]
    n = len(order)
    k = int(round(float(target) * n))
    positive = int((order > 0).sum())
    k = min(max(k, 0), positive)            # (a texel of no alpha is never kept)
    if 0 < k < n and order[k - 1] - order[k] <= EQUAL:
        # (a run of equal values: kept whole or cut whole, whichever share comes nearer the target; kept on a tie)
        near = np.abs(order - order[k - 1]) <= EQUAL
        first, last = int(np.argmax(near)), int(n - 1 - np.argmax(near[::-1]))
        k = first if abs(float(target) - first / n) < abs((last + 1) / n - float(target)) else min(last + 1, positive)
    if k == 0:
        return np.clip(a * (threshold * 0.5 / order[0]), 0.0, 1.0)
    low = order[k - 1]
    high = order[k] if k < n else 0.0
    q = (low + high) / 2 if high > 0 else low / 2
    return np.clip(a * (threshold / q), 0.0, 1.0)


def vertex_alpha(model, source):
    """None (the file gives no vertex colours, or the slot's alphas are all 1), ('one', alpha) where the slot's corners'
    alphas are one value, else ('many', uvs (n, 3, 2), alphas (n, 3)) of the slot's triangles: the alpha its vertex
    colours (COLOR_0) multiply its base colour's by, as model_slots.vertex_colours gives their colour."""
    colours = model.get('colors')
    if colours is None:
        return None
    pick = model_slots.triangles_of(model, source)
    a = np.asarray(colours)[pick][:, :, 3]
    if not len(a) or np.abs(a - 1.0).max() <= model_slots.ONE_COLOUR:
        return None
    mean = float(a.mean())
    if np.abs(a - mean).max() <= model_slots.ONE_COLOUR:
        return ('one', mean)
    return ('many', np.asarray(model['uvs'])[pick], a)


def painted_alpha(faded, side):
    """(side, side) a slot's varying vertex alphas (vertex_alpha's 'many') painted where its triangles lie in texture
    space, as model_slots.paint_colours paints colours."""
    alphas = np.repeat(np.asarray(faded[2], np.float64)[:, :, None], 3, 2)
    return model_slots.paint_colours(faded[1], alphas, side)[0][:, :, 0]


def slot_textures(model, source, plan=None):
    """{role: dict(key, side, make, alpha, format)} of a slot (the module's notes): `make()` gives the top mip as the
    role's values, colour in linear light, the normal as unit vectors in 0..1, the mask as its values, a fourth
    channel where the base reads an alpha (`alpha`: 'cut' or 'glow', else None)."""
    plan = plan or dict(base='PROP_Objects', draws='opaque', cutoff=None)
    base = plan['base']
    material = model_slots.material_of(model, source)
    images = model['images']
    f = model_slots.factors(material)
    named = (material or {}).get('images') or {}

    def pic(name):
        return images[named[name]] if name in named else None

    def digest(*pics):
        return [hashlib.sha256(p['data']).hexdigest() if p else None for p in pics]
    basep, glow, normal, mr = pic('baseColor'), pic('emissive'), pic('normal'), pic('metallicRoughness')
    glows = glow is not None or any(f['emissive'])
    colours = model_slots.vertex_colours(model, source)
    factor = np.array(f['baseColor'][:3], np.float64)
    painted = None
    if colours is not None and colours[0] == 'one':
        factor = factor * np.array(colours[1])
    elif colours is not None:
        painted = colours
    cutting = plan['draws'] == 'cutout'
    cutoff = plan.get('cutoff') if plan.get('cutoff') is not None else 0.5
    alpha_factor = float(f['baseColor'][3]) if len(f['baseColor']) > 3 else 1.0
    # (a cut-out's vertex alpha is in its coverage, as glTF multiplies the base colour's alpha by COLOR_0's: one value
    # into the factor, varying ones painted through the texture coordinates as varying colours are; KB-175)
    vertex = vertex_alpha(model, source) if cutting else None
    if vertex is not None and vertex[0] == 'one':
        alpha_factor *= vertex[1]
    faded = vertex if vertex is not None and vertex[0] == 'many' else None
    normal_scale = float((material or {}).get('normalScale', 1.0)) if normal is not None else 1.0
    roles = [r for _, r in material_bases.BASES[base]['textures']]
    sides = dict(Diffuse=side_of('Diffuse', [p for p in (basep, glow) if p]),
                 Normal=side_of('Normal', [p for p in (normal,) if p]),
                 Spc_Ems_Mpc_Opc=side_of('Spc_Ems_Mpc_Opc', [p for p in (mr, glow) + ((basep,) if cutting else ()) if p]),
                 Tint=TINT_SIDE)
    if painted is not None:
        sides['Diffuse'] = max(sides['Diffuse'], min(model_slots.colour_side(len(painted[1])), LIMITS['Diffuse']))
    cut_role = material_bases.BASES[base]['cut'] if cutting else None
    if faded is not None and cut_role in sides:
        sides[cut_role] = max(sides[cut_role], min(model_slots.colour_side(len(faded[1])), LIMITS[cut_role]))

    def colour(p, side, default):
        return to_linear(_picture(p['data'], side)) if p else np.full((side, side, 3), default, np.float64)

    def emission(side):
        return colour(glow, side, 1.0) * np.array(f['emissive'], np.float64)

    def opacity(side):
        a = model_slots.picture_alpha(basep['data'], side) if basep else np.ones((side, side))
        if faded is not None:
            a = a * painted_alpha(faded, side)
        return cut(a * alpha_factor, cutoff)

    def lit_colour(s):
        lit = colour(basep, s, 1.0) * factor
        if painted is not None:
            lit = lit * model_slots.paint_colours(painted[1], painted[2], s)[0]
        return lit

    def glow_mask(s):
        return model_slots.glow_colour(np.zeros((s, s, 3)), emission(s))[1]

    def diffuse():
        s = sides['Diffuse']
        lit = lit_colour(s)
        rgb = np.clip(lit, 0.0, 1.0) if not glows or material_bases.BASES[base]['glow'] is None \
            else model_slots.glow_colour(lit, emission(s))[0]
        if diffuse_alpha == 'cut':
            return np.concatenate([rgb, opacity(s)[:, :, None]], 2)
        if diffuse_alpha == 'glow':
            return np.concatenate([rgb, glow_mask(s)[:, :, None]], 2)
        return rgb

    def normal_map():
        s = sides['Normal']
        if normal is None:
            out = np.zeros((s, s, 3))
            out[:, :, 2] = 1.0
            return out * 0.5 + 0.5
        n = _picture(normal['data'], s)
        n[:, :, 1] = 1.0 - n[:, :, 1]
        if normal_scale != 1.0:
            # (glTF's normal scale: the picture's x and y times it before the normal is made unit again; KB-175)
            v = n * 2.0 - 1.0
            v[:, :, :2] *= normal_scale
            n = v * 0.5 + 0.5
        return _unit(n)

    def mask():
        s = sides['Spc_Ems_Mpc_Opc']
        values = _picture(mr['data'], s) if mr else np.ones((s, s, 3))
        out = np.zeros((s, s, 4 if mask_alpha else 3))
        out[:, :, 0] = model_slots.shine(values[:, :, 1] * f['roughness'], values[:, :, 2] * f['metallic'])
        if glows:
            out[:, :, 1] = glow_mask(s)
        if mask_alpha:
            out[:, :, 3] = opacity(s)
        return out

    def tint():
        s = TINT_SIDE
        mean = colour(basep, 32, 1.0).reshape(-1, 3).mean(0) if basep else np.ones(3)
        return np.broadcast_to(np.clip(mean * factor, 0.0, 1.0), (s, s, 3)).copy()
    # (the alpha each role carries: a cut-out's where its base cuts by that texture, a glow mask where its base glows
    # by the colour's alpha)
    cuts_by = material_bases.BASES[base]['cut'] if cutting else None
    diffuse_alpha = 'cut' if cuts_by == 'Diffuse' else ('glow' if material_bases.BASES[base]['glow'] == 'Diffuse' and glows
                                                       else None)
    mask_alpha = cuts_by == 'Spc_Ems_Mpc_Opc'
    painted_key = None
    if painted is not None:
        painted_key = hashlib.sha256(np.ascontiguousarray(painted[1], np.float64).tobytes()
                                     + np.ascontiguousarray(painted[2], np.float64).tobytes()).hexdigest()
    faded_key = None
    if faded is not None:
        faded_key = hashlib.sha256(np.ascontiguousarray(faded[1], np.float64).tobytes()
                                   + np.ascontiguousarray(faded[2], np.float64).tobytes()).hexdigest()
    cut_key = ([float(cutoff), alpha_factor] + (['gltf'] if _cut_changed(cutoff) else [])
               + ([faded_key] if faded_key else [])) if cutting else None
    inputs = dict(Diffuse=(diffuse, dict(pictures=digest(basep, glow), base=[float(v) for v in factor],
                                         glow=f['emissive'] if glows and material_bases.BASES[base]['glow'] else None,
                                         painted=painted_key, alpha=diffuse_alpha, cut=cut_key if diffuse_alpha == 'cut' else None),
                           diffuse_alpha),
                  Normal=(normal_map, dict(pictures=digest(normal), **({'scale': normal_scale} if normal_scale != 1.0
                                                                         else {})), None),
                  Spc_Ems_Mpc_Opc=(mask, dict(pictures=digest(mr, glow) + (digest(basep) if mask_alpha else []),
                                              roughness=f['roughness'], metallic=f['metallic'],
                                              glow=f['emissive'] if glows else None,
                                              cut=cut_key if mask_alpha else None), 'cut' if mask_alpha else None),
                  Tint=(tint, dict(pictures=digest(basep), base=[float(v) for v in factor]), None))
    out = {}
    for role in roles:
        make, what, alpha = inputs[role]
        # (version 2's keys stand for an opaque PROP_Objects slot's three textures: what a key is made from is the same)
        key = hashlib.sha256(json.dumps([WRITER_VERSION, role, sides[role], what], sort_keys=True).encode()).hexdigest()
        out[role] = dict(key=key, side=sides[role], make=make, alpha=alpha, format='PF_DXT5' if alpha else 'PF_DXT1')
    return out


def slot_values(model, source, plan, glow=GLOW):
    """The values a slot's instance on its base sets (`plan` material_bases.plan's): EmsValue the slot's glow strength
    where the base reads one (on PROP_DifEms_Nrm only where the slot glows), SpcColor_SpcGloss the slot's mean shine
    (grey) at POWER where the base has no packed mask to carry its shine texel by texel."""
    base = material_bases.BASES[plan['base']]
    scalars, vectors = {}, {}
    material = model_slots.material_of(model, source)
    glows = 'emissive' in ((material or {}).get('images') or {}) or any(model_slots.factors(material)['emissive'])
    # (PROP_DifEms_Nrm glows by its colour's alpha times EmsValue, whose master's default is 0: a slot that does not
    # glow keeps 0, as its DXT1 colour reads an alpha of 1 everywhere)
    if 'EmsValue' in base['scalars'] and (base['glow'] != 'Diffuse' or glows):
        scalars['EmsValue'] = float(glow)
    if 'SpcColor_SpcGloss' in base['vectors']:
        s = model_slots.mean_shine(model, source)
        vectors['SpcColor_SpcGloss'] = [s, s, s, POWER]
    return dict(scalars=scalars, vectors=vectors)


def picture_textures(colour, normal=None, flip_green=True, limit=1024):
    """{role: dict(key, side, make, alpha, format)} of a material made from pictures (`colour` and `normal` their
    bytes, PNG, JPEG or TGA): its Diffuse in linear light from the colour picture, its Normal from the normal picture
    with its green turned round where `flip_green` (a picture drawn with green up, as most tools draw them), flat
    without one. The groundwork of materials from pictures (the asset library plan, 8.1 and 8.2), on a base such as
    BLDG_Enterable (material_bases)."""
    from PIL import Image
    import io

    def side(data):
        with Image.open(io.BytesIO(data)) as im:
            longest = max(im.size)
        s = MIN_SIDE
        while s * 2 <= min(longest, limit):
            s *= 2
        return s
    sides = dict(Diffuse=side(colour), Normal=side(normal) if normal else MIN_SIDE)

    def diffuse():
        return to_linear(_picture(colour, sides['Diffuse']))

    def normal_map():
        s = sides['Normal']
        if normal is None:
            out = np.zeros((s, s, 3))
            out[:, :, 2] = 1.0
            return out * 0.5 + 0.5
        n = _picture(normal, s)
        if flip_green:
            n[:, :, 1] = 1.0 - n[:, :, 1]
        return _unit(n)
    out = {}
    for role, make, what in (('Diffuse', diffuse, [hashlib.sha256(colour).hexdigest()]),
                             ('Normal', normal_map, [hashlib.sha256(normal).hexdigest() if normal else None, flip_green])):
        key = hashlib.sha256(json.dumps([WRITER_VERSION, 'picture', role, sides[role], what]).encode()).hexdigest()
        out[role] = dict(key=key, side=sides[role], make=make, alpha=None, format='PF_DXT1')
    return out


def _unit(n):
    """Codes 0..1 of vectors made unit length again (a flat normal where one is nothing)."""
    v = n * 2.0 - 1.0
    length = np.linalg.norm(v, axis=2, keepdims=True)
    flat = np.zeros_like(v)
    flat[:, :, 2] = 1.0
    return np.where(length > 1e-9, v / np.where(length > 1e-9, length, 1.0), flat) * 0.5 + 0.5


def _halve(level):
    h, w = level.shape[:2]
    if h == w:
        return level.reshape(h // 2, 2, w // 2, 2, level.shape[2]).mean((1, 3))
    # (a rectangle, a material's picture of its own shape: each side halved while it is more than 1, the square's
    # path above kept as it was, so a model's textures are the same bytes)
    if h > 1:
        level = level.reshape(h // 2, 2, w, level.shape[2]).mean(1)
    if w > 1:
        level = level.reshape(level.shape[0], w // 2, 2, level.shape[2]).mean(2)
    return level


def levels(role, top, alpha=None):
    """Each mip's codes in 0..1 as the texture stores them, down to 1 by 1: colour halved in linear light then
    stored sRGB, a normal map's vectors halved and made unit again, a mask's values halved and stored sRGB; a fourth
    channel (an alpha) halved and stored as it is, a cut-out's (`alpha` 'cut') scaled to keep the first mip's
    coverage (keep_coverage)."""
    out, level, target = [], np.asarray(top, np.float64), None
    while True:
        rgb = level[:, :, :3]
        codes = _unit(rgb) if role == 'Normal' else to_srgb(rgb)
        if level.shape[2] == 4:
            a = level[:, :, 3]
            if alpha == 'cut':
                if target is None:
                    target = coverage(a)
                a = keep_coverage(a, target)
            codes = np.concatenate([codes, a[:, :, None]], 2)
        out.append(codes)
        if level.shape[0] == 1 and level.shape[1] == 1:
            return out
        level = _halve(level)


def encode(role, top, pool=None, alpha=None):
    """[(width, height, block bytes)]: DXT1, or DXT5 where the top has an alpha (the module's notes: under 4 by 4 one
    4 by 4 block, the texels at its top left)."""
    images = levels(role, top, alpha)
    threshold = material_bases.THRESHOLD if alpha == 'cut' else None
    blocks = (dxt5.encode_mips(images, pool, threshold) if images[0].shape[2] == 4
              else dxt1.encode_mips([dxt5.pad(i) for i in images], pool))
    return [(max(i.shape[1], 4), max(i.shape[0], 4), b) for i, b in zip(images, blocks)]


def _cache_file(cache, key):
    return Path(cache).joinpath(*FOLDER, key, 'mips')


def encoded(cache, role, key, make, pool=None, alpha=None):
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
    mips = encode(role, make(), pool, alpha)
    if path is not None:
        head = json.dumps(dict(version=WRITER_VERSION, key=key, role=role, format=format_of(mips),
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


def format_of(mips):
    """PF_DXT1 or PF_DXT5, told by the first mip's bytes (8 or 16 a block)."""
    w, h, b = mips[0]
    return 'PF_DXT5' if len(b) == 16 * max(1, (w + 3) // 4) * max(1, (h + 3) // 4) else 'PF_DXT1'


# ---------------------------------------------------------------- the exports
def _tag(g, name, kind, size, index=0):
    return struct.pack('<iiiiii', g.name(name), 0, g.name(kind), 0, size, index)


def _enum(g, name, enum, value):
    return _tag(g, name, 'ByteProperty', 8) + struct.pack('<iiii', g.name(enum), 0, g.name(value), 0)


def texture_data(g, mips, role, net, at, fmt=None):
    """A texture export's data for a place at the logical offset `at` (each mip's record saves its own position):
    the net index, the properties as the game's textures of the role save them (ROLE_PROPERTIES; without a texture
    cache: NeverStream in its place; a DXT5's no CompressionNoAlpha, F-690), the native data with every mip in the
    package. `fmt`: PF_DXT1 or PF_DXT5 (None: told by the mips, format_of)."""
    rp = ROLE_PROPERTIES[role]
    fmt = fmt or format_of(mips)
    if fmt not in FORMATS:
        raise ValueError('a model texture is %s, not %s' % (' or '.join(FORMATS), fmt))
    width, height = mips[0][0], mips[0][1]
    out = bytearray(struct.pack('<i', net))
    for name, side in (('SizeX', width), ('SizeY', height), ('OriginalSizeX', width), ('OriginalSizeY', height)):
        out += _tag(g, name, 'IntProperty', 4) + struct.pack('<i', side)
    out += _enum(g, 'Format', 'EPixelFormat', fmt)
    out += _tag(g, 'MipTailBaseIdx', 'IntProperty', 4) + struct.pack('<i', len(mips) - 1)
    if not rp['srgb']:
        out += _tag(g, 'SRGB', 'BoolProperty', 0) + b'\x00'
    out += _tag(g, 'NeverStream', 'BoolProperty', 0) + b'\x01'
    if fmt == 'PF_DXT1':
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
        data[rows['guid']:rows['guid'] + 16] = lighting_guid(stem)
    struct.pack_into('<i', data, 0, net)
    return bytes(data)


def lighting_guid(stem):
    """An instance's LightingGuid of its own, by its name (the copy's and the recipe's alike)."""
    return hashlib.md5((stem + '|lighting').encode()).digest()


def control_texture(g, p, base, walker):
    """The control's Diffuse texture (an export of the map): the entry a new texture's is copied from."""
    data, rows = control_rows(g, p, base, walker)
    template = struct.unpack_from('<i', data, rows['textures']['Diffuse'])[0]
    if template <= 0 or p.cls(template) != 'Texture2D':
        raise ValueError("the control instance %s's Diffuse is no texture of the map's" % p.name(base))
    return template


__all__ = ['FORMATS', 'GLOW', 'LIMITS', 'MIN_SIDE', 'POWER', 'ROLES', 'ROLE_PROPERTIES', 'SUFFIX', 'TINT_SIDE',
           'WRITER_VERSION', 'control_rows', 'control_texture', 'coverage', 'cut', 'encode', 'encoded', 'format_of',
           'instance_data', 'keep_coverage', 'levels', 'lighting_guid', 'painted_alpha', 'picture_textures', 'side_of',
           'slot_textures', 'slot_values', 'texture_data', 'to_linear', 'to_srgb', 'vertex_alpha']
