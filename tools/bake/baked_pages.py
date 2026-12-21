"""Sample an opaque painted patch in unlit linear channels. Build and preview share the exact field."""
import math
from pathlib import Path
import tempfile
import threading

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


def asset_layer(material, *, flatten=False):
    record, files = material['record'], material['files']
    if not flatten and material_pictures.glows(record, files):
        raise ValueError('Choose opaque materials without glow for a baked blend.')
    textures = material_pictures.textures(record, files)
    fields = {role: textures[role]['make']() for role in ROLES}
    if flatten:
        fields['Spc_Ems_Mpc_Opc'][:, :, 1] = 0
    return fields


def _top_uv(shape, bounds):
    """Use the same original face as ground.build, including world alignment and slope unfolding."""
    import ground
    import looks
    plain = {k: v for k, v in shape.items() if k != 'surfacePaint'}
    plain = looks.resolved(dict(kind='ground', ground=plain))['ground']
    ground.check_free(plain)
    a, b, _, d = np.asarray(ground.faces_of(plain).polys[0]['uv0'])
    x0, y0, x1, y1 = bounds
    dx, dy = (b - a) / (x1-x0), (d - a) / (y1-y0)
    return np.column_stack((dx, dy, a-dx*x0-dy*y0)).tolist()


def _transform(layer):
    if '_uv' in layer:
        # The inverse UV Jacobian's first column is the original face tangent. Preserve
        # the sign of each axis when rotating its normal map into the page's tangent frame.
        uv = np.asarray(layer['_uv'])
        a, b = uv[:, :2]
        sign = -1 if a[0]*b[1] < a[1]*b[0] else 1
        length = math.hypot(*b)
        if not length:
            return uv, np.eye(2)
        c, s = b[1]*sign/length, -b[0]*sign/length
        return uv, np.array([[c, -s*sign], [s, c*sign]])
    m = layer.get('mapping') or dict(u=192, v=192)
    angle = math.radians(m.get('turn', 0))
    c, s = math.cos(angle), math.sin(angle)
    u, v = m['u'], m['v']
    return np.array([[c/u, s/u, 0.], [-s/v, c/v, 0.]]), np.array([[c, -s], [s, c]]) * np.sign([u, v])


def _source(pictures, layer, dx, dy):
    """Filter before wrapping. Normal maps are already in the game's green convention."""
    uv, rotation = _transform(layer)
    result = {}
    for role in ROLES:
        src = np.asarray(pictures[role], dtype=np.float32)
        while min(src.shape[:2]) > 1 and np.max(np.linalg.norm(
                uv[:, :2] * [dx, dy] * np.array(src.shape[1::-1])[:, None], axis=0)) >= 2:
            src = material_make._halve(src)
        if role == 'Normal':
            src = material_make._unit(src)
            src[:, :, :2] = (src[:, :, :2] - .5) @ rotation.T + .5
        if np.all(src == src[0, 0]):
            src = src[:1, :1].copy()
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


def _base_image(picture, matrix, x, y):
    """Separable form of _sample for an axis-aligned base. Reuse each filtered row."""
    h, w = picture.shape[:2]
    if h == w == 1:
        return np.broadcast_to(picture, (len(y), len(x), 3)).copy()
    a, b = matrix
    u = (x*a[0] + a[2])*w - .5
    v = (y*b[1] + b[2])*h - .5
    left, top = np.floor(u).astype(np.intp), np.floor(v).astype(np.intp)
    du = (u-left).astype(np.float32)[None, :, None]
    dv = (v-top).astype(np.float32)[:, None, None]
    rows = (1-du)*picture[:, left % w] + du*picture[:, (left+1) % w]
    return (1-dv)*rows[top % h] + dv*rows[(top+1) % h]


def _page(page, nx, ny, bounds, sources, strokes, channels=None, coverage=None):
    # Global integer addresses give adjacent pages bit-identical samples in overlapping gutters.
    x0, y0, x1, y1 = bounds
    dx, dy = (x1-x0)/(nx*WIDTH), (y1-y0)/(ny*WIDTH)
    x = np.arange(recipe.SIDE) + page['column']*WIDTH - recipe.BORDER
    y = np.arange(recipe.SIDE) + page['row']*WIDTH - recipe.BORDER
    x = np.clip(x0 + (x+.5)*dx, x0, x1)
    y = np.clip(y0 + (y+.5)*dy, y0, y1)
    # The commonest case on large ground is a page entirely or mostly covered by the base.
    # Sample its repeating picture once without building per-pixel brush inputs.
    base = sources.get(0)
    if base and not base[0][0, 1] and not base[0][1, 0]:
        fields = {k: _base_image(image, base[0], x, y) for k, image in base[1].items()}
        if not strokes:
            if coverage is not None:
                coverage.fill(False)
            fields['Normal'] = material_make._unit(fields['Normal'])
            return fields
        fields = {k: image.reshape(-1, 3) for k, image in fields.items()}
        sources = {k: v for k, v in sources.items() if k}
    else:
        fields = {k: np.zeros((len(x)*len(y), 3), dtype=np.float32) for k in ROLES}
    grid = np.stack(np.meshgrid(x, y), axis=2).reshape(-1, 2)
    sweeps = list(map(paint_field.Sweep, strokes))
    for start in range(0, len(grid), 32768):
        part = slice(start, start+32768)
        xy = grid[part]
        weights = paint_field.weights(strokes, xy, sweeps=sweeps, channels=channels, width=recipe.SIDE)
        if coverage is not None:
            # Use the final brush weights, including erasure, smoothing and scattering.
            # The bounds of a stroke with widely separated dabs can span the whole map.
            coverage.reshape(-1)[part] = np.any(weights[:, 1:] > 0, axis=1)
        if channels is None:
            weights[:, 2] += weights[:, 0]   # The original baked surface is the selected grass picture.
        elif 0 not in sources:
            weight = weights[:, :1].astype(np.float32)
            for pixels in fields.values():
                pixels[part] *= weight
        for channel, (matrix, pictures) in sources.items():
            use = weights[:, channel] > 0
            if not np.any(use):
                continue
            uv = xy[use] @ matrix[:, :2].T + matrix[:, 2]
            weight = weights[use, channel, None].astype(np.float32)
            for role, picture in pictures.items():
                fields[role][part][use] += weight * _sample(picture, uv)
    result = {role: image.reshape(recipe.SIDE, recipe.SIDE, 3) for role, image in fields.items()}
    result['Normal'] = material_make._unit(result['Normal'])
    return result


def inputs(shape):
    """Validate the recipe and resolve the grid, transforms and active strokes, even on a cache hit."""
    g = dict(kind='ground', version=3, ground=shape)
    surface_paint.validate(shape['surfacePaint'], g)
    s = shape['surfacePaint']['surfaces'][0]
    texture = recipe.is_texture(shape['surfacePaint'])
    bounds = recipe.texture_bounds(g)
    nx, ny = recipe._grid(g)
    dx, dy = (bounds[2]-bounds[0])/(nx*WIDTH), (bounds[3]-bounds[1])/(ny*WIDTH)
    layers = {layer['id']: layer for layer in s['palette']['layers']}
    top = _top_uv(shape, bounds) if texture else None
    return nx, ny, bounds, dx, dy, layers, top, recipe.active_pages(shape, shape['surfacePaint'])


def channels_for(layers, strokes, texture):
    if not texture:
        return dict(earth=1, grass=2, leaves=3)
    names = {s['layer'] for s in strokes if 'layer' in s} | {'base'}
    return {k: i for i, k in enumerate(k for k in layers if k in names)}


def iter_render(shape, source, output=None, prepare=None):
    """One page per section. Resolve only locally needed sources, in palette order for exact joins."""
    nx, ny, bounds, dx, dy, layers, top, pages = inputs(shape)
    texture = top is not None
    sources = {}
    source_lock = threading.Lock()

    def prepare_once(key):
        # The preview can render several pages at once. Share the source pixels read-only.
        with source_lock:
            if key not in sources:
                layer = dict(layers[key], _uv=top) if key == 'base' else layers[key]
                sources[key] = prepare(layer, dx, dy) if prepare else _source(source(layers[key]), layer, dx, dy)
            return sources[key]

    for page, strokes in pages:

        def make(page=page, strokes=strokes, *, coverage=None):
            channels = channels_for(layers, strokes, texture)
            local = {index: prepare_once(key) for key, index in channels.items() if key in layers}
            return _page(page, nx, ny, bounds, local, strokes, channels if texture else None, coverage)

        yield output(page, strokes, make) if output else make()


def render(shape, source, output=None, prepare=None):
    """Collect pages for the editor, or stream them on Build with iter_render."""
    return list(iter_render(shape, source, output, prepare))
