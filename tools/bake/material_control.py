"""The control a model's material is made from, found on a game install: the game material instance the Build copies
(material_make.py; EXP-146 played it), with its parent, the textures and inputs it is copied with, and what the game
must already hold for the copy to draw. The asset library plan's first gate: every part identified on the install,
and a missing or changed part named with what to do about it.

  resolve(game, shared=None, shaders=False, keep=None) -> dict, or Missing
  python -B tools/bake/material_control.py [--game <install>] [--shaders]

The map is found among the install's maps as the editor finds a donor (library_donors.donor_path); the game install
comes from the settings when none is given. What is checked, in order, each failure a Missing with its code:

  map-missing      URB_Bar is not among the install's maps
  map-unreadable   its package can't be read
  base-missing     the map holds no ArcadeMachine.Materials.ArcadeMachine
  base-changed     it is not a MaterialInstanceConstant of PROP_Objects with no permutation of its own, or sets no
                   texture for one of Diffuse, Normal and Spc_Ems_Mpc_Opc, or no EmsValue: not the game's own
  parent-missing   PROP_Objects, its parent, is not in the map
  texture-missing  a texture it names is no Texture2D of the map, or its texture cache is not in the cooked folder
  startup-missing  its physical material is in no package the game always loads (ALWAYS_LOADED)
  shaders-missing  (with `shaders`) the install's shader cache has no compiled shaders for PROP_Objects without
                   switches: a copy would draw as the engine's default material
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import paths  # noqa: E402
paths.use('viewer', 'upk')

MAP = 'URB_Bar'
MATERIAL = 'ArcadeMachine.Materials.ArcadeMachine'
MASTER = 'GEN_MaterialParents.Master_Materials.PROP_Objects'
TEXTURES = ('Diffuse', 'Normal', 'Spc_Ems_Mpc_Opc')     # material_make.ROLES
SCALARS = ('EmsValue',)
# The packages the game loads before any map (T-32: a map's imports are found only in these): the startup package
# and the script packages, whose classes' defaults carry art (XComGame holds PhysicalMaterials.PM_Metal)
ALWAYS_LOADED = ('Startup', 'XComGame', 'Engine', 'Core', 'GameFramework', 'XComStrategyGame')
VERIFY = ("Verify the game's files (in Steam: the game's Properties, Installed Files, Verify integrity of game files), "
          "or set the game setting to a complete Enemy Within install (python tools/viewer/viewer.py settings "
          "--game <folder>).")


class Missing(ValueError):
    """A part of the control the install lacks: `code` (the module's list), `missing` (what), `fix` (what to do)."""

    def __init__(self, code, missing, fix=VERIFY):
        super().__init__('%s %s' % (missing, fix))
        self.code, self.missing, self.fix = code, missing, fix


def _changed(what):
    return Missing('base-changed', "This install's %s has %s, not the game's own %s: a mod may have replaced the map."
                   % (MAP, what, MATERIAL), "Restore the game's own file: " + VERIFY[0].lower() + VERIFY[1:])


def resolve(game, shared=None, shaders=False, keep=None):
    """The control on the install `game`: dict(map, package (its file), digest (its SHA-256), kind (settings.game_kind),
    material and index (the instance in the map), master and masterIndex, textures {parameter: dict(texture, index,
    format, cache)}, scalars {name: value}, phys (its physical material, or None: held by a package the game always loads), shaderMap (the shader cache's map,
    with `shaders`; else None)). `shared`: a reader's (library_donors.share), so its donors and packages are reused.
    `keep`: where the shader cache's decompressed copy may be kept (shader_cache.open_cache). Missing otherwise."""
    import library_donors
    import settings
    from package import Package, FormatError, cache_file
    from projects import ProjectError
    game = Path(game)
    shared = library_donors.share(game, None, shared)
    try:
        path = library_donors.donor_path(game, MAP, shared, what="a model's material is copied")
    except ProjectError:
        raise Missing('map-missing', 'The map %s, which a model\'s material is copied from, is not in the game install '
                      '(%s).' % (MAP, settings.kind_label(game))) from None
    try:
        p = Package(path, caches=shared.get('caches'))
    except (OSError, ValueError) as error:
        raise Missing('map-unreadable', 'The map %s could not be read (%s).' % (MAP, error)) from None
    index = p.by_name.get(MATERIAL)
    if index is None:
        raise Missing('base-missing', 'The map %s holds no %s, the material a model\'s material is copied from.'
                      % (MAP, MATERIAL))
    try:
        found = _read(p, index, path, cache_file)
    except (FormatError, ValueError, KeyError, IndexError) as error:
        if isinstance(error, Missing):
            raise
        raise _changed('a material that does not read as expected (%s)' % error) from None
    found.update(map=MAP, package=str(path), digest=library_donors.digest_of(path), kind=settings.game_kind(game))
    found['phys'] = _startup(game, found['phys'])
    found['shaderMap'] = _shaders(game, p, found['masterIndex'], keep) if shaders else None
    return found


def _read(p, index, path, cache_file):
    if p.cls(index) != 'MaterialInstanceConstant':
        raise _changed('a %s' % p.cls(index))
    if p.own(index, 'bHasStaticPermutationResource', False):
        raise _changed('a shader permutation of its own')
    parent = p.own(index, 'Parent', 0) or 0
    if parent <= 0 or p.name(parent) != MASTER:
        if MASTER not in p.by_name:
            raise Missing('parent-missing', 'The map %s holds no %s, the parent of %s.' % (MAP, MASTER, MATERIAL))
        raise _changed('another parent (%s)' % (p.name(parent) if parent else 'none'))
    if p.cls(parent) != 'Material':
        raise _changed('a parent that is a %s' % p.cls(parent))
    textures, scalars = {}, {}
    for row in p.structs(p.own(index, 'TextureParameterValues')):
        name = row.get(('ParameterName', 0), {}).get('value')
        textures[name] = row.get(('ParameterValue', 0), {}).get('value')
    for row in p.structs(p.own(index, 'ScalarParameterValues')):
        name = row.get(('ParameterName', 0), {}).get('value')
        scalars[name] = row.get(('ParameterValue', 0), {}).get('value')
    lacking = [t for t in TEXTURES if not isinstance(textures.get(t), int) or not textures.get(t)]
    if lacking:
        raise _changed('no texture for %s' % ', '.join(lacking))
    lacking = [s for s in SCALARS if not isinstance(scalars.get(s), float)]
    if lacking:
        raise _changed('no value for %s' % ', '.join(lacking))
    out = {}
    for role in TEXTURES:
        t = textures[role]
        if t < 0 or p.cls(t) != 'Texture2D':
            raise Missing('texture-missing', 'The texture %s of %s is not a texture the map %s holds.'
                          % (p.name(t), MATERIAL, MAP))
        cache = p.effective(t, 'TextureFileCacheName')
        if cache is not None:
            file = cache_file(Path(path).parent, cache, p.caches)
            if not file.is_file():
                raise Missing('texture-missing', 'The texture cache %s.tfc, which holds the larger pictures of %s, is '
                              'not in the game install.' % (cache, p.name(t)))
        out[role] = dict(texture=p.name(t), index=t, format=p.effective(t, 'Format'), cache=cache)
    phys = p.own(index, 'PhysMaterial', 0) or 0
    return dict(material=MATERIAL, index=index, master=MASTER, masterIndex=parent, textures=out,
                scalars={s: scalars[s] for s in SCALARS}, phys=p.name(phys) if phys else None)


def _startup(game, phys):
    """The physical material's path, checked to be in a package the game always loads (ALWAYS_LOADED: a map's imports
    come from packages loaded before it, T-32); None when the instance names none."""
    import settings
    from package import Package
    if phys is None:
        return None
    for name in ALWAYS_LOADED:
        for folder in settings.cooked_folders(game):
            file = Path(folder) / (name + '.upk')
            try:
                if file.is_file() and phys in Package(file).by_name:
                    return phys
            except (OSError, ValueError):
                continue
    raise Missing('startup-missing', 'The physical material %s of %s is in no package the game always loads (%s).'
                  % (phys, MATERIAL, ', '.join(ALWAYS_LOADED)))


def _shaders(game, p, master, keep):
    """The index of the shader cache's map PROP_Objects draws with when nothing switches it (what the copy, with no
    permutation of its own, draws with)."""
    import material_programs
    import settings
    import shader_cache
    from package import FormatError
    path = settings.game_cooked(game) / shader_cache.FILE_NAME
    try:
        cache = shader_cache.open_cache(path, keep=keep)
        how, base, switches, _ = material_programs.shader_key(p, master)
        kind, smap = material_programs.match(cache, base, switches)
    except (OSError, ValueError, FormatError) as error:
        raise Missing('shaders-missing', 'The game\'s shader cache %s could not be read (%s).'
                      % (shader_cache.FILE_NAME, error)) from None
    if smap is None or kind != 'exact':
        raise Missing('shaders-missing', 'The game\'s shader cache has no compiled shaders for %s (%s): a copy would '
                      'draw as the default material.' % (MASTER, kind))
    return smap.index


def main(argv=None):
    import argparse
    import json
    import settings
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--game', help="the game install (default: the game setting's)")
    ap.add_argument('--shaders', action='store_true', help="check the shader cache too (it takes some seconds)")
    a = ap.parse_args(argv)
    if a.game:
        game = Path(a.game)
    else:
        game, why = settings.game_install(settings.load_settings())
        if game is None:
            raise SystemExit(why)
    try:
        found = resolve(game, shaders=a.shaders)
    except Missing as error:
        print(json.dumps(dict(ok=False, code=error.code, missing=error.missing, fix=error.fix), indent=1))
        return 1
    print(json.dumps(dict(ok=True, **{k: v for k, v in found.items() if k != 'package'}), indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
