"""A material made from the user's own pictures, as the game's textures and values on a base (the asset library plan,
8.1 to 8.3; stage L4a). Its record is tools/viewer/material_assets.py's; its pictures are read by picture_file.py, the
one reader; its textures are encoded by material_make.py (`encoded`, `texture_data`) as a model's are.

What each picture becomes, by role (the game's own of the role, F-433):

  Diffuse          the colour picture made linear, times the tint (`values.tint`, linear), resized in linear light to
                   its output size, stored sRGB: DXT1 (its alpha is not read: a material from pictures is opaque)
  Normal           the normal map: a DirectX one keeps its green, an OpenGL one has it turned once (the game's points
                   down the picture), resized, each mip's vectors made unit length again: DXT1, linear, TC_Normalmap,
                   TEXTUREGROUP_WorldNormalMap, UnpackMin -1. With none: flat, at MIN_SIDE
  Spc_Ems_Mpc_Opc  PROP_Objects' packed mask, stored sRGB as the game's (its codes the values the shader reads): red the
                   shine (the mask's red, a shine picture's grey, turned over where the record says it is a roughness
                   picture, `roughness`, else `values.shine`), raised where metal (a metal
                   picture's grey, the mask's blue): shine + (1 - shine) * 0.65 * metal; green the glow (the mask's
                   green, a glow picture's grey, else none); blue nothing. A constant is made at MIN_SIDE

Each texture's key is a SHA-256 of what it is made from (the role, its size, the pictures' SHA-256, the green's
convention, the tint and the values it reads, WRITER_VERSION), so a material placed again, in any map, encodes
nothing, and two uses on one base share their textures.

Uses (a material is not made for one use: the plan's section 40, answer 1): a made wall, a floor or roof, a ground
shape, a model's slot. Each use's base and route (USE_BASES): every use on PROP_Objects by the recipe (F-746 drew a
material from pictures on made pieces on it; F-740 the recipe as the copy), its physical material the record's
surface's (SURFACES: a bullet's mark and sound follow it). BLDG_Enterable, the one master marked for fractured meshes,
is not offered (material_bases.OFFERED): it reads one shine value, no glow, costs a map that lacks it twice
PROP_Objects' objects, and draws the piece's own coordinates as PROP_Objects does (its TileXY 1).

    textures(record, pictures, base='PROP_Objects')   {role: dict(key, width, height, make, alpha, format, picture)}
    values(record, base, pictures)                    dict(scalars, vectors): EmsValue where it glows, the one grey
                                                      highlight a base with no packed mask takes
    phys(record)                                      the physical material's path of its surface
    uses(record)                                      [dict(use, base, route, works, words)] for asset show and the page
    plan(record, use)                                 dict(base, route, phys): what a use is built on
    sizes(record, pictures)                           {role: [w, h]} the output size of each role
    tops(record, pictures)                            {role: [w, h]} the largest each role may be built at
    glows(record, pictures)                           whether it glows
"""
import hashlib
import json

import numpy as np

import material_bases
import material_make
import picture_file
from model_slots import to_linear

ROLES = dict(colour='Diffuse', normal='Normal', mask='Spc_Ems_Mpc_Opc')
LIMITS = dict(Diffuse=1024, Normal=1024, Spc_Ems_Mpc_Opc=512)       # material_make.LIMITS
SIZE_ROLES = dict(colour='Diffuse', normal='Normal', mask='Spc_Ems_Mpc_Opc')
SHINE = 0.2                 # the shine a material takes where its record gives none (EXP-196's brick)
GLOW = 1.0                  # its glow strength (EmsValue) where it glows and its record gives none
METAL_RAISE = 0.65
USES = ('wall', 'floor', 'ground', 'slot')
USE_WORDS = dict(wall='a made wall', floor='a made floor or roof', ground='a ground shape', slot="a model's slot")
MADE_BASE = 'PROP_Objects'
USE_BASES = dict(wall=(MADE_BASE, 'recipe'), floor=(MADE_BASE, 'recipe'), ground=(MADE_BASE, 'recipe'),
                 slot=(MADE_BASE, 'recipe'))
# the physical material of each surface: XComGame's PM_Metal (loaded before any map), else the PhysicalMaterials every
# URB map holds (eleven in URB_Bar), brought from there where a map lacks one (material_bases.MAP)
PM = 'PhysicalMaterials.PM_'
SURFACES = dict(stone='Masonry', brick='Masonry', plaster='Masonry', concrete='Masonry', tile='Masonry',
                sand='Dirt', dirt='Dirt', earth='Dirt', gravel='Gravel', metal='Metal', wood='Wood', glass='Glass',
                cloth='Cloth', asphalt='AsphaltTarRoof', foliage='Foliage', water='Water', alien='Machine_Alien')
SURFACE = 'stone'           # a record's surface where it gives none
MAPPINGS = ('tile', 'along')    # how it repeats: both ways, or along only and fitted once across (a band)
REPEAT = 192.0              # two tiles, along and up, where the record gives none


def phys(record):
    """The physical material's path of the record's surface."""
    return PM + SURFACES[record.get('surface') or SURFACE]


def mapping(record):
    """The surface mapping a zone naming the material takes by default (uv_mapping's form): its repeat [along, up] in
    game units, aligned to the world; where it repeats along only, fitted once across ({modeV: fit}: on a wall's face
    the picture's foot at the zone's foot, a dado)."""
    u, v = (float(x) for x in record.get('repeat') or (REPEAT, REPEAT))
    out = dict(mode='size', u=round(u, 2), v=round(v, 2), world=True)
    if record.get('mapping') == 'along':
        out['modeV'] = 'fit'
    return out


def plan(record, use):
    """dict(base, route, phys) a use of the material is built on (the module's notes)."""
    base, route = USE_BASES[use]
    return dict(base=base, route=route, phys=phys(record))


def _picture(pictures, record, role):
    name = (record.get('pictures') or {}).get(role)
    return None if name is None else pictures[name]


def glows(record, pictures=None):
    """Whether it glows: a glow picture, or a mask picture (whose green it is)."""
    p = record.get('pictures') or {}
    return 'glow' in p or 'mask' in p


def sizes(record, pictures):
    """{role: [w, h]}: each texture's output size (the record's `sizes`, else picture_file.fit_size of its picture; the
    mask's from its pictures' largest, MIN_SIDE square where it has none)."""
    out = {}
    given = record.get('sizes') or {}
    facts = {name: picture_file.header(data) for name, data in pictures.items()}
    for key, role in SIZE_ROLES.items():
        if key == 'mask':
            names = [record['pictures'][k] for k in ('mask', 'shine', 'metal', 'glow') if k in (record.get('pictures') or {})]
        else:
            names = [record['pictures'][key]] if key in (record.get('pictures') or {}) else []
        if not names:
            out[role] = [picture_file.MIN_SIDE, picture_file.MIN_SIDE]
            continue
        if key in given:
            out[role] = list(given[key])
            continue
        biggest = max((facts[n] for n in names), key=lambda f: f['width'] * f['height'])
        out[role] = picture_file.fit_size(biggest['width'], biggest['height'], LIMITS[role])
    return out


def tops(record, pictures):
    """{role: [w, h]}: the largest size each texture may be built at (picture_file.fit_size of its largest picture at
    its role's limit): the top of the size choices the page and `asset show` offer (material_weight.card)."""
    out = {}
    facts = {name: picture_file.header(data) for name, data in pictures.items()}
    named = record.get('pictures') or {}
    for key, role in SIZE_ROLES.items():
        names = [named[k] for k in (('mask', 'shine', 'metal', 'glow') if key == 'mask' else (key,)) if k in named]
        if names:
            biggest = max((facts[n] for n in names), key=lambda f: f['width'] * f['height'])
            out[role] = picture_file.fit_size(biggest['width'], biggest['height'], LIMITS[role])
    return out


def _resized(pixels, size, linear):
    """`pixels` (h, w, c) resized to `size` [w, h] channel by channel (float), filtered as they are given (linear light
    for colour, codes for the rest): LANCZOS up, BOX down, as model_slots.picture."""
    from PIL import Image
    w, h = size
    if pixels.shape[1] == w and pixels.shape[0] == h:
        return np.asarray(pixels, np.float64)
    out = []
    for c in range(pixels.shape[2]):
        im = Image.fromarray(np.asarray(pixels[:, :, c], np.float32), mode='F')
        method = Image.LANCZOS if max(im.size) < max(w, h) else Image.BOX
        out.append(np.asarray(im.resize((w, h), method), np.float64))
    return np.clip(np.stack(out, 2), 0.0, 1.0)


def _digest(data):
    return hashlib.sha256(bytes(data)).hexdigest() if data is not None else None


def green(record):
    return (record.get('normal') or {}).get('green', 'directx')


def textures(record, pictures, base=MADE_BASE):
    """{role: dict(key, width, height, make, alpha, format, picture)} of the material on `base` (the module's notes):
    `pictures` {file name: bytes}, the record's files."""
    roles = [r for _, r in material_bases.BASES[base]['textures']]
    size = sizes(record, pictures)
    tint = [float(v) for v in (record.get('values') or {}).get('tint') or (1.0, 1.0, 1.0)]
    shine = float((record.get('values') or {}).get('shine', SHINE))
    colour, normal = _picture(pictures, record, 'colour'), _picture(pictures, record, 'normal')
    mask, shine_p, metal_p, glow_p = (_picture(pictures, record, k) for k in ('mask', 'shine', 'metal', 'glow'))
    flip = green(record) == 'opengl'
    rough = bool(record.get('roughness')) and shine_p is not None

    def diffuse():
        rgb = to_linear(picture_file.read(colour)['pixels'][:, :, :3]) * np.array(tint)
        return _resized(np.clip(rgb, 0.0, 1.0), size['Diffuse'], True)

    def normal_map():
        w, h = size['Normal']
        if normal is None:
            out = np.zeros((h, w, 3))
            out[:, :, 2] = 1.0
            return out * 0.5 + 0.5
        n = picture_file.read(normal)['pixels'][:, :, :3].copy()
        if flip:
            n[:, :, 1] = 1.0 - n[:, :, 1]
        return material_make._unit(_resized(n, size['Normal'], False))

    def grey(data):
        return _resized(picture_file.read(data)['pixels'][:, :, :3].mean(2, keepdims=True), size['Spc_Ems_Mpc_Opc'],
                        False)[:, :, 0]

    def packed():
        w, h = size['Spc_Ems_Mpc_Opc']
        out = np.zeros((h, w, 3))
        m = _resized(picture_file.read(mask)['pixels'][:, :, :3], [w, h], False) if mask is not None else None
        s = grey(shine_p) if shine_p is not None else (m[:, :, 0] if m is not None else np.full((h, w), shine))
        if shine_p is not None and rough:
            s = 1.0 - s         # (a roughness picture, read turned over: the game's shine runs the other way)
        metal = grey(metal_p) if metal_p is not None else (m[:, :, 2] if m is not None else np.zeros((h, w)))
        out[:, :, 0] = np.clip(s + (1.0 - s) * METAL_RAISE * metal, 0.0, 1.0)
        if glow_p is not None:
            out[:, :, 1] = grey(glow_p)
        elif m is not None:
            out[:, :, 1] = m[:, :, 1]
        return out
    what = dict(
        Diffuse=(diffuse, dict(pictures=[_digest(colour)], tint=tint), 'colour'),
        Normal=(normal_map, dict(pictures=[_digest(normal)], green=green(record) if normal is not None else None),
                'normal'),
        Spc_Ems_Mpc_Opc=(packed, dict(pictures=[_digest(p) for p in (mask, shine_p, metal_p, glow_p)],
                                      shine=None if (shine_p is not None or mask is not None) else shine,
                                      # (only where it is turned: every other key as it was before the field)
                                      **({'roughness': True} if rough else {})), 'mask'))
    out = {}
    for role in roles:
        make, inputs, key = what[role]
        w, h = size[role]
        digest = hashlib.sha256(json.dumps([material_make.WRITER_VERSION, 'material', role, [w, h], inputs],
                                           sort_keys=True).encode()).hexdigest()
        out[role] = dict(key=digest, width=w, height=h, make=make, alpha=None, format='PF_DXT1', picture=key)
    return out


def values(record, base=MADE_BASE, pictures=None):
    """dict(scalars, vectors) the material's instance on `base` sets (the module's notes)."""
    b = material_bases.BASES[base]
    scalars, vectors = {}, {}
    v = record.get('values') or {}
    if 'EmsValue' in b['scalars'] and glows(record):
        scalars['EmsValue'] = float(v.get('glow', GLOW))
    elif 'EmsValue' in b['scalars'] and b['glow'] == 'mask':
        scalars['EmsValue'] = 0.0       # (no glow: the control's EmsValue is a strength, its mask's green none)
    if 'SpcColor_SpcGloss' in b['vectors']:
        s = float(v.get('shine', SHINE))
        vectors['SpcColor_SpcGloss'] = [s, s, s, material_make.POWER]
    return dict(scalars=scalars, vectors=vectors)


def uses(record):
    """[dict(use, base, route, works, words)]: each use of the material and what it is built on (the module's notes);
    a use whose base is not offered says so."""
    out = []
    for use in USES:
        p = plan(record, use)
        works = material_bases.offered((p['base'], 'opaque', p['route']))
        words = '%s: on %s, written from its values, physical material %s' % (
            USE_WORDS[use], p['base'], p['phys'].split('.')[-1])
        if not works:
            words += ' (its base is not offered yet: %s)' % material_bases.status((p['base'], 'opaque', p['route']))[0]
        out.append(dict(use=use, base=p['base'], route=p['route'], phys=p['phys'], works=works, words=words))
    return out


__all__ = ['GLOW', 'MADE_BASE', 'MAPPINGS', 'REPEAT', 'ROLES', 'SHINE', 'SURFACE', 'SURFACES', 'USES', 'USE_BASES',
           'glows', 'green', 'phys', 'plan', 'sizes', 'textures', 'tops', 'uses', 'values']
