"""The presets a model that breaks plays (the asset library plan, 32.8; findings F-613, F-614, F-710 to F-716 and
F-729 to F-733): each
effect preset the game's own effect, its sound and its parameter set, each blast preset the radius and damage of the
game's own with its explosion and sound, and the car's fire for one that burns first. A model's record names a preset
(`breaks.effect`, `breaks.blast`); what the name is made of lives here only, so a later editor can change a preset
without touching an asset. model_breaks.py writes what they expand to.

    EFFECTS, BLASTS                 the presets by name, each with its words (what it is, for the editor and the map
                                    maker) and what it is made of
    VERSION                         what the table is made of: the Build's request names it (model_breaks.check), so a
                                    build compiled under another table is compiled again, and the build's captured
                                    assets keep it (asset_pins.Pins.table), so a build made under another is stale
    OFFERED                         the one table the game runs fill in: (kind, name) -> (status, evidence); only
                                    'played' is offered (offered()); the others are built and checked offline and wait
                                    for their run. A trial builds them by naming them in TRYING or in the environment
                                    variable XMW_TRY_BREAKS (`effect/<name>`, `blast/<name>`, `*` for all, split by
                                    commas), read by the compiler's process; `rebuilt/<name>` (or `rebuilt/*`) builds
                                    an offered effect as its `rebuilt` make-up (make_up)
    rebuilt(effect)                 whether this process's trial builds the effect as its `rebuilt` make-up (the
                                    compiler says so in the request: `rebuilt`, so the Build follows it)
    make_up(effect, rebuilt_)       an effect preset as it is built: its table entry, or with `rebuilt_` (None: as
                                    rebuilt() says) the entry with its `rebuilt` fields over it
    expand(effect, blast, box, burns_first, footprint, rebuilt_)
                                    dict(destroyed, damaged, lasting): the events of the presets for a model of the
                                    mesh-frame box `box` ([x0, x1, y0, y1, z0, z1]), and whether the model stays in its
                                    destroyed state for good (the fire's: the game's lasting effects save
                                    TimeBeforeDeath -1); a blast counted from the model's sides takes `footprint` (the
                                    model's collision box in the same frame: placed_blasts)
    placed_blasts(blast, footprint) [(radius, damage, offset)] of a blast preset on a model of that footprint: its own
                                    blasts, or for one counted from its sides (`edge`) one blast at the footprint's
                                    middle, foot high, its radius the edge plus the footprint's larger half
    reach(blast, footprint)         (the farthest it reaches from the model's middle, its damage)
    beyond(blast, footprint)        (the least, the most) it reaches beyond the footprint's sides, or None unknown
    assets_of(effect, blast, burns_first, rebuilt_)
                                    the paths of the effects, sounds and impact definitions the presets play (what the
                                    map must hold)
    words(kind, name, footprint)    the preset in words, with the blast's reach in tiles and its damage
    label(kind, name)               the name the editor and the map maker show it by (dust's is Rubble: what the game
                                    run showed of it, chunks of rubble; the stored name stays `dust`, which records name)
    name_of(kind, word)             the preset a name or a label names (any case), or None
    listing(kind)                   [dict(name, label, offered, words)] in the table's order (the map maker's help and
                                    `asset show`)
    burns(blast, burns_first)       whether a blast burns a turn first (its preset's own, unless the record says)
    bring_bytes(path)               about what bringing an effect or a sound into a map costs (the audit's closures)
    DONORS                          a map of the game's that holds each effect and sound, which the Build brings it
                                    from into a map that lacks it

An effect's parameter set is the game's own set of its reference prop, parameter for parameter, in the game's order
(F-714: the proof wrote a third of them, and the run saw none of its debris), its Size_X and Size_Y the model's half
extents as the game's sets give their prop's, and its Size_Z the model's half height as played in EXP-198, or, with
`heights` 'whole', its whole height, which is what the game's sets give (F-732: the median of 963 debris actions is
1.75 half heights; the templates spawn from the bounds' bottom middle upward). Where the reference prop's action names
an impact definition (`impacts`: {system: path}) the action names it too: the game's script then spawns, beside the
template, the effect the definition gives the last damage's type (an explosion's: burning sparks and small fires,
F-733).
"""
import os

VERSION = 3        # 3: stage B1b: EXP-198's presets offered (fire, metal, dust as Rubble, the large blast), the small
#                    blast counted from the model's sides, the impact definitions and the whole heights

# (a parameter: (name, 'color', (r, g, b, a), vector) its Color and the Vector the game's sets save beside it;
# (name, 'scalar', value or None for none saved); (name, 'vector', scalar, vector); (name, 'size') the model's half
# extent on that axis, Size_Z its whole height where the preset's `heights` is 'whole')
_INNARDS = ('Machine_Innards_Color', 'color', (0x7f, 0x7f, 0x7f, 0x00), (0.5, 0.5, 0.5))
_MASONRY = [  # URB_Bar's ARC_ParkingBlock, DPS_ParkingBlock
    ('Chunk_Color', 'color', (0xa3, 0xa1, 0x9b, 0xff), (1.0, 1.0, 1.0)), ('Chunk_Brightness', 'scalar', 1.0),
    ('Chunk_B_Color', 'color', (0x7d, 0x7b, 0x7a, 0xff), (1.0, 1.0, 1.0)), ('Chunk_B_Brightness', 'scalar', 1.0),
    ('Dust_Color', 'color', (0xa0, 0x9e, 0x98, 0xff), (0.3, 0.3, 0.3)), ('Dust_Brightness', 'scalar', 1.0),
    _INNARDS, ('Machine_Innards_Brightness', 'scalar', 1.0), ('Spawn', 'scalar', 0.5), ('Extra_Dust', 'scalar', None),
    ('Extra_Masked_Chunks', 'scalar', None), ('Chunks', 'scalar', 1.0), ('panels', 'scalar', 1.0),
    ('Machine_Innards', 'scalar', 1.0), ('Size_X', 'size'), ('Size_Y', 'size'), ('Size_Z', 'size'),
    ('Panel_Size', 'scalar', 1.0), ('Machine_Innards_Size', 'scalar', 1.0), ('DIF_Exponent', 'scalar', 2.2),
]
_METAL = [  # URB_Bar's ARC_CommercialKitchenCounter, DPS_CommercialKitchenCounter
    ('Chunk_Color', 'color', (0x97, 0xaf, 0xab, 0xff), (1.0, 1.0, 1.0)), ('Chunk_Brightness', 'scalar', 1.0),
    ('Chunk_Size', 'vector', 1.0, (1.0, 1.0, 1.0)),
    ('Chunk_B_Color', 'color', (0xff, 0xff, 0xff, 0x00), (1.0, 1.0, 1.0)), ('Chunk_B_Brightness', 'scalar', 1.0),
    ('Chunk_B_Size', 'vector', 1.0, (1.0, 1.0, 1.0)),
    ('Dust_Color', 'color', (0x55, 0x55, 0x55, 0x00), (0.3, 0.3, 0.3)), ('Dust_Brightness', 'scalar', 1.0),
    ('Dust_Size', 'scalar', 1.0), ('Masked_Chunk_Size', 'vector', 1.0, (1.0, 1.0, 1.0)),
    _INNARDS, ('Machine_Innards_Brightness', 'scalar', 1.0), ('Spawn', 'scalar', 1.0), ('Extra_Dust', 'scalar', None),
    ('Extra_Masked_Chunks', 'scalar', None), ('Chunks', 'scalar', 1.0), ('panels', 'scalar', 0.8),
    ('Machine_Innards', 'scalar', 1.0), ('Size_X', 'size'), ('Size_Y', 'size'), ('Size_Z', 'size'),
    ('Vertical_Velocity_Added', 'scalar', None), ('Panel_Size', 'vector', 1.0, (1.0, 1.0, 1.0)),
    ('Machine_Innards_Size', 'scalar', 1.0), ('DIF_Exponent', 'scalar', 2.2),
]
_WOOD = [  # URB_Bar's ARC_DinerTableWood_Dest, DPS_DinerTableWood
    ('Chunk_Color', 'color', (0x75, 0x46, 0x2b, 0xff), (1.0, 1.0, 1.0)), ('Chunk_Brightness', 'scalar', 1.0),
    ('Chunk_B_Color', 'color', (0x4e, 0x30, 0x1e, 0xff), (1.0, 1.0, 1.0)), ('Chunk_B_Brightness', 'scalar', 1.0),
    ('Dust_Color', 'color', (0x6c, 0x69, 0x68, 0xff), (0.3, 0.3, 0.3)), ('Dust_Brightness', 'scalar', 1.0),
    _INNARDS, ('Machine_Innards_Brightness', 'scalar', 1.0), ('Spawn', 'scalar', 0.25), ('Extra_Dust', 'scalar', 0.5),
    ('Extra_Masked_Chunks', 'scalar', None), ('Chunks', 'scalar', 1.0), ('panels', 'scalar', 1.0),
    ('Machine_Innards', 'scalar', 1.0), ('Size_X', 'size'), ('Size_Y', 'size'), ('Size_Z', 'size'),
    ('Panel_Size', 'scalar', 1.0), ('Machine_Innards_Size', 'scalar', 0.25), ('DIF_Exponent', 'scalar', 2.2),
]
_GLASS = [  # URB_Bar's ARC_ComKitWindow_LongDoubleA, DPS_CKW_LongDouble_Glass
    ('Chunk_Color', 'color', (0xff, 0xff, 0xff, 0xff), (1.0, 1.0, 1.0)), ('Chunk_Brightness', 'scalar', 1.4),
    ('Chunk_B_Color', 'color', (0xff, 0xff, 0xff, 0x00), (1.0, 1.0, 1.0)), ('Chunk_B_Brightness', 'scalar', 1.0),
    ('Dust_Color', 'color', (0xa4, 0xa4, 0xa4, 0x00), (0.3, 0.3, 0.3)), ('Dust_Brightness', 'scalar', 1.0),
    _INNARDS, ('Machine_Innards_Brightness', 'scalar', 1.0), ('Spawn', 'scalar', 2.0), ('Extra_Dust', 'scalar', None),
    ('Extra_Masked_Chunks', 'scalar', None), ('Chunks', 'scalar', 1.0), ('panels', 'scalar', 1.0),
    ('Machine_Innards', 'scalar', 1.0), ('Size_X', 'size'), ('Size_Y', 'size'), ('Size_Z', 'size'),
    ('Panel_Size', 'scalar', 1.0), ('Machine_Innards_Size', 'scalar', 1.0), ('DIF_Exponent', 'scalar', 2.2),
]
_MACHINE = [  # URB_Bar's ARC_StoreTV_B, DPS_StoreTV_b
    ('Chunk_Color', 'color', (0x12, 0x14, 0x17, 0xff), (1.0, 1.0, 1.0)), ('Chunk_Brightness', 'scalar', 1.0),
    ('Chunk_B_Color', 'color', (0xff, 0xff, 0xff, 0x00), (1.0, 1.0, 1.0)), ('Chunk_B_Brightness', 'scalar', 1.0),
    ('Dust_Color', 'color', (0x55, 0x55, 0x55, 0x00), (0.3, 0.3, 0.3)), ('Dust_Brightness', 'scalar', 1.0),
    _INNARDS, ('Machine_Innards_Brightness', 'scalar', 1.0), ('Spawn', 'scalar', 1.0), ('Extra_Dust', 'scalar', None),
    ('Extra_Masked_Chunks', 'scalar', None), ('Chunks', 'scalar', 1.0), ('panels', 'scalar', 0.75),
    ('Machine_Innards', 'scalar', 1.0), ('Size_X', 'size'), ('Size_Y', 'size'), ('Size_Z', 'size'),
    ('Panel_Size', 'vector', 1.0, (0.5, 0.5, 0.5)), ('Machine_Innards_Size', 'scalar', 0.5),
    ('DIF_Exponent', 'scalar', 2.2),
]
_SPARKS = [  # URB_Bar's ARC_StoreTV_B, DPS_StoreTV_B_Sparks
    ('Chunk_Color', 'color', (0xff, 0xfe, 0xa4, 0xff), (1.0, 1.0, 1.0)), ('Chunk_Brightness', 'scalar', 1.0),
    ('Chunk_Size', 'vector', 1.0, (1.0, 1.0, 1.0)),
    ('Chunk_B_Color', 'color', (0xff, 0xff, 0xff, 0x00), (1.0, 1.0, 1.0)), ('Chunk_B_Brightness', 'scalar', 1.0),
    ('Chunk_B_Size', 'vector', 1.0, (1.0, 1.0, 1.0)),
    ('Dust_Color', 'color', (0x55, 0x55, 0x55, 0x00), (0.3, 0.3, 0.3)), ('Dust_Brightness', 'scalar', 1.0),
    ('Dust_Size', 'scalar', 1.0), ('Masked_Chunk_Size', 'vector', 1.0, (1.0, 1.0, 1.0)),
    _INNARDS, ('Machine_Innards_Brightness', 'scalar', 1.0), ('Spawn', 'scalar', 1.0), ('Extra_Dust', 'scalar', None),
    ('Extra_Masked_Chunks', 'scalar', None), ('Chunks', 'scalar', 1.0), ('panels', 'scalar', 1.0),
    ('Machine_Innards', 'scalar', 1.0), ('Size_X', 'size'), ('Size_Y', 'size'), ('Size_Z', 'size'),
    ('Vertical_Velocity_Added', 'scalar', None), ('Panel_Size', 'vector', 1.0, (1.0, 1.0, 1.0)),
    ('Machine_Innards_Size', 'scalar', 1.0), ('DIF_Exponent', 'scalar', 2.2), ('Frequency', 'scalar', 4.0),
    ('Spark_Size', 'scalar', 1.0),
]

# The effect presets: each its effects ([system, its parameter set or None, its position over the foot of the model's
# bounds or None]), its sounds, its reference prop of the game's (what its parameters were read from, on URB_Bar, and
# what a test holds the built actions to, field for field), and its words. `lasting`: the model stays in its destroyed
# state for good, so what it plays goes on (the game's six props with lasting sparks save TimeBeforeDeath -1, F-713).
FIRE = dict(system='FX_Fire_Dynamic.P_Fire_DamagedVehicle', sound='SoundAmbience.FireCarTruckCue')
# the impact definitions the reference props' debris actions name (F-733): the game's script spawns, beside the
# template, the effect each gives the last damage's type (an explosion's Fire_Md, Fire or Fire_Md_NoFloor: burning
# sparks for a second or two and small fires for a few; a bullet's none)
IMPACTS = 'FX_Destruction_Data_Types.Impacts_Destructibles.'
IMPACT_MED, IMPACT_LARGE, IMPACT_NO_FLOOR = IMPACTS + 'Med', IMPACTS + 'Large', IMPACTS + 'Med_NoFloor'
EFFECTS = {
    # (shown as Rubble: EXP-198 saw its chunks and heard it, and no dust cloud; its name stays dust, records name it.
    # `rebuilt`: its make-up after stage B1b's reading, built only for a trial (XMW_TRY_BREAKS rebuilt/dust))
    'dust': dict(effects=[('FX_Destructible_Templates.Masonry', _MASONRY, None)], label='Rubble',
                 sounds=['SoundAmbience.StoneRubbleMediumCue'], reference='ParkingBlock.Archetypes.ARC_ParkingBlock',
                 words='chunks of rubble flying as the game\'s concrete blocks break, and the sound of falling stone',
                 rebuilt=dict(heights='whole', impacts={'FX_Destructible_Templates.Masonry': IMPACT_MED})),
    'metal': dict(effects=[('FX_Destructible_Templates.Metal', _METAL, None)],
                  sounds=['SoundAmbience.DebrisMetalCue'],
                  reference='CommercialKitchenCounter.Archetypes.ARC_CommercialKitchenCounter',
                  words='metal debris and its clatter, as the game\'s kitchen counters break',
                  rebuilt=dict(heights='whole', impacts={'FX_Destructible_Templates.Metal': IMPACT_LARGE})),
    # (the three not offered are made as the game makes their reference props': the whole height, and the impact
    # definition their actions name, F-732 and F-733)
    'splinters': dict(effects=[('FX_Destructible_Templates.Wood', _WOOD, None)],
                      sounds=['SoundAmbience.DebrisWoodMediumCue'],
                      reference='DinerTable.Archetypes.ARC_DinerTableWood_Dest',
                      words='wood splinters and dust, as the game\'s wooden tables break, and the sound of wood',
                      heights='whole', impacts={'FX_Destructible_Templates.Wood': IMPACT_MED}),
    'glass': dict(effects=[('FX_Destructible_Templates.Glass', _GLASS, None)],
                  sounds=['SoundAmbience.GlassBreakBuildingWindowCue'],
                  reference='ComKitWindows.Archetypes.ARC_ComKitWindow_LongDoubleA',
                  words='shards of glass and the sound of a window breaking, as the game\'s windows break',
                  heights='whole'),
    'sparks': dict(effects=[('FX_Destructible_Templates.Machine_Human', _MACHINE, None),
                            ('FX_Environmental_XPack.P_Sparks_Burst', _SPARKS, None)],
                   sounds=['SoundFX.ElectricalSparkCue', 'SoundAmbience.DebrisMetalCue'],
                   heights='whole', impacts={'FX_Destructible_Templates.Machine_Human': IMPACT_NO_FLOOR},
                   reference='StoreTV.Archetypes.ARC_StoreTV_B',
                   words='a burst of electrical sparks with a machine\'s debris, as the game\'s televisions break, and '
                         'the crackle of sparks'),
    # (the car's own fire, which showed in the game (EXP-194), and its crackle, on the destroyed event; the model
    # stays destroyed for good so the fire burns on, before and after a load alike: a looping sound in a destroyed
    # event of a model that goes on to its last state is played again at a load and never stopped there, F-712)
    'fire': dict(effects=[(FIRE['system'], None, (0.0, 0.0, 15.0))], sounds=[FIRE['sound']], lasting=True,
                 reference='VEH_SedanB.Prefab.PRE_SedanBWreckA.PRE_SedanBWreckA_Arc1',
                 words='the car\'s own fire and its crackle, burning on where it stood for the rest of the mission'),
}
# Blasts by size (F-614): the radius and damage of the game's own, their explosion and sound, and whether it burns a
# turn first as the vehicles do (the damaged state's fire, its sound and a damage over time of 1000 a turn later).
# `edge`: a blast counted from the model's sides (placed_blasts): one blast at the middle of the model's footprint, foot
# high, reaching `edge` beyond its farthest side, as the game's one-blast props reach about half a tile beyond theirs
# (the generator 46 to 47, the gas pump 56, the golf cart 44: F-729); its `blasts` row is its blast on a model one tile
# across, the generator's own
BLASTS = {
    'small': dict(blasts=[(96.0, 3.0, (0.0, 0.0, 0.0))], edge=48.0, burns=False, sound='SoundAmbience.PropaneExplosionCue',
                  system='FX_Destruction_Archetypes.Cover_Destruction_Specific.Generator_96x96',
                  words='a generator\'s blast and its bang, counted from the model\'s sides'),
    'car': dict(blasts=[(165.0, 6.0, (-120.0, 0.0, 0.0)), (165.0, 6.0, (120.0, 0.0, 0.0))], burns=True,
                system='FX_Vehicle_Destruction.P_Car_Explosion', sound='SoundAmbience.CarExplosionCue',
                words='a car\'s explosion, two blasts 120 units either side of its middle'),
    'large': dict(blasts=[(195.0, 15.0, (-150.0, 0.0, 0.0)), (195.0, 15.0, (0.0, 0.0, 0.0)), (195.0, 15.0, (150.0, 0.0, 0.0))],
                  burns=True, system='FX_Vehicle_Destruction.P_Car_Explosion', sound='SoundAmbience.CarExplosionCue',
                  words='a tank\'s explosion, three blasts along its length'),
}
TILE = 96.0

# The one table the game runs fill in: (kind, name) -> (status, evidence). Only 'played' is offered; 'built' is built
# and checked offline (its effects and sounds in the map, wired field for field as its reference prop's), not yet seen
# in the game.
OFFERED = {
    ('blast', 'car'): ('played', 'EXP-194: a car\'s look, sound and damage, two in a group, burns first'),
    ('blast', 'small'): ('built', 'EXP-198: seen and heard, but its 96 from the middle reached nothing beyond a model '
                                  'two tiles across (F-726)'),
    ('blast', 'large'): ('played', 'EXP-198: a fireball, burning pieces and its sound; a can and most of a made wall '
                                   'broken (F-726)'),
    ('effect', 'dust'): ('played', 'EXP-198: a few chunks in the blast\'s frame and its sound, no dust cloud: shown as '
                                   'Rubble (F-724)'),
    ('effect', 'metal'): ('played', 'EXP-198: a few pale chunks in the blast\'s frame and its sound (F-724)'),
    ('effect', 'splinters'): ('built', 'EXP-198: its pieces seen, its sound not caught (F-724)'),
    ('effect', 'glass'): ('built', 'EXP-198: its shards seen, its sound not caught (F-724)'),
    ('effect', 'sparks'): ('built', 'EXP-198: both its sounds heard, no spark seen (F-724)'),
    ('effect', 'fire'): ('played', 'EXP-198: the car\'s fire on the wreck over turns and a load, one fire (F-725)'),
}
# a trial's own: the keys of OFFERED a private trial builds as if offered (('*',) any; (kind, '*') any of a kind),
# empty in every editor run: a trial sets it, or XMW_TRY_BREAKS, before it compiles
TRYING = set()
# (about what bringing each into a map that lacks it costs: the audit's closures into URB_Bar, bytes;
# research/evidence/asset-library-b1-breaking-props-2026-12-19.json)
BRING_BYTES = {
    'FX_Destructible_Templates.Masonry': 89680, 'SoundAmbience.StoneRubbleMediumCue': 410607,
    'FX_Destructible_Templates.Metal': 63628, 'SoundAmbience.DebrisMetalCue': 178229,
    'FX_Destructible_Templates.Wood': 63886, 'SoundAmbience.DebrisWoodMediumCue': 227731,
    'FX_Destructible_Templates.Glass': 188603, 'SoundAmbience.GlassBreakBuildingWindowCue': 302818,
    'FX_Destructible_Templates.Machine_Human': 127974, 'FX_Environmental_XPack.P_Sparks_Burst': 30049,
    'SoundFX.ElectricalSparkCue': 120108, 'FX_Fire_Dynamic.P_Fire_DamagedVehicle': 203620,
    'SoundAmbience.FireCarTruckCue': 101079, 'FX_Vehicle_Destruction.P_Car_Explosion': 4643300,
    'SoundAmbience.CarExplosionCue': 495666,
    'FX_Destruction_Archetypes.Cover_Destruction_Specific.Generator_96x96': 179234,
    'SoundAmbience.PropaneExplosionCue': 133567,
    # (the impact definitions with their effects' closures, from URB_Bar: stage B1b, 19 December 2026; every one of
    # the eleven town maps read holds all three, F-733)
    IMPACT_MED: 133353, IMPACT_LARGE: 135451, IMPACT_NO_FLOOR: 128373,
}
# (and what the same adds to a map's file, each export compressed alone as the Build stores a block:
# model_weight.compressed_alone over the closure from its donor, DONORS; measured 19 December 2026)
BRING_DISK = {
    'FX_Destructible_Templates.Glass': 169820, 'FX_Destructible_Templates.Machine_Human': 91473,
    'FX_Destructible_Templates.Masonry': 56986, 'FX_Destructible_Templates.Metal': 43831,
    'FX_Destructible_Templates.Wood': 40860,
    'FX_Destruction_Archetypes.Cover_Destruction_Specific.Generator_96x96': 121847,
    'FX_Environmental_XPack.P_Sparks_Burst': 18574, 'FX_Fire_Dynamic.P_Fire_DamagedVehicle': 173839,
    'FX_Vehicle_Destruction.P_Car_Explosion': 3526006, 'SoundAmbience.CarExplosionCue': 495423,
    'SoundAmbience.DebrisMetalCue': 177360, 'SoundAmbience.DebrisWoodMediumCue': 225990,
    'SoundAmbience.FireCarTruckCue': 100991, 'SoundAmbience.GlassBreakBuildingWindowCue': 299919,
    'SoundAmbience.PropaneExplosionCue': 133089, 'SoundAmbience.StoneRubbleMediumCue': 409906,
    'SoundFX.ElectricalSparkCue': 119024, IMPACT_MED: 79675, IMPACT_LARGE: 80808, IMPACT_NO_FLOOR: 77503,
}
# a map of the game's that holds each, which the Build brings it from where the map being built lacks it (URB_Bar
# where it holds it, the control's map; else URB_Boulevard; the electrical spark's only on the alien maps)
_BAR, _BOULEVARD = 'URB_Bar', 'URB_Boulevard'
DONORS = {path: _BAR for path in BRING_BYTES}
DONORS.update({'FX_Destruction_Archetypes.Cover_Destruction_Specific.Generator_96x96': _BOULEVARD,
               'SoundAmbience.PropaneExplosionCue': _BOULEVARD, 'SoundAmbience.StoneRubbleMediumCue': _BOULEVARD,
               'SoundFX.ElectricalSparkCue': 'AlienBase01'})
STATUS_WORDS = dict(built='built and checked offline; this editor offers it once a game run has shown it',
                    failed='failed in the game')


def _from_environment():
    out = set()
    for word in (os.environ.get('XMW_TRY_BREAKS') or '').split(','):
        word = word.strip()
        if word:
            out.add(tuple(word.split('/')))
    return out


TRYING |= _from_environment()


def known(kind, name):
    return name in (EFFECTS if kind == 'effect' else BLASTS)


def offered(kind, name):
    """Whether a preset is offered (the module's notes): played in a game run, or tried by a trial."""
    if (kind, name) in TRYING or ('*',) in TRYING or (kind, '*') in TRYING:
        return known(kind, name)
    return OFFERED.get((kind, name), ('untested', ''))[0] == 'played'


def status(kind, name):
    return OFFERED.get((kind, name), ('untested', ''))


def names(kind, only_offered=False):
    table = EFFECTS if kind == 'effect' else BLASTS
    return [n for n in table if not only_offered or offered(kind, n)]


def burns(blast, burns_first=None):
    """Whether the blast `blast` burns a turn first: the record's `burnsFirst` where it says, else its preset's own."""
    if not blast or blast not in BLASTS:
        return False
    return BLASTS[blast]['burns'] if burns_first is None else bool(burns_first)


def rebuilt(effect):
    """Whether this process builds the effect preset `effect` as its `rebuilt` make-up: an offered one with one, which a
    trial names (XMW_TRY_BREAKS rebuilt/<name> or rebuilt/*)."""
    spec = EFFECTS.get(effect) or {}
    return bool(spec.get('rebuilt')) and (('rebuilt', effect) in TRYING or ('rebuilt', '*') in TRYING)


def make_up(effect, rebuilt_=None):
    """The effect preset `effect` as it is built: its table entry, or with `rebuilt_` (None: as this process's trial
    says, rebuilt()) its `rebuilt` fields over it."""
    spec = dict(EFFECTS[effect])
    if (rebuilt(effect) if rebuilt_ is None else rebuilt_) and spec.get('rebuilt'):
        spec.update(spec['rebuilt'])
    spec.pop('rebuilt', None)
    return spec


def _footprint(footprint):
    if not (isinstance(footprint, (list, tuple)) and len(footprint) == 6):
        return None
    return [float(v) for v in footprint]


def placed_blasts(blast, footprint=None):
    """[(radius, damage, offset)] of the blast preset `blast` on a model whose collision stands in `footprint` ([x0, x1,
    y0, y1, z0, z1] in its mesh's frame, the actor's from its pivot): its own blasts, or for one counted from the model's
    sides (`edge`) one blast at the footprint's middle, at its foot, its radius the edge and the footprint's larger
    half. Without a footprint, an edge blast's own row (its blast on a model one tile across)."""
    spec = BLASTS[blast]
    f = _footprint(footprint)
    if spec.get('edge') is None or f is None:
        return [(float(r), float(a), tuple(float(v) for v in o)) for r, a, o in spec['blasts']]
    half = max(f[1] - f[0], f[3] - f[2]) / 2
    middle = (round((f[0] + f[1]) / 2, 1), round((f[2] + f[3]) / 2, 1), round(f[4], 1))
    return [(round(spec['edge'] + half, 1), float(spec['blasts'][0][1]), middle)]


def reach(blast, footprint=None):
    """(the farthest a blast reaches from the model's middle (the footprint's, else the pivot), in units; its damage)."""
    f = _footprint(footprint)
    cx, cy = ((f[0] + f[1]) / 2, (f[2] + f[3]) / 2) if f else (0.0, 0.0)
    rows = placed_blasts(blast, f)
    return (max(r + max(abs(o[0] - cx), abs(o[1] - cy)) for r, _, o in rows), max(a for _, a, _ in rows))


def beyond(blast, footprint):
    """(the least, the most) the blast reaches beyond the footprint's sides, along each axis from its middle (a car's
    86 to 89 beyond its body, F-729), or None without a footprint."""
    f = _footprint(footprint)
    if f is None:
        return None
    rows = placed_blasts(blast, f)
    sides = [max(o[0] + r for r, _, o in rows) - f[1], f[0] - min(o[0] - r for r, _, o in rows),
             max(o[1] + r for r, _, o in rows) - f[3], f[2] - min(o[1] - r for r, _, o in rows)]
    return round(min(sides), 1), round(max(sides), 1)


def label(kind, name):
    """The name a preset is shown by (its table's `label`, else its name with a capital)."""
    spec = (EFFECTS if kind == 'effect' else BLASTS).get(name) or {}
    return spec.get('label') or name.capitalize()


def name_of(kind, word):
    """The preset of `kind` that `word` names, by its name or its label in any case, or None."""
    if not isinstance(word, str):
        return None
    w = word.strip().lower()
    for name in (EFFECTS if kind == 'effect' else BLASTS):
        if w in (name, label(kind, name).lower()):
            return name
    return None


def listing(kind):
    """[dict(name, label, offered, words)] of the presets of `kind`, in the table's order."""
    return [dict(name=n, label=label(kind, n), offered=offered(kind, n), words=words(kind, n)) for n in names(kind)]


def words(kind, name, footprint=None):
    """A preset in words: what it is, and a blast's reach in tiles and its damage; with the model's `footprint`
    (placed_blasts'), its reach on that model and how far beyond its sides."""
    if kind == 'effect':
        return EFFECTS[name]['words']
    spec = BLASTS[name]
    burning = '; it burns a turn first, as a car does, unless set not to' if spec['burns'] else ''
    f = _footprint(footprint)
    if spec.get('edge') is not None and f is None:
        radius, damage, _ = spec['blasts'][0]
        return ('%s: %s, %g damage from its middle to %g units (%.1f tiles) past its farthest side and more past its '
                'nearer ones (a radius of %g, %.1f tiles, on a model one tile across)%s' % (
                    label(kind, name), spec['words'], damage, spec['edge'], spec['edge'] / TILE, radius, radius / TILE,
                    burning))
    rows = placed_blasts(name, f)
    far, damage = reach(name, f)
    radius = rows[0][0]
    said = '%s: %s of radius %g (%.1f tiles), %g damage%s, reaching %.1f tiles from its middle' % (
        label(kind, name), spec['words'], radius, radius / TILE, damage, ' each' if len(rows) > 1 else '', far / TILE)
    if f is not None:
        least, most = beyond(name, f)
        said += ', %.0f to %.0f units beyond its sides' % (least, most) if most - least >= 1 else \
            ', %.0f units beyond its sides' % least
    return said + burning


# ---------------------------------------------------------------------------------------------------- the presets
def _effect(system, params, position=None, heights=None, impact=None):
    out = dict(kind='effect', system=system)
    if params:
        out['params'] = [list(p) for p in params]
        if heights == 'whole':
            out['heights'] = 'whole'
    if position is not None:
        out['position'] = [float(v) for v in position]
    if impact:
        out['impact'] = impact
    return out


def expand(effect=None, blast=None, box=None, burns_first=None, footprint=None, rebuilt_=None):
    """dict(destroyed, damaged, lasting): the events of an effect preset (EFFECTS, as make_up builds it: `rebuilt_` the
    request's) and a blast preset (BLASTS) for a model of the mesh-frame box `box` ([x0, x1, y0, y1, z0, z1]), and
    whether it stays destroyed for good. The blasts are placed_blasts' on `footprint` (the box where none is given),
    their offsets in the actor's frame from its pivot; a burning one's fire stands in the model's middle, a third of its
    height up. An effect's parameters keep their 'size' rows: model_breaks writes the extents there (its `heights`
    'whole': Size_Z the whole height), and an effect names its reference's impact definition where it has one."""
    destroyed, damaged, lasting = [], [], False
    if effect:
        spec = make_up(effect, rebuilt_)
        impacts = spec.get('impacts') or {}
        destroyed += [_effect(system, params, position, spec.get('heights'), impacts.get(system))
                      for system, params, position in spec['effects']]
        destroyed += [dict(kind='sound', cue=c) for c in spec['sounds']]
        lasting = bool(spec.get('lasting'))
    if blast:
        spec = BLASTS[blast]
        destroyed.append(dict(kind='effect', system=spec['system']))
        destroyed.append(dict(kind='sound', cue=spec['sound']))
        destroyed += [dict(kind='blast', radius=r, amount=a, offset=list(o))
                      for r, a, o in placed_blasts(blast, footprint if footprint is not None else box)]
        if burns(blast, burns_first):
            up = (box[5] - box[4]) / 3 if box else 0.0
            damaged += [dict(kind='effect', system=FIRE['system'], position=[0.0, 0.0, round(up, 1)]),
                        dict(kind='sound', cue=FIRE['sound']), dict(kind='burn', amount=1000, turns=1)]
    return dict(destroyed=destroyed, damaged=damaged, lasting=lasting)


def assets_of(effect=None, blast=None, burns_first=None, rebuilt_=None):
    """The paths of the effects, sounds and impact definitions the presets play (what the map must hold: transplant's
    breakAssets)."""
    e = expand(effect, blast, None, burns_first, None, rebuilt_)
    out = []
    for state in ('destroyed', 'damaged'):
        for ev in e[state]:
            for path in (ev.get('system') or ev.get('cue'), ev.get('impact')):
                if path and path not in out:
                    out.append(path)
    return out


def bring_bytes(path):
    """About the bytes bringing `path` into a map that lacks it adds (BRING_BYTES), or None where it is not known."""
    return BRING_BYTES.get(path)


def bring_disk(path):
    """About what bringing `path` adds to a map's file, compressed (BRING_DISK), or None where it is not known."""
    return BRING_DISK.get(path)


def state():
    """The table as it stands, in a few letters: its version and what is offered (what a cache key or a test names)."""
    import hashlib
    import json
    played = sorted(list(k) for k, (s, _) in OFFERED.items() if s == 'played')
    return hashlib.sha256(json.dumps([VERSION, played, sorted(list(k) for k in TRYING)]).encode()).hexdigest()[:16]


__all__ = ['BLASTS', 'BRING_BYTES', 'BRING_DISK', 'DONORS', 'EFFECTS', 'FIRE', 'IMPACT_LARGE', 'IMPACT_MED',
           'IMPACT_NO_FLOOR', 'OFFERED', 'STATUS_WORDS', 'TRYING', 'VERSION', 'assets_of', 'beyond', 'bring_bytes',
           'bring_disk', 'burns', 'expand', 'known', 'label', 'listing', 'make_up', 'name_of', 'names', 'offered',
           'placed_blasts', 'reach', 'rebuilt', 'state', 'status', 'words']
