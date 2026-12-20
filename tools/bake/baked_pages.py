"""Sample an opaque painted patch in unlit linear channels. Build and preview share the exact field."""
import math
from pathlib import Path
import tempfile

import numpy as np

import baked_paint as recipe
import material_make
import material_pictures
import paint_field
import surface_paint

ROLES = ('Diffuse', 'Normal', 'Spc_Ems_Mpc_Opc')
WIDTH = recipe.SIDE - 2*recipe.BORDER
GAME_LAYERS = dict(grass=('Mid_Diffuse', None), earth=('Botom_Diffuse', 'Botom_Normal'),
                   leaves=('Top_Diffuse', 'Top_Normal'))


def game_layer(p, key):
    """Only the known static pictures of the receiver, never a material swatch."""
    from PIL import Image
    import texture
    from model_slots import to_linear
    diffuse, normal = GAME_LAYERS[key]

    def read(slot):
        path = surface_paint.TEXTURES[slot]
        i = p.by_name.get(path)
        if not i or p.cls(i) != 'Texture2D':
            raise ValueError('This game has no readable %s for the ground blend.' % path)
        with tempfile.TemporaryDirectory(prefix='ground-layer-') as tmp:
            file = Path(tmp)/'layer.png'
            texture.export_texture(p, i, file)
            with Image.open(file) as image:
                return np.asarray(image.convert('RGB'), dtype=np.float32) / 255.

    rgb = to_linear(read(diffuse))
    n = material_make._unit(read(normal)) if normal else np.array([[[.5, .5, 1.]]])
    return dict(Diffuse=rgb, Normal=n, Spc_Ems_Mpc_Opc=np.array([[[material_pictures.SHINE, 0., 0.]]]))


def asset_layer(material):
    record, files = material['record'], material['files']
    if material_pictures.glows(record, files):
        raise ValueError('Choose opaque materials without glow for a baked blend.')
    textures = material_pictures.textures(record, files)
    return {role: textures[role]['make']() for role in ROLES}


def _transform(layer):
    m = layer.get('mapping') or dict(u=192, v=192)
    angle = math.radians(m.get('turn', 0))
    c, s = math.cos(angle), math.sin(angle)
    u, v = m['u'], m['v']
    return np.array([[c/u, s/u], [-s/v, c/v]]), np.array([[c, -s], [s, c]]) * np.sign([u, v])


def _source(pictures, layer, dx, dy):
    """Filter before wrapping. Normal maps are already in the game's green convention."""
    uv, rotation = _transform(layer)
    result = {}
    for role in ROLES:
        src = np.asarray(pictures[role], dtype=np.float32)
        while min(src.shape[:2]) > 1 and np.max(np.linalg.norm(
                uv * [dx, dy] * np.array(src.shape[1::-1])[:, None], axis=0)) >= 2:
            src = material_make._halve(src)
        if role == 'Normal':
            src = material_make._unit(src)
            src[:, :, :2] = (src[:, :, :2] - .5) @ rotation.T + .5
        result[role] = src
    return uv, result


def _sample(picture, uv):
    h, w = picture.shape[:2]
    if h == w == 1:
        return picture[0, 0]
    xy = uv * (w, h) - .5
    a = np.floor(xy).astype(np.int64)
    t = (xy-a).astype(np.float32)
    x, y = a[:, 0] % w, a[:, 1] % h
    right, down = (x+1) % w, (y+1) % h
    u, v = t[:, :1], t[:, 1:]
    return ((1-v) * ((1-u)*picture[y, x] + u*picture[y, right])
            + v * ((1-u)*picture[down, x] + u*picture[down, right]))


def _page(page, nx, ny, bounds, sources, strokes):
    # Global integer addresses give adjacent pages bit-identical samples in overlapping gutters.
    x0, y0, x1, y1 = bounds
    dx, dy = (x1-x0)/(nx*WIDTH), (y1-y0)/(ny*WIDTH)
    x = np.arange(recipe.SIDE) + page['column']*WIDTH - recipe.BORDER
    y = np.arange(recipe.SIDE) + page['row']*WIDTH - recipe.BORDER
    x = np.clip(x0 + (x+.5)*dx, x0, x1)
    y = np.clip(y0 + (y+.5)*dy, y0, y1)
    grid = np.stack(np.meshgrid(x, y), axis=2).reshape(-1, 2)
    sweeps = list(map(paint_field.Sweep, strokes))
    fields = {k: np.zeros((len(grid), 3), dtype=np.float32) for k in ROLES}
    for start in range(0, len(grid), 32768):
        part = slice(start, start+32768)
        xy = grid[part]
        weights = paint_field.weights(strokes, xy, sweeps=sweeps)
        weights[:, 2] += weights[:, 0]   # The original baked surface is the selected grass picture.
        for channel, (matrix, pictures) in sources.items():
            use = weights[:, channel] > 0
            if not np.any(use):
                continue
            uv = xy[use] @ matrix.T
            weight = weights[use, channel, None].astype(np.float32)
            for role, picture in pictures.items():
                fields[role][part][use] += weight * _sample(picture, uv)
    result = {role: image.reshape(recipe.SIDE, recipe.SIDE, 3) for role, image in fields.items()}
    result['Normal'] = material_make._unit(result['Normal'])
    return result


def render(shape, source, output=None, prepare=None):
    """One page per section. Source resolves a layer to three immutable linear images."""
    g = dict(kind='ground', version=3, ground=shape)
    surface_paint.validate(shape['surfacePaint'], g)
    s = shape['surfacePaint']['surfaces'][0]
    bounds = surface_paint.check_target(g)
    nx, ny = recipe._grid(g)
    dx, dy = (bounds[2]-bounds[0])/(nx*WIDTH), (bounds[3]-bounds[1])/(ny*WIDTH)
    channels = dict(earth=1, grass=2, leaves=3)
    sources = {}
    result = []
    for page, strokes in recipe.active_pages(shape, shape['surfacePaint']):

        def make():
            if not sources:
                for layer in s['palette']['layers']:
                    data = prepare(layer, dx, dy) if prepare else _source(source(layer), layer, dx, dy)
                    sources[channels[layer['id']]] = data
            return _page(page, nx, ny, bounds, sources, strokes)

        result.append(output(page, strokes, make) if output else make())
    return result
