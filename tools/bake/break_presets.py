"""The presets a model that breaks plays (the asset library plan, 32.8; findings F-613 and F-614): each effect preset the
game's own effect, its sound and its parameter set, each blast preset the radius and damage of the game's own with its
explosion and sound, and the car's fire for one that burns first. Names and values only: model_breaks.py writes what
they expand to.

    expand(effect, blast, box)      dict(destroyed, damaged): the events of an effect preset (EFFECTS) and a blast preset
                                    (BLASTS) for a model of the mesh-frame box `box`
    assets_of(breaks)               the paths of the effects and sounds a request plays
"""


# The presets (the asset library plan, 32.8; F-613, F-614): each the game's own effect, its sound and its parameter set
# (the colours and amounts the game's props of that kind save, read from URB_Bar on 18 December 2026; Size_X/Y/Z the
# model's half extents, as the game's sets give their prop's)
_STD = dict(DIF_Exponent=2.2, Machine_Innards=1.0)
EFFECTS = {
    'dust': dict(system='FX_Destructible_Templates.Masonry', sounds=['SoundAmbience.StoneRubbleMediumCue'],
                 colors=dict(Chunk_Color=(0xa3, 0xa1, 0x9b, 255), Chunk_B_Color=(0x7d, 0x7b, 0x7a, 255),
                             Dust_Color=(0xa0, 0x9e, 0x98, 255)),
                 scalars=dict(_STD, Spawn=0.5, Chunks=1.0, panels=1.0)),
    'metal': dict(system='FX_Destructible_Templates.Metal', sounds=['SoundAmbience.DebrisMetalCue'],
                  colors=dict(Chunk_Color=(0x17, 0x21, 0x32, 255), Chunk_B_Color=(0x20, 0x29, 0x41, 255),
                              Dust_Color=(0x55, 0x55, 0x55, 0)),
                  scalars=dict(_STD, Spawn=0.75, Chunks=0.5, panels=0.5)),
    'splinters': dict(system='FX_Destructible_Templates.Wood', sounds=['SoundAmbience.DebrisWoodMediumCue'],
                      colors=dict(Chunk_Color=(0x75, 0x46, 0x2b, 255), Chunk_B_Color=(0x4e, 0x30, 0x1e, 255),
                                  Dust_Color=(0x6c, 0x69, 0x68, 255)),
                      scalars=dict(_STD, Spawn=0.25, Extra_Dust=0.5, Chunks=1.0, panels=1.0)),
    'glass': dict(system='FX_Destructible_Templates.Glass', sounds=['SoundAmbience.GlassBreakBuildingWindowCue'],
                  colors=dict(Chunk_Color=(0xcc, 0xcb, 0xc6, 255), Chunk_B_Color=(255, 255, 255, 0),
                              Dust_Color=(0x55, 0x55, 0x55, 0)),
                  scalars=dict(_STD, Spawn=2.0, Chunks=1.0, panels=1.0)),
    # (the game's sparks are a system of their own, played with a machine's debris: P_Sparks_Burst with
    # Machine_Human on the install's sparking props)
    'sparks': dict(system='FX_Environmental_XPack.P_Sparks_Burst', sounds=['SoundFX.ElectricalSparkCue',
                                                                           'SoundAmbience.DebrisMetalCue'],
                   also=dict(system='FX_Destructible_Templates.Machine_Human',
                             colors=dict(Chunk_Color=(0x12, 0x14, 0x17, 255), Chunk_B_Color=(255, 255, 255, 0),
                                         Dust_Color=(0x55, 0x55, 0x55, 0)),
                             scalars=dict(_STD, Spawn=1.0, Chunks=1.0, panels=0.75))),
    # (a fire that burns where it stood: the gas pump's and forklift's fill fire, with the looping car fire's sound)
    'fire': dict(system='FX_Fire_Dynamic.P_Fire_Fill', sounds=['SoundAmbience.FireCarTruckCue']),
}
# Blasts by size (F-614): the radius and damage of the game's own, their explosion and sound, and whether it burns a
# turn first as the vehicles do (the damaged state's fire, its sound and a damage over time of 1000 a turn later)
FIRE = dict(system='FX_Fire_Dynamic.P_Fire_DamagedVehicle', sound='SoundAmbience.FireCarTruckCue')
BLASTS = {
    'small': dict(blasts=[(96.0, 3.0, (0.0, 0.0, 0.0))], burns=False, sound='SoundAmbience.PropaneExplosionCue',
                  system='FX_Destruction_Archetypes.Cover_Destruction_Specific.Generator_96x96'),
    'car': dict(blasts=[(165.0, 6.0, (-120.0, 0.0, 0.0)), (165.0, 6.0, (120.0, 0.0, 0.0))], burns=True,
                system='FX_Vehicle_Destruction.P_Car_Explosion', sound='SoundAmbience.CarExplosionCue'),
    'large': dict(blasts=[(195.0, 15.0, (-150.0, 0.0, 0.0)), (195.0, 15.0, (0.0, 0.0, 0.0)), (195.0, 15.0, (150.0, 0.0, 0.0))],
                  burns=True, system='FX_Vehicle_Destruction.P_Car_Explosion', sound='SoundAmbience.CarExplosionCue'),
}


# ---------------------------------------------------------------------------------------------------- the presets
def _effect(spec, box, position=None):
    out = dict(kind='effect', system=spec['system'])
    if spec.get('colors') or spec.get('scalars'):
        out['params'] = dict(colors={k: list(v) for k, v in (spec.get('colors') or {}).items()},
                             scalars=dict(spec.get('scalars') or {}), size=True)
    if position is not None:
        out['position'] = [float(v) for v in position]
    return out


def expand(effect=None, blast=None, box=None):
    """dict(destroyed, damaged): the events of an effect preset (EFFECTS) and a blast preset (BLASTS) for a model of the
    mesh-frame box `box` ([x0, x1, y0, y1, z0, z1]). The blast's offsets are in the actor's frame, from its pivot; a
    burning one's fire stands in the model's middle, a third of its height up."""
    destroyed, damaged = [], []
    if effect:
        spec = EFFECTS[effect]
        destroyed.append(_effect(spec, box))
        if spec.get('also'):
            destroyed.append(_effect(spec['also'], box))
        destroyed += [dict(kind='sound', cue=c) for c in spec['sounds']]
    if blast:
        spec = BLASTS[blast]
        destroyed.append(dict(kind='effect', system=spec['system']))
        destroyed.append(dict(kind='sound', cue=spec['sound']))
        destroyed += [dict(kind='blast', radius=r, amount=a, offset=list(o)) for r, a, o in spec['blasts']]
        if spec['burns']:
            up = (box[5] - box[4]) / 3 if box else 0.0
            damaged += [dict(kind='effect', system=FIRE['system'], position=[0.0, 0.0, round(up, 1)]),
                        dict(kind='sound', cue=FIRE['sound']), dict(kind='burn', amount=1000, turns=1)]
    return dict(destroyed=destroyed, damaged=damaged)


def assets_of(breaks):
    """The paths of the effects and sounds a request plays (what the map must hold: transplant's breakAssets)."""
    out = []
    for state in ('destroyed', 'damaged'):
        for e in breaks.get(state) or []:
            path = e.get('system') or e.get('cue')
            if path and path not in out:
                out.append(path)
    return out


__all__ = ['BLASTS', 'EFFECTS', 'FIRE', 'assets_of', 'expand']
