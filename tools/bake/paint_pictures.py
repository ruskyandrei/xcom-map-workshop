"""Resolve a paint source to its static colour and matching normal in the local game.

Use the same parameter choice for the material card and the compositor. Read the real
texture mip, including any external texture cache. A multi-input shader supplies one
picture, without its animation, cut-outs, reflection, damage or other runtime effects.
"""
from functools import lru_cache
from pathlib import Path
import tempfile

import numpy as np
from PIL import Image

import material_source
import material_index
import material_make
import material_pictures
import model_slots
import paint_tiles
import settings
import surface_paint
import texture
from package import Package, cache_file


# When a native brush becomes a texture brush its strokes name these pictures directly.
_FOREST = surface_paint.TEXTURES
_ROCK = paint_tiles.TEXTURES
_ORIGINALS = {
    _FOREST['Botom_Diffuse']: (surface_paint.MATERIAL, _FOREST['Botom_Normal']),
    _FOREST['Mid_Diffuse']: (surface_paint.MATERIAL, None),
    _FOREST['Top_Diffuse']: (surface_paint.MATERIAL, _FOREST['Top_Normal']),
    _ROCK['Dirt']: (surface_paint.ROCK, _ROCK['Dirt_Normal']),
    'EarthElevation.Textures.EarthElevation_DIF': (surface_paint.ELEVATION, _FOREST['Botom_Normal']),
}
_FORMATS = {*texture.BLOCK_FORMATS, 'PF_A8R8G8B8', 'PF_G8'}
_CODES = np.arange(256, dtype=np.float32) / 255.
_COLOUR = model_slots.to_linear(_CODES).astype(np.float32)


def _colour(path, links, parameters):
    """The same parent defaults and nearest instance assignments as the scene exporter."""
    import export
    import ground_measure
    import materials
    params = {k: v for k, v in sorted(parameters.items()) if v and not export.placeholder(v)}
    if path in surface_paint.MATERIALS and 'Mid_Diffuse' in params:
        return 'Mid_Diffuse'
    if path == surface_paint.ROCK and 'Grass' in params:
        return 'Grass'
    profile = materials.profile(links, None, params, {}, {})
    return (profile['diffuseParameter'] or export.diffuse_parameter(params)
            or next((k for k in params if ground_measure.DIFFUSE_NAME.search(k)
                     and not ground_measure.NOT_DIFFUSE.search(k)), None))


def _normal(params, colour):
    """Keep a paired normal with the selected layer. A missing normal leaves that layer flat."""
    import export
    paired = (colour.replace('Diffuse', 'Normal'), colour + '_Normal', colour.split(' |')[0].replace('Diffuse', 'Normal'))
    for key in (*paired, 'Normal', 'NormalMap', 'Normal Map', 'Normal_Map', 'Normal_AB'):
        if key != colour and params.get(key) and not export.placeholder(params[key]):
            return params[key]
    return None


def _rows(entry):
    return {t['parameter']: t for t in entry.get('textures') or []
            if t.get('path') and t.get('digest') and t.get('format') in _FORMATS}


def swatch(entry):
    """The picker digest of the actual picture used for a game material."""
    import material_rows
    rows = _rows(entry)
    direct = rows.pop(material_rows.COMPILED_COLOUR, {})
    key = _colour(entry['path'], entry.get('chain') or [entry['path']], {k: t['path'] for k, t in rows.items()})
    return rows[key]['digest'] if key else direct.get('digest')


@lru_cache(maxsize=1)
def _looks():
    import looks
    return {r['material']: r['map'] for r in looks.catalogue('ground')[0]['looks']}


def offered(entry):
    # Some measured looks bind a texture directly in compiled code or use a saved colour.
    import asset_refs
    return bool(asset_refs.GAME_PATH.fullmatch(entry['path']) and (swatch(entry) or entry['path'] in _looks()))


def _extras(index):
    """An additional diffuse input is usable even when its material also samples others."""
    import asset_refs
    import export
    import ground_measure
    import material_rows
    entries = [e for e in index['materials'] if e.get('holders') and not e['path'].startswith(material_rows.LEVEL_OWN)]
    seen = {e['path'] for e in entries}
    for entry in entries:
        selection = swatch(entry)
        if selection:
            seen.update(t['path'] for t in entry['textures'] if t.get('digest') == selection)
    for entry in entries:
        rows = _rows(entry)
        rows.pop(material_rows.COMPILED_COLOUR, None)
        for key, t in rows.items():
            path = t['path']
            if path in seen or not asset_refs.GAME_PATH.fullmatch(path) or export.placeholder(path):
                continue
            colour = ground_measure.DIFFUSE_NAME.search(key) or export.DIFFUSE_NAME.search(path)
            if not colour or ground_measure.NOT_DIFFUSE.search(key):
                continue
            seen.add(path)
            params = {k: v['path'] for k, v in rows.items()}
            yield dict(path=path, name=material_rows.short(path), swatch=t['digest'],
                       source=entry['holders'][0]['package'], material=entry['path']), _normal(params, key)


def extra_pictures(index):
    return [row for row, _ in _extras(index)]


def _identity(file):
    st = file.stat()
    return str(file), st.st_size, st.st_mtime_ns


@lru_cache(maxsize=1)
def _holders(cache, identity):
    """Keep just the holder choices of the current scan, including maps from the library."""
    index = material_index.load_index(cache) if identity else None
    if not index:
        return {}
    out = {e['path']: (e['holders'][0]['package'], None) for e in index['materials'] if e.get('holders')}
    for row, normal in _extras(index):
        out[row['path']] = (row['source'], normal)
    for t in index.get('textures', {}).values():
        out.setdefault(t['path'], (t['package'], None))
    return out


@lru_cache(maxsize=256)
def _exports(identity):
    import material_scan
    return frozenset(name for name, cls in material_scan.exports_of(identity[0]).items()
                     if cls in material_source.MATERIAL_CLASSES or cls == 'Texture2D')


@lru_cache(maxsize=512)
def _holder(game, cache, imported, index_stamp, path):
    # Known looks remain paintable before the first scan. Keep their measured donor.
    look = _ORIGINALS.get(path, (path, None))[0]
    if look in _looks():
        file = settings.game_cooked(game) / (_looks()[look] + '.upk')
        if file.is_file():
            return file, _ORIGINALS.get(path, (None, None))[1]
    indexed = _holders(cache, index_stamp)
    name, normal = indexed.get(path, (None, None))
    donors = material_index.donor_list(game, imported)
    if name:
        for package, _, file, _ in donors:
            if package.lower() == name.lower():
                return file, normal
    if not indexed:
        # On a fresh machine an exchanged paint document may predate the first scan.
        for _, _, file, _ in donors:
            try:
                if path in _exports(_identity(file)):
                    return file, None
            except (OSError, ValueError):
                continue
    raise ValueError('No game picture found for %s. Scan the material library again.' % path)


def _binding(p, path, paired=None):
    """Resolve the chosen file's actual bindings, including a direct compiled input."""
    import material_facts
    import material_rows
    import materials
    i = p.by_name.get(path)
    if not i:
        raise ValueError('The map %s no longer holds %s. Refresh the material library.' % (p.path.stem, path))
    if p.cls(i) == 'Texture2D':
        normal = _ORIGINALS.get(path, (None, paired))[1]
        return path, normal if normal in p.by_name else None, None, None
    if p.cls(i) not in material_source.MATERIAL_CLASSES:
        raise ValueError('Choose a game material or colour picture for terrain paint.')
    records = {}
    link = path
    while link in p.by_name and link not in records and len(records) < 32:
        records[link] = material_facts.material_record(p, p.by_name[link])
        link = records[link].get('parent')
    links = material_facts.chain(records, path)
    phys = next((r['phys'] for r in records.values() if r.get('phys')), None)

    def readable(name):
        return (name in p.by_name and p.cls(p.by_name[name]) == 'Texture2D'
                and p.effective(p.by_name[name], 'Format') in _FORMATS)

    params = {k: v for k, v in material_rows.effective_textures(records, links).items() if readable(v)}
    key = _colour(path, links, params)
    if key:
        return params[key], _normal(params, key), None, phys
    # A few looks have a compiled texture list but no texture parameters.
    root = next(reversed(records))
    constant, _ = materials.constant_color(p, p.by_name[root])
    if constant is not None:
        return None, None, tuple(constant), phys
    colour, names = material_rows.compiled_colour(records, links, readable)
    if colour:
        normal = next((t for t in names if 'Normalmap' in str(p.effective(p.by_name[t], 'CompressionSettings'))), None)
        return colour, normal, None, phys
    # Water bottoms have a saved colour instead of a colour map.
    vectors = {k: r['default'] for k, r in records[root].get('expressions', {}).items() if r['cls'] == 'VectorParameter'}
    for rec in reversed(records.values()):
        vectors.update(rec.get('vectors', {}))
    if root in materials.BY_KIND or any(materials.COLOUR_VECTOR.search(k) for k in vectors):
        colour, _ = materials.approximate_colour(links, vectors)
        return None, None, tuple(colour), phys
    raise ValueError('%s has no readable colour picture for terrain paint.' % path)


@lru_cache(maxsize=1)
def _package(cooked, identity):
    return Package(identity[0], caches=cooked)


@lru_cache(maxsize=512)
def _source(cooked, identity, reference):
    p = _package(cooked, identity)
    colour, normal, constant, phys = _binding(p, *reference)
    names = {p.effective(p.by_name[t], 'TextureFileCacheName') for t in (colour, normal) if t}
    caches = tuple(sorted(n for n in names if n and n != 'None' and n.replace('_', '').isalnum()))
    return colour, normal, constant, phys, caches


def stamp(game, path, *, cache=None, imported=None):
    """Hashable preview key invalidated by holder or external texture cache changes."""
    if not game:
        raise ValueError('Choose a game install to use game pictures for terrain paint.')
    cache = cache or settings.configured('cache')
    index = material_index.index_path(cache) if cache else None
    cooked = settings.game_cooked(game)
    try:
        holder, paired = _holder(game, cache, imported, _identity(index) if index and index.is_file() else None, path)
        identity = _identity(holder)
        *_, caches = _source(cooked, identity, (path, paired))
        return str(cooked), identity, (path, paired), tuple(_identity(cache_file(holder.parent, n, cooked)) for n in caches)
    except OSError as error:
        raise ValueError('Could not read the game files for %s. Refresh the material library.' % path) from error


def phys(game, path, **options):
    cooked, identity, ref, _ = stamp(game, path, **options)
    return _source(Path(cooked), identity, ref)[3]


@lru_cache(maxsize=4)
def _read(cooked, identity, name, normal, caches):
    p = _package(Path(cooked), identity)
    with tempfile.TemporaryDirectory(prefix='paint-picture-') as folder:
        file = Path(folder) / 'picture.dds'
        info = texture.export_texture(p, p.by_name[name], file, container='auto')
        with Image.open(file.with_name(info['output'])) as image:
            codes = _COLOUR if not normal and info['srgb'] else _CODES
            pixels = codes[np.asarray(image.convert('RGB'))]
    # Keep the page sampler's halving chain valid even for an odd-sized source.
    size = [min(1024, 1 << (d - 1).bit_length()) for d in pixels.shape[1::-1]]
    if size != list(pixels.shape[1::-1]):
        pixels = material_pictures._resized(pixels, size, not normal)
    if normal:
        pixels = material_make._unit(pixels)
    pixels = np.asarray(pixels, dtype=np.float32)
    pixels.flags.writeable = False
    return pixels


def load(game, path, **options):
    """Linear picture arrays for baked_pages, with a neutral highlight and no glow."""
    cooked, identity, ref, caches = stamp(game, path, **options)
    diffuse, normal, constant, _, _ = _source(Path(cooked), identity, ref)
    try:
        rgb = _read(cooked, identity, diffuse, False, caches) if diffuse else np.array([[constant]], np.float32)
        n = _read(cooked, identity, normal, True, caches) if normal else np.array([[[.5, .5, 1.]]], np.float32)
    except (OSError, ValueError) as error:
        raise ValueError('Could not read the colour or normal map for %s. %s' % (path, error)) from error
    return dict(Diffuse=rgb, Normal=n, Spc_Ems_Mpc_Opc=np.array([[[material_pictures.SHINE, 0., 0.]]], np.float32))
