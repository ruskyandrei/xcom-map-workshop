# How the game's own props are lit and what they play after a break (the asset library plan, stage B1)

Read on 19 December 2026 from a Long War Rebalance v3 install (the game's maps are Firaxis's cook) with
[audit_breaking.py](../../tools/upk/audit_breaking.py), whose `_light` pass was added for this stage:

    python -B tools/upk/audit_breaking.py --out <out.json> --jobs 6 --closures 50

The same 152 maps and 41,262 props as [stage B0's audit](asset-library-b0-breaking-props-2026-12-18.md), every one read,
none failed. The whole output is [asset-library-b1-breaking-props-2026-12-19.json](asset-library-b1-breaking-props-2026-12-19.json).
Findings F-710 to F-717 in the [register](../findings-register.md). The decompiled script read beside it is the game's
`XComDestructibleActor` (its states and its checkpoint record).

## A gone prop's shadow (KB-120)

Whether each prop is a shadow caster of the bake (`shadows.is_caster`: CastShadow on, bCastStaticShadow not off, LOD 0
lit by a lightmap or shadow maps, not hidden), by what it leaves when destroyed:

| Leaves | A static shadow caster | CastShadow off | bCastStaticShadow off | not lit by the bake |
| --- | ---: | ---: | ---: | ---: |
| nothing (hidden) | 21,935 | 167 | 7 | 66 |
| a wreck mesh | 18,794 | 25 | 0 | 2 |
| the same look | 43 | 220 | 0 | 1 |

No prop saves `bCastHiddenShadow` (all 41,261 that could take the class default); 356 save `bCastStaticShadow` off, the
others take its default (on). The 1,001 light environments saved as objects of their own are all `bEnabled` false.
**So the game's props cast into the ground's lightmap and leave that shadow when they go**: 99 % of the props that
are hidden on a break.

## A wreck's light

Each swap record (the component's destroyed mesh-swap LOD record) of the 18,821 props that swap to a mesh:

| What it holds | Props |
| --- | ---: |
| a texture lightmap (16,689 in the whole LOD's own texture, 1,802 in another; its light GUIDs the whole's) | 18,491 |
| no lightmap (the UFO maps' alien cover: their whole LOD is lit, the wreck is not) | 310 |
| no lightmap, the whole LOD none or no LOD | 20 |
| shadow maps: none, one, two, three | 7,315, 11,456, 49, 1 |

`bRemoveLightmap` is never saved (18,822 at the default). **So the game bakes its wrecks where they stand**, into the
whole's lightmap texture.

## What plays after the break, and for how long

Sound actions by state and whether the cue loops (a `SoundNodeLooping` among its nodes):

| State | Plays once | Loops |
| --- | ---: | ---: |
| destroyed | 36,077 | 1 (a fire hydrant's fountain, `ARC_FireHydrant_B` on URB_Boulevard_Euro) |
| damaged | 2,694 | 665 (every one `FireCarTruckCue`, a vehicle's fire) |

The game's fires are all damaged events: `P_Fire_DamagedVehicle` on 593 and `P_Fire_Fill` on 72, never on a destroyed
event. `TimeBeforeDeath` (how long the destroyed state lasts before its last, `Dead`) is the class default, 10 seconds,
on 41,256 props; six save -1, and each plays a lasting effect on its destroyed event: two gas station signs and a pizza
sign (`P_Sparks_Sporadic`) and three air-conditioning units (`P_Sparks_StreetLight`). The script's
`ApplyCheckpointRecord` sets every action the save holds as activated and calls its `Load`; the `Dead` state ignores
its tick and has no end that cleans up what `Load` started.

## The reference props of the effect presets

Each preset's effect and parameter set is read from one prop of URB_Bar (`tools/bake/break_presets.py`), all
archetypes cooked into the map:

| Preset | Prop | Plays on being destroyed |
| --- | --- | --- |
| dust | `ARC_ParkingBlock` | Hide; `Masonry` with `DPS_ParkingBlock` (20 parameters) and an impact definition (Med) |
| metal | `ARC_CommercialKitchenCounter` | a swap; `Metal` with its set (25) and an impact definition (Large); `DebrisMetalCue` |
| splinters | `ARC_DinerTableWood_Dest` | a swap; `DebrisMetalCue`; `Wood` with `DPS_DinerTableWood` (20) and an impact definition (Med) |
| glass | `ARC_ComKitWindow_LongDoubleA` | Hide; `GlassBreakBuildingWindowCue`; `Glass` (20); `Metal` (its frame); a clank |
| sparks | `ARC_StoreTV_B` | Hide; `GlassBreakCarWindowCue`; `Machine_Human` (20) with an impact definition; `P_Sparks_Burst` with `DPS_StoreTV_B_Sparks` (27) |

Every parameter set saves its rows in one order: each colour with its `Color` and a `Vector` beside it, a `Brightness`
for each colour, the sizes (`Size_X`, `Y`, `Z` the prop's half extents; `Chunk_Size`, `Dust_Size` and others), and for
sparks `Frequency` 4 and `Spark_Size` 1. The proof's presets wrote 8 to 11 of them and none for `P_Sparks_Burst`.

The spark sound brought from AlienBase01 into the proof's map was read back the same as its donor's: its five waves,
its attenuation (radius 5,000) and its duration (2.75 s).

## A wreck's actor and its tiles

The proof's built map (stage B0's trial, read offline): the breaking actor saves `bPathColliding` false and
`bCanClimbOnto` true (kept from the plain piece it was made on), with no `bCanStepUpOn`. The tile forecast of its wreck
with a floor on its top (`model_tiles.forecast` with the floor role) gives no cover on the tiles over the wreck's low
body, where EXP-194's soldiers stood raised and read none or less than the forecast without one.
