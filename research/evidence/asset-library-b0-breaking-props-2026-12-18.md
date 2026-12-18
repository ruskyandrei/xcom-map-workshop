# How the game's own props break (the asset library plan, stage B0)

Read on 18 December 2026 from a Long War Rebalance v3 install (the game's maps are Firaxis's cook, licensee 64) with
[audit_breaking.py](../../tools/upk/audit_breaking.py):

    python -B tools/upk/audit_breaking.py --out <out.json> --jobs 6 --closures 50

The maps read are the 152 base maps and streams the install's map list names and Firaxis cooked
(`library_donors.donors`: the maps a project can be made on). Every `XComDestructibleActor` of their persistent
levels: **41,262 props**. The whole output is [asset-library-b0-breaking-props-2026-12-18.json](asset-library-b0-breaking-props-2026-12-18.json)
(counts, the commonest values of every action's properties, every effect and sound with where it lives, every prop
that blasts by archetype). Findings F-610 to F-615 in the [register](../findings-register.md).

## What a prop is

| What | Count |
| --- | ---: |
| props (all `XComDestructibleActor`; no `XComFriendlyDestructibleActor` is placed) | 41,262 |
| with an archetype cooked into the map | 37,780 |
| with no archetype (the class default; the UFO maps' alien cover among them) | 3,482 |
| with exactly one mesh component (none has two) | 41,262 |
| doors and collectibles beside them, not read here (`XComInteractiveLevelActor`, `XComCollectible`) | 726, 352 |

What the actor saves itself (of 41,262): `StaticMeshComponent` and `CollisionComponent` all, `DestroyedEvents`
41,250, `Toughness` 3,532 (the others take their archetype's), `DamagedEvents` 3,418, `AffectedChildren` 3,225,
`VisibilityBlockingData` 3,142, `bIgnoreForCover` 2,118, `LightEnvironment` 1,201. **No prop saves
`bDestroysSurroundingArea`**: every one has the class default, on. 41,256 keep `TimeBeforeDeath` at its default (10
seconds), six save -1.

## The toughness

Every toughness but 9 is one of the game's shared objects (`GameData_Toughness.Toughness_METAL` and its kin); none
lives under its actor. The nine with none get the class default, 3. Saved properties: `Health` on all, `bFragile` on
9,345 (glass, foliage, decoration). The commonest health values: 20 (9,163 props), 90 (`METAL`, 9,006), 40 (`WOOD`,
5,456), 110 (`ALIENTECH`, 4,871), 80 (`MASONRY`, 4,016), 50, 10, 250 (`TREE`), 160, 500 (`SMALLCAR`, `TRUCKS`: 693).

## The events

An event is a struct saving `Action` alone; 663 damaged events also save `Turns`. **Every event's `Time` is 0**. Turns
are 0 but for 663 of the 665 damage-over-time events (1). An action's properties come from its archetype (an
archetype's own action) on 97 % of the actions; the actor's own action saves only the subobject it owns (its
`EffectCue` or `MeshCue`) and, on 3,839 sound actions, the `Sound`.

| State | Look | Props |
| --- | --- | ---: |
| destroyed | gone (`Hide` 21,576; a swap to no mesh 599) | 22,175 |
| destroyed | a mesh (a wreck) | 18,822 |
| destroyed | the same (no look change) | 252 |
| damaged | none (no damaged events) | 37,844 |
| damaged | a mesh | 2,660 |
| damaged | the same look (a car's fire) | 670 |

Destroyed actions by class: `PlayEffectCue` 41,675, `PlaySoundCue` 36,309, `Hide` 21,592, `SwapStaticMesh` 19,664
(and 1,154 disabled), `ToggleEffect` 1,948, `RadialDamage` 1,324, `RemoteEvent` 479 (the alien base's holograms),
`ToggleSoundCue` 373, `ToggleLight` 37, `DestroyActor` 14, `SwapMaterial` 1. Damaged: `PlayEffectCue` 3,398,
`PlaySoundCue` 3,382, `SwapStaticMesh` 2,669, `DamageOverTime` 665, `SwapMaterial` 44, `Hide` 35, `ToggleEffect` 14.
The commonest destroyed sets: swap + effect + sound (14,409), hide + effect + sound (10,207), hide alone (4,264).
The order in the array is the mesh change first, then the effects and sounds, then the blasts.

## A swap to a mesh (a wreck)

Of the 18,822 destroyed swaps:

- the swap mesh is an export of the map on all; the cue (`StaticMeshCue` under the action) has one entry on 18,794,
  two on 28; an entry saves `StaticMesh` (and `Weight` 0 on four);
- **collision**: turned off (`bDisableCollision`) on 13,674; kept on 5,148, the wreck's own mesh colliding; 18,226 of
  the wreck meshes save a `BodySetup`;
- **materials**: the component's overrides removed (the class default) on 15,188; kept (`OVERRIDE_Keep`) on 3,634;
- `bRemoveLightmap` is never set;
- **the component's destroyed record** (slot 1 of the two mesh-swap LOD records after the LODs) names the swap mesh
  on 18,786 (another mesh on 35); its lightmap is a texture lightmap on 18,491, none on 330; it lists exactly the
  whole LOD's lights on all 18,491; its texture is the whole LOD's own atlas on 16,689 (another on 1,802); it has one
  shadow map on 11,456, none on 7,315, two or three on 50; no shadow vertex buffers and no painted colours on any.
- **The 330 records with no lightmap**: 310 on a prop whose whole LOD has a texture lightmap, 19 where neither has
  one. The 310 save no archetype and no light environment, and keep the component's default precomputed shadows:
  the UFO maps' alien cover (`AlienCoverDestro.Meshes.AlienDestro_3x1_B` and its kin, `Toughness_ALIENTECH`, collision
  kept, materials removed). The game ships them so.

The wreck against the whole, by the height of each mesh's box above the whole's foot at the actor's scale (the cover
rule's sweeps, research/native/cover-build.md):

| Whole | Wreck | Props |
| --- | --- | ---: |
| low (44 to 88) | none (under 44) | 8,127 |
| high (88 or more) | none | 4,441 |
| high | high | 3,891 |
| low | low | 1,103 |
| high | low | 1,061 |
| none | none | 197 |

By height: under a third of the whole's on 9,784, a third to two thirds on 4,228, two thirds to whole on 4,300,
taller on 508. The cover-related settings the actors save: `CoverForceFlag` low on 1,085, high on 201;
`bIgnoreForCover` true on 16,923; `bPathColliding` true on 5,294; `bIgnoreForPathing` true on 9,240; `bCanClimbOver`
true on 1,615. These stay on the actor after a break: a wreck keeps whatever cover rule its whole had.

## What breaks as one

No prop is made of several mesh components. Several actors break as one through `AffectedChildren`: 3,312 props list
children (1,997 one, 783 two, up to 17), 4,890 of them `XComDestructibleActor`s (and 159 collectibles, 20 doors, 17
level actors, 16 emitters, 4 decals, 625 empty slots); 952 links go both ways. The examples are things standing on
others: a pallet lists the barrels on it, a filing cabinet what stands on it. Cars link their doors the same way
(F-256).

## Effects and sounds

46 particle systems and 44 sound cues are played by props' events. **Every one is cooked into each map that uses it**
(an export of that map): none is imported, and none lies in Startup.upk (whose packages are `EngineMaterials`,
`EngineSounds`, `XComEngineMaterials`, `GEN_MaterialParents`, `UnitPalettes`, the narrative moments and fonts). A map
without one has to bring it from a map that has it. "Bring" below is transplant.closure into an empty map (the
objects and their bytes in the map; texture mips kept outside a map are not counted).

| Group | Effect (uses, maps) | Its usual sound | Bring the effect | Bring the sound |
| --- | --- | --- | --- | --- |
| dust and debris | `FX_Destructible_Templates.Masonry` (5,135, 80) | `SoundAmbience.StoneRubbleMediumCue` | 181 objects, 90 KB | 12, 411 KB |
| metal debris | `FX_Destructible_Templates.Metal` (4,852, 71) | `SoundAmbience.DebrisMetalCue` | 138, 64 KB | 9, 178 KB |
| splinters | `FX_Destructible_Templates.Wood` (7,927, 88) | `SoundAmbience.DebrisWoodMediumCue` | 154, 64 KB | 13, 228 KB |
| glass | `FX_Destructible_Templates.Glass` (2,087, 50) | `SoundAmbience.GlassBreakBuildingWindowCue` | 149, 189 KB | 19, 303 KB |
| foliage | `FX_Destructible_Templates.Foliage` (9,304, 58) | `SoundAmbience.BulletBurstImpactsFoliageCue` | 158, 56 KB | 9, 127 KB |
| machine (human) | `FX_Destructible_Templates.Machine_Human` (1,638, 62) | `SoundAmbience.DebrisMetalCue` | 197, 128 KB | as above |
| machine (alien) | `FX_Destructible_Templates.Machine_Alien` (5,449, 37) | `SoundAmbience.DebrisMetalCue` | 209, 139 KB | as above |
| sparks | `FX_Environmental_XPack.P_Sparks_Burst` (391, 36) | `SoundFX.ElectricalSparkCue` with `DebrisMetalCue` | 73, 30 KB | 9, 120 KB |
| fire (a car's while damaged) | `FX_Fire_Dynamic.P_Fire_DamagedVehicle` (593, 52) | `SoundAmbience.FireCarTruckCue` (looping) | 177, 204 KB | 5, 101 KB |
| fire (a smaller fill) | `FX_Fire_Dynamic.P_Fire_Fill` (72, 33) | `SoundAmbience.FireCarTruckCue` | 150, 67 KB | as above |
| a car's explosion | `FX_Vehicle_Destruction.P_Car_Explosion` (626, 53) | `SoundAmbience.CarExplosionCue` | 483, 4.6 MB | 12, 496 KB |
| a small explosion | `FX_Destruction_Archetypes.Cover_Destruction_Specific.Generator_96x96` (37, 10) | `SoundAmbience.PropaneExplosionCue` | 294, 179 KB | 7, 134 KB |
| a grenade's explosion | `FX_WP_Grenade.P_GrenadeExplosion` (44, 20) | `PropaneExplosionCue` or a rocket's | 258, 4.4 MB | |
| a gas pump's explosion | `FX_Destruction_Archetypes.Cover_Destruction_Specific.Gas_Pump_96x192` (17, 4) | `SoundAmbience.CarExplosionCue` | 362, 4.4 MB | |
| trash | `FX_Trash.Trash_Explosion.P_Trash_Explosion_Large` (191, 37) | `DebrisPlasticCue`, `DebrisMetalCue` | 98, 56 KB | |

The `FX_Destructible_Templates` systems are templates: the action's `InstanceParameters` names an
`EmitterInstanceParameterSet` of the prop's package (`Stool_A.DPS_Stool_A`, `VEH_DeliveryVan.DPS_DeliveryVanSide`)
whose parameters give the debris its box (`Size_X`, `Size_Y`, `Size_Z`), colours (`Chunk_Color`, `Dust_Color`, ...),
amounts (`Spawn`, `Chunks`, `panels`, `Extra_Dust`) and sizes. 31,086 effect actions also name a
`WeaponImpactDefinitions` (`FX_Destruction_Data_Types.Impacts_Destructibles.Med`, `Large`, their `_NoFloor`
kinds), a second effect chosen by the last hit's weapon. 8,412 save a `PositionAdjustment`; the effect stands at the
bottom middle of the component's bounds plus that, turned with the component.

URB_Bar (the trial's map) holds the templates Metal, Generic, Wood, Masonry, Machine_Human, Glass and Foliage, the car's
explosion and fire, the fill fire, the trash explosions and the sparks burst; of their sounds it lacks
`StoneRubbleMediumCue`, `ElectricalSparkCue` and `PropaneExplosionCue`.

## Props that blast

1,324 radial damage actions on 689 props of 65 archetypes. `DamageAmount` 6 on 1,223, 10 on 49, 3 on 34, 15 on 18;
`DamageRadius` 165 on 720 (96 to 260 over all); an `Offset` in the actor's frame (`bLocalSpace`, the default) on
1,263, so a car's two blasts stand 120 units each side of its middle. Every one keeps the default damage type
(`XComDamageType_Explosion`) and momentum. Every damage over time is `DamageAmount` 1000 of `XComDamageType_Explosion`.

**A car, end to end** (`PRE_SedanBFull_Arc1`, 66 on 21 maps, every one alike):

- toughness `Toughness_SMALLCAR`, 500, no flags; `bDestroysSurroundingArea` on (the default); `TimeBeforeDeath` 10;
- **damaged** (its health at or under three quarters, `ApplyDamageToMe`; entering the state caps its health at half):
  `PlayEffectCue` `FX_Fire_Dynamic.P_Fire_DamagedVehicle` at (0, 135, 35), `PlaySoundCue`
  `SoundAmbience.FireCarTruckCue`, `DamageOverTime` 1000 of explosion damage, its event's `Turns` 1: it burns, and at
  the turn's change it takes 1000 and is destroyed;
- **destroyed**: `SwapStaticMesh` to its burnt mesh, collision kept, `PlayEffectCue` `P_Car_Explosion`,
  `PlaySoundCue` `CarExplosionCue`, `RadialDamage` 165 radius, 6 damage at (-120, 0, 0) and again at (120, 0, 0).

**17 cars on 7 maps save no archetype** and carry the same events of their own: "burns, then explodes after a turn" is
events alone on an actor with no archetype, and needs no damaged mesh (their damaged state swaps none).

Others that blast, by size (each the commonest recipe of its archetype):

| Size | Prop | Toughness | Burns first | Blast | Effect and sound |
| --- | --- | ---: | --- | --- | --- |
| small | `ARC_ExplosiveGenerator_Small` (28, 7 maps) | 10 | no | 96 radius, 3 | `Generator_96x96`, `PropaneExplosionCue` |
| small | `ARC_ScooterA` (3) | 90 | yes | 96, 3 | `P_GrenadeExplosion`, a rocket's explosion |
| medium | `ARC_GasPumpModern` (17, 4 maps) | 90 (600 and 1 on four) | yes (`P_Fire_Fill`) | 140, 6 | `Gas_Pump_96x192`, `CarExplosionCue`, two emitters toggled |
| medium | `ARC_ForkLift_DESTR` (26, 15) | 500 | yes (`P_Fire_Fill`) | 145, 6 | metal debris, `P_GrenadeExplosion`, `PropaneExplosionCue` |
| car | the cars, pickups and vans | 500 | yes | two of 150 to 175, 6 | `P_Car_Explosion`, `CarExplosionCue` |
| large | `ARC_excavator` (5) | 400 | yes | 180, 10 | `P_Car_Explosion`, `CarExplosionCue` |
| large | `ARC_LeopardTank` (6, one map) | 400 | yes | three of 195, 15 | `P_Car_Explosion`, `CarExplosionCue` |
| large | `ARC_APC_Full` (1) | 400 | yes | four of 150 to 260, 10 | as the tank's |

What the radial damage does to what stands in it is the action's native code, not read here. Earlier runs saw a car's
blast take about 241 from a car beside it (F-18), and a hit on a fracturing piece by anything but a projectile counts
1000 (F-68), so a car's blast breaks a wall in reach; its units' damage is the `DamageAmount` as far as known.

## Plain Enemy Within

Every class here is the base game's (`XComGame`): Long War Rebalance adds no destructible class and the maps are
Firaxis's cook. The effects and sounds are the maps' own objects. What a plain install needs checked: the same maps
hold the same objects (an install of other DLC holds fewer maps), and the damage a blast deals to units and the
explosion damage type's settings, which are config the mods may change.
