"""A picture file read (the asset library plan, 8.2, with 6.7's limits): the one checked reader of the pictures a
material is made from, as model_file.py is of models. The asset store's save, the Build, the page's routes and
`mapmaker asset` take what it answers, so a picture one of them takes the others take too.

A picture is told by its bytes, never by its name: PNG and JPEG by their signatures, a 2D DDS by its own ('DDS ' and
a header of 124 bytes), a TGA by its header's form (it has no signature). Its sides are read from its header and held
to the limits before a pixel is decoded:

  BYTES        64 MiB a file
  SIDE         4,096 pixels on its longer side
  PIXELS       16 Mi pixels in all

A DDS is taken when it is one 2D picture (no cube map, no volume, no DX10 header) of DXT1, DXT5 or 8-bit RGB or RGBA,
its data as long as its mips' blocks; only its first mip is read (the Build makes its own). PNG, JPEG and TGA are
decoded through Pillow. Every refusal is a PictureError with a code, the words and the remedy.

    kind_of(data)              'png', 'jpg', 'tga', 'dds' or None
    header(data)               dict(kind, width, height, alpha (whether it has one), format (a DDS's)), no pixel decoded
    read(data)                 header's dict with `pixels`: (height, width, 4) codes in 0..1 as stored (sRGB colour
                               is not made linear here), its alpha 1 where it has none
    fit_size(width, height, limit)   [w, h]: the output size a picture takes by default, each side a power of two from
                               MIN_SIDE, the longer one at most `limit` and the picture's own, the shape kept
    sizes_under(size, limit)   the sizes a picture may be chosen at instead: each halving of `size` down to MIN_SIDE
    green_guess(name)          ('directx' | 'opengl' | None, why): what a normal map's file name says of its green
"""
import io
import re
import struct

import numpy as np

KINDS = ('png', 'jpg', 'tga', 'dds')
EXTENSIONS = dict(png='png', jpg='jpg', tga='tga', dds='dds')
BYTES = 64 << 20
SIDE = 4096
PIXELS = 16 << 20
MIN_SIDE = 64
SIGNATURES = (('png', b'\x89PNG\r\n\x1a\n'), ('jpg', b'\xff\xd8\xff'), ('dds', b'DDS '))
TGA_TYPES = (1, 2, 3, 9, 10, 11)
TGA_DEPTHS = (8, 15, 16, 24, 32)
DDS_HEADER = 124
DDSD_DEPTH = 0x800000
DDSCAPS2_CUBEMAP, DDSCAPS2_VOLUME = 0x200, 0x200000
DDPF_ALPHAPIXELS, DDPF_FOURCC, DDPF_RGB = 0x1, 0x4, 0x40
SAVE_AS = 'save it as a PNG (or a JPEG, a TGA, or a DDS of DXT1 or DXT5) and give it again'


class PictureError(ValueError):
    """A picture that can't be read: `code`, its words, `remedy`, and the numbers behind it (`numbers`)."""

    def __init__(self, code, words, remedy, **numbers):
        super().__init__('%s: %s' % (words, remedy))
        self.code, self.words, self.remedy, self.numbers = code, words, remedy, numbers


def kind_of(data):
    """The picture's kind told by its bytes (the module's notes), or None."""
    data = bytes(data[:32])
    for kind, magic in SIGNATURES:
        if data.startswith(magic):
            return kind
    if _tga_header(data) is not None:
        return 'tga'
    return None


def _tga_header(data):
    if len(data) < 18:
        return None
    id_len, cmap, kind = data[0], data[1], data[2]
    width, height, depth, descriptor = struct.unpack_from('<HHBB', data, 12)
    if cmap not in (0, 1) or kind not in TGA_TYPES or depth not in TGA_DEPTHS or width == 0 or height == 0:
        return None
    if (cmap == 0) != (kind not in (1, 9)) or descriptor & 0xC0:
        return None
    return dict(width=width, height=height, alpha=depth == 32 or (descriptor & 0x0F) > 0)


def _limits(kind, width, height, size):
    if size > BYTES:
        raise PictureError('picture-bytes', 'the picture is %d bytes, more than the %d a picture may have' % (size, BYTES),
                           'make it smaller', found=size, limit=BYTES)
    if width < 1 or height < 1:
        raise PictureError('picture-empty', 'the %s says it is %d by %d pixels' % (kind.upper(), width, height), SAVE_AS)
    if max(width, height) > SIDE:
        raise PictureError('picture-side', 'the picture is %d by %d pixels, more than the %d a side a picture may have'
                           % (width, height, SIDE), 'make it smaller (the game draws at most 1,024 a side of it)',
                           found=max(width, height), limit=SIDE)
    if width * height > PIXELS:
        raise PictureError('picture-pixels', 'the picture is %d by %d pixels, more than the %d a picture may have in all'
                           % (width, height, PIXELS), 'make it smaller', found=width * height, limit=PIXELS)


def _dds(data):
    """A DDS's facts from its header (the module's rules), or a PictureError."""
    if len(data) < 4 + DDS_HEADER:
        raise PictureError('picture-short', 'the DDS is cut short (%d bytes, its header alone is 128)' % len(data), SAVE_AS)
    size, flags, height, width, _pitch, depth, mips = struct.unpack_from('<7I', data, 4)
    pf_size, pf_flags, fourcc, bits, rmask, gmask, bmask, amask = struct.unpack_from('<2I4s5I', data, 76)
    caps2 = struct.unpack_from('<I', data, 112)[0]
    if size != DDS_HEADER or pf_size != 32:
        raise PictureError('dds-header', 'the DDS\'s header is not one this editor reads (its sizes are %d and %d, not '
                           '124 and 32)' % (size, pf_size), SAVE_AS)
    if caps2 & (DDSCAPS2_CUBEMAP | DDSCAPS2_VOLUME) or (flags & DDSD_DEPTH and depth > 1):
        raise PictureError('dds-2d', 'the DDS is a cube map or a volume, not one flat picture', SAVE_AS)
    if pf_flags & DDPF_FOURCC:
        fmt = fourcc.decode('latin-1')
        if fmt not in ('DXT1', 'DXT5'):
            raise PictureError('dds-format', 'the DDS is of the format %s, not DXT1, DXT5 or 8-bit RGB or RGBA'
                               % fmt.strip('\0'), SAVE_AS, format=fmt)
        block = 8 if fmt == 'DXT1' else 16
        alpha = fmt == 'DXT5'

        def length(w, h):
            return block * max(1, (w + 3) // 4) * max(1, (h + 3) // 4)
    elif pf_flags & DDPF_RGB and bits in (24, 32) and {rmask, gmask, bmask} == {0xFF, 0xFF00, 0xFF0000}:
        alpha = bool(pf_flags & DDPF_ALPHAPIXELS) and bits == 32 and amask == 0xFF000000
        fmt = 'RGBA8' if alpha else ('RGBX8' if bits == 32 else 'RGB8')

        def length(w, h):
            return w * h * bits // 8
    else:
        raise PictureError('dds-format', 'the DDS is of a format this editor does not read (not DXT1, DXT5 or 8-bit '
                           'RGB or RGBA)', SAVE_AS)
    _limits('dds', width, height, len(data))
    need, w, h = 0, width, height
    for _ in range(max(1, min(mips, 16))):
        need += length(w, h)
        w, h = max(1, w // 2), max(1, h // 2)
    if len(data) - 128 < need:
        raise PictureError('dds-short', 'the DDS holds %d bytes of pixels where its header says %d'
                           % (len(data) - 128, need), SAVE_AS, found=len(data) - 128, need=need)
    return dict(kind='dds', width=width, height=height, alpha=alpha, format=fmt,
                masks=(rmask, gmask, bmask, amask), bits=bits, first=length(width, height))


def header(data):
    """The picture's kind, sides and whether it has an alpha, from its header alone (the module's notes)."""
    data = bytes(data)
    kind = kind_of(data)
    if kind is None:
        raise PictureError('picture-kind', 'it is not a PNG, JPEG, TGA or DDS picture (told by its bytes)', SAVE_AS)
    if kind == 'dds':
        return _dds(data)
    from PIL import Image
    try:
        with Image.open(io.BytesIO(data)) as im:
            width, height = im.size
            bands = im.getbands()
            alpha = 'A' in bands or (im.mode == 'P' and 'transparency' in im.info)
            told = (im.format or '').lower()
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        raise PictureError('picture-damaged', 'the %s does not read (%s)' % (kind.upper(), error), SAVE_AS) from None
    if {'jpeg': 'jpg'}.get(told, told) not in (kind, ''):
        raise PictureError('picture-kind', 'its bytes begin as a %s but read as a %s' % (kind.upper(), told.upper()),
                           SAVE_AS)
    _limits(kind, width, height, len(data))
    return dict(kind=kind, width=width, height=height, alpha=bool(alpha), format=None)


def read(data):
    """The picture decoded (the module's notes): header's facts and `pixels`."""
    data = bytes(data)
    facts = header(data)
    if facts['kind'] == 'dds':
        pixels = _dds_pixels(data, facts)
    else:
        from PIL import Image
        try:
            with Image.open(io.BytesIO(data)) as im:
                im.load()
                rgba = im.convert('RGBA')
                pixels = np.asarray(rgba, np.float64) / 255.0
        except (OSError, ValueError, Image.DecompressionBombError) as error:
            raise PictureError('picture-damaged', 'the %s does not read whole (%s)' % (facts['kind'].upper(), error),
                               SAVE_AS) from None
    if pixels.shape[:2] != (facts['height'], facts['width']):
        raise PictureError('picture-damaged', 'the picture decodes to %d by %d pixels where its header says %d by %d'
                           % (pixels.shape[1], pixels.shape[0], facts['width'], facts['height']), SAVE_AS)
    return dict(facts, pixels=pixels)


def _dds_pixels(data, facts):
    import dxt1
    import dxt5
    w, h = facts['width'], facts['height']
    raw = data[128:128 + facts['first']]
    if facts['format'] == 'DXT1':
        rgb = dxt1.decode_image(raw, w, h)
        return np.concatenate([rgb, np.ones((h, w, 1))], 2)
    if facts['format'] == 'DXT5':
        out = dxt5.decode_image(raw, w, h).astype(np.float64)
        out[:, :, 3] = out[:, :, 3] / 255.0 if out[:, :, 3].max() > 1.0 else out[:, :, 3]
        return out
    n = facts['bits'] // 8
    a = np.frombuffer(raw, np.uint8).reshape(h, w, n).astype(np.float64) / 255.0
    rmask = facts['masks'][0]
    order = [0, 1, 2] if rmask == 0xFF else [2, 1, 0]
    rgb = a[:, :, order]
    alpha = a[:, :, 3:4] if facts['alpha'] else np.ones((h, w, 1))
    return np.concatenate([rgb, alpha], 2)


def _floor_power(v):
    p = MIN_SIDE
    while p * 2 <= v:
        p *= 2
    return p


def fit_size(width, height, limit):
    """[w, h] by default for a picture of `width` by `height` (the module's notes)."""
    scale = min(1.0, float(limit) / max(width, height))
    return [min(limit, _floor_power(width * scale)), min(limit, _floor_power(height * scale))]


def sizes_under(size, limit=None):
    """[[w, h]] the choices a picture of output `size` [w, h] has: itself and each halving, each side kept at MIN_SIDE
    at least, the longer side at most `limit`."""
    w, h = size
    out = []
    while True:
        if limit is None or max(w, h) <= limit:
            out.append([w, h])
        if max(w, h) <= MIN_SIDE:
            return out
        w, h = max(MIN_SIDE, w // 2), max(MIN_SIDE, h // 2)


GREEN_NAMES = (
    (re.compile(r'(?:^|[_\-. ])(?:normal|nrm|nor|norm|n)?_?(?:dx|directx|d3d)(?:$|[_\-. ])', re.I), 'directx'),
    (re.compile(r'(?:^|[_\-. ])(?:normal|nrm|nor|norm|n)?_?(?:gl|opengl|ogl)(?:$|[_\-. ])', re.I), 'opengl'),
)


def green_guess(name):
    """(convention, why) a normal map's file name says (the module's notes): `_NormalDX`, `_nrm_dx`, `-directx` and the
    like DirectX; `_NormalGL`, `_ogl` and the like OpenGL; else None (a plain `_nrm`, `_normal` says nothing of it)."""
    stem = str(name or '').rsplit('/', 1)[-1].rsplit('\\', 1)[-1].rsplit('.', 1)[0]
    for pattern, convention in GREEN_NAMES:
        if pattern.search(stem):
            return convention, 'its file name, %s, says %s' % (stem, dict(directx='DirectX', opengl='OpenGL')[convention])
    if re.search(r'[_\-. ]nrm$', stem, re.I):
        return 'directx', 'its file name, %s, ends _nrm, the Unreal name for a normal map, which is drawn DirectX' % stem
    return None, 'its file name says nothing of its green'


__all__ = ['BYTES', 'KINDS', 'MIN_SIDE', 'PIXELS', 'PictureError', 'SIDE', 'fit_size', 'green_guess', 'header',
           'kind_of', 'read', 'sizes_under']
