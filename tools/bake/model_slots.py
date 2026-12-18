"""What one of a model's material slots becomes in the game (the asset library plan, 8.4), worked out from the file's
material (model_file.read) and the slot's record (asset_store: `name`, `source`, `glow`, `material`): the conversion's
arithmetic, which material_make.py writes into the textures, and what it changes or leaves out, said in notes.

The game draws a model's slot with a copy of a PROP_Objects instance (material_make.py), which reads three textures and
EmsValue (F-434):

  colour      the Diffuse: the base colour's picture times its factor times the vertex colours (COLOR_0), once and in
              linear light. A slot whose vertex colours are one colour takes it into the factor; one whose colours vary
              has them painted into the colour texture through its texture coordinates (paint_colours), averaged where
              several faces share a texel.
  glow        the game's glow is the Diffuse times the packed mask's green times EmsValue times the tint (F-483): the
              mask's green is the emission's brightest channel (its picture times its factor and strength, clipped to
              1), and where it is lit the Diffuse is the emission's hue at full value (glow_colour), wholly from a mask
              of GLOW_FULL, blended with the base colour below it. The glow then comes out as the file's emission. Lit
              by the map's light those texels show the hue too: said in the slot's notes. EmsValue is the slot's
              `glow` (1 unless the record says otherwise).
  shine       the packed mask's red: one less the roughness (the picture's green times its factor), raised where the
              surface is metal (the picture's blue times its factor): (1 - r) * (0.35 + 0.65 m). The game's highlight is
              the control's, white at a power of 10, for every slot: a metal keeps its colour as its surface colour
              and its highlight is not tinted by it, and nothing reflects its surroundings (said in the notes).

What a slot is drawn without is said, never passed over (`notes`): its occlusion picture (the map's baked light shades
the model), a cut-out (MASK) or see-through (BLEND) surface and double-sided faces, each drawn opaque and one-sided in
this stage; a slot that names a material of the user's library is built with the file's own until a later stage binds
it.

    notes(model, source, slot=None)   [dict(code, words)] what the slot's conversion changes or leaves out
    rows(model, slots)                a row a slot: its binding, glow, alpha mode, sides and notes (the import's, the
                                      asset's geometry's and mapmaker asset show's)
    glow_facts(model, source, side)   what the glow does to the colour there (decoded small): the share of the texture
                                      that glows, its base colour and its glow's hue there (sRGB), or None
    glow_colour(lit, shine)           (Diffuse, mask) from the lit colour and the emission (linear, (s, s, 3))
    vertex_colours(model, source)     None, ('one', rgb) or ('many', uvs, colours) of the slot's triangles
    paint_colours(uvs, colours, side) ((side, side, 3) the colours painted in texture space, the share of the covered
                                      texels whose faces disagree)
"""
import io
import math

import numpy as np

GLOW = 1.0                  # a slot's glow strength (EmsValue) unless its record gives one
GLOW_RANGE = (0.0, 16.0)    # what a record may give
GLOW_FULL = 0.25            # the mask's value from which a texel's Diffuse is wholly the emission's hue
ONE_COLOUR = 1.0 / 512      # vertex colours this close to their mean are one colour
DISAGREE = 0.1              # two faces' colours in one texel disagree past this (linear, each channel)
SAMPLES = 8_000_000         # the most points one slot's colours are painted with
FILL = 8                    # passes that spread painted colours into the texels round them
COLOUR_SIDES = (64, 1024)   # a colour texture painted from vertex colours alone: its side's range
CHECK_SIDE = 128            # the side the notes paint vertex colours at to find texels whose faces disagree
SHARED = 0.01               # the share of such texels from which it is said


# ---------------------------------------------------------------- colour
def to_linear(c):
    """sRGB codes (0..1) as linear light."""
    c = np.asarray(c, np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def to_srgb(v):
    """Linear values (0..1) as sRGB codes."""
    v = np.clip(np.asarray(v, np.float64), 0.0, 1.0)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)


def picture(data, side):
    """A picture's bytes (PNG or JPEG) as (side, side, 3) codes in 0..1 (its alpha dropped)."""
    from PIL import Image
    with Image.open(io.BytesIO(data)) as im:
        im = im.convert('RGB')
        if im.size != (side, side):
            im = im.resize((side, side), Image.LANCZOS if max(im.size) < side else Image.BOX)
        return np.asarray(im, np.float64) / 255.0


def glow_colour(lit, shine):
    """(Diffuse, mask green) of texels whose lit colour is `lit` and whose emission is `shine` (linear, (..., 3)): the
    mask the emission's brightest channel clipped to 1; the Diffuse its hue at full value, wholly from GLOW_FULL and
    blended with `lit` below it, so the game's glow (Diffuse times mask) is the emission (the module's notes)."""
    shine = np.maximum(np.asarray(shine, np.float64), 0.0)
    peak = shine.max(-1, keepdims=True)
    mask = np.clip(peak[..., 0], 0.0, 1.0)
    hue = np.where(peak > 1e-6, shine / np.where(peak > 1e-6, peak, 1.0), 0.0)
    w = np.clip(mask / GLOW_FULL, 0.0, 1.0)[..., None]
    return np.clip(np.asarray(lit, np.float64) * (1.0 - w) + hue * w, 0.0, 1.0), mask


def shine(rough, metal):
    """The packed mask's red from roughness and metal values (the module's notes)."""
    return np.clip((1.0 - rough) * (0.35 + 0.65 * metal), 0.0, 1.0)


# ---------------------------------------------------------------- the slot's triangles
def material_of(model, source):
    return model['materials'][source] if source is not None and 0 <= source < len(model['materials']) else None


def triangles_of(model, source):
    """The slot's triangles (a boolean mask): those of the file's material `source` (None: those of none)."""
    return np.asarray(model['material']) == (-1 if source is None else source)


def vertex_colours(model, source):
    """None (the file has none, or the slot's are white), ('one', rgb) where they are one colour, else ('many', uvs,
    colours): the slot's triangles' first texture coordinates and their corners' colours (linear rgb)."""
    colours = model.get('colors')
    if colours is None:
        return None
    pick = triangles_of(model, source)
    c = np.asarray(colours)[pick][:, :, :3]
    if not len(c) or np.abs(c - 1.0).max() <= ONE_COLOUR:
        return None
    mean = c.reshape(-1, 3).mean(0)
    if np.abs(c - mean).max() <= ONE_COLOUR:
        return ('one', [float(v) for v in mean])
    return ('many', np.asarray(model['uvs'])[pick], c)


def colour_side(count):
    """The side of a colour texture painted from the vertex colours of `count` triangles where no picture gives one:
    about four texels a triangle, a power of two in COLOUR_SIDES."""
    side = COLOUR_SIDES[0]
    while side < COLOUR_SIDES[1] and side < 4 * math.sqrt(max(count, 1)):
        side *= 2
    return side


def _samples(uvs, side):
    """(triangle, u, v) points over each triangle in texture space, about two a texel it covers (one at least), at
    fixed places (the plastic numbers' sequence folded into the triangle), at most SAMPLES in all."""
    e1, e2 = uvs[:, 1] - uvs[:, 0], uvs[:, 2] - uvs[:, 0]
    area = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / 2 * side * side
    want = np.maximum(1, np.ceil(area * 2)).astype(np.int64)
    if want.sum() > SAMPLES:
        want = np.maximum(1, (want * (SAMPLES / float(want.sum()))).astype(np.int64))
    tri = np.repeat(np.arange(len(uvs)), want)
    start = np.cumsum(want) - want
    j = np.arange(len(tri)) - np.repeat(start, want)
    a = np.mod((j + 0.5) * 0.7548776662466927, 1.0)
    b = np.mod((j + 0.5) * 0.5698402909980532, 1.0)
    fold = a + b > 1.0
    a, b = np.where(fold, 1.0 - a, a), np.where(fold, 1.0 - b, b)
    centre = want[tri] == 1             # (a triangle of one point is taken at its middle)
    a, b = np.where(centre, 1 / 3, a), np.where(centre, 1 / 3, b)
    return tri, a, b


def paint_colours(uvs, colours, side):
    """((side, side, 3) the vertex colours painted where the triangles lie in texture space (wrapped, as a tiled texture
    repeats), each texel the mean of what falls in it, the texels round them filled from their neighbours and the rest
    the colours' mean; the share of the covered texels whose faces' colours disagree there)."""
    uvs = np.asarray(uvs, np.float64)
    colours = np.asarray(colours, np.float64)
    tri, a, b = _samples(uvs, side)
    c = 1.0 - a - b
    u = uvs[tri, 0] * c[:, None] + uvs[tri, 1] * a[:, None] + uvs[tri, 2] * b[:, None]
    rgb = colours[tri, 0] * c[:, None] + colours[tri, 1] * a[:, None] + colours[tri, 2] * b[:, None]
    x = np.floor(np.mod(u[:, 0], 1.0) * side).astype(np.int64) % side
    y = np.floor(np.mod(u[:, 1], 1.0) * side).astype(np.int64) % side
    cell = y * side + x
    count = np.bincount(cell, minlength=side * side).astype(np.float64)
    total = np.stack([np.bincount(cell, rgb[:, k], side * side) for k in range(3)], 1)
    covered = count > 0
    mean = np.where(covered[:, None], total / np.maximum(count, 1)[:, None], 0.0)
    # (faces disagree in a texel where two of them that fall in it have mean colours there DISAGREE apart: a colour's
    # own change across a face, or between faces that meet, stays under it)
    pair, inverse = np.unique(cell * len(uvs) + tri, return_inverse=True)
    n = np.bincount(inverse).astype(np.float64)
    each = np.stack([np.bincount(inverse, rgb[:, k]) for k in range(3)], 1) / n[:, None]
    owner = pair // len(uvs)
    low = np.full((side * side, 3), np.inf)
    high = np.full((side * side, 3), -np.inf)
    np.minimum.at(low, owner, each)
    np.maximum.at(high, owner, each)
    spread = np.where(covered[:, None], high - low, 0.0).max(1)
    disagree = float((spread[covered] > DISAGREE).sum()) / max(int(covered.sum()), 1)
    image, have = mean.reshape(side, side, 3), covered.reshape(side, side)
    for _ in range(FILL):               # (filled outwards a texel a pass, so filtering and mips keep the colours)
        if have.all():
            break
        acc, n = np.zeros_like(image), np.zeros((side, side))
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            acc += np.roll(np.where(have[:, :, None], image, 0.0), (dy, dx), (0, 1))
            n += np.roll(have, (dy, dx), (0, 1))
        grow = ~have & (n > 0)
        image = np.where(grow[:, :, None], acc / np.maximum(n, 1)[:, :, None], image)
        have = have | grow
    image = np.where(have[:, :, None], image, colours.reshape(-1, 3).mean(0))
    return np.clip(image, 0.0, 1.0), disagree


# ---------------------------------------------------------------- what is said of a slot
def factors(material):
    """The file's material's factors (glTF's defaults for a slot of none: white, not metal, rough, no glow)."""
    return (material or {}).get('factors') or dict(baseColor=[1, 1, 1, 1], metallic=0.0, roughness=1.0, emissive=[0, 0, 0])


def glow_facts(model, source, side=64):
    """What the glow does to the colour where it is lit (the module's notes), from the slot's pictures decoded at
    `side`: dict(share (of the texture's texels whose mask is lit), base and hue (their mean sRGB codes 0..255 there),
    mask (the mask's mean there)), or None where the slot doesn't glow."""
    material = material_of(model, source)
    f = factors(material)
    named = (material or {}).get('images') or {}
    if 'emissive' not in named and not any(f['emissive']):
        return None
    images = model['images']

    def colour(role, default):
        if role in named:
            return to_linear(picture(images[named[role]]['data'], side))
        return np.full((side, side, 3), default, np.float64)
    lit = colour('baseColor', 1.0) * np.array(f['baseColor'][:3], np.float64)
    emission = colour('emissive', 1.0) * np.array(f['emissive'], np.float64)
    diffuse, mask = glow_colour(lit, emission)
    on = mask > 1.0 / 255
    if not on.any():
        return None
    return dict(share=round(float(on.mean()), 4),
                base=[int(round(v)) for v in to_srgb(lit[on].mean(0)) * 255],
                hue=[int(round(v)) for v in to_srgb(diffuse[on].mean(0)) * 255],
                mask=round(float(mask[on].mean()), 3), peak=round(float(emission.max()), 3))


def notes(model, source, slot=None, glow=None):
    """[dict(code, words)]: what the slot's conversion changes or leaves out (the module's notes). `slot` its record
    (its `glow` and `material`); `glow` glow_facts' answer where it has been worked out."""
    material = material_of(model, source)
    slot = slot or {}
    f = factors(material)
    named = (material or {}).get('images') or {}
    out = []

    def say(code, words):
        out.append(dict(code=code, words=words))
    strength = float(slot.get('glow', GLOW))
    if glow:
        say('slot-glow', 'where it glows (%d%% of its texture) the game\'s glow is its colour times the glow mask '
            '(F-483), so its colour there is the glow\'s hue, sRGB %d, %d, %d, in place of its base colour, %d, %d, %d: '
            'lit by the map\'s light those parts show the glow\'s colour too. Its glow strength is %g' % (
                round(glow['share'] * 100), *glow['hue'], *glow['base'], strength))
        if glow.get('peak', 0) > 1.0:
            say('slot-glow-bright', 'its emission is up to %.2f times brighter than the glow mask holds, so it is '
                'clipped to 1: a glow strength of %.2f keeps it as bright' % (glow['peak'], glow['peak'] * strength))
    elif 'emissive' in named or any(f['emissive']):
        say('slot-glow', 'it glows with the colour of its emission; its glow strength is %g' % strength)
    metal = float(f['metallic'])
    if metal > 0 and 'metallicRoughness' in named:
        metal *= float(picture(model['images'][named['metallicRoughness']]['data'], 32)[:, :, 2].max())
    if metal > 0.05:
        say('slot-metal', 'its metal is drawn as the game\'s older surfaces are: its colour stays its surface colour '
            'and its shine is raised, the highlight is white for every slot (the control\'s), and nothing reflects its '
            'surroundings, so a polished metal reads as a bright painted one')
    if 'occlusion' in named:
        say('slot-occlusion', 'its occlusion picture is left out: the map\'s baked light shades the model')
    alpha = (material or {}).get('alpha', 'OPAQUE')
    if alpha == 'MASK':
        say('slot-opaque', 'it is a cut-out (alpha mode MASK, cut at %g) and is drawn opaque: the cut-away parts are drawn '
            'solid in their colour, as cut-outs come in a later stage' % float((material or {}).get('cutoff', 0.5)))
    elif alpha == 'BLEND':
        say('slot-opaque', 'it is see-through (alpha mode BLEND) and is drawn opaque: glass and other see-through '
            'surfaces come in a later stage')
    if (material or {}).get('doubleSided'):
        say('slot-one-sided', 'it is double-sided in the file and is drawn from its front only: a face seen from '
            'behind is not drawn, as double-sided faces come in a later stage')
    colours = vertex_colours(model, source)
    if colours is not None:
        if colours[0] == 'one':
            say('slot-vertex-colour', 'its vertex colours, one colour (linear %.3f, %.3f, %.3f), are multiplied into '
                'its base colour' % tuple(colours[1]))
        else:
            spread = np.ptp(colours[1].reshape(-1, 2), 0) if len(colours[1]) else np.zeros(2)
            if float(spread.max()) < 1e-9:
                say('slot-vertex-colour', 'its vertex colours vary, and its faces share one texture coordinate, so '
                    'their average colour is multiplied into its base colour')
            else:
                say('slot-vertex-colour', 'its vertex colours are painted into its colour texture through its texture '
                    'coordinates and multiplied into its base colour (the game\'s material reads no vertex colour)')
                _, disagree = paint_colours(colours[1], colours[2], CHECK_SIDE)
                if disagree > SHARED:
                    say('slot-vertex-colour-shared', 'in %d%% of the texels its faces share, their vertex colours '
                        'differ: the texture holds one colour a texel, so their average is taken there' % round(
                            disagree * 100))
    if slot.get('material'):
        ref = slot['material']
        what = ('the game material %s' % ref['game'] if 'game' in ref else
                'the material %s, revision %s, of the assets' % (ref.get('asset'), ref.get('revision')))
        say('slot-library', 'it names %s: a model\'s slot is built with the file\'s own material until a later stage '
            'binds another material to it' % what)
    return out


def rows(model, slots=None):
    """A row a slot (`slots` the record's, else the file's own, asset_store.model_slots' form): its name, source
    binding, glow strength, alpha mode, whether it is double-sided, the material it names instead (if any) and its
    notes (notes, with the glow's colour worked out small)."""
    if slots is None:
        slots = [dict(name=model['materials'][s]['name'] if s >= 0 else 'No material', source=s if s >= 0 else None)
                 for s in model['slots']]
    out = []
    for slot in slots:
        source = slot.get('source')
        material = material_of(model, source)
        row = dict(name=slot['name'], source=source, glow=float(slot.get('glow', GLOW)),
                   alpha=(material or {}).get('alpha', 'OPAQUE'), doubleSided=bool((material or {}).get('doubleSided')),
                   notes=notes(model, source, slot, glow_facts(model, source)))
        if slot.get('material'):
            row['material'] = dict(slot['material'])
        out.append(row)
    return out


__all__ = ['GLOW', 'GLOW_FULL', 'GLOW_RANGE', 'colour_side', 'factors', 'glow_colour', 'glow_facts', 'material_of', 'notes',
           'paint_colours', 'picture', 'rows', 'shine', 'to_linear', 'to_srgb', 'triangles_of', 'vertex_colours']
