# Skyranger place plan, Part A: the offline reads 2 to 5 (6 December 2026)

Reads 2 to 5 of `private/plans/todo/skyranger-place-plan.md`, Part A (read 1 is F-337, in
[exalt-missions-reads.md](exalt-missions-reads.md)). Nothing here was played; the plan's hidden run (Part A's three
looks) is separate.

**Sources.**
- Scripts decompiled with [UeDecompile.cs](../tools/upk/UeDecompile.cs) from copies of the LWR v3 lab copy's packages
  (beta 22), never in an install: `XComGame.upk` and `XComLZMutator.u` (the decompiles of 5 December, the EXALT
  reads), and from `Engine.upk` this time `SeqAct_GetLocationAndRotation`, `SeqAct_GetVectorComponents`,
  `SeqCond_CompareFloat`, `SeqCond_CompareInt`, `SeqAct_SetLocation`, `SeqAct_ActivateRemoteEvent`,
  `SeqAct_MultiLevelStreaming`, `SeqAct_LevelVisibility`, `SeqAct_LevelStreaming(Base)`, `LevelStreaming(Kismet)`,
  `PlayerController` and `CheatManager`. Scratch: `<lab>\scratch\skyranger-reads\`.
- The exe, read only from the lab's copy (`<lab>\re\XComEW-copy.exe`, dumpbin and the lab's helpers, as in
  [native-code-notes.md](native-code-notes.md)): `XComMapManager::AddStreamingMap` (`0x78B170`), the plain body of
  `AddStreamingMapsFromURL` (`0x4C5740`), and the engine's streaming-level lookup (`0x10842F0`) with its name helper
  (`0x1083F30`).
- Packages read from copies of the lab copy's `CookedPCConsole`: `CIN_DropshipIntros.upk`, `CIN_FastropeIntros.upk`,
  `DLC2_2_Deluge_Stream.upk`, `DLC1_2_CnfndLight_Stream.upk`, `EWI_ChryssalidHive.upk`, `URB_OfficePaper_EWI.upk`,
  with [upkinfo](../tools/upk/upkinfo.py) and [props.tags](../tools/upk/props.py).
- Read 5's reader is new: [intro_flights.py](../tools/upk/intro_flights.py). Its outputs:
  [dropship_flights.json](../tools/viewer/dropship_flights.json) (the editor's data) and
  [skyranger-intro-flights.json](evidence/skyranger-intro-flights.json) (the fuller reading). Reproduce with
  `python -B tools/upk/intro_flights.py <copy of CIN_DropshipIntros.upk> --json tools/viewer/dropship_flights.json
  --evidence research/evidence/skyranger-intro-flights.json`.
- The register's F-96, F-97, F-98, F-106, F-120, F-287, F-328, F-336, F-337.

**Words.** "Read" means read in code, the exe or packages; "seen" means seen in a game run or its log; "inferred" is
said where it is. Offsets "at +n" are from the start of the export's data (its net index is the first 4 bytes).

## Read 2: SetupForMatinee and the pawn's attach

**Answer.** Neither moves the pawn. When `SeqEvent_OnTacticalIntro` fires, every pawn handed to it as `Soldier1`..,
`Mec1`.. still stands at its spawn point (its world `Location`), only now based on the dropship's `Cabin` socket.
Nothing in the intro's Kismet before the rig's Set Location moves the dropship either, so a chain read there (stage
2, F2) reads the squad's spawn places (read; the run F4 still shows it).

**Evidence** (XGBattle and the pawn classes, LWR v3 beta 22, decompiled; the same calls in stock EW's script).
- `XGBattle.PlayCinTacticalIntro`: finds the dropship as the `SkeletalMeshActor` tagged `CinematicDropship`; for every
  squad member first appends `kUnit.GetPawn().Location` to `m_arrInitialUnitLocs` (the covert operative's armour,
  `eItem_ArmorCovertOps`, is left out of the sorted list, so it is not shown); sorts the rest (`SortCinIntroSoldiers`,
  by MEC and tank); then for each sorted unit:
  - `kPawn.SetBase(Dropship, , Dropship.SkeletalMeshComponent, 'Cabin')`;
  - `kPawn.SetupForMatinee(, , true)`, no matinee base given;
  - the slot: psi rank 7 (the Volunteer) goes to `Soldier1`, else `AddPawnToTacticalIntro` (the intro's event saves
    `CollapseSlots` true, so soldiers, MECs and SHIVs count their own slots; on mission type 10, the final mission,
    the soldiers start at slot 2). Slots past six are hidden (`SetHidden(true)`).
  - then `CheckActivate` fires the event with `GroupNumber` = `GetSpawnGroup()` and `MapName`.
- `XComUnitPawn.SetupForMatinee(MatineeBase, bDisableFootIK, bDisableGenderBlender)`: calls `SetBase` only when a base
  is given (none here); turns foot IK off, collision off (`PushCollisionCylinderEnable(false)`), physics to
  `PHYS_Interpolating`, saves the anim sets, puts the idle state machine to sleep. `XComHumanPawn`'s override adds
  `PrepForMatinee` (mesh update flags, hair) and the gender blender. No `SetLocation`, no move.
- `SetBase` with a socket keeps the actor's world place and records it relative to the base (the engine's attach: an
  attached actor follows its base only when the base moves; inferred from UE3's `AActor::SetBase`, not read in the
  exe). The dropship stands at the intro level's own place until the rig's Set Location runs.
- The intro's start (Kismet): event, cinematic mode on, `CIN_HideForIntro`, the SHIV-only check
  (`SeqCond_SquadIsAllShivs`: true goes straight to `CIN_DS_Stop`, no flight), "Hide unused soldiers" (`Soldier5`,
  `Soldier6`, `Mec3`..`Mec6`, `Shiv1`..`Shiv6`), then the four Switch Strings and the map's Set Location. None of
  these moves the dropship or the pawns.
- After the flight: `RestoreIntroPawns` (state `LevelCinematicIntro`, after `m_bTacticalIntroDone` and the fade) calls
  `ReturnFromMatinee` (not for tanks) and `SetLocation(m_arrInitialUnitLocs[i])`, faces each pawn along its focal
  point, unhides it. It does not clear the pawn's base.
- `Soldier1` is empty with a squad of MECs and SHIVs only; the event's links hand on `Soldier1`..`Soldier6`, `Mec1`,
  `Mec2` only (its `Mec3`..`Mec6` and `Shiv` links hold no variable), so a chain reading the squad's place reads
  those eight.

## Read 3: how the map manager streams the intro, its end, and Long War v3's HideDropShip

**Answer.**
- **The streaming object** is a `LevelStreamingKismet` that `XComMapManager::AddStreamingMap` makes for each of the
  record's streams, its `PackageName` the name built from the record's `MapName` string, added to
  `WorldInfo.StreamingLevels` with `bShouldBeLoaded` and `bShouldBeVisible` set (read, exe). A variant's record names
  `CIN_DropshipIntros_<variant>` (build.py's `config_lines` replaces `MapName="CIN_DropshipIntros"` with the copy's
  name), so that is the streaming level's `PackageName`.
- **The intro's own end does not reach a copy today.** Its "Unload!" (`SeqAct_MultiLevelStreaming`) and its load
  hide (`SeqAct_LevelVisibility`) save no level object, only a `LevelName` of `CIN_DropshipIntros`; the engine finds
  the streaming level by comparing that name with each `StreamingLevels` entry's `PackageName`, index and number
  exactly (read, exe). No entry is named `CIN_DropshipIntros` on a built map, so both do nothing there and the
  flight's ship stays where it landed (as F-106 and F-287's runs saw). Written as the copy's name (the same base
  name and number the engine makes from the record's string, `intro_copy.split_name`), both reach it.
- **A loaded save streams no intro at all, on any map** (read, exe and script): both load paths
  (`AddStreamingMapsFromURL(URL, false)` from `XComTacticalGame` and `AddStreamingMaps(name, false)` from `XGLevel`)
  skip every stream whose name contains `CIN_DropshipIntros` or `CIN_FastropeIntros` (a substring test, so a copy
  too), and nothing in a save records streamed levels. So the intro's ship is not there after a load, and
  `CIN_DS_OnLoadedSaveGame` (fired by `XGLevel` after streaming) finds no listener. **This differs from the plan's
  reading** ("after a loaded save a built map's intro level comes back as saved"): by this read, Part A's look 2
  should find no intro ship after the load, base map or built map. The Level Visibility write is harmless but has no
  case that reaches it in the shipped game.
- **Long War v3's `HideDropShip`** is 2.x's (the upstream source) line for line: every actor whose archetype is one of
  the grounded Skyranger's (`PRE_SkyrangerGrounded_4Arc0` the mesh, `_Arc1` the idle emitter, `_Arc2` its
  `PointInSpace`, `_5Arc0` the sound, `ARC_Skyranger_Ground_Periphery` the dust) or one of the landing prefab's
  extras (`SoldierSpawns_DrpshipVol_12Arc1`, the landing's `PointInSpace`; `_8Arc0`..`_8Arc10`, emitters of another
  landing prefab) is hidden and destroyed (emitters shut down, the sound stopped first). Nothing is spawned from
  them. The landing it then lays out (`FindLZObjectsByArchetype`, `RespawnLZObjects`) needs only the landing
  prefab's frame, evac volume and six soldier points (eight found, else "Can't find LZ objects") plus its player
  start. **A map with no grounded Skyranger lands the same** (read).

**Evidence.**
- *`AddStreamingMap`* (`0x78B170`, plain body): returns nothing while a global flag is set (taken to be the
  editor's); under the flag that also gives the `UEDPIE` prefix below (Play-in-Editor, inferred) refuses
  `CIN_DropshipIntros` names other than `CIN_DROPSHIPINTROS_INTRO`; asks the package file cache for the name (none:
  returns nothing); re-uses an entry of `WorldInfo.StreamingLevels` (`WorldInfo+0x46C`) whose `PackageName` matches
  ("Re-using already loaded streaming map %s", setting its load and visible flags); else constructs an object of the
  class whose pointer is at `0x1D268E0` (named `LevelStreamingKismet` by the lab's class-name helper), sets
  `PackageName` (`+0x3C`, name index and number) from `FName(<string>, add, split)` (`0xF8CC80` with 1, 1), `Offset`
  and `RotationOffset` from the arguments, the flags at `+0x6C` `bShouldBeLoaded` (0x80), `bShouldBeVisible`
  (0x100), `bShouldBlockOnLoad` (0x200, the argument) and `bProgrammaticallyStreamed` (0x1000), appends it to
  `StreamingLevels` and logs "Streaming %s at %s (%s)".
- *The lookup* (`0x10842F0`, the engine's find-and-cache of a level streaming action, six callers): if the action's
  `Level` is empty and its name is not `None`, it maps the name (`0x1083F30`: `UEDPIE` + name only under
  Play-in-Editor, `UEDPC` only for a world launched from the editor on PC; unchanged in a game), then walks
  `WorldInfo.StreamingLevels` and takes the first whose `PackageName` index and number both equal the name's, and
  caches it in `Level`. FNames are case-blind (one name table entry per spelling family), so only the text and the
  number matter.
- *What "Unload" then does* (inferred from UE3's `USeqAct_MultiLevelStreaming`, not read in the exe): clears the
  found entry's `bShouldBeLoaded` and `bShouldBeVisible`, so the level is hidden and unloaded with its actors (the
  dropship and the rig). An action whose level is not found finishes doing nothing.
- *The load paths* (`0x4C5740`, the body behind `AddStreamingMapsFromURL`): with `bAllowDropshipIntro` false it adds
  a stream only when its upper-cased name equals `CIN_DROPSHIPINTROS_INTRO`, or when it contains neither
  `CIN_DropshipIntros` nor `CIN_FastropeIntros` (`wcsstr`) and is not `CIN_TP12A_ARRIVETEMPLESHIP`. The body behind
  `AddStreamingMaps` (`0x64B920`) skips the same names ([native-code-notes.md](native-code-notes.md), "The map's
  record", read 14 November; not read again here).
  `XComTacticalGame.PendingMatch` calls it with `false` on a `LoadingSave` URL; `XGLevel`'s state code calls
  `AddStreamingMaps(DisplayName, !m_bLoadingSaveGame)`, then fires `CIN_DS_OnLoadedSaveGame` when loading.
  `Checkpoint_TacticalGame`'s recorded classes hold no level or streaming object. F-120 saw the same in logs (no
  `AddStreamingMap` of the intro on a reload).
- *The intro's two level actions* (`CIN_DropshipIntros`):

  | Export | Class | Property | Value | Where |
  |---|---|---|---|---|
  | `SeqAct_MultiLevelStreaming_1` (export 2854, 522 bytes, comment "Unload!") | `SeqAct_MultiLevelStreaming` | `Levels`: ArrayProperty, 44 bytes: count 1, one struct `{LevelName: NameProperty}` then `None`; no `Level` saved | `CIN_DropshipIntros` | the name value (index, number: 8 bytes) at +56 |
  | `SeqAct_LevelVisibility_3` (export 2851, 431 bytes) | `SeqAct_LevelVisibility` | `LevelName`: NameProperty, the export's first property; no `Level` saved | `CIN_DropshipIntros` | at +28 |

  Layout of the first: +0 net index; +4 the tag `Levels` / `ArrayProperty` / size 44 / index 0 (24 bytes); +28 the
  count (1); +32 the tag `LevelName` / `NameProperty` / 8 / 0; +56 the value; +64 `None`. Then
  `bMakeVisibleAfterLoad` 0, `InputLinks` (Load, Unload), `OutputLinks` (Finished), `ObjInstanceVersion` 1,
  `ParentSequence`, `ObjComment`. The second: +4 the tag `LevelName` / `NameProperty` / 8 / 0, +28 the value.
  Reached by: `CIN_DS_Stop` → "Unhide unused soldiers" → lighting channels → cinematic mode off → Compare Int of
  `GroupNumber` → `CIN_IntroFinished`, `CIN_IntroFinished1` or `CIN_IntroFinished2` → `SeqAct_Log_1` →
  `SeqAct_ModifyProperty_2` (`BattleObj`, sets `m_bTacticalIntroDone`) → input 1 (Unload) of
  `SeqAct_MultiLevelStreaming_1`. The remote event `CIN_UnloadDropshipLevel` also leads to `SeqAct_Log_1`.
  `CIN_DS_OnLoadedSaveGame` → input 1 (Hide) of `SeqAct_LevelVisibility_3`.
- *CIN_FastropeIntros's*: `SeqAct_MultiLevelStreaming_0` (export 1749, 486 bytes, no comment; `CIN_FastropeIntros`
  at +56, the same layout) reached from `CIN_IntroFinished`, `_1`, `_2`'s Activate Remote Events straight to its
  input 1; `SeqAct_LevelVisibility_3` (export 1747, 431 bytes, `CIN_FastropeIntros` at +28) on
  `CIN_DS_OnLoadedSaveGame`.
- *The name the copy needs*: the dropship intro's name table holds `CIN_DropshipIntros` (the fast-rope one holds
  `CIN_FastropeIntros`) but no copy's name; the write is a same-size change of the 8 bytes to the index of the
  copy's base name (added to the table) and its number (the engine's split: a last `_<digits>` without a leading
  zero, or `_0`, is kept as the number plus one). A variant name ending in `_<digits>` past 2^31 would split
  differently in the game (`appAtoi` overflows) than in Python; output names are 24 characters at most.
- *Archetypes in a map* (URB_OfficePaper_EWI): the landing prefab's frame `XComLevelActor_231`
  (`SoldierSpawns_DrpshipVol_12Arc0`), `PointInSpace_14` (`_12Arc1`), `PlayerStart_0` (`_2Arc0`), volume
  `XComBuildingVolume_2` (`_Arc0`), points `XComSpawnPoint_0`..`_4` (`_Arc1`..`_Arc5`) and `_5` (`_7Arc0`); the
  grounded Skyranger `XComLevelActor_551` (`PRE_SkyrangerGrounded_4Arc0`), `Emitter_450` (`_Arc1`), `PointInSpace_193`
  (`_Arc2`), `AmbientSoundSimpleToggleable_1` (`_5Arc0`). `HideDropShip` runs before `FindLZObjectsByArchetype`, so
  the landing's `PointInSpace` is gone before the search and is not laid out again (2.x and v3 alike).
- *When it runs* (v3 `PostLevelLoaded`): after the map packs' lines are added, not for mission types 5 and 6 or council
  types 3 and 4 (F-336), not for council type 2 unless the bomb mutator runs; on a Hold the Line mission before its
  own landing; otherwise only when the map has lines (`DataArray.Length > 0`), whichever line is picked (the
  default one included). `PostLoadSaveGame` runs it again on a load when a line was saved.

## Read 4: the bytes of the node kinds stage 2 needs

**Answer.** The intro package lacks three classes: **`Engine.SeqAct_GetLocationAndRotation`,
`Engine.SeqAct_GetVectorComponents` and `Engine.SeqCond_CompareFloat`** (class imports under its `Engine` package
import, -166) and their names. It already imports the classes `SeqVar_Float` (-115) and `SeqVar_Vector` (-122)
(as variable links' expected types) but has **no** float or vector variable objects; it has `SeqVar_Named` (124),
`SeqVar_Object` (267), `SeqVar_ObjectList` (11), `SeqVar_Player` (28), `SeqVar_Bool` (2), `SeqVar_Int` (1),
`SeqVar_String` (1). New float and vector variables need no class import. Names the copy must add: the three class
names and `InVector` (and `RotationVector` only for the four-link layout of Get Location and Rotation); `Targets`,
`Location`, `Rotation`, `X`, `Y`, `Z`, `ValueA`, `ValueB` and `FloatProperty` are there.

**Evidence: the game's streams** (all three streams save the same layouts; DLC2_2_Deluge_Stream quoted).
- `Mission_Logic.Spawn_New_Aliens.SpawnEffectsWithAliens.SeqAct_GetLocationAndRotation_2` (export 474, 788 bytes,
  the short layout, also DLC1_2_CnfndLight_Stream's): `InputLinks` [{`LinkDesc` 'In', `DrawY`}]; `OutputLinks`
  [{`Links` [{`LinkedOp` → SeqAct_GetVectorComponents_1}], `LinkDesc` 'Out', `DrawY`}]; `VariableLinks` 2 structs:
  [0] {`ExpectedType` Engine.SeqVar_Object, `LinkedVariables` [SeqVar_Object_19], `LinkDesc` 'Target',
  `PropertyName` Targets, `MaxVars` 1}, [1] {`ExpectedType` Engine.SeqVar_Vector, `LinkedVariables`
  [SeqVar_Vector_1], `LinkDesc` 'Location', `PropertyName` Location, `bWriteable` 1}; `ObjInstanceVersion` 3,
  `ParentSequence`, `DrawWidth`, `DrawHeight`. No native data after the properties.
- `Mission_Logic.Lose.SeqAct_GetLocationAndRotation_1` (export 471, 1161 bytes, the long layout; EWI_ChryssalidHive's
  thirteen are this one, 1143 bytes without `DrawX`/`DrawY`): the same, `VariableLinks` 4 structs, adding
  [2] {SeqVar_Vector, 'Rotation Vector', `PropertyName` RotationVector, `bWriteable` 1, `bHidden` 1} and
  [3] {SeqVar_Vector, 'Rotation', `PropertyName` Rotation, `bWriteable` 1, `bHidden` 1}, each with `DrawX`.
- `Mission_Logic.Lose.SeqAct_GetVectorComponents_0` (export 481, 1050 bytes): `InputLinks` [In]; `OutputLinks` [Out →
  SeqAct_SubtractFloat_0]; `VariableLinks` 4: [0] {Engine.SeqVar_Vector, [SeqVar_Vector_4], 'Input Vector',
  `PropertyName` InVector}, [1] {Engine.SeqVar_Float, [SeqVar_Float_3], 'X', `PropertyName` X}, [2] {..., 'Y', Y},
  [3] {..., 'Z', Z} (no `bWriteable` saved on X, Y, Z, as the class default); `ObjInstanceVersion` 1,
  `ParentSequence`, `DrawWidth`, `DrawHeight`.
- Their variables (`SeqVar_Vector_0`, export 1261; `SeqVar_Float_3`, 897; `SeqVar_Object_12`, 1111; 124 bytes each)
  save only `ObjInstanceVersion` 1, `ParentSequence`, `DrawWidth`, `DrawHeight`: no value (zero, or set at run time).
- Every Kismet export in these packages and the intro has archetype index 0 (cooked: the class default) and flags
  `0x0007000100000000`.

**Evidence: the class defaults** (Engine, decompiled).
- `SeqAct_GetLocationAndRotation`: `Location`, `RotationVector`, `Rotation` (vectors), `SocketOrBoneName`;
  `VariableLinks` Target (SeqVar_Object, `PropertyName` Targets, `MaxVars` 1), Location, Rotation Vector, Rotation
  (SeqVar_Vector, writeable); class version +2 (so instances save `ObjInstanceVersion` 3).
- `SeqAct_GetVectorComponents`: `InVector`, `X`, `Y`, `Z`; links Input Vector (SeqVar_Vector), X, Y, Z (SeqVar_Float).
- `SeqCond_CompareFloat`: `ValueA`, `ValueB` (floats); `OutputLinks` 'A <= B', 'A > B', 'A == B', 'A < B', 'A >= B'
  (in that order); `VariableLinks` A (SeqVar_Float, `PropertyName` ValueA), B (SeqVar_Float, `PropertyName` ValueB);
  no class version of its own (instances save `ObjInstanceVersion` 1, as Compare Int's do).
- `SeqCond_CompareInt`: the same with ints and SeqVar_Int.
- Which of several linked targets Get Location and Rotation reads is native and **not read**: UE3's node (inferred)
  walks the Target link's objects and uses the first actor found (a controller's pawn in its place). The class's
  `MaxVars` 1 is an editor limit. Twelve named variables on its Target, some empty, is to be seen in F4's run; the
  short layout above with one variable per node is what the game's streams use.

**Evidence: the intro's own nodes** (`CIN_DropshipIntros`).
- `SeqCond_CompareInt_0` (export 3017, 1257 bytes, comment "Which dropship group?"): `ValueB` IntProperty 1 (the
  first property, at +28); `InputLinks` [In]; `OutputLinks` 5 structs, in the class order: 'A <= B' {`DrawY`,
  `bHidden` 1, no links}, 'A > B' {`Links` [SeqAct_SetLocation_131]}, 'A == B' {[SeqAct_SetLocation_133]}, 'A < B'
  {[SeqAct_SetLocation_132]}, 'A >= B' {`bHidden` 1, no links}; `VariableLinks` 2: [0] {`ExpectedType`
  Engine.SeqVar_Int, `LinkedVariables` [SeqVar_Named_10: `FindVarName` GroupNumber, `ExpectedType` SeqVar_Int],
  `LinkDesc` 'A', `PropertyName` ValueA, `DrawX`}, [1] {Engine.SeqVar_Int, 'B', `PropertyName` ValueB, `bHidden` 1,
  `DrawX`, no variable}; `ObjInstanceVersion` 1; `ParentSequence` Main_Sequence; `ObjComment`; `DrawWidth`,
  `DrawHeight`. **A Compare Float on its pattern**: the class `SeqCond_CompareFloat`, `ValueB` a `FloatProperty`
  (4 bytes), both links' `ExpectedType` Engine.SeqVar_Float (-115), A linked to the X or Y float variable, the
  outputs' links set as needed (unlinked ones may keep `bHidden`).
- `SeqAct_SetLocation_74` (export 2974, 1067 bytes, URB_OfficePaper_EWI's): `LocationValue` Vector (value at +36),
  `RotationValue` Rotator (at +80); `InputLinks` [In]; `OutputLinks` [Out → SeqAct_ActivateRemoteEvent_64];
  `VariableLinks` 3: Location {SeqVar_Vector, `bHidden` 1, `MaxVars` 1}, Rotation {the same}, Target
  {SeqVar_Object, [SeqVar_Object_76 = SkeletalMeshActor_6, comment "CineDummy (Use to relocate scene in game map)"],
  `PropertyName` Target, `bWriteable` 1, `MaxVars` 1}; `ObjInstanceVersion` 3; `ParentSequence`; `ObjComment` (the
  map's name); `DrawWidth`, `DrawHeight`. `bSetLocation` and `bSetRotation` are not saved (true by default). One
  Set Location (URB_StreetHurricane_Terror's, F-106) saves no `LocationValue`.
- `SeqAct_ActivateRemoteEvent_64` (export 2806, 560 bytes): `EventName` NameProperty (the first property, value at
  +28: `CIN_PlayDS_04`); `InputLinks` [In]; `OutputLinks` [{'Out', `bHidden` 1, no links}]; `VariableLinks`
  [{SeqVar_Object, 'Instigator', `PropertyName` Instigator, `bHidden` 1}]; `ObjInstanceVersion` 3; `ParentSequence`;
  `DrawWidth`, `DrawHeight`. Some save an `ObjComment` after `ParentSequence` (`' '`, "Needs Hiden"); in all 117 that
  follow a Set Location, `EventName` is the first property, its value at +28, and the Set Location is the only op
  linking to it (intro_flights.py checks both).
- `Main_Sequence` (export 3078): `SequenceObjects` 852 entries (an ArrayProperty of object references), then
  `DefaultViewX`, `DefaultViewY`, `DefaultViewZoom`. Every new node must be added there and name it as
  `ParentSequence`.

## Read 5: the flights, one by one

**Answer.** Nine matinees, one per remote event. The ship's path in comes from the dropship's skeletal animation (the
Skyranger skeleton's `Hover_bindjoint`), not from movement keys; [intro_flights.py](../tools/upk/intro_flights.py)
reads it and writes each path in the rig's frame. In that frame the landed ship's nose points to −y, its ramp to
+y, its left to −x; its Hover bone ends 189 to 200 units behind the rig's origin and 222 up (the ship's middle).
"Ahead", "behind", "left" and "right" below are the ship's.

| Flight | Event, matinee (comment) | Seconds (lands at) | Where the ship comes from | Cameras (reach from the rig) | Slots shown |
|---|---|---|---|---|---|
| 01 Vertical landing | `CIN_PlayDS_01`, `SeqAct_Interp_10` ("1 Vertical landing") | 7.9 (7.2) | straight down from 3,388 up, 340 behind | one, on the ground ahead-left (1,295) | none |
| 02 From the left | `_02`, `SeqAct_Interp_11` ("2 Land from left") | 9.3 (7.3) | from the left and behind, 2,852 out, 1,492 up | one, ahead-right moving right (935) | Soldier1-4, Mec1-2 |
| 03 Street, long | `_03`, `SeqAct_Interp_3` ("3 Street") | 22.9 (19.9) | a long low curve from 18,052 out ahead-right, round to behind | ground camera (1,452), one riding the ship (1,774), close camera (1,236) | Soldier1-4, Mec1-2 |
| 04 Highway | `_04`, `SeqAct_Interp_2` ("4 Highway") | 17.9 (14.3) | high from 24,527 out behind-left, hover, straight landing | opening (2,351), landing (1,463), cabin riding (483), exit (903) | Soldier1-4, Mec1-2 |
| 05 Helicopter shot | `_05`, `SeqAct_Interp_6` ("5 Helicopter Shot") | 7.4 (still flying) | a curve from 15,137 out to the right; ends hovering 233 over its landed height | one flying alongside, up to 2,420 high (5,972) | none |
| 06 From the left, rear camera | `_06`, `SeqAct_Interp_4` ("6 Land from Left Rear Cam") | 10.0 (7.3) | as 02 | one behind the ship (1,922) | Soldier1-4, Mec1-2 |
| 07 Street, short | `_07`, `SeqAct_Interp_5` ("3 Street") | 11.1 (8.2) | the street landing's last 1,432, low from behind | one close camera (1,235) | Soldier1-4, Mec1-2 |
| 08 Highway, short | `_08`, `SeqAct_Interp_16` ("Highway Dropship Intro MEC") | 7.7 (3.9) | the highway landing's last 427 (the settle) | cabin riding (496), exit (903) | Soldier1-4, Mec1-2 |
| Highway1 | `_Highway1`, `SeqAct_Interp_0` ("Highway Dropship Intro MEC") | 19.8 (16.2) | as 04 | as 04 | Soldier1-4, Mec1-2 |

- **Highway1 is not a flight of its own, nor 08:** it is flight 04 with rain. The same animations (Approach and
  Hover at 1.5 times, then Land Straight from 1.63 s), the same four shots, the same path within 80 units, started
  1.93 s later (a longer opening), with the groups `WaterTrails`, `RainonSign`, `WaterKickup` in place of 04's
  `DebrisKickup`. One place uses it (URB_Highway1). 08 shares its comment and its last two shots, and plays only
  the end of Land Straight (from 6.6 s). By the plan's rule, Highway1 is not offered in the picker.
- **The picker's names and lines** (in [dropship_flights.json](../tools/viewer/dropship_flights.json)):
  - 01 Vertical landing: Drops straight down onto the spot from about 3,400 up, seen from one camera on the ground
    ahead and to the left. No soldiers shown.
  - 02 From the left: Glides in from the left and behind, from about 2,800 away, seen from one camera ahead and to
    the right. The squad and MECs walk out.
  - 03 Street, long: A long low curve in from far ahead and to the right (about 18,000 away) round to behind the
    spot; three shots, one riding the ship. The squad and MECs walk out.
  - 04 Highway: Comes in high from far behind and to the left (about 24,000 away), hovers, then lands straight;
    opening, landing, cabin and exit shots. The squad and MECs walk out.
  - 05 Helicopter shot: Curves in from the right (about 15,000 away) with one camera flying high alongside; ends
    still hovering about 230 up. No soldiers shown.
  - 06 From the left, rear camera: The glide of 02 in from the left and behind, seen from one camera behind the
    ship. The squad and MECs walk out.
  - 07 Street, short: Only the last 1,400 units of the street landing, low from behind, from one close camera. The
    squad and MECs walk out.
  - 08 Highway, short: Only the last settle of the highway landing: a cabin shot, then the exit. The squad and MECs
    walk out.
- **Flight 05 ends in the air**: its Anim Control key (Land Street from 6.83 s, end offset 4.99) is at 14.3 s of the
  31.7 s sequence when the 7.4 s matinee ends, so the ship hangs about 233 units over its landed height (the
  Calibrator and dropship keys put that hover over the rig). On the game's maps the level unloads at once; with the
  Skyranger kept on the map (S10) it would stay hovering.
- **What a flight needs of the map**: nothing in the intro itself. Each map's own Kismet hides what stands in its
  flight's way on `CIN_HideForIntro` and shows it on `CIN_IntroFinished` (F-337). The one place marked "Needs Hiden"
  (`SeqAct_ActivateRemoteEvent_81`, behind `SeqAct_SetLocation_127`, CSmallScout_DirtRoad, flight 01) is such a
  case: that map hides five pine trees (`ARC_PineTree_Destro` and others) with its landings for the intro. A place
  moved elsewhere has no such hides: the flight's path meeting pieces is S5's note.
- **Room**: the paths' horizontal reach from the rig (the ship's whole flight) is 339 (01), 2,852 (02, 06), 18,052
  (03), 24,527 (04), 15,137 (05), 1,432 (07), 427 (08); the cameras' reach is in the table. The cameras are what
  needs clear room nearby: 900 to 2,400 for all but 05.
- **Cuts in a path** (`breaks` in the JSON): 03 at 8.33 s and 11.07 s (its Anim Control restarts Land Street a little
  back, about 290 units, at two camera cuts), 04 at 6.2 s and Highway1 at 8.13 s (the dropship's own key jumps 1,534
  units, constant interpolation, at the cut to the landing shot). A camera cut hides each.

**Evidence.**
- *The matinees*: each `SeqEvent_RemoteEvent` "Play in game" named `CIN_PlayDS_<n>` leads to input 0 (Play) of its
  `SeqAct_Interp`, whose `Data` link is its `InterpData` (`InterpLength` the seconds above). Each has a `Dropship`
  group (bound to `SkeletalMeshActor_2`) with one Move track and one Anim Control track, a `Calibrator` group
  (`SkeletalMeshActor_1`) with one Move track, camera groups (CameraActor_0..11), soldier groups bound to both the
  named variable (`Soldier1`.., the real pawn) and a preview stand-in (`SkeletalMeshActorMAT_*`), effect and light
  groups, and a Director group (cuts, events, fade, sound).
- *The rig*: `SkeletalMeshActor_6` (no base, "CineDummy") ← `SkeletalMeshActor_1` (based on it, not hard-attached,
  `PHYS_Interpolating`) ← `SkeletalMeshActor_2` (hard-attached to `_1`, tag `CinematicDropship`, mesh
  `VEH_Lv1Skyranger.SM_SkyRanger`). Every Move track of the 129 in Main_Sequence is `IMF_World` and
  `IMR_Keyframed`; an actor with a base takes its keys relative to the base (the engine's
  `InterpTrackMove::GetMoveRefFrame`, inferred from UE3; the saved Calibrator key (344, 120, 0) yaw 90 equals the
  Calibrator's saved place relative to a rig at the origin, and the places on the maps fit only that way).
- *Keys per flight* (relative to the base): Calibrator (342 to 344, 117 to 128, 0) yaw 90 in all but 05 ((1286, −659,
  0) yaw 135); dropship (−117.5, 342.05, 0) yaw −90 (03 with five keys, 04 and Highway1 two: (1706, −719, −42) yaw −73
  during the approach, then the landing key at the cut; 05 with z 28).
- *The animations* (`Dropship.Dropship_Ship`, 24 sequences, 62 track bones from `GameRoot_bindjoint`): all
  `AKF_VariableKeyLerp`, translation `ACF_None` (12 bytes a key), rotation `ACF_Fixed48NoW` (6 bytes) or
  `ACF_Float96NoW`; per track 4 ints in `CompressedTrackOffsets` (translation offset and count, rotation offset and
  count); after the properties an empty raw data array and the byte stream; a key frame table follows each multi-key
  track at the next 4-byte boundary, 16-bit frames when the sequence has more than 255. The root bone has one
  identity key in every sequence; `Hover_bindjoint` carries the flight and ends at (0, −189, 222) in the mesh (its
  reference pose (0, −189.02, 250.17)). The mesh's `RotOrigin` is yaw 32768.
- *Check against a map*: URB_OfficePaper_EWI's grounded Skyranger (`XComLevelActor_551`, yaw 26020) has its landing
  frame (`XComLevelActor_231`, (220, 2480)) 2,180 units off at 93.7° from its facing, its local +y; the flight's
  ramp is at the rig's +y, and the rig's yaw (24639, `SeqAct_SetLocation_74`) is within 8° of the Skyranger's. So
  the squad walks off the ramp toward the frame, as the frame's place says.
- *Places* (117 Set Locations of the rig, each followed by its own Activate Remote Event, 139 map and group entries for
  81 maps: 52 with one place, 29 with a Compare Int of the group, giving groups 0 to 2): flights 01: 27, 02: 11, 03: 6, 04: 14, 05: 3, 06: 17, 07: 16, 08: 22,
  Highway1: 1. The two-landing maps use 'A < B' for group 0 and 'A == B' with 'A >= B' for groups 1 and 2 (so their
  group 2 is group 1's place). Fourteen Set Locations are named by two maps of one family (CLrgScout_* and
  COverseer_*, Act2_Pier and URB_PierA, Act2_Pier_Asian and URB_PierA_Asian, DLC2_2_Deluge and DEMO_SonOfFacemelt).
  A map no case names gets the last switch's Default: `SeqAct_ActivateRemoteEvent_19` (`CIN_DS_Stop`), no flight.
  The intro spells the farm `CsmallScout_Farm`: match map names without regard to case.
- *The flight names in the name table*: `CIN_PlayDS_01` to `_08` are names 419 to 426 and `CIN_PlayDS_Highway1` 427, so
  another flight's name is a same-size write of the 8 bytes at +28 of the Activate Remote Event (index, number 0).
- *The console previews*: nine `SeqEvent_Console` "Play preview", `ConsoleEventName` `DS1`..`DS8` and `DS_Highway1`,
  each leading to an Activate Remote Event of `CIN_DS_StartPreview` (`CIN_DS_StartPreview_NoSoldiers` for DS1 and DS5)
  whose own output plays the matinee. `CIN_DS_StartPreview` shows the preview stand-ins, turns cinematic mode on and
  sets `IsPreview` (read by nothing). Engine's `PlayerController` has `exec CauseEvent(name)` and `exec CE(name)`,
  which fire every console event of that name found in the game sequence and its streamed levels' sequences (as
  `PlayCinTacticalIntro` finds the intro's event). So **`ce DS4`** (or `causeevent DS4`) typed at the console plays
  flight 04 at the rig's current place, but only while the intro's level is loaded: on the game's maps it is
  unloaded when the intro ends, on a built map of today it stays (the unload misses it), and once the copy's unload
  names the copy it goes, unless the Skyranger is kept (S10, the unload cut). Inferred, not tried: a preview after
  the intro also drags the real pawns (the named `Soldier1`.. still hold them) into the cabin, then ends through
  `CIN_DS_Stop` (`CIN_IntroFinished*` again, the battle's intro flag again, the unload) and nothing puts the pawns
  back; for checks, a preview right after the landing, before any move, and judged by its look only.

### The places, by map and group

Set Location (SL) and Activate Remote Event (ARE) export names shortened; the flight each names in bold. A map with
one landing has its place under "Single".

| Map | Single | Group 0 | Group 1 | Group 2 |
|---|---|---|---|---|
| Act2_Pier | SL 8, ARE 57: **04** |  |  |  |
| Act2_Pier_Asian | SL 118, ARE 109: **08** |  |  |  |
| CAbductor_Cliffside |  | SL 38, ARE 73: **02** | SL 39, ARE 59: **03** | SL 39, ARE 59: **03** |
| CAbductor_ScorchedEarth |  | SL 234, ARE 214: **06** | SL 51, ARE 63: **01** | SL 50, ARE 213: **04** |
| CBattleship_01 |  | SL 43, ARE 117: **01** | SL 46, ARE 118: **07** | SL 42, ARE 61: **02** |
| CBattleship_02 |  | SL 36, ARE 119: **07** | SL 45, ARE 116: **01** | SL 44, ARE 27: **06** |
| CLrgScout_DeepWoods |  | SL 47, ARE 75: **08** | SL 37, ARE 111: **08** | SL 52, ARE 112: **04** |
| CLrgScout_ForestTrench |  | SL 67, ARE 120: **01** | SL 66, ARE 121: **08** | SL 65, ARE 72: **04** |
| CLrgScout_Stonewall |  | SL 119, ARE 102: **08** | SL 120, ARE 103: **01** | SL 121, ARE 78: **07** |
| CLrgScout_TheBarrens |  | SL 62, ARE 101: **02** | SL 63, ARE 4: **01** | SL 62, ARE 101: **02** |
| COverseer_DeepWoods |  | SL 47, ARE 75: **08** | SL 37, ARE 111: **08** | SL 52, ARE 112: **04** |
| COverseer_ForestTrench |  | SL 67, ARE 120: **01** | SL 66, ARE 121: **08** | SL 65, ARE 72: **04** |
| COverseer_Stonewall |  | SL 119, ARE 102: **08** | SL 120, ARE 103: **01** | SL 121, ARE 78: **07** |
| COverseer_TheBarrens |  | SL 64, ARE 0: **02** | SL 63, ARE 4: **01** | SL 62, ARE 101: **02** |
| CSmallScout_Badlands |  | SL 130, ARE 85: **02** | SL 129, ARE 91: **06** | SL 128, ARE 83: **06** |
| CSmallScout_DirtRoad |  | SL 125, ARE 95: **04** | SL 126, ARE 96: **01** | SL 127, ARE 81: **01** |
| CSmallScout_Marshlands |  | SL 132, ARE 93: **06** | SL 133, ARE 94: **06** | SL 131, ARE 92: **02** |
| CSmallScout_NukedCity |  | SL 57, ARE 38: **08** | SL 81, ARE 155: **07** | SL 81, ARE 155: **07** |
| CSmallScout_Quagmire |  | SL 136, ARE 130: **06** | SL 135, ARE 84: **01** | SL 134, ARE 136: **08** |
| CSmallScout_Roadhouse |  | SL 82, ARE 164: **08** | SL 101, ARE 32: **02** | SL 101, ARE 32: **02** |
| CSupplyShip_OverlookA |  | SL 141, ARE 88: **01** | SL 142, ARE 133: **01** | SL 142, ARE 133: **01** |
| CSupplyShip_Wildfire |  | SL 137, ARE 134: **04** | SL 139, ARE 87: **04** | SL 138, ARE 90: **08** |
| CsmallScout_Farm |  | SL 58, ARE 137: **02** | SL 87, ARE 149: **06** | SL 56, ARE 138: **08** |
| DEMO_SonOfFacemelt | SL 94, ARE 43: **05** |  |  |  |
| DLC1_2_CnfndLight | SL 73, ARE 31: **01** |  |  |  |
| DLC2_1_Portent | SL 72, ARE 160: **08** |  |  |  |
| DLC2_2_Deluge | SL 94, ARE 43: **05** |  |  |  |
| DLC2_3_Furies | SL 13, ARE 11: **04** |  |  |  |
| EWI_MeldTutorial | SL 83, ARE 52: **07** |  |  |  |
| LAbductor_FarmOutskirts |  | SL 48, ARE 77: **08** | SL 49, ARE 62: **01** | SL 49, ARE 62: **01** |
| LAbductor_WindingStream |  | SL 19, ARE 60: **07** | SL 41, ARE 82: **01** | SL 40, ARE 115: **01** |
| LLrgScout_CreepyForest |  | SL 153, ARE 98: **08** | SL 71, ARE 97: **04** | SL 152, ARE 80: **06** |
| LLrgScout_Hillside |  | SL 124, ARE 99: **04** | SL 123, ARE 100: **06** | SL 122, ARE 79: **01** |
| LSmallScout_River |  | SL 146, ARE 139: **08** | SL 147, ARE 140: **04** | SL 148, ARE 135: **08** |
| LSmallScout_Rivervalley |  | SL 151, ARE 141: **08** | SL 150, ARE 142: **01** | SL 149, ARE 122: **01** |
| LSupplyShip_ForestGrove |  | SL 144, ARE 132: **01** | SL 145, ARE 89: **01** | SL 145, ARE 89: **01** |
| LSupplyShip_RockyGorge |  | SL 59, ARE 76: **07** | SL 60, ARE 131: **01** | SL 60, ARE 131: **01** |
| URB_Bar | SL 84, ARE 23: **03** |  |  |  |
| URB_Bar_Terror | SL 25, ARE 26: **03** |  |  |  |
| URB_Boulevard | SL 75, ARE 65: **06** |  |  |  |
| URB_Boulevard_Euro | SL 116, ARE 107: **06** |  |  |  |
| URB_CemeteryGrand | SL 76, ARE 66: **08** |  |  |  |
| URB_CommercialAlley | SL 77, ARE 67: **07** |  |  |  |
| URB_CommercialAlley_Terror | SL 30, ARE 45: **07** |  |  |  |
| URB_CommercialRestaurant | SL 15, ARE 30: **08** |  |  |  |
| URB_CommercialStreet | SL 79, ARE 69: **07** |  |  |  |
| URB_CommercialStreet_Terror | SL 18, ARE 56: **07** |  |  |  |
| URB_ConvienienceStore | SL 78, ARE 68: **07** |  |  |  |
| URB_ConvienienceStore_Terror | SL 17, ARE 20: **01** |  |  |  |
| URB_Demolition_EWI | SL 85, ARE 147: **06** |  |  |  |
| URB_FastFood | SL 24, ARE 37: **02** |  |  |  |
| URB_FastFood_EWI | SL 86, ARE 148: **02** |  |  |  |
| URB_GasStation_EWI | SL 88, ARE 28: **03** |  |  |  |
| URB_Highway1 | SL 23, ARE 36: **Highway1** |  |  |  |
| URB_HighwayBridge | SL 22, ARE 15: **01** |  |  |  |
| URB_HighwayConstruction | SL 35, ARE 16: **01** |  |  |  |
| URB_HighwayConstruction_EWI | SL 89, ARE 151: **07** |  |  |  |
| URB_HighwayFallen | SL 28, ARE 58: **06** |  |  |  |
| URB_IndustrialOffice | SL 20, ARE 41: **04** |  |  |  |
| URB_LiquorStore | SL 21, ARE 50: **06** |  |  |  |
| URB_MilitaryAmmo | SL 11, ARE 33: **08** |  |  |  |
| URB_OfficePaper | SL 155, ARE 49: **08** |  |  |  |
| URB_OfficePaper_EWI | SL 74, ARE 64: **04** |  |  |  |
| URB_OfficePaper_Terror | SL 90, ARE 152: **08** |  |  |  |
| URB_PierA | SL 8, ARE 57: **04** |  |  |  |
| URB_PierA_Asian | SL 118, ARE 109: **08** |  |  |  |
| URB_PierA_Terror | SL 91, ARE 153: **05** |  |  |  |
| URB_PoliceStation | SL 10, ARE 48: **08** |  |  |  |
| URB_ResearchOutpost | SL 9, ARE 10: **03** |  |  |  |
| URB_ResearchOutpost_EWI | SL 93, ARE 156: **03** |  |  |  |
| URB_RooftopsConst | SL 3, ARE 54: **06** |  |  |  |
| URB_RooftopsConst_Asian | SL 92, ARE 158: **02** |  |  |  |
| URB_SlaughterhouseA | SL 26, ARE 39: **07** |  |  |  |
| URB_SmallCemetery | SL 29, ARE 8: **07** |  |  |  |
| URB_StreetHurricane | SL 80, ARE 70: **01** |  |  |  |
| URB_StreetHurricane_Terror | SL 34, ARE 42: **01** |  |  |  |
| URB_StreetOverpass | SL 27, ARE 40: **07** |  |  |  |
| URB_StreetOverpass_EWI | SL 96, ARE 159: **05** |  |  |  |
| URB_TrainStation | SL 5, ARE 6: **06** |  |  |  |
| URB_Trainyard | SL 1, ARE 12: **04** |  |  |  |
| URB_TruckStop | SL 2, ARE 22: **01** |  |  |  |

## What this changes in the plan

- **Read 2 / F2, F4.** The read before the Set Location gives the spawn places; F4 keeps only the run's look. Read
  the eight slots the event fills (`Soldier1`..`Soldier6`, `Mec1`, `Mec2`).
- **Read 3 / S6, S10, Part A's look 2.** The unload name is what makes the copy leave like the game's; write the
  unload's `LevelName` (+56 of `SeqAct_MultiLevelStreaming_1`). The load hide (+28 of `SeqAct_LevelVisibility_3`)
  reaches nothing in the game either way: no intro streams on a load. Look 2's expected answer becomes "no intro ship
  after the load" (base map and built map alike), and the "known bug of every built map" it was to find is not
  expected; what does differ on a built map today is the ship staying after the intro until a load. With the
  Skyranger kept (S10), the ship that stays under Long War is the intro's and goes at a load (the plan's "Not in this
  plan" item); under plain EW the grounded Skyranger is the one that stays.
- **Read 3 / S10, the grounded Skyranger.** Taking every grounded Skyranger out is safe under Long War: its mutator
  only removes them. Its removal of the landing's `PointInSpace` (`_12Arc1`) is Long War's own, on every map with
  lines.
- **Read 4 / F2.** Three class imports and four names, then copies of the short layouts above; the float and vector
  variables use the existing class imports.
- **Read 5 / S9.** Eight flights in the picker (Highway1 left out: it is 04 in the rain). Flight 05 should not be
  offered, or should warn, with "Stays on the map": its ship ends hovering. The paths are long (up to 24,500 units)
  for 03, 04 and 05: the view's faint path will leave the map; the cameras' reach (900 to 2,400, 6,000 for 05) is
  the room that matters.
- **kismet_links.intro_anchors** reads a two-landing map's 'A >= B' as no group (P5, F-348: fixed).

## The findings (in the register as F-344 to F-349; EXP-129 played Part A's looks)

P1 (F-344). **The game finds a streamed level by its exact package name, which a built map's intro copy never had** —
**Read** (6 December 2026, the Skyranger place plan's read 3; the exe copy and the decompiled scripts; not played).
- `XComMapManager::AddStreamingMap` (`0x78B170`) makes a `LevelStreamingKismet` per stream, its `PackageName` the
  record's `MapName` as a name (split), and adds it to `WorldInfo.StreamingLevels` loaded and visible.
- A level action that saves only a `LevelName` (the intros' "Unload!" and load hide) is resolved by `0x10842F0`, which
  takes the first `StreamingLevels` entry whose `PackageName` index and number equal the name (a Play-in-Editor or
  editor-launched prefix aside).
- So a variant's copy, streamed as `CIN_DropshipIntros_<variant>` (or `CIN_FastropeIntros_<variant>`), is reached by
  neither action while they name `CIN_DropshipIntros`: the intro's level never unloads on a built map and its ship
  stays where the flight left it (as F-106 and F-287's runs saw). Written as the copy's name (`intro_copy.split_name`
  for the number) the actions reach it. The values: `SeqAct_MultiLevelStreaming_1` (export 2854) at +56 and
  `SeqAct_LevelVisibility_3` (export 2851) at +28 in CIN_DropshipIntros; `SeqAct_MultiLevelStreaming_0` (1749) at
  +56 and `SeqAct_LevelVisibility_3` (1747) at +28 in CIN_FastropeIntros.

P2 (F-345). **A loaded save streams no landing intro on any map** — **Read** (6 December 2026, read 3; the exe copy and the
scripts; F-120 saw the reload's log). Both load paths, `AddStreamingMapsFromURL(URL, false)` (`XComTacticalGame`,
body `0x4C5740`) and `AddStreamingMaps(name, false)` (`XGLevel`), skip every stream whose name contains
`CIN_DropshipIntros` or `CIN_FastropeIntros` (a substring test, so a variant's copy too), and a save records no
streamed level. The intro's ship is therefore not there after a load, on the game's maps or a built map, and
`CIN_DS_OnLoadedSaveGame` (fired by `XGLevel`) finds no listener: the intros' Level Visibility on it never runs.
Corrects the Skyranger plan's reading that a built map's intro level comes back after a load. Open: Part A's look 2
shows it.

P3 (F-346). **The pawns stand at their spawn points when the landing intro's event fires** — **Read** (6 December 2026, read
2; LWR v3's XGBattle and pawn classes, decompiled; not played). `PlayCinTacticalIntro` records each pawn's
`Location`, then attaches it to the dropship's `Cabin` socket (`SetBase`, which keeps its world place) and calls
`SetupForMatinee` without a base (physics interpolating, collision and foot IK off, no move); the event then fires
with the pawns as `Soldier1`..`Soldier6`, `Mec1`, `Mec2` (slots counted apart: `CollapseSlots`; the Volunteer in
`Soldier1`; the covert operative left out). Nothing before the rig's Set Location moves the dropship. So a Kismet
read of the first filled slot's location before the Set Location gives the squad's landing. Open: F4's run.

P4 (F-347). **The landing intro's flight is the Skyranger's Hover bone in its animations; nine matinees, eight flights** —
**Read** (6 December 2026, read 5; [intro_flights.py](../tools/upk/intro_flights.py),
[skyranger-intro-flights.json](evidence/skyranger-intro-flights.json); not played).
- Each `CIN_PlayDS_<n>` plays one `SeqAct_Interp`; the dropship and its Calibrator hold one key or a few relative to
  their bases, and the path is `Hover_bindjoint`'s translation in the played sequences (VariableKeyLerp; root bone
  still), turned by the mesh's RotOrigin (yaw 180).
- In the rig's frame the landed ship's nose points to −y, its ramp to +y; the paths reach 339 (01) to 24,527 (04)
  units, the cameras 900 to 2,400 (5,972 for 05).
- `CIN_PlayDS_Highway1` is flight 04 with rain effects and a longer opening (one place, URB_Highway1); 06 is 02's
  path from a rear camera; 07 and 08 are the ends of the street and highway landings.
- Flight 05 ends with the ship about 233 units over its landed height (the matinee ends mid-sequence).
- 117 Set Locations each lead to their own Activate Remote Event, `EventName` its first property at +28; the nine
  flight names are all in the name table (419 to 427), so a place's flight is a same-size write.
- The flights need nothing of a map but what each map's own Kismet hides for the intro (F-337; "Needs Hiden" on
  CSmallScout_DirtRoad's flight 01, whose map hides five pine trees).

P5 (F-348). **kismet_links.intro_anchors reads a two-landing map's second place as having no group** — **Open** (6 December
2026, found in read 5; read from the intro and the code; not played). The five two-landing maps' Compare Int
(CAbductor_Cliffside, CSupplyShip_OverlookA, LAbductor_FarmOutskirts, LSupplyShip_ForestGrove,
LSupplyShip_RockyGorge) sends group 1 by 'A == B' and groups 1 and 2 by 'A >= B' to one Set Location;
`intro_anchors` knows only 'A < B', 'A == B', 'A > B' and lists that Set Location a second time with group None,
which `intro_copy.move_anchors` takes for landing 0's. So a project that moves landing 0 of such a map also moves
landing 1's flight place by landing 0's move (written twice when both move, the later write staying). Under Long
War only group 0's flight plays, so it shows under plain EW only. The fix: read the five comparisons against the
node's `ValueB` (intro_flights.py's `map_cases`).

P6 (F-349). **A console event of the landing intro can play a flight in battle while the intro's level is loaded** —
**Read, not tried** (6 December 2026, read 5; Engine's PlayerController, the intro's Kismet). `ce DS1`..`ce DS8`,
`ce DS_Highway1` (`exec CE`, `exec CauseEvent`) fire the intro's "Play preview" events, which play the flight at the
rig's place with the preview stand-ins. On the game's maps the level is gone when the intro ends; on a built map
of today it stays; with the copy's unload named it goes, unless the unload's link is cut. Inferred: the real pawns,
still in the named slots, are pulled into the cabin and not put back, and the preview's end runs the intro's end
again (`CIN_IntroFinished*`, the unload).
