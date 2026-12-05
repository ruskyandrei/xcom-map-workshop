# EXALT missions plan, Part A: the offline reads A-R1 to A-R8 (5 December 2026)

The eight reads of `private/plans/todo/exalt-missions-plan.md`, section 6, Part A, and the Skyranger place plan's Part A
read 1 (the maps' own Kismet round the intro), read once for both. Nothing here was played for these reads; one
observation comes from the logs of earlier hidden runs (EXP-72's Police Station runs).

**Sources.**
- The census: [audit_missions.py](../tools/upk/audit_missions.py) `--exalt` over the LWR v3 lab copy (beta 22), its
  output [exalt-missions-census.json](evidence/exalt-missions-census.json); `--intro` over every base map its records
  play, [exalt-missions-census-intro.json](evidence/exalt-missions-census-intro.json). Reproduce with
  `python -B tools/upk/audit_missions.py --exalt <game> research/evidence/exalt-missions-census.json --label "<what>"`
  (and `--intro` to the other file). The map packages are the game's own; the records of the two kinds are the same in
  the LWR 2.x lab copy (which has one more, an editor play record).
- Scripts decompiled with [UeDecompile.cs](../tools/upk/UeDecompile.cs) from copies of the packages (never the
  installs): Long War v3 beta 22's `XComLZMutator.u`, `XComMutator.u`, `LWRebalance.u`, `XComGame.upk` and
  `Engine.upk` (lab3 copy); the stock game's `XComGame.upk` from Long War's own backup of it in the install
  (`Long War Files`, decompressed first with `upkinfo.load`); LWR 2.x's from the lab copy and `<lab>\reference`.
  Scratch: `<lab>\scratch\exalt-reads\`.
- The register's F-96 to F-99, F-246, F-247, F-264, F-287, F-291 and the native code notes.

**Findings** in the [register](findings-register.md): F-328 (A-R1), F-337 (A-R2 and the Skyranger plan's read 1),
F-331 (A-R3), F-332 (A-R4), F-335 (A-R4, open), F-333 (A-R5), F-329 and F-330 (A-R6; F-330 open), F-336 (A-R7),
F-334 (A-R8).

**Words.** A *level* is a mission's streamed package (`_CovExt`, `_CNH`); the *map* is the base map a record plays.
"Read" means read in code or packages; "seen" means seen in a game run or its log; "inferred" is said where it is.

## A-R1: which landing plays when the map and the mission's level both have one

**Answer.** On each of the ten levels that bring a landing, the level's own landing plays, because the map's landing is
taken out before the pick: every EXALT level's script removes, as it loads, every actor in the world whose `Tag` is
`deleteme` (Portent's level: `EXT_deleteme`) and every actor tagged `FogPod`, and the ten maps whose level brings a
landing tag their own landing (and its grounded Skyranger) exactly so. The other ten levels bring none and use the
map's landing, which those maps do not tag so. Without the removal both landings would be candidates:
the native pick walks every loaded level's prefab instances (F-96), so a streamed level's landing is a candidate
beside the map's, and the group would rotate with the play count.

**Evidence.**
- *The removal (read).* Each of the 20 levels has a `SeqEvent_LevelLoaded` ("Loaded and Visible") leading to two
  `SeqAct_RemoveActor` actions with a `Tag` set and no target, commented "Delete fogged bodies" (`deleteme`) and
  "Delete more fogpod crap" (`FogPod`). `SeqAct_RemoveActor.Activated` (XComGame, the same in stock, 2.x and v3) with
  no `TargetActor` walks `AllActors` and, for each actor of that tag, shuts an emitter down, force-destroys a KAsset,
  or hides and destroys anything else. Gas Station's level also removes `XComAlienPod_Abduction`.
- *What the maps tag.* `deleteme` on the 20 maps covers the terror dressing (dead civilians' KAssets, decals, blood
  emitters, terror and abduction pods: 4 to 114 actors a map) and, on 10 maps, the whole landing and its Skyranger:
  Police Station, Commercial Restaurant, Gas Station, Highway Construction, Office Paper, Truck Stop (data recovery),
  Military Ammo, Research Outpost, Street Overpass (covert extraction) and Portent (`EXT_deleteme`, its level removes
  that tag). Pier A Terror tags its landing `nodeleteme`. The other maps' landings carry `XComSpawnPoint` (the
  archetype's default) or `Group0`.
- *What the levels' landings carry (read).* Each of the ten levels with a landing has the landing prefab (frame,
  evac volume, start, `PointInSpace`, six soldier points) with the soldier points' tag `XComSpawnPoint` (no saved
  tag: the archetype's default), no grounded Skyranger and no Skyranger pieces. Police Station's level has two
  prefab instances of the landing, one of them empty.
- *Groups left.* Once the removal is done, every one of the 20 records has one group: the level's landing on the ten,
  the map's on the other ten (Pier A's `nodeleteme` among them). So the group index is 0 at any play count.
- *Seen.* EXP-72's three plays of Police Station's data recovery (out folders `<lab>\hidden-runs\sp9-police-*`, LWR
  2.x lab copy): `FindSpawnGroup: Looking for spawn points with tag: None`, then Long War's spawn mutator logging the
  squad's points `XComSpawnPoint_19` to `_24` at (1872 to 2160, -240 to 144, 48), which are the level's landing's,
  not the map's (1774 to 2062, -1776 to -1392). A play started by `open` has play count 0, so this alone does not
  tell the removal from the sort; the removal is read.
- *`ForcedSpawnGroupIndex`* (`XComTacticalGame.InitGame`, read): set from a `?SpawnGroup=<tag>` option to the number
  written after "Group" in the tag (0 for a tag without one), else -1. `XGBattle.GetSpawnGroup` returns it when it is
  not -1, else `GetSpawnGroupIndex(m_kDesc.m_iPlayCount)`; `GetSpawnPoints` hands the tag and index to
  `FindSpawnGroup`. The same index is the intro's `GroupNumber` and the Meld group.
- *The intro.* The ten levels with a landing are all played with `CIN_FastropeIntros`, whose place for each of those
  maps stands at the level's landing (36 units from Police Station's level frame; the dropship intro's place for the
  same maps stands at the map's deleteme Skyranger). The other levels play the dropship intro at the map's landing,
  except Commercial Alley and Convenience Store (fast rope at the map's landing). Each level with a landing hides its
  landing's frame or prefab on `CIN_HideForIntro` and shows it on `CIN_IntroFinished`, and turns the camera
  (`SeqAct_YawCamera`) as it loads.

**What stays inferred.** That `FindSpawnGroup` skips destroyed actors (F-96: medium; Long War's own respawned landings
rely on it), and that the level's `LevelLoaded` fires before the battle asks for spawn points (the Police Station
logs fit it). On a map whose landings are not tagged `deleteme`, a level with a landing of its own adds a group:
tags sort as text with their case (`Group0` < `XComSpawnPoint` < `deleteme`), and a tag the map and the level share
makes one group of twelve points.

## A-R2: the pick on these kinds when a map has several landings, and the evac's helpers

**Answer.** Long War's landing mutator stands aside on both kinds (A-R7), so the game's own pick runs (F-96): the
group at play count modulo the number of tags, or `?SpawnGroup=`. In the game's own content the question never arises:
each of the 20 maps has one live landing (Trainyard, Commercial Alley, Gas Station, Police Station, Research Outpost,
Rooftops and Pier A keep two more empty landing prefabs), and with the removal of A-R1 every record has one group.
The evac's floor marker, its two helpers and the trigger volumes stand at the landing that plays: the marker within
0.5 to 48 units of that landing's evac volume on all 20 levels (the map's landing on ten, the level's on ten).

**On a map of several landings** (an added kind, Part E) the squad lands at a group chosen at run time, while the
helpers stand at one place. Two things soften it, both read:
- *Any dropship volume is the evac.* `XComUnitPawn.Touch` sets `m_bInDropShip` and fires
  `SeqEvent_OnUnitTouchedDropshipVolume` for any `XComBuildingVolume` with `IsDropShip`, and on a covert extraction
  takes the operative out of the battle there; the level's script hears the class event, not a volume. So the
  operative leaves at whichever landing's volume it reaches.
- *The maps' own intro script removes the other landings' evac volumes.* On all 33 maps with several landings (the
  `--intro` census), `CIN_IntroFinished`, `CIN_IntroFinished1` and `CIN_IntroFinished2` (fired by the intro for group
  0, 1, 2) each show the played group's landing and Skyranger, destroy the other groups' evac volumes and turn off
  their Skyranger sounds. So after the intro only the played landing's volume is an evac, and the arrow, the marker
  and the reminder point at the donor's place, wherever that is.

**The maps' own Kismet round the intro, by group** (the Skyranger plan's read 1). Over the 105 maps with a landing
that the lab3 copy's records play (a few of them editor test records): 101 have intro events that act on something;
90 hide a Skyranger on `CIN_HideForIntro` (by its prefab instance or its mesh and emitter) and show it on
`CIN_IntroFinished`; one-landing maps hide and show their landing and Skyranger the same way (Liquor Store a lamp
post too). On the 33 maps with several landings every landing and Skyranger is hidden for the intro and only the
played group's are shown again: the others' Skyrangers stay hidden for the battle, their evac volumes are destroyed,
their sounds turned off. The game's `PrefabInstance` has a native `SetHidden` of its own (Engine, decompiled; the
2011 UDK's has none), so hiding a landing's or a Skyranger's prefab instance is how those maps hide its pieces (what
the native does is not read). This answers F-98's open question (CsmallScout_Farm's three Skyrangers are reached
through the prefab instances in its `Group0` to `Group2` lists).

## A-R3: how many arrays are switched on for a covert extraction

**Answer.** Stock Enemy Within: two. Long War Rebalance 2.x and v3 (beta 22): three. Data recovery: all of them, with no
objective look, in all three. The level's script counts two hacks to complete the objective in every case.

**Evidence** (`XGBattle_SPCovertOpsExtraction.InitRadarArrays`, run from state `Running`'s `BeginState` unless loading
a save). For mission type 5 it collects every `XComRadarArrayActor` and, when there are at least two, switches on a
random one, takes it out of the list, then another (stock), and a third (LWR 2.x and v3, the same bytecode in both).
With exactly two placed under Long War the third pick reads an empty list (an "Accessed None" in the log, two
switched on); with fewer than two none is switched on and the mission cannot be completed. Any other mission type
switches each array on with `ActivateRadar(false)`. `SeqAct_GetRadarArrayActors` hands the script two arrays
(`pisFirstArray`, `pisSecondArray`) for its camera, and the objective counter starts at 2.

## A-R4: what the templates hold by reference or by name; the evac group

**Answer.** By reference the templates hold, in every level, only Kismet variables declared in the level's own
`Main_Sequence` (`SeqVar_Object` with a `VarName`) and the covert extraction's two touch events' volumes:
- `pisEvac`: a `PointInSpace` 80 to 320 units over the floor marker (the camera's "Show the evac zone" and the UI
  arrow's target);
- `pisEvacWaypoint`: the floor marker (`XComLevelActor`, archetype `ARC_largeWaypoint_Floor`), shown by a
  `SeqAct_ToggleHidden` "Show evac zone UI";
- `pisEvacWaypointIcon`: a hidden `Emitter` over the marker, shown with it;
- data recovery: `pisTransmitter` and `pisDataRelay`, `PointInSpace`s 58 to 83 units from the first and second hold
  area's captured actor, which the script's camera looks at and reveals the map round
  (`SeqAct_AddVisibilityMapViewer`, "Reveal transmitter", "Reveal data relay");
- covert extraction: `SeqEvent_Touch` "Reinforcements volume" and "Reminder volume", each with its `TriggerVolume` as
  `Originator`;
- Liquor Store only: `pisCovertOperative` (its operative's point), used by nothing;
- the levels with a landing of their own: their landing's frame or prefab instance (hidden for the intro).

Everything else goes by class or by event names: the arrays and hold areas by class and their event names, the
operative and its pawn by `SeqAct_GetCovertOperative`, the dropship volume by the class event
`SeqEvent_OnUnitTouchedDropshipVolume`, the wave sets by the names of the actions that start them. Every named
variable a level finds is declared in that level, except Liquor Store's `bFirstWave` (declared by none there: its
"first wave" line never plays).

**The complete evac group** of a covert extraction level: the floor marker, `pisEvac`, `pisEvacWaypointIcon`, the
reminder and the reinforcements trigger volumes, and in 9 of 10 levels a third trigger volume of the evac volume's
size (288 by 480 by 192, either way round) standing on it, named by nothing. Plus, by class, every dropship volume.
A data recovery level's: the marker, `pisEvac`, `pisEvacWaypointIcon` (no trigger volume).

**The plan's group rule needs a change.** "A trigger volume whose box holds the floor marker" catches 28 of the 29
covert trigger volumes; Portent's reinforcements volume stands 1,795 units from its marker and does not hold it.
Every trigger volume of the 10 covert levels belongs to the evac, and the data recovery levels have none, so the rule
can be "every trigger volume of the level". Sizes: reminder volumes 1,120 to 5,552 units a side,
reinforcements volumes 2,112 to 5,566, heights 192 to 1,063.

**Where `pisEvacWaypoint` and `pisEvacWaypointIcon` are declared:** in each level's own Kismet, as `SeqVar_Object`s
holding the level's marker and emitter, in all 20 levels.

## A-R5: the ten graphs of each kind, op by op

**Answer.** One template per kind, with small, listed differences; nothing names a map but Truck Stop's call to the
fast-rope intro. Compared by op labels (class and every saved value that is no drawing, comment or link, references
written as what they point at) and by links, each level against the level nearest all the others
(`graph_differences`).

**Covert extraction** (template Commercial Alley): the same graph in Commercial Alley, Convenience Store, Highway
Construction, Pier A Terror and Trainyard. Differences:
- Military Ammo, Research Outpost, Street Overpass (levels with a landing): `CIN_HideForIntro` and
  `CIN_IntroFinished` listeners hiding and showing the landing (one `ToggleHidden`, one object variable) and a
  `SeqAct_YawCamera` with its angle (five or six ops, four or five links).
- Portent: removes `EXT_deleteme` in place of `deleteme`, and a `SeqAct_YawCamera` of -90.
- Liquor Store: `pisCovertOperative` added, `bFirstWave`'s declaration missing.

**Data recovery** (template Boulevard): the same graph in Boulevard, Demolition, Industrial Office and Rooftops.
Differences:
- Commercial Restaurant, Highway Construction, Office Paper (with a landing): as above, six ops.
- Police Station: as above, and one more `SeqAct_AddVisibilityMapViewer`.
- Truck Stop: as above, and a remote event `CIN_TruckStop_CNH` fired and heard ("Tell FastropeIntros map that this is
  the CNH version of Truckstop").
- Gas Station: as above, a `CNH_HideDropship` event, the removal of `XComAlienPod_Abduction`, an added
  `XGBattle_Running_BeginBlockFinished` listener, and its evac objective's text from the data recovery strings
  ("Report to EVAC zone.") where the other nine use the covert extraction's ("Eliminate remaining EXALT forces, or get
  to the EVAC zone.").

So a donor's script works on another map as it stands; a donor with a landing of its own brings a hide/show of that
landing and a camera turn that belong to it (and move with it).

## A-R6: the census

[exalt-missions-census.json](evidence/exalt-missions-census.json) (`summary` per level, `levels` in full, `bases`,
`graphs`). Corrections to the plan's section 3.2 table:

| | Data recovery (10) | Covert extraction (10) |
|---|---|---|
| Hold areas | 2; sequence 0 captures `ARC_Encoder_CapturePoint`, 1 `ARC_Transmitter_CapturePoint`; 2 or 3 turns; 3 to 14 tiles a side, not always whole tiles (10.83, 5.17); all plain boxes with no saved turn or scale | none |
| Arrays | 4 (Gas Station 5), shared names `RadarArrayUsed`, `RadarArrayNearby` | 4, own names `Array<N>Hacked`, `Array<N>Proximity` |
| Wave sets | 2 | 5: `StartWaveSpawner` (stopped by `StopWaveSpawner`) and `SpawnArray1..4Reinforcements` |
| Drop-in points | 24 to 61 | 19 to 64; Portent, Military Ammo, Research Outpost use destinations only |
| Trigger volumes | none | 3 (Convenience Store 2): evac-sized, reminder, reinforcements |
| Evac helpers | marker, `pisEvac`, icon emitter; plus the two hold areas' points | marker, `pisEvac`, icon emitter |
| Rebuild volumes | 2 to 4 | 0 to 3 |
| A landing of its own | 6 (fast-rope intro, no grounded Skyranger) | 4 (the same) |

- *An array's set.* Each covert array's `Array<N>Proximity` (fired when the operative first stands where it could
  hack it, `CanInteract`) leads to an Activate Remote Event `SpawnArray<N>Reinforcements`, the set's `EventName`;
  `XComWaveSystem` starts a set once that action's `ActivateCount` is over 0. All 40 arrays map this way.
- *Distance from each covert array to the nearest destination of its set* (D5), in tiles across the floor: 0.92 to
  21.18; 34 of 40 within 8.6, 38 within 14; the two farthest are Portent's array 1 (19.78) and Highway Construction's
  array 4 (21.18). The farthest destination of a set is 5.9 to 23.4 tiles from its array.
- *The clear of the triggers* (`kismet_talk.py` over each map and every level loaded with it, as the export reads
  it): on every covert extraction it takes the reminder volume (Liquor Store's 1,440 by 1,440; Research Outpost's
  `TriggerVolume_1`), keeps the reinforcements volume and the evac-sized one, and switches off seven events, among
  them the four `Array<N>Proximity` listeners. Those are what fire the four `SpawnArray<N>Reinforcements` actions, so
  **the clear leaves all four array sets with no trigger: a cleared covert extraction gets no array reinforcements**
  (F-330). The talk rule follows a fired remote event to its listeners only, and no listener hears those names: the
  wave system watches the action itself. On data recovery the clear takes no volume and cuts no set.
- *Grounded Skyrangers.* No level has one, with its landing or alone.

## A-R7: Long War v3 (beta 22)

**Answer.** On both kinds v3 does what 2.x does: no landing mutator, no `HideDropShip`, three arrays, pods kept out of
the hold areas; and its EXALT AI goes by where the objectives stand. Nothing in it matches "(Covert Extraction)" or
"(Capture and Hold)".
- *Landing mutator* (`XComLZMutator.PostLevelLoaded`): after adding the map packs' landing lines (new in v3), it
  logs "Disabled for MissionType" and does nothing more for mission type 5 or 6 (or council types 3 and 4). So no
  Long War line, a map pack's included, plays on these kinds, `HideDropShip` does not run and the grounded Skyranger
  of the landing used stands (as far as the map's own script shows it: A-R2). The Hold the Line landing comes after
  that test and never runs here either.
- *The operative's start* (`XComSpawnMutator.InitOpStartLoc`, types 5 and 6): the points of unit type 10; only when
  there is exactly one does it keep pods 2,048 units from it (`OP_PROXIMITY` 32, counted in steps of 64, in
  `DefaultRandomSpawns.ini`). Two operative points or more switch that check off (the battle still picks one).
- *Pods and the hold areas* (`IsInsideCaptureVolume`, type 6 with `AVOID_CAPTURE_ZONES = true`): a pod place inside
  any `XComCapturePointVolume` by `EncompassesPoint` is refused. v3 adds a walk test (`CanWalkToXCOM`: a pod place
  with no route to XCOM's landing is refused).
- *Arrays:* three (A-R3); `XGBattle_SPCovertOpsExtraction` is byte for byte the 2.x class.
- *Its EXALT AI* (`LWR_AlienMoves`): EXALT's units are leashed to 12 tiles (across the floor) of an anchor
  (`LeashAnchors`, `LeashCheck`): the active hold area's `Location` on a data recovery, the location of every
  switched-on array on a covert extraction. One unit is "the hacker" (`HackerSpot`, `HackerHandOff`): it heads for
  the active hold area, which it tests with `EncompassesPoint` at its feet and 96 units up (`InHackZone`) and reads
  by the volume's components' bounding box and the nearest valid floor to the volume's `Location`.
- *Display names:* the words occur only in a settings text ("How many Covert Extraction and Data Recovery missions
  Bradford explains..."). `RebalanceMutator.IsExaltMission` is mission types 5, 6, 13 or a scavenger operation.

## A-R8: how a hold area counts its units and draws its border

**Answer.** Neither tile by tile. It counts the living units whose pawns touch the volume (`TouchingActors`), and draws
its border from its brush component's world bounds, an axis-aligned box less 16 units on each side. Long War's pod
check and its AI use `EncompassesPoint`. All three go through the brush's collision as the actor holds it, and a
volume stretched by `DrawScale3D` is read and touched at its stretched size by the game (F-125: no-spawn volumes;
F-170: a made building's floor volumes, unevenly stretched, touched by the units at their stretched shape). So a
stretched volume is enough; the brush's vertices need not be written for its size (only a turn would need them, as
for the evac volume, F-98).

**Evidence** (`XComCapturePointVolume`, the same in stock, 2.x and v3).
- `UpdateCaptureState`: `foreach TouchingActors(class'XComUnitPawn')`, counting alive units of the alien team (16) and
  XCOM (8), battle scanners left out; aliens and no XCOM is "in danger" (the hack advances at the alien turn's
  start, `OnActivePlayerChanged`), both is "held", none is "uncontested". `Touch` and `UnTouch` of a unit pawn call it
  again. A unit counts when its collision cylinder overlaps the brush, so a face part way across a tile takes a unit
  on that tile when the face is within the pawn's radius of its middle (inferred; the radius not read).
- `InitVisualizationComponent`: the border effect `FX_Zone_Marker.P_Zone_Marker` sized by `BrushComponent.Bounds`'
  extent less 16 on each axis, placed at the bounds' origin.
- `UpdateIndicatorArrow` points at the captured actor's bounds, 192 up: the arrow follows the actor, not the volume.

**For D7.** Nothing in the game snaps a hold area to tiles; but which tiles' units count depends on where the faces
fall within the tiles. The game's own are 3 to 14 tiles a side, some by halves.

## What this changes in the plan

- **A-R1 / D1, B2, G9.** A level's own landing plays only because the map's landing is tagged `deleteme`. On a new
  map, a donor with a landing of its own adds a group unless the Build tags the map's landings `deleteme` (or takes
  them out) in the variant; with them left, the squad lands at the map's landing or the donor's by play count, and
  the intro's group follows. A donor without one lands at the map's landing, but **every donor removes everything
  the new map tags `deleteme`**: on the 14 maps that tag their one landing so (F-99: 13 `deleteme` and Portent's
  `EXT_deleteme`; besides the EXALT maps, DLC1_1_LowFriends, URB_CommercialAlley, URB_PierA and URB_ResearchOutpost)
  a default donor (Liquor Store, Boulevard) would leave the squad no landing at all, and on any map it removes the
  terror dressing and pods tagged so.
- **Today's editor, G9's words.** On the ten maps whose level brings a landing, the squad lands at the level's
  landing whatever the project's zones do: a zone holding the map's own landing moves a landing the mission's script
  removes. G9's warning ("the squad lands where <map> has its own landing") is right for the other ten only.
  Recommendation for **D1**: take a donor **with** a landing of its own (`URB_PoliceStation_CNH`, played;
  `URB_ResearchOutpost_CovExt`, 19 points) and have the Build give the variant's own landings a tag the script
  removes (`deleteme`) wherever the project places the donor's landing as its zone, so the one landing that plays is
  the donor's, with its evac and helpers in one level, on any map, a map with no landing of its own included. Keep
  the default donors as the second way only with a check that no landing of the map is tagged `deleteme`. The
  `deleteme` rule also needs a line in G9's warning and in B3.
- **A-R2 / B1, B3, risks.** With a donor's own landing as the only one, the helpers follow one landing and B3's
  "more than one landing it may use" warning concerns only the default donors. On a map of several landings without
  that, the helpers stand at one place while the squad's group rotates; the game removes the others' evac volumes
  after the intro, so a warning is right, as B3 has it.
- **A-R3 / F2.** F2's warning: below two arrays a covert extraction cannot be completed (none is switched on); with two
  under Long War all are on. Three or more placed is the game's case.
- **A-R4 / B1, Part C, Part D.** B1's group: the marker, `pisEvac`, the icon emitter and every trigger volume of a
  covert level (not "whose box holds the marker": Portent). Data recovery: a hold area's group must take its
  `pisTransmitter` or `pisDataRelay` point along (F-335), or the camera and the fog reveal stay at the old place
  (EXP-55 moves capture point 1 without it).
- **A-R5 / risk "the script may hold more than was read".** Closed: one template per kind.
- **A-R6 / D5, E3, F-246's clear.** D5: 20 tiles flags one of the game's 40 arrays (Highway Construction's array 4,
  21.18); 22 tiles flags none, 14 flags two. Recommendation: 22. The clear of the triggers must keep the
  `Array<N>Proximity` chains (or the actions the wave sets watch) on every kept or added covert extraction before
  Part E; it is a bug of today's Build (F-330, to go into KNOWN-BUGS).
- **A-R7 / G9, E1.** G9 stands for v3 too, map packs' lines included. E1's display names: no words to keep.
- **A-R8 / D7, Part C.** Recommendation for **D7**: the Snap setting (the default), with the compiler counting the
  floor tiles whose middles the box takes in; a stretched `DrawScale3D` is enough (no vertices); R5 still shows it in
  a run.
