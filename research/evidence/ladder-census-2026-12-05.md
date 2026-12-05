# Ladder census and the reads for an invisible ladder (5 December 2026)

For the invisible ladder plan's stage L0 ("reads and the census"). No game was run. Read from:
- the LWR 2.06 install's packages (`<LWR install>`), the two LWR v3 beta 22 copies (`<LWR v3 install>`: a player's
  copy, read only, and the lab copy) and the 2.06 lab copy (`<lab copy>`);
- the decompiled scripts in `<lab>\reference\XComGame-decompiled` (`XComLadder.uc`, `XComLevelActor.uc`,
  `XGAction_ClimbLadder.uc`, `XComContentManager.uc`);
- the source text that Long War's patch levels and mod packages carry (each script class's `ScriptText`).

The census is [audit_ladders.py](../../tools/upk/audit_ladders.py), its output
[ladder-census-2026-12-05.json](ladder-census-2026-12-05.json):

    python -B tools/upk/audit_ladders.py --jobs 2 --memory-cap 4 --out research/evidence/ladder-census-2026-12-05.json

The other reads (sections 2 to 4) were one-off scripts over `tools/viewer/package.py`, `tools/upk/kismet_links.py`
and `tools/upk/lighting_records.py`; they are not kept.

## 1. The census

The install's donor maps (`library.donors`): 151 packages, 71 of them with ladders, 453 ladders. Every ladder is in a
base map; no stream holds one.

| Type | Ladders | Maps |
| --- | --- | --- |
| Ladder (no `eType` saved) | 271 | 56 |
| Pipe | 123 | 28 |
| AirLift | 59 | 9 |

These are the plan's numbers.

**The loop rule holds on all 453**: `LoopAnimations` = nominal height / 64 - 3, never under 0. The nominal height is
the number in the mesh's name (439 ladders: `LadderMetalA_448`, `DrainPipeA_128`, `BulletTrainLadder192`), else the
height's whole storeys (14: the APC's ladder, the arrival-board ladders, the fish market's, the anchor chain). The
name has to come first. The mesh stands 1.07 to 73.18 units over its nominal height (192 and up), so the height alone
can be read two ways: `BulletTrainLadder192` is 265 tall and has no loops.

**Where the point stands in its foot tile** (the foot tile is the tile of the climb's foot point, 16 behind the
point):
- Against the editor's grid (the level volume's corner, where the maps' pieces stand on whole tiles): 403 of 453
  within 2 units of the tile's middle along the facing, and 441 within 2 across it. The rest are 4 to 16 off along
  the facing.
- Against the game's own corner (a unit lower on each axis): 391 within 2 along, 432 across. The rest are 3 to 17 off.
- Two drain pipes of 128 on URB_PierA_Terror stand on the tile's side edge (48 across the facing).

**Yaws**: 440 at a quarter turn, 10 more within 8 rotator units of one. Three are further off: URB_HighwayFallen's two
ladders (32 off) and one APC ladder on DLC2_1_Portent (652 off, and pitched and rolled with its APC).

**Finding 9 checked** (the cache's maps): the viewer cache holds 46 maps today, 29 of them with ladders, 200 ladders.
The census over those 29 maps' packages gives the same 200. Of them, 179 stand within 2 units of the grid's tile
middle along the facing, and 190 at a quarter turn with 10 more 8 off. Finding 9 said 28 maps, 199 ladders and 178.
That tally was not kept, so the one ladder's difference can't be traced; the cache has had one map exported since.
Its "the rest 31 to 65 units into it" is the distance from the tile's back edge by the game's corner (48 ± 17). Over
the whole install, the quarter-turn rule has the three exceptions above.

Other counts:
- No ladder is hidden and none is scaled (actor or mesh component).
- 88 ladders have no archetype (the abductors, the four supply ships, DLC2_3_Furies). The rest share 42 archetypes.
- No placed ladder has a floor component of its own. 365 get one through their archetype; the 88 without an
  archetype have none.
- 299 ladders do not block unit sight (`VisibilityBlockingData {bBlockUnitVisibility False}`: 295 through their
  archetype, 4 on the actor). The other 154 keep the class default, which blocks.
- `eType` is saved on 182: on the archetype for 162, and on the actor for the 20 lifts of the four supply ships,
  which have no archetype. No ladder saves `eLadderType_Ladder`.

## 2. Long War's hidden ladders, property by property

Long War's patch levels hold 81 ladders in 30 patch packages. The 30 packages are byte for byte the same in the LWR
2.06 copy and both LWR v3 copies. 79 of the ladders are hidden.

Every one of the 81:
- has no archetype (the class default);
- has export flags 0x0207000100000000, the same as the cover blocks' actor;
- has one child, a `StaticMeshComponent` with archetype `XComGame.Default__XComLadder.StaticMeshComponent0` and flags
  0x0007000100000000;
- has no floor component, and saves no `FloorComponent`.

**The actor's properties**, in the order saved. Brackets mark the ones only some save:

| Property | Hidden ladders saving it | Value |
| --- | --- | --- |
| [`LoopAnimations`] | 18 | 1 to 4, never 0 |
| `StaticMesh` | 79 | the component (XComLadder's own variable) |
| [`eType`] | 2 | `eLadderType_Pipe` (a ByteProperty of enum `ELadderType`) |
| [`VisibilityBlockingData`] | 72 | `{bBlockUnitVisibility False}` |
| [`bAlwaysConsiderForCover`] | 2 | False (the two pipes) |
| [`bCanClimbOver`] | 68 | True |
| [`bCanClimbOnto`] | 1 | False |
| [`bIgnoreForCover`] | 74 | True |
| `StaticMeshComponent` | 79 | the component |
| `Location` | 79 | |
| [`Rotation`] | 63 | only when turned |
| `bHidden` | 79 | True |
| [`bCanStepUpOn`] | 14 | False |
| `Tag` | 78 | `XComLadder` |
| `CollisionComponent` | 79 | the component |

The actor saves no collision switch. Its native data is empty after the properties.

**The component** saves `StaticMesh`, `ReplacementPrimitive` (none), `BlockZeroExtent` False (56 of the 79; the other
23 don't save it) and `LightingChannels {bInitialized, Static}`. One hidden ladder (patch_icecreamshop's `XComLadder_1`)
has no mesh at all. So does a visible one of patch_boulevard, at the same point. Every mesh the hidden ladders
use is the patch's own copy of a game ladder mesh, and **none of them has a BodySetup**. URB_Bar's own copies of the
same meshes have one.

**The game's own ladders**, for comparison:
- URB_Bar `XComLadder_4` (Ladder, archetype `ARC_LadderMetalA_448`) saves `StaticMesh`,
  `bIgnoreFor3DCursorCollision`, `StaticMeshComponent`, `Location`, `Rotation`, `bDirtyComponents`, `bLockLocation`,
  `CreationTime`, `Layer`, `CollisionComponent`. Its archetype saves `LoopAnimations` 4, `StaticMesh`,
  `FloorComponent`, `StaticMeshComponent`, `CreationTime`, `Tag`, `CollisionComponent`.
- URB_ConvienienceStore `XComLadder_0` (Pipe, archetype `ARC_DrainPipeA_384`) saves the same kind of list. Its
  archetype saves `LoopAnimations` 3, `StaticMesh`, `eType` Pipe, `FloorComponent`,
  `VisibilityBlockingData {False}`, `bIgnoreForCover` True, `StaticMeshComponent`, `bCanStepUpOn` False,
  `CreationTime`, `Tag`, `CollisionComponent`.
- CSupplyShip_OverlookA `XComLadder_23` (AirLift, no archetype) saves `StaticMesh`, `eType` AirLift,
  `bIgnoreFor3DCursorCollision`, `StaticMeshComponent`, `Location`, `Rotation`, `bDirtyComponents`, `Tag`
  XComLadder, `Layer`, `CollisionComponent`. Its component's archetype is `Default__XComLadder.StaticMeshComponent0`,
  as Long War's are.
- AlienBase02, CBattleship_01 and TempleShip lifts get `eType` from `ARC_Airlift_192` or `ARC_Airlift_384`.

**`eType` with `LoopAnimations`**: Long War's two hidden pipes, and 125 of the game's archetypes (drain pipes and
`ARC_Airlift_384`), save both. The order is always `LoopAnimations`, `StaticMesh`, `eType`. No placed game ladder
saves both itself. Every list follows the class's order: XComLadder's own variables first, then XComLevelActor's, then
Actor's.

**The component's native data** (the bytes after its properties):
- The game's ladders: one LOD with a texture lightmap (0 or 1 shadow maps), then Enemy Within's two mesh-swap LOD
  records and their two meshes (none). That is 135 to 423 bytes; no game ladder has an empty LODData.
- Long War's: 4 zero bytes. The UDK (licensee 0) writes the LODData count only.
- The cover blocks' recipe: 46 zero bytes (`cover_blocks.py` RECIPES `mesh` `tail`). That is the game's layout with
  no LOD: an empty LODData, the two empty swap records and their two meshes (F-79).

**What matters for a recipe:**
1. The component's tail must be the cover blocks' 46 zero bytes, not Long War's 4. Long War's form, built into a map,
   is what stopped the game loading in F-79. The game's ladders show the same layout with a lightmap in it.
2. The actor's class is `XComGame.XComLadder`. The component's archetype is
   `XComGame.Default__XComLadder.StaticMeshComponent0`, not XComLevelActor's. There is no actor archetype (as
   Long War's and the 88 game ladders without one), and the export flags are the cover blocks'.
3. Save `StaticMesh` (XComLadder's own variable) as the component, right after `LoopAnimations`. Every ladder,
   Long War's and the game's, saves it beside `StaticMeshComponent` and `CollisionComponent`; the cover blocks'
   level actor has no such property.
4. No floor component. Long War's hidden ladders and the game's archetype-less ones have none. This differs from the
   cover blocks' level actor, which writes one.
5. `eType` goes after `StaticMesh`, as a ByteProperty of enum `ELadderType` (the recipe's `enum` kind). Save it only
   for Pipe and AirLift. Save `LoopAnimations` only when above 0.
6. Long War's values: `VisibilityBlockingData {bBlockUnitVisibility False}`, `bIgnoreForCover` True, `bHidden` True,
   `Tag` `XComLadder`. `bCanClimbOver` True is saved on 68, but it is a cover flag of the level actor, with no part
   in the climb.
7. Collision. Long War does not switch the actor's collision off. Its hidden ladders draw meshes with no BodySetup,
   which the tile build's traces skip (plan finding 5). On 56 of 79, the component also saves `BlockZeroExtent`
   False, so line traces pass it. Our mesh with no BodySetup does the same. Saving `BlockZeroExtent` False as well
   answers "do shots and sight pass it" the way Long War does, whatever the mesh holds.
8. Keep `Tag` `XComLadder`, not `XComLevelActor` (section 3).

## 3. Long War's patch scripts and ladders

The patch levels' scripts are Kismet, run when the level loads. Their actions are Long War's own (`XComUDK`,
`XComMapCleaner`), and their source is in each patch package. They walk every actor and filter in one of these ways:
- by class (`IsA`), which a ladder matches as `XComLadder`, `XComLevelActor`, `StaticMeshActor` or `Actor`;
- by archetype, comparing the archetype's object name only;
- by layer, by tag or by actor name;
- optionally limited to the actors in a volume, or that overlap it.

An unsaved `ActorFilterType` means by class.

Across the 90 patch levels of each copy there are 501 actions that walk actors, in 77 packages. They are identical in
LWR 2.06 and both v3 copies.

**By archetype (the F-322 kind)**: 71 actions in 33 patches. Each finds the ladders of one archetype of the map,
anywhere on it, and sets their DrawScale3D:
- Z 1.001 on 59 actions;
- Z 1.0001 on 8 (patch_farm and others);
- Z 1.01 on 4 (patch_boulevard).

The patches are patch_bar, boulevard, cnfndlight, commercialrestaurant, convstore, deluge, exalthq, farm, fastfood,
fastfood_ewi, highway1, highwaybridge, highwayconstruction, icecreamshop, lidhive, lowfriends, militaryammo,
officepaper, officepaper2, officepaper_terror, pier_terror, piera, portent, researchoutpost, roadhouse, rooftopconstr,
slaughterhouse, streethurricane, streetoverpass, streetoverpassewi, trainyard, xcomhq and xcomhq-mp. They name 28
ladder archetypes; `ARC_LadderVehicleA_256` is named 19 times. None names a lift archetype, and one names a drain pipe
(`ARC_DrainPipeA_448`).

**By class `XComLadder`**: one action. patch_commercialalley_ewi takes the first ladder that overlaps its rebuild
volume 0 (at -1776, -432) and lowers it by 6 units.

**By tag**: none uses `XComLadder`. Six use `XComLevelActor`; five of them could take a game ladder that carries that
tag (copied from level actors):
- patch_hideroofs, over the whole map: it sets the 3D cursor flags;
- patch_cnfndlight, in a volume: cover flags;
- patch_officepaper_ewi, in a volume: hide;
- patch_scoutcity, in a volume: remove.

**By name**: none of the 161 name lookups names a ladder.

**Any actor in a volume**: 24 actions in 21 patches take the actors in a volume with no filter, or by a class a ladder
passes (`Actor`, `StaticMeshActor`, `XComLevelActor`, `XComLadder`). What they do:
- remove it (12; the patch_clean_* levels, patch_deluge, patch_piera, patch_roadhouse, the two computer fixes,
  patch_militaryammo);
- set its cursor flags (4) or its cover flags (3);
- change its collision (2), hide it (1), or only log it (1);
- move it (1: the ladder above).

Seven more name no volume and match nothing: the call on an empty volume fails.

**So, for an invisible ladder** (no archetype of a map's, `Tag` `XComLadder`):
- No archetype or tag action reaches it.
- The class action reaches it only inside that one volume on URB_CommercialAlley_EWI, where it would be lowered by 6.
- The volume actions reach it as they reach any piece a project adds inside one of those volumes: it can be removed,
  hidden or have its collision changed. That is a hazard for every added piece, not for ladders alone.

Two more points:
- A cleared map streams no patch (F-163), so none of this runs there.
- `Tag` `XComLevelActor`, which the cover blocks write, is matched map-wide by patch_hideroofs. That action only sets
  cursor flags.

**Mod scripts**: none of LWR 2.06's mod packages names `XComLadder`. LWR v3's `LWRebalance.u` has a test command,
`LWRTest Ladders [R]` (`LWR_TestCmds`). It walks `AllActors(class'XComLadder')` and logs each ladder's type, foot
tile, top tile and height to the log. It reads only. In the LWR v3 lab copy it can list a built map's ladders, ours
included, for the game check.

## 4. Where the lift's ride effects are cooked

`XComLadder.PostBeginPlay` loads `FX_Alien_Air_Lift.P_Alien_Air_Lift_Up` and `_Down` by name. Every package of the 2.06
lab copy was read (5,668 packages: its Enemy Within folder and the base game's), and the LWR v3 lab copy's Enemy
Within folder (3,040).

- **No `FX_Alien_Air_Lift.upk` exists** in any copy.
- **Both ride effects are cooked into `TacticalResources_SF.upk`**, Firaxis's seek-free package. It is byte for byte
  the same in all four copies.
  - `DefaultEngine.ini` lists it (`+SeekFreePackage=TacticalResources`).
  - `DefaultContent.ini` loads it for every tactical map (`[Content.MapContent]`: `Map=$TACTICAL`,
    `Package=TacticalResources`).
  - The base game's `XComGame.upk` (Enemy Unknown's folder) holds them too.
- **The nine lift maps do not hold them.** Each holds only `P_Alien_Air_Lift_Idle`, the standing beam, with its emitter
  archetype and materials. So their rides already take the effects from `TacticalResources`.
- **No map without a lift holds the ride effects.** Three DLC streams (CnfndLight, Deluge, Furies) hold the lift's
  tube meshes and materials as scenery, no particle systems.

**What this means**: on any battle map the two effects are in memory before a ladder looks them up, so a lift on a
city map should show its ride beam as the alien maps do. Decision D2's case (a), a float with no beam, should not
arise. The standing beam is map content (`P_Alien_Air_Lift_Idle`), already placeable from the Effects library. The
game check (plan L5 item 3) confirms.

There is no plain Enemy Within copy on this computer: every copy read is LWR, and LWR only adds `LongWar` to the same
`$TACTICAL` list. `TacticalResources_SF.upk` and the maps are Firaxis's own files.

## 5. The get-off at the top of each climb

The census checks every ladder's climb the way the native `DoClimbOverCheck` picks its get-off
([ladder-links.md](../native/ladder-links.md), "The climb itself"):
- The foot tile and the linked top tile come from the map's tile data (`tools/bake/tile_links.py`): the foot point's
  tile, and the top point's tile or the one under it, each with a floor. n is the storeys between them.
- The top floor is the linked top tile's floor record, else the tile's bottom + 16.
- Two level lines are traced 32 over the top floor against the world-geometry pieces, ladders left out
  (`tools/bake/tile_world.py`, kind `engine`). The up line runs 64 along the facing from the foot point; the down line
  runs 64 back from the top point.
- A hit picks StopB, so the predicted `LoopAnimations` is n - 3, or n - 2 with a hit. A lift has its own get-offs and
  no StopB, so it is predicted n - 3 and counted apart.

Only the pieces whose box comes within 600 units of a ladder's top point are read. Whole-map worlds took one worker
past 48 GB. Backdrop pieces (a box over 16384 units wide: sky domes, black ground planes, background mountains) are
left out too: 340 on 71 maps. Each one held every top inside its box, and tile_world's 128-unit cell index then
filled tens of millions of cells. Each worker is capped at 4 GB, and four maps hit the cap before this rule. On the
other maps, leaving the backdrops out changed none of the 425 climbs. With the rule, the largest worker seen used
about 350 MB.

Results over all 453 ladders:
- 448 have a climb. The other 5 have no floored foot tile: two ladders on CAbductor_Cliffside, and DEMO_SonOfFacemelt's
  three, which have no top tile either.
- 427 match their saved loops.
- Lifts: 59 climb and all 59 match n - 3.
- Ladders and pipes: 389 climb.
  - The up line's rule fits 368, the down line's 372 and either line's 372.
  - The two lines disagree on 4 ladders, all hit by the down line only. All 4 save n - 2, so the down line, or
    either line, fits best.
  - The up line hits on 63, and the down line hits on all of them too. 56 of the 63 match.

A ladder's loops always follow its mesh's nominal height (section 1), so the question is how the mesh's storeys
compare with the climb's:

| Nominal storeys against n | Up hit | Down hit | Ladders | Match the up line's rule |
| --- | --- | --- | --- | --- |
| the same | no | no | 296 | all |
| one more | yes | yes | 56 | all |
| one more | no | yes | 4 | none (all match the down line's) |
| the same | yes | yes | 7 | none |
| one more | no | no | 6 | none |
| one fewer | no | no | 4 | none |

So the designers sized a ladder to its climb, and one storey taller where it goes over a parapet. The 21 that do not
fit:

| Map | Ladder | n | Saved loops | Up hit | Down hit | Top floor |
| --- | --- | --- | --- | --- | --- | --- |
| URB_CommercialAlley_EWI | XComLadder_5 (pipe) | 8 | 6 | - | XComFracLevelActor_74 | 513 |
| URB_CommercialRestaurant | XComLadder_0 (pipe) | 7 | 5 | - | XComDestructibleActor_28 | 450 |
| URB_FastFood_EWI | XComLadder_4 (pipe) | 4 | 2 | - | XComFracLevelActor_1 | 258 |
| URB_FastFood_EWI | XComLadder_7 (pipe) | 4 | 2 | - | XComFracLevelActor_20 | 258 |
| CLrgScout_City | XComLadder_3 (pipe) | 6 | 3 | XComDestructibleActor_596 | the same | 388 |
| CSmallScout_NukedCity | XComLadder_0 (pipe) | 6 | 3 | XComDestructibleActor_515 | the same | 983.67 |
| DLC2_1_Portent | XComLadder_11 | 7 | 4 | XComDecoFracLevelActor_82 | the same | 450 |
| DLC2_1_Portent | XComLadder_5 (pipe) | 4 | 1 | XComDecoFracLevelActor_44 | the same | 274 |
| URB_CommercialAlley, _EWI, _Terror | XComLadder_6 (pipe) | 6 | 3 | XComFracLevelActor_33 | the same | 322 |
| URB_CommercialAlley, _EWI, _Terror | XComLadder_1 | 5 | 3 | - | - | 378.65 |
| URB_CommercialAlley, _EWI, _Terror | XComLadder_7 | 4 | 2 | - | - | 315.57 |
| DLC1_2_CnfndLight | XComLadder_0, _5, _6 | 4 | 0 | - | - | 267.82 |
| DLC1_2_CnfndLight | XComLadder_2 | 5 | 1 | - | - | 267.82 |

"The same": the down line meets the piece the up line meets. A row that names three maps or three ladders stands
for three ladders.

What is open:
- The first 4 rows fit the down line's rule: the ladder is a storey taller, and a piece stands where the down line
  runs but not where the up line does. Only a game run can say which line the game traces, or whether the game
  climbs these ladders right.
- The next 7 ladders are as tall as their climb, but both lines meet a destructible, fracturing or deco-fracturing
  piece over the top floor. Either the game's line misses these pieces, or these climbs land a storey off in the game.
- Six CommercialAlley ladders are a storey taller with nothing in either line. Confounding Light's four are a storey
  shorter than their climb. Either the tile link differs from the one the rebuild gives, or these climbs land off in
  the game.

## 6. What the plan should take from this

- Finding 9's numbers become 29 maps, 200 ladders and 179. Its "the rest 31 to 65 units into it" becomes "4 to 16
  units off the middle along the facing".
- The whole install has ladders off a quarter turn (32 and 652 units), and two pipes on a tile's side edge.
- The mesh stands 1 to 73 units over the nominal height (the plan says 2 to 73).
- The recipe follows Long War's hidden ladder, with:
  - the cover blocks' 46-byte component tail;
  - XComLadder's own `StaticMesh` property;
  - no floor component;
  - Long War's `BlockZeroExtent` False on the component.
- Long War's patch scripts go by archetype. The one that goes by class `XComLadder` is limited to one volume.
- The lift's ride effects load on every battle map.
- An invisible ladder's loops should follow the climb as the game traces it: n - 3, + 1 when a line 32 over the top
  floor meets a piece. Taking either line fits the game's own ladders as well as the down line alone (372 of 389),
  and better than the up line alone (368). A hidden run on one of the four down-only ladders (URB_FastFood_EWI's
  pipes are the smallest) would settle which line the game traces.
